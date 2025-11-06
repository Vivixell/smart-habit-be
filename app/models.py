# app/models.py
from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey, func
from enum import Enum
import uuid

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    full_name: str
    email: str = Field(unique=True, index=True)
    hashed_password: str
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class NotificationType(str, Enum):
    HABIT_REMINDER = "habit_reminder"
    ACHIEVEMENT = "achievement"
    STREAK_MILESTONE = "streak_milestone"
    ENCOURAGEMENT = "encouragement"
    GOAL_DEADLINE = "goal_deadline"
    WEEKLY_SUMMARY = "weekly_summary"

class NotificationStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    READ = "read"
    DISMISSED = "dismissed"

class Notification(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    title: str = Field(max_length=200)
    message: str = Field(sa_column=Column(Text))
    notification_type: NotificationType
    status: NotificationStatus = Field(default=NotificationStatus.PENDING)

    is_popup: bool = Field(default=True)
    popup_priority: int = Field(default=1)
    popup_duration: Optional[int] = Field(default=5000)

    is_push: bool = Field(default=False)
    push_sent_at: Optional[datetime] = None

    scheduled_for: Optional[datetime] = None
    expires_at: Optional[datetime] = None

    extra_data: Optional[str] = Field(default=None)  # JSON string for extra data

    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime, default=datetime.utcnow),
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow),
    )

class UserNotificationSettings(SQLModel, table=True):  # type: ignore[call-arg]
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")

    enable_popups: bool = Field(default=True)
    popup_frequency: int = Field(default=3)  # Max popups per day
    quiet_hours_start: Optional[str] = Field(default="22:00")
    quiet_hours_end: Optional[str] = Field(default="08:00")

    enable_push: bool = Field(default=True)
    habit_reminders: bool = Field(default=True)
    achievements: bool = Field(default=True)
    weekly_summaries: bool = Field(default=True)

    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime, default=datetime.utcnow),
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow),
    )

class Contact(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100)
    email: str = Field(index=True, max_length=120)
    subject: str = Field(max_length=200)
    message: str = Field(sa_column=Column(Text))
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=func.now()),
    )

class PasswordResetOTP(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True)
    otp: str
    expires_at: datetime
    is_used: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class NewsletterSubscription(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, nullable=False)
    email: str = Field(index=True, unique=True, nullable=False)
    subscribed_at: datetime = Field(default_factory=datetime.utcnow)

