# app/routers/contact.py
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlmodel import Session
from typing import List

from app.db.session import get_session
from app import crud
from app.schemas import ContactCreate, ContactRead
from app.services.email_service import send_contact_email
from app.core.config import settings

router = APIRouter(prefix="/contacts", tags=["contacts"])

@router.post("/", response_model=ContactRead)
def create_contact(
    contact: ContactCreate,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    saved_contact = crud.create_contact(session, contact)

    # Queue background email sending
    background_tasks.add_task(
        send_contact_email,
        settings.CONTACT_RECEIVER_EMAIL,  # company email configured in .env
        contact.name,
        contact.email,
        contact.subject,
        contact.message,
    )

    return saved_contact

