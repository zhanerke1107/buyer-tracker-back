from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..domain import COUNTRIES, KZ_CITIES, next_num, now_ms, public_token
from ..models import Client, Item, Order, OrderFile, User
from ..schemas import DataOut, FileIn, OrderIn, OrderPatch
from ..security import current_user
from ..snapshot import user_snapshot
from .common import codes, fail, get_owned

router = APIRouter(prefix="/api/orders", tags=["orders"])


def _validate(body: OrderIn):
    if not body.client_id:
        fail("client", "Выберите клиента")
    if body.client_id == "__new" and len(body.new_client_name.strip()) < 2:
        fail("client", "Укажите имя клиента")
    if not body.supplier.strip():
        fail("supplier", "Укажите поставщика")
    if body.origin_country not in COUNTRIES or body.origin_city not in COUNTRIES[body.origin_country]:
        fail("originCity", "Неизвестный город отправления")
    if body.dest_city not in KZ_CITIES:
        fail("destCity", "Город назначения должен быть в Казахстане")
    for i, r in enumerate(body.items):
        if not r.name.strip():
            fail(f"i{i}", "Укажите название товара")


def _resolve_client(db: Session, user: User, body: OrderIn) -> Client:
    if body.client_id == "__new":
        code = "C-" + str(next_num(codes(db, Client, user), 1)).zfill(2)
        c = Client(user_id=user.id, code=code, name=body.new_client_name.strip(), phone=body.new_client_phone.strip(), city=body.dest_city)
        db.add(c)
        db.flush()
        return c
    return get_owned(db, Client, user, body.client_id)


def _fields(body: OrderIn, client: Client) -> dict:
    return dict(client_id=client.id, supplier=body.supplier.strip(), supplier_contact=body.supplier_contact.strip(),
                origin_country=body.origin_country, origin_city=body.origin_city, dest_city=body.dest_city,
                eta=body.eta or "", notes=body.notes or "")


def _item_counter(db: Session, user: User):
    n = next_num(codes(db, Item, user), 1)
    while True:
        yield "IT-" + str(n).zfill(4)
        n += 1


@router.post("", response_model=DataOut, status_code=201)
def create_order(body: OrderIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _validate(body)
    client = _resolve_client(db, user, body)
    code = "BT-" + str(next_num(codes(db, Order, user), 1001))
    order = Order(user_id=user.id, code=code, created_at=now_ms(), base_stage=0, archived=False, token=public_token(), **_fields(body, client))
    db.add(order)
    db.flush()
    gen = _item_counter(db, user)
    for r in body.items:
        db.add(Item(user_id=user.id, code=next(gen), order_id=order.id, client_id=client.id, name=r.name.strip(), qty=r.qty, price=r.price, photo=r.photo))
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message=f"Заказ {code} создан")


@router.put("/{code}", response_model=DataOut)
def update_order(code: str, body: OrderIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _validate(body)
    order = get_owned(db, Order, user, code)
    client = _resolve_client(db, user, body)
    for k, v in _fields(body, client).items():
        setattr(order, k, v)
    existing = {i.code: i for i in order.items}
    keep = {r.id for r in body.items if r.id}
    for c, it in existing.items():
        if c not in keep:
            db.delete(it)
    gen = _item_counter(db, user)
    for r in body.items:
        vals = dict(name=r.name.strip(), qty=r.qty, price=r.price, photo=r.photo, client_id=client.id)
        if r.id and r.id in existing:
            for k, v in vals.items():
                setattr(existing[r.id], k, v)
        else:
            db.add(Item(user_id=user.id, code=next(gen), order_id=order.id, **vals))
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message="Изменения сохранены")


@router.patch("/{code}", response_model=DataOut)
def patch_order(code: str, body: OrderPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Archive / unarchive, change base stage (0/1) or save the note."""
    order = get_owned(db, Order, user, code)
    msg = None
    if body.archived is not None:
        order.archived = body.archived
        msg = f"Заказ {code} перенесён в архив" if body.archived else "Заказ возвращён из архива"
    if body.base_stage is not None:
        order.base_stage = body.base_stage
    if body.notes is not None:
        order.notes = body.notes
        msg = msg or "Заметка сохранена"
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message=msg)


@router.delete("/{code}", response_model=DataOut)
def delete_order(code: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(get_owned(db, Order, user, code))
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message=f"Заказ {code} удалён")


@router.post("/{code}/token", response_model=DataOut)
def regenerate_token(code: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    order = get_owned(db, Order, user, code)
    order.token = public_token()
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message="Новая ссылка создана, старая больше не работает")


@router.post("/{code}/files", response_model=DataOut, status_code=201)
def add_file(code: str, body: FileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    order = get_owned(db, Order, user, code)
    if body.kind not in ("Фото", "PDF", "Документ"):
        fail("kind", "Неизвестный тип файла")
    db.add(OrderFile(order_id=order.id, name=body.name[:255], size=max(0, body.size), kind=body.kind, data=body.data, at=now_ms()))
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code, message="Файл прикреплён")


@router.delete("/{code}/files/{file_id}", response_model=DataOut)
def remove_file(code: str, file_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    order = get_owned(db, Order, user, code)
    f = db.scalar(select(OrderFile).where(OrderFile.id == file_id, OrderFile.order_id == order.id))
    if not f:
        fail("file", "Файл не найден", 404)
    db.delete(f)
    db.commit()
    return DataOut(data=user_snapshot(db, user), id=code)
