"""Push notification service with Firebase Cloud Messaging integration."""

import logging
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import settings
from app.models import Guard, GuardNotification

logger = logging.getLogger(__name__)


async def send_push_notification(
    guard_ids: list[int],
    title: str,
    body: str,
    data: dict | None,
    db: AsyncSession,
) -> list[int]:
    """
    Send push notification to specified guards and save to database.

    In development mode (or if no Firebase credentials), logs instead of sending.
    Always saves notifications to GuardNotification table.

    Args:
        guard_ids: List of guard IDs to notify.
        title: Notification title.
        body: Notification body text.
        data: Optional data payload.
        db: Async database session.

    Returns:
        List of created notification IDs.
    """
    notification_ids = []
    data = data or {}

    # Fetch guards with FCM tokens
    result = await db.execute(select(Guard).where(Guard.id.in_(guard_ids)))
    guards = result.scalars().all()

    tokens = [g.fcm_token for g in guards if g.fcm_token]

    # Save notification records
    for guard_id in guard_ids:
        notification = GuardNotification(
            guard_id=guard_id,
            title=title,
            body=body,
            data=data,
            sent_at=datetime.now(timezone.utc),
            delivered=False,
        )
        db.add(notification)
        await db.flush()
        notification_ids.append(notification.id)

    # Send via Firebase or log in development
    if settings.ENVIRONMENT == "development" or not tokens:
        logger.info(
            f"[DEV] Push notification: title='{title}', body='{body}', "
            f"guards={guard_ids}, tokens={len(tokens)}"
        )
    else:
        try:
            import firebase_admin
            from firebase_admin import credentials, messaging

            # Initialize Firebase if not already done
            if not firebase_admin._apps:
                cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
                firebase_admin.initialize_app(cred)

            message = messaging.MulticastMessage(
                tokens=tokens,
                notification=messaging.Notification(title=title, body=body),
                data={k: str(v) for k, v in data.items()},
            )
            response = messaging.send_each_for_multicast(message)
            logger.info(
                f"FCM sent: {response.success_count} success, "
                f"{response.failure_count} failures"
            )

            # Mark delivered
            for notification_id in notification_ids:
                result = await db.execute(
                    select(GuardNotification).where(GuardNotification.id == notification_id)
                )
                notif = result.scalar_one_or_none()
                if notif:
                    notif.delivered = True

        except Exception as e:
            logger.error(f"FCM send failed: {e}")

    return notification_ids
