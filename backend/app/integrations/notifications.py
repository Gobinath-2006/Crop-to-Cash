import logging
import uuid

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Notification


logger = logging.getLogger(__name__)


def create_notification(
    db: Session,
    user_id: uuid.UUID,
    title: str,
    message: str,
    notification_type: str = "info",
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
    )
    db.add(notif)

    settings = get_settings()
    if settings.FCM_SERVER_KEY:
        logger.info("FCM dispatch hook ready for user %s: %s", user_id, title)
    return notif
