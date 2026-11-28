from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import User


def fail(field: str, message: str, code: int = status.HTTP_422_UNPROCESSABLE_CONTENT):
    raise HTTPException(code, {"field": field, "message": message})


def get_owned(db: Session, model, user: User, code: str):
    row = db.scalar(select(model).where(model.user_id == user.id, model.code == code))
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, {"field": "id", "message": f"{code} не найден"})
    return row


def codes(db: Session, model, user: User) -> list[str]:
    return list(db.scalars(select(model.code).where(model.user_id == user.id)))
