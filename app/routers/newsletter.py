from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.models import NewsletterSubscription
from app.schemas import NewsletterSubscribeRequest, NewsletterResponse
from app.db.session import get_session

router = APIRouter(prefix="/newsletter", tags=["newsletter"])

@router.post("/subscribe", response_model=NewsletterResponse)
def subscribe(request: NewsletterSubscribeRequest, session: Session = Depends(get_session)):
    # check if already subscribed
    existing = session.exec(
        select(NewsletterSubscription).where(NewsletterSubscription.email == request.email)
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="Email already subscribed")

    subscription = NewsletterSubscription(email=request.email)
    session.add(subscription)
    session.commit()
    session.refresh(subscription)

    return subscription

