from fastapi import HTTPException, status


class AppError(HTTPException):
    """Structured API error with bilingual message support."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message_en: str,
        message_ta: str = "",
        details: dict | None = None,
    ):
        super().__init__(
            status_code=status_code,
            detail={
                "error": {
                    "code": code,
                    "message": message_en,
                    "message_ta": message_ta or message_en,
                    "details": details or {},
                }
            },
        )


def not_found(entity: str) -> AppError:
    return AppError(
        status.HTTP_404_NOT_FOUND,
        "NOT_FOUND",
        f"{entity} not found",
        f"{entity} கிடைக்கவில்லை",
    )


def forbidden(msg: str = "You do not have permission to perform this action") -> AppError:
    return AppError(
        status.HTTP_403_FORBIDDEN,
        "FORBIDDEN",
        msg,
        "இந்த செயலைச் செய்ய உங்களுக்கு அனுமதி இல்லை",
    )


def bad_request(msg: str, msg_ta: str = "") -> AppError:
    return AppError(
        status.HTTP_400_BAD_REQUEST,
        "BAD_REQUEST",
        msg,
        msg_ta or msg,
    )
