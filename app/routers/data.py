from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas import DataOut
from ..security import current_user
from ..seed import clear_user_data, load_demo
from ..snapshot import user_snapshot

router = APIRouter(prefix="/api", tags=["data"])


@router.get("/data", response_model=DataOut)
def get_data(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Everything the buyer's workspace needs: clients, orders, items, shipments (+events)."""
    return DataOut(data=user_snapshot(db, user))


@router.post("/demo", response_model=DataOut)
def load_demo_data(user: User = Depends(current_user), db: Session = Depends(get_db)):
    load_demo(db, user)
    db.commit()
    return DataOut(data=user_snapshot(db, user), message="Демо-данные загружены")


@router.delete("/data", response_model=DataOut)
def clear_data(user: User = Depends(current_user), db: Session = Depends(get_db)):
    clear_user_data(db, user)
    user.demo = False
    db.commit()
    return DataOut(data=user_snapshot(db, user), message="Демо-данные удалены")
