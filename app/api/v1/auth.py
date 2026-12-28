
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models.driver_registration import DriverRegistration
from app.models.user import User
from app.schemas.auth import CurrentUserResponse, TokenResponse
from app.services.auth_service import (
    authenticate_user,
    create_user_access_token,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = authenticate_user(
        db=db,
        email=form_data.username,
        password=form_data.password,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_user_access_token(user)

    return TokenResponse(access_token=access_token)


@router.get("/me", response_model=CurrentUserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    driver_id = None

    if current_user.role == "DRIVER":
        registration = db.scalar(
            select(DriverRegistration).where(
                DriverRegistration.user_id == current_user.id,
                DriverRegistration.status == "APPROVED",
            )
        )

        if registration:
            driver_id = registration.driver_id

    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "driver_id": driver_id,
    }
