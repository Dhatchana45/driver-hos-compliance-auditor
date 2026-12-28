from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.password import PasswordChangeRequest
from app.services.password_service import change_user_password

router = APIRouter(
    prefix="/password",
    tags=["Password"],
)


@router.post(
    "/change",
    status_code=status.HTTP_200_OK,
)
def change_password_endpoint(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    change_user_password(
        db=db,
        user=current_user,
        payload=payload,
    )

    return {"message": "Password changed successfully."}