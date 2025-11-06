from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from sqlmodel import Session, select
from datetime import timedelta, datetime

from app.models import User, PasswordResetOTP
from app import schemas 
from app.db.session import get_session
from app import crud
from app.core.security import verify_password, create_access_token, decode_access_token, hash_password
from app.core.config import settings

import random
from app.services.email_service import send_contact_email, send_password_reset_email


router = APIRouter(prefix="/auth", tags=["auth"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


@router.post("/register", response_model=schemas.UserResponse)
def register(user: schemas.UserCreate, session: Session = Depends(get_session)):
    existing_user = crud.get_user_by_email(session, user.email)
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    new_user = crud.create_user(session, user.full_name, user.email, user.password)
    return new_user


@router.post("/login", response_model=schemas.TokenResponse)
def login(user: schemas.UserLogin, session: Session = Depends(get_session)):
    db_user = crud.get_user_by_email(session, user.email)
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    access_token = create_access_token({"sub": db_user.email})
    return {"access_token": access_token, "token_type": "bearer"}


def get_current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)):
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )

    email = payload["sub"]  # now sub contains the email
    user = crud.get_user_by_email(session, email)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


@router.get("/me", response_model=schemas.UserResponse)
def read_me(current_user=Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=schemas.UserResponse)
def update_me(payload: schemas.UserUpdate, session: Session = Depends(get_session), current_user=Depends(get_current_user)):
    if payload.full_name:
        current_user.full_name = payload.full_name
    if payload.email:
        current_user.email = payload.email
    if payload.password:
        current_user.hashed_password = hash_password(payload.password)
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(session: Session = Depends(get_session), current_user=Depends(get_current_user)):
    session.delete(current_user)
    session.commit()
    return None


@router.post("/logout")
def logout():
    return {"message": "Successfully logged out. Please discard your token client-side."}


@router.post("/forgot-password")
def forgot_password(request: schemas.ForgotPasswordRequest, session: Session = Depends(get_session)):
    user = crud.get_user_by_email(session, request.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # generate 4-digit OTP
    otp = f"{random.randint(1000, 9999)}"
    expires_at = datetime.utcnow() + timedelta(minutes=5)

    reset_otp = PasswordResetOTP(email=request.email, otp=otp, expires_at=expires_at)
    session.add(reset_otp)
    session.commit()

    # send OTP via email
    send_password_reset_email(user.email, otp)

    return {"message": "OTP sent to your email."}


@router.post("/verify-reset-otp", response_model=schemas.VerifyOTPResponse)
def verify_reset_otp(request: schemas.VerifyOTPRequest, session: Session = Depends(get_session)):
    record = session.exec(
        select(PasswordResetOTP).where(
            PasswordResetOTP.email == request.email,
            PasswordResetOTP.otp == request.otp,
            PasswordResetOTP.is_used == False,
            PasswordResetOTP.expires_at > datetime.utcnow(),
        )
    ).first()

    if not record:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")

    record.is_used = True
    session.add(record)
    session.commit()

    # issue short-lived reset token
    token = create_access_token(
        {"sub": request.email, "purpose": "reset_password"},
        expires_delta=timedelta(minutes=15),
    )

    return {"reset_token": token, "message": "OTP verified, you can now reset your password."}


@router.post("/reset-password")
def reset_password(request: schemas.ResetPasswordRequest, session: Session = Depends(get_session)):
    payload = decode_access_token(request.token)
    if not payload or payload.get("purpose") != "reset_password":
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    email = payload.get("sub")
    user = crud.get_user_by_email(session, email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.hashed_password = hash_password(request.new_password)
    session.add(user)
    session.commit()
    return {"message": "Password reset successfully"}

@router.post("/resend-reset-otp")
def resend_reset_otp(request: schemas.ForgotPasswordRequest, session: Session = Depends(get_session)):
    user = crud.get_user_by_email(session, request.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Invalidate active OTPs
    old_otps = session.exec(
        select(PasswordResetOTP).where(
            PasswordResetOTP.email == request.email,
            PasswordResetOTP.is_used == False,
            PasswordResetOTP.expires_at > datetime.utcnow(),
        )
    ).all()
    for otp in old_otps:
        otp.is_used = True
        session.add(otp)
    session.commit()

    # Generate new OTP
    otp_code = f"{random.randint(1000, 9999)}"
    expires_at = datetime.utcnow() + timedelta(minutes=5)
    reset_otp = PasswordResetOTP(email=request.email, otp=otp_code, expires_at=expires_at)
    session.add(reset_otp)
    session.commit()

    # Send email
    send_password_reset_email(user.email, otp_code)

    return {"message": "A new OTP has been sent to your email."}

