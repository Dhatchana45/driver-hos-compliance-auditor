
from math import ceil

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


def create_user(db: Session, payload: UserCreate) -> User:
    email = str(payload.email).lower()

    existing = db.query(User).filter(User.email == email).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def get_user(db: Session, user_id: int) -> User:
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return user


def list_users(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
) -> dict:
    query = db.query(User)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (User.email.ilike(term))
            | (User.full_name.ilike(term))
        )

    if role:
        query = query.filter(User.role == role)

    if is_active is not None:
        query = query.filter(User.is_active == is_active)

    total = query.with_entities(func.count(User.id)).scalar() or 0

    users = (
        query.order_by(User.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    total_pages = ceil(total / page_size) if total else 0

    return {
        "total_records": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "returned_count": len(users),
        "has_next": page < total_pages,
        "has_previous": page > 1 and total_pages > 0,
        "data": users,
    }


def update_user(
    db: Session,
    user_id: int,
    payload: UserUpdate,
    acting_user_id: int,
) -> User:
    user = get_user(db, user_id)
    updates = payload.model_dump(exclude_unset=True)

    new_role = updates.get("role", user.role)
    new_active = updates.get("is_active", user.is_active)

    removes_admin = (
        user.role == "ADMIN"
        and user.is_active
        and (new_role != "ADMIN" or new_active is False)
    )

    if removes_admin:
        if user.id == acting_user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot remove your own active ADMIN access.",
            )

        remaining_admins = (
            db.query(User)
            .filter(
                User.role == "ADMIN",
                User.is_active.is_(True),
                User.id != user.id,
            )
            .count()
        )

        if remaining_admins == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove the last active administrator.",
            )

    for field, value in updates.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)

    return user
