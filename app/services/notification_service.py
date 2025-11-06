from typing import Dict, List, Optional
from datetime import datetime, timedelta
import json
import asyncio
import random
from sqlmodel import Session, select

from app.db.session import get_session
from app.schemas import NotificationCreate
from app.models import Notification, NotificationStatus, NotificationType
from app.crud import (
    create_habit_reminder,
    create_achievement_notification,
    create_streak_milestone,
    get_pending_popups,
    create_notification,
)


class NotificationService:
    """Service class for managing notifications"""

    def __init__(self):
        self.active_campaigns = {}

    async def schedule_habit_reminders(self, session: Session):
        """Schedule habit reminders based on user habits and preferences"""
        # This would integrate with your habit tracking logic
        # Example implementation:

        # Get all users with active habits that need reminders
        # For each user:
        #   - Check their notification settings
        #   - Check if reminder is due
        #   - Create reminder notification

        pass  # Implement based on your habit model

    async def check_achievement_triggers(
        self, session: Session, user_id: int, habit_id: int
    ):
        """Check if user has earned any achievements"""
        # Example achievement checks:
        achievements = []

        # Check for streak milestones (3, 7, 14, 30, 100 days, etc.)
        # Check for habit completion milestones
        # Check for consistency achievements

        for achievement in achievements:
            create_achievement_notification(
                session, user_id, achievement["title"], achievement["description"]
            )

    async def send_weekly_summaries(self, session: Session):
        """Send weekly progress summaries to users"""
        # Get all users who want weekly summaries
        # Generate summary data
        # Create summary notifications
        pass

    async def cleanup_expired_notifications(self, session: Session):
        """Remove expired notifications"""
        expired_notifications = session.exec(
            select(Notification).where(
                Notification.expires_at < datetime.utcnow(),
                Notification.status.in_(
                    [NotificationStatus.PENDING, NotificationStatus.SENT]
                ),
            )
        ).all()

        for notification in expired_notifications:
            notification.status = NotificationStatus.DISMISSED

        session.commit()
        return len(expired_notifications)


# Background task functions
async def notification_scheduler():
    """Background task to handle scheduled notifications"""
    service = NotificationService()

    while True:
        try:
            with next(get_session()) as session:
                await service.schedule_habit_reminders(session)
                await service.cleanup_expired_notifications(session)

            # Run every 5 minutes
            await asyncio.sleep(300)

        except Exception as e:
            print(f"Notification scheduler error: {e}")
            await asyncio.sleep(60)  # Wait 1 minute before retry


# Utility functions for creating notifications
def trigger_habit_completion_flow(
    session: Session, user_id: int, habit_id: int, habit_name: str
):
    """Trigger notifications when a habit is completed"""
    # This could check for streaks, achievements, etc.

    # Example: Check if this completion creates a milestone
    # streak_count = get_current_streak(session, user_id, habit_id)
    # if streak_count in [3, 7, 14, 30, 100]:
    #     create_streak_milestone(session, user_id, habit_name, streak_count)

    pass


def create_motivational_notification(session: Session, user_id: int, habit_name: str):
    """Create a motivational notification for users who might be struggling"""

    messages = [
        f"Don't give up on your {habit_name} habit! Every small step counts. 💪",
        f"Remember why you started {habit_name}. You've got this! 🌟",
        f"Consistency beats perfection. Get back to your {habit_name} habit! 🎯",
        f"Your {habit_name} habit is waiting for you. Let's do this! 🚀",
    ]

    message = random.choice(messages)

    notification_data = NotificationCreate(
        user_id=user_id,
        title="Stay Strong! 💪",
        message=message,
        notification_type=NotificationType.ENCOURAGEMENT,
        is_popup=True,
        popup_priority=1,
        is_push=True,
        expires_at=datetime.utcnow() + timedelta(days=1),
    )

    return create_notification(session, notification_data)


# WebSocket manager for real-time notifications
class NotificationManager:
    """WebSocket manager for real-time popup notifications"""

    def __init__(self):
        self.active_connections: Dict[int, List] = {}  # user_id -> [connections]

    async def connect(self, websocket, user_id: int):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)

    def disconnect(self, websocket, user_id: int):
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

    async def send_notification(self, user_id: int, notification: dict):
        if user_id in self.active_connections:
            connections = self.active_connections[user_id].copy()
            for connection in connections:
                try:
                    await connection.send_json(notification)
                except:
                    # Remove dead connections
                    self.disconnect(connection, user_id)

    async def send_popup_notification(self, session: Session, user_id: int):
        """Send pending popup notifications via WebSocket"""
        popups = get_pending_popups(session, user_id)

        for popup in popups:
            notification_data = {
                "id": popup.id,
                "title": popup.title,
                "message": popup.message,
                "type": popup.notification_type,
                "priority": popup.popup_priority,
                "duration": popup.popup_duration,
                "extra_data": json.loads(popup.extra_data)
                if popup.extra_data
                else None,
            }

            await self.send_notification(user_id, notification_data)

            # Mark as sent
            popup.status = NotificationStatus.SENT

        session.commit()


# Global notification manager instance
notification_manager = NotificationManager()


# WebSocket endpoint (add this to your router)
from fastapi import WebSocket, WebSocketDisconnect


async def notification_websocket_endpoint(websocket: WebSocket, user_id: int):
    """WebSocket endpoint for real-time notifications"""
    await notification_manager.connect(websocket, user_id)
    try:
        while True:
            # Keep connection alive and listen for client messages
            data = await websocket.receive_text()

            # Handle client messages (like marking notifications as read)
            if data == "get_popups":
                with next(get_session()) as session:
                    await notification_manager.send_popup_notification(session, user_id)

    except WebSocketDisconnect:
        notification_manager.disconnect(websocket, user_id)
