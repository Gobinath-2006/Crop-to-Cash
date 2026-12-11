from io import BytesIO
from pathlib import Path
import uuid

import boto3
from PIL import Image, UnidentifiedImageError

from app.core.config import get_settings
from app.core.exceptions import bad_request


ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_DOC_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}


class StorageService:
    """S3/MinIO object storage with automatic local disk fallback for development."""

    def __init__(self):
        self.settings = get_settings()
        self.upload_dir = Path(self.settings.LOCAL_UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def _s3_client(self):
        return boto3.client(
            "s3",
            endpoint_url=self.settings.S3_ENDPOINT_URL,
            aws_access_key_id=self.settings.S3_ACCESS_KEY,
            aws_secret_access_key=self.settings.S3_SECRET_KEY,
            region_name=self.settings.S3_REGION,
        )

    def validate_and_compress_image(
        self, raw_bytes: bytes, content_type: str, max_bytes: int | None = None
    ) -> tuple[bytes, bytes, str]:
        limit = max_bytes or self.settings.MAX_UPLOAD_BYTES
        if content_type not in ALLOWED_IMAGE_MIME_TYPES:
            raise bad_request(
                "Unsupported image type. Allowed: JPEG, PNG, WebP.",
                "ஆதரிக்கப்படாத பட வகை. JPEG, PNG அல்லது WebP பயன்படுத்தவும்.",
            )
        if len(raw_bytes) > limit:
            raise bad_request(
                f"Image exceeds maximum size of {limit // (1024 * 1024)} MB.",
                "படத்தின் அளவு அதிகமாக உள்ளது.",
            )

        try:
            img = Image.open(BytesIO(raw_bytes))
            img.verify()
            img = Image.open(BytesIO(raw_bytes)).convert("RGB")
        except (UnidentifiedImageError, OSError):
            raise bad_request("Invalid or corrupted image file.", "தவறான படக் கோப்பு.")

        # Resize large uploads to max 1600px while preserving aspect ratio
        img.thumbnail((1600, 1600))
        compressed_buf = BytesIO()
        img.save(compressed_buf, format="JPEG", quality=82, optimize=True)

        thumb = img.copy()
        thumb.thumbnail((400, 400))
        thumb_buf = BytesIO()
        thumb.save(thumb_buf, format="JPEG", quality=75, optimize=True)

        return compressed_buf.getvalue(), thumb_buf.getvalue(), "image/jpeg"

    def upload_bytes(self, key: str, data: bytes, content_type: str) -> str:
        if self.settings.STORAGE_BACKEND == "s3":
            try:
                client = self._s3_client()
                client.put_object(
                    Bucket=self.settings.S3_BUCKET_NAME,
                    Key=key,
                    Body=data,
                    ContentType=content_type,
                )
                return f"s3://{self.settings.S3_BUCKET_NAME}/{key}"
            except Exception:
                # Fallback to local storage in dev if MinIO isn't running
                if not self.settings.is_development:
                    raise

        dest = self.upload_dir / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return f"/uploads/{key}"

    def save_image_with_thumbnail(self, folder: str, raw_bytes: bytes, content_type: str) -> tuple[str, str]:
        compressed, thumb, mime = self.validate_and_compress_image(raw_bytes, content_type)
        file_id = str(uuid.uuid4())
        main_key = f"{folder}/{file_id}.jpg"
        thumb_key = f"{folder}/thumbs/{file_id}_thumb.jpg"
        main_url = self.upload_bytes(main_key, compressed, mime)
        thumb_url = self.upload_bytes(thumb_key, thumb, mime)
        return main_url, thumb_url
