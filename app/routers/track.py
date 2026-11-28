from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Order
from ..schemas import DataOut
from ..snapshot import public_snapshot

router = APIRouter(prefix="/api/track", tags=["public"])


@router.get("/{token}", response_model=DataOut)
def track(token: str, db: Session = Depends(get_db)):
    """Public tracking by the order's secret link token — no auth."""
    order = db.scalar(select(Order).where(Order.token == token, Order.archived.is_(False)))
    if not order:
        raise HTTPException(404, {"field": "token", "message": "Заказ не найден"})
    return DataOut(data=public_snapshot(db, order))
