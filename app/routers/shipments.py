from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..domain import ALL_CITIES, CARRIERS, KZ_CITIES, STAGES, TRACK_RE, build_route, next_num, now_ms
from ..models import Item, Shipment, ShipmentEvent, User
from ..schemas import DataOut, EventIn, ItemIdsIn, ShipmentIn
from ..security import current_user
from ..snapshot import user_snapshot
from .common import codes, fail, get_owned

router = APIRouter(prefix="/api", tags=["shipments"])


def _validate(body: ShipmentIn):
    if body.carrier not in CARRIERS:
        fail("carrier", "Неизвестный перевозчик")
    if body.track and not TRACK_RE.match(body.track.strip()):
        fail("track", "Только латиница, цифры, «-», от 4 символов")
    if body.origin_city not in ALL_CITIES:
        fail("originCity", "Неизвестный город отправления")
    if body.dest_city not in KZ_CITIES:
        fail("destCity", "Город назначения должен быть в Казахстане")


def _items_by_codes(db: Session, user: User, item_codes: list[str]) -> list[Item]:
    if not item_codes:
        return []
    return list(db.scalars(select(Item).where(Item.user_id == user.id, Item.code.in_(item_codes))))


def _locked_ids(db: Session, user: User) -> set[int]:
    return set(db.scalars(select(Shipment.id).where(Shipment.user_id == user.id, Shipment.stage > 1)))


@router.post("/shipments", response_model=DataOut, status_code=201)
def create_shipment(body: ShipmentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _validate(body)
    now = now_ms()
    code = "SH-" + str(next_num(codes(db, Shipment, user), 301))
    s = Shipment(user_id=user.id, code=code, carrier=body.carrier, track=body.track.strip(), origin_city=body.origin_city,
                 dest_city=body.dest_city, route=build_route(body.origin_city, body.dest_city), stage=1, eta=body.eta or "",
                 delayed=False, created_at=now,
                 events=[ShipmentEvent(stage=1, city=body.origin_city, at=now, note="Отправление создано")])
    db.add(s)
    db.flush()
    locked = _locked_ids(db, user)
    for it in _items_by_codes(db, user, body.item_ids):
        if it.shipment_id not in locked:
            it.shipment_id = s.id
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message=f"Отправление {code} создано")


@router.put("/shipments/{code}", response_model=DataOut)
def update_shipment(code: str, body: ShipmentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _validate(body)
    s = get_owned(db, Shipment, user, code)
    s.carrier = body.carrier
    s.track = body.track.strip()
    s.eta = body.eta or ""
    s.dest_city = body.dest_city
    if s.stage <= 1:  # origin can only change before handover to carrier
        s.origin_city = body.origin_city
    s.route = build_route(s.origin_city, s.dest_city)
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message="Отправление обновлено")


@router.delete("/shipments/{code}", response_model=DataOut)
def delete_shipment(code: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = get_owned(db, Shipment, user, code)
    for it in db.scalars(select(Item).where(Item.shipment_id == s.id)):
        it.shipment_id = None
    db.delete(s)
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message=f"{code} удалено")


@router.post("/shipments/{code}/events", response_model=DataOut, status_code=201)
def add_event(code: str, body: EventIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Manual status update: appends an event and moves the shipment to the given stage."""
    s = get_owned(db, Shipment, user, code)
    if not body.city.strip():
        fail("city", "Укажите город")
    if body.at > now_ms() + 60_000:
        fail("at", "Нельзя указать время в будущем")
    s.stage = body.stage
    s.delayed = False if body.stage == 7 else body.delayed
    s.events.append(ShipmentEvent(stage=body.stage, city=body.city.strip(), at=body.at, note=body.note.strip()))
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message=f"{code}: {STAGES[body.stage]}")


@router.post("/shipments/{code}/items", response_model=DataOut)
def assign_items(code: str, body: ItemIdsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = get_owned(db, Shipment, user, code)
    if s.stage > 1:
        fail("shipment", f"{code} уже передано перевозчику — товары добавить нельзя", 409)
    locked = _locked_ids(db, user)
    moved = 0
    for it in _items_by_codes(db, user, body.item_ids):
        if it.shipment_id in locked or it.shipment_id == s.id:
            continue
        it.shipment_id = s.id
        moved += 1
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message=f"В {code} добавлено: {moved} тов." if moved else None)


@router.post("/items/unassign", response_model=DataOut)
def unassign_items(body: ItemIdsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    locked = _locked_ids(db, user)
    moved = 0
    for it in _items_by_codes(db, user, body.item_ids):
        if it.shipment_id and it.shipment_id not in locked:
            it.shipment_id = None
            moved += 1
    db.commit()
    return DataOut(data=user_snapshot(db, user), message=f"Возвращено в нераспределённые: {moved}" if moved else None)


@router.get("/clients")
def list_clients(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_snapshot(db, user)["clients"]


@router.get("/orders")
def list_orders(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_snapshot(db, user)["orders"]


@router.get("/shipments")
def list_shipments(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_snapshot(db, user)["shipments"]
