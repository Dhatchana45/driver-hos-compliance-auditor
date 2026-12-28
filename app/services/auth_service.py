
from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.models.user import User


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    user = db.query(User).filter(
        User.email == email.lower()
    ).first()

    if user is None or not user.is_active:
        return None

    if not verify_password(password, user.password_hash):
        return None

    return user


def create_user_access_token(user: User) -> str:
    return create_access_token(
        subject=str(user.id),
        token_version=user.token_version,
    )
