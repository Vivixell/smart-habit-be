# Create app/routers/notifications.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import Session
from typing import List, Optional

from app.db.session import get_session
from app.models import NotificationType, NotificationStatus
from app.schemas import (
    NotificationCreate,
    NotificationRead,
    NotificationUpdate,
    UserNotificationSettingsRead,
    UserNotificationSettingsUpdate,
)
from app.crud import (
    create_notification,
    get_user_notifications,
    get_pending_popups,
    update_notification_status,
    mark_notifications_as_read,
    get_user_notification_settings,
    create_or_update_notification_settings,
    create_habit_reminder,
    create_achievement_notification,
    create_streak_milestone,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


# You'll need to implement this dependency based on your auth system
def get_current_user_id():
    # Return current authenticated user ID
    return 1  # Placeholder


@router.get("/popups", response_model=List[NotificationRead])
def get_popup_notifications(
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Get pending popup notifications for the current user"""
    popups = get_pending_popups(session, current_user_id)

    # Mark as sent
    for popup in popups:
        popup.status = NotificationStatus.SENT
    session.commit()

    return popups


@router.get("/", response_model=List[NotificationRead])
def get_notifications(
    status_filter: Optional[NotificationStatus] = Query(None),
    notification_type: Optional[NotificationType] = Query(None),
    limit: int = Query(50, le=100),
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Get notifications for the current user"""
    return get_user_notifications(
        session, current_user_id, status_filter, notification_type, limit
    )


@router.patch("/{notification_id}/status")
def update_notification_status_endpoint(
    notification_id: int,
    status_update: NotificationUpdate,
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Update notification status (mark as read, dismissed, etc.)"""
    notification = update_notification_status(
        session, notification_id, status_update.status
    )

    # Verify the notification belongs to the current user
    if notification.user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this notification",
        )

    return {"status": "updated", "notification_id": notification_id}


@router.patch("/mark-read")
def mark_multiple_as_read(
    notification_ids: List[int],
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Mark multiple notifications as read"""
    count = mark_notifications_as_read(session, current_user_id, notification_ids)
    return {"marked_as_read": count}


@router.get("/settings", response_model=UserNotificationSettingsRead)
def get_notification_settings(
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Get user's notification settings"""
    settings = get_user_notification_settings(session, current_user_id)
    if not settings:
        # Create default settings
        settings = create_or_update_notification_settings(session, current_user_id, {})
    return settings


@router.put("/settings")
def update_notification_settings(
    settings_update: UserNotificationSettingsUpdate,
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Update user's notification settings"""
    settings_data = settings_update.dict(exclude_unset=True)
    settings = create_or_update_notification_settings(
        session, current_user_id, settings_data
    )
    return {"status": "updated", "settings": settings}


# Helper endpoints for creating specific types of notifications
@router.post("/habit-reminder")
def create_habit_reminder_endpoint(
    habit_name: str,
    habit_id: int,
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Create a habit reminder notification"""
    notification = create_habit_reminder(session, current_user_id, habit_name, habit_id)
    return {"status": "created", "notification_id": notification.id}


@router.post("/achievement")
def create_achievement_endpoint(
    achievement_title: str,
    description: str,
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Create an achievement notification"""
    notification = create_achievement_notification(
        session, current_user_id, achievement_title, description
    )
    return {"status": "created", "notification_id": notification.id}


@router.post("/streak-milestone")
def create_streak_milestone_endpoint(
    habit_name: str,
    streak_count: int,
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Create a streak milestone notification"""
    notification = create_streak_milestone(
        session, current_user_id, habit_name, streak_count
    )
    return {"status": "created", "notification_id": notification.id}


@router.get("/unread-count")
def get_unread_count(
    session: Session = Depends(get_session),
    current_user_id: int = Depends(get_current_user_id),
):
    """Get count of unread notifications"""
    notifications = get_user_notifications(
        session, current_user_id, NotificationStatus.PENDING
    )
    return {"unread_count": len(notifications)}
