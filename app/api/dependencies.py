
from typing import Callable

import jwt
from fastapi import Depends, HTTPException, Path, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.database import get_db
from app.models.driver import Driver
from app.models.driver_registration import DriverRegistration
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login"
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(token)

        user_id = payload.get("sub")
        token_version = payload.get("ver")

        if user_id is None or token_version is None:
            raise credentials_exception

        user_id = int(user_id)
        token_version = int(token_version)

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_exception

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if (
        user is None
        or not user.is_active
        or user.token_version != token_version
    ):
        raise credentials_exception

    return user


def get_linked_driver(
    current_user: User,
    db: Session,
) -> Driver:
    registration = db.query(DriverRegistration).filter(
        DriverRegistration.user_id == current_user.id,
        DriverRegistration.status == "APPROVED",
        DriverRegistration.driver_id.isnot(None),
    ).first()

    if registration is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No approved driver profile is linked to this account.",
        )

    driver = db.get(Driver, registration.driver_id)

    if driver is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The linked driver profile could not be found.",
        )

    return driver


def get_current_driver(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Driver:
    if current_user.role != "DRIVER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is available only to driver accounts.",
        )

    return get_linked_driver(current_user, db)


def require_driver_access(*allowed_roles: str) -> Callable:
    def access_checker(
        driver_id: int = Path(...),
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:

        if current_user.role == "DRIVER":
            linked_driver = get_linked_driver(
                current_user,
                db,
            )

            if linked_driver.id != driver_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You can access only your own driver records.",
                )

            return current_user

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )

        return current_user

    return access_checker


def require_roles(*allowed_roles: str) -> Callable:
    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )

        return current_user

    return role_checker
