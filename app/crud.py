# app/crud.py
from sqlmodel import select, Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from app.models import User, Contact
from app.core.security import hash_password, verify_password
from datetime import datetime, timedelta
from typing import List, Optional
import json

from app.core.security import hash_password
from app.models import (
    Notification,
    UserNotificationSettings,
    NotificationType,
    NotificationStatus,
)
from app.schemas import NotificationCreate, NotificationUpdate, ContactCreate

def create_user(session: Session, full_name: str, email: str, password: str):
    hashed_pw = hash_password(password)
    user = User(
        full_name=full_name, email=email, hashed_password=hashed_pw, is_active=True
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user

def get_user_by_email(session: Session, email: str):
    statement = select(User).where(User.email == email)
    return session.exec(statement).first()

def authenticate_user(session, username_or_email: str, password: str):
    statement = select(User).where(
        (User.email == username_or_email) | (User.username == username_or_email)
    )
    user = session.exec(statement).first()
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user

def create_notification(session, notification_data: NotificationCreate) -> Notification:
    """Create a new notification"""
    notification = Notification(**notification_data.dict())
    session.add(notification)
    try:
        session.commit()
        session.refresh(notification)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Error creating notification",
        )
    return notification

def get_user_notifications(
    session,
    user_id: int,
    status_filter: Optional[NotificationStatus] = None,
    notification_type: Optional[NotificationType] = None,
    limit: int = 50,
) -> List[Notification]:
    """Get notifications for a user with optional filters"""
    statement = select(Notification).where(Notification.user_id == user_id)

    if status_filter:
        statement = statement.where(Notification.status == status_filter)

    if notification_type:
        statement = statement.where(Notification.notification_type == notification_type)

    # Only show non-expired notifications
    statement = statement.where(
        (Notification.expires_at.is_(None))
        | (Notification.expires_at > datetime.utcnow())
    )

    statement = statement.order_by(Notification.created_at.desc()).limit(limit)
    return session.exec(statement).all()

def get_pending_popups(session, user_id: int) -> List[Notification]:
    """Get pending popup notifications for a user"""
    # Check user's notification settings first
    settings = get_user_notification_settings(session, user_id)
    if not settings or not settings.enable_popups:
        return []

    # Check if we're in quiet hours
    if is_quiet_hours(settings):
        return []

    # Check daily popup limit
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_popups = session.exec(
        select(Notification).where(
            Notification.user_id == user_id,
            Notification.is_popup == True,
            Notification.status.in_([NotificationStatus.SENT, NotificationStatus.READ]),
            Notification.created_at >= today_start,
        )
    ).all()

    if len(today_popups) >= settings.popup_frequency:
        return []

    # Get pending popups
    statement = (
        select(Notification)
        .where(
            Notification.user_id == user_id,
            Notification.status == NotificationStatus.PENDING,
            Notification.is_popup == True,
            (Notification.scheduled_for.is_(None))
            | (Notification.scheduled_for <= datetime.utcnow()),
            (Notification.expires_at.is_(None))
            | (Notification.expires_at > datetime.utcnow()),
        )
        .order_by(Notification.popup_priority.desc(), Notification.created_at.asc())
    )

    return session.exec(statement).all()

def update_notification_status(
    session, notification_id: int, status: NotificationStatus
) -> Notification:
    """Update notification status"""
    notification = session.get(Notification, notification_id)
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found"
        )

    notification.status = status
    notification.updated_at = datetime.utcnow()
    session.commit()
    session.refresh(notification)
    return notification

def mark_notifications_as_read(
    session, user_id: int, notification_ids: List[int]
) -> int:
    """Mark multiple notifications as read"""
    statement = select(Notification).where(
        Notification.id.in_(notification_ids), Notification.user_id == user_id
    )
    notifications = session.exec(statement).all()

    count = 0
    for notification in notifications:
        if notification.status != NotificationStatus.READ:
            notification.status = NotificationStatus.READ
            notification.updated_at = datetime.utcnow()
            count += 1

    session.commit()
    return count

def get_user_notification_settings(
    session, user_id: int
) -> Optional[UserNotificationSettings]:
    """Get user's notification settings"""
    statement = select(UserNotificationSettings).where(
        UserNotificationSettings.user_id == user_id
    )
    return session.exec(statement).first()

def create_or_update_notification_settings(
    session, user_id: int, settings_data: dict
) -> UserNotificationSettings:
    """Create or update user notification settings"""
    existing = get_user_notification_settings(session, user_id)

    if existing:
        for key, value in settings_data.items():
            if value is not None:
                setattr(existing, key, value)
        existing.updated_at = datetime.utcnow()
        session.commit()
        session.refresh(existing)
        return existing
    else:
        settings = UserNotificationSettings(user_id=user_id, **settings_data)
        session.add(settings)
        session.commit()
        session.refresh(settings)
        return settings


def is_quiet_hours(settings: UserNotificationSettings) -> bool:
    """Check if current time is within user's quiet hours"""
    if not settings.quiet_hours_start or not settings.quiet_hours_end:
        return False

    now = datetime.utcnow().time()
    start = datetime.strptime(settings.quiet_hours_start, "%H:%M").time()
    end = datetime.strptime(settings.quiet_hours_end, "%H:%M").time()

    if start <= end:
        return start <= now <= end
    else:  # Quiet hours span midnight
        return now >= start or now <= end

def create_habit_reminder(session, user_id: int, habit_name: str, habit_id: int):
    """Create a habit reminder notification"""
    notification_data = NotificationCreate(
        user_id=user_id,
        title=f"Time for {habit_name}! 🎯",
        message=f"Don't break your streak! Complete your {habit_name} habit now.",
        notification_type=NotificationType.HABIT_REMINDER,
        is_popup=True,
        popup_priority=2,
        is_push=True,
        expires_at=datetime.utcnow() + timedelta(hours=2),
        extra_data=json.dumps({"habit_id": habit_id, "habit_name": habit_name}),
    )
    return create_notification(session, notification_data)

def create_achievement_notification(
    session, user_id: int, achievement_title: str, description: str
):
    """Create an achievement notification"""
    notification_data = NotificationCreate(
        user_id=user_id,
        title=f"🏆 Achievement Unlocked!",
        message=f"{achievement_title}: {description}",
        notification_type=NotificationType.ACHIEVEMENT,
        is_popup=True,
        popup_priority=3,
        popup_duration=8000,  # Longer duration for achievements
        is_push=True,
        extra_data=json.dumps({"achievement": achievement_title}),
    )
    return create_notification(session, notification_data)

def create_streak_milestone(session, user_id: int, habit_name: str, streak_count: int):
    """Create a streak milestone notification"""
    notification_data = NotificationCreate(
        user_id=user_id,
        title=f"🔥 {streak_count} Day Streak!",
        message=f"Amazing! You've maintained your {habit_name} habit for {streak_count} days straight!",
        notification_type=NotificationType.STREAK_MILESTONE,
        is_popup=True,
        popup_priority=3,
        popup_duration=10000,
        is_push=True,
        extra_data=json.dumps({"habit_name": habit_name, "streak_count": streak_count}),
    )
    return create_notification(session, notification_data)

def create_contact(session: Session, contact_data: ContactCreate) -> Contact:
    contact = Contact(**contact_data.dict())
    session.add(contact)
    session.commit()
    session.refresh(contact)
    return contact

def list_contacts(session: Session, limit: int = 50):
    statement = select(Contact).order_by(Contact.created_at.desc()).limit(limit)
    return session.exec(statement).all()