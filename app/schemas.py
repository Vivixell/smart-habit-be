# app/schemas.py

from sqlmodel import SQLModel
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional
from enum import Enum
import uuid

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    is_active: bool

    class Config:
        from_attributeg = True

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None

class NotificationType(str, Enum):
    INFO = "info"
    WARNING = "warning"
    SUCCESS = "success"
    ERROR = "error"

class NotificationStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    READ = "read"
    FAILED = "failed"

class NotificationCreate(SQLModel):
    user_id: int
    title: str
    message: str
    notification_type: NotificationType
    is_popup: bool = True
    popup_priority: int = 1
    popup_duration: Optional[int] = 5000
    is_push: bool = False
    scheduled_for: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    extra_data: Optional[str] = None

class NotificationRead(SQLModel):
    id: int
    title: str
    message: str
    notification_type: NotificationType
    status: NotificationStatus
    is_popup: bool
    popup_priority: int
    popup_duration: Optional[int]
    scheduled_for: Optional[datetime]
    expires_at: Optional[datetime]
    extra_data: Optional[str]
    created_at: datetime

class NotificationUpdate(SQLModel):
    status: Optional[NotificationStatus] = None

class UserNotificationSettingsRead(SQLModel):
    id: int
    user_id: int
    enable_popups: bool
    popup_frequency: int
    quiet_hours_start: Optional[str]
    quiet_hours_end: Optional[str]
    enable_push: bool
    habit_reminders: bool
    achievements: bool
    weekly_summaries: bool

class UserNotificationSettingsUpdate(SQLModel):
    enable_popups: Optional[bool] = None
    popup_frequency: Optional[int] = None
    quiet_hours_start: Optional[str] = None
    quiet_hours_end: Optional[str] = None
    enable_push: Optional[bool] = None
    habit_reminders: Optional[bool] = None
    achievements: Optional[bool] = None
    weekly_summaries: Optional[bool] = None

class ContactCreate(BaseModel):
    name: str
    email: EmailStr
    subject: str
    message: str

class ContactRead(BaseModel):
    id: int
    name: str
    email: EmailStr
    subject: str
    message: str
    created_at: datetime

    class Config:
        from_attributes = True

class NewsletterSubscribeRequest(BaseModel):
    email: EmailStr

class NewsletterResponse(BaseModel):
    id: uuid.UUID
    email: EmailStr
    subscribed_at: datetime

    class Config:
        orm_mode = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str

class VerifyOTPResponse(BaseModel):
    reset_token: str
    message: str

