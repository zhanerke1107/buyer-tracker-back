"""Serialises DB rows into the camelCase snapshot the React app works with."""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .models import Client, Item, Order, Shipment, User


def _client(c: Client) -> dict:
    return {"id": c.code, "name": c.name, "phone": c.phone, "city": c.city}


def _order(o: Order, client_code: str) -> dict:
    return {
        "id": o.code, "clientId": client_code, "originCountry": o.origin_country, "originCity": o.origin_city,
        "destCity": o.dest_city, "createdAt": o.created_at, "eta": o.eta or "", "baseStage": o.base_stage,
        "supplier": o.supplier, "supplierContact": o.supplier_contact, "notes": o.notes or "",
        "archived": o.archived, "token": o.token,
        "files": [{"id": f.id, "name": f.name, "size": f.size, "kind": f.kind, "data": f.data, "at": f.at} for f in o.files],
    }


def _item(i: Item, order_code: str, client_code: str, ship_code: str | None) -> dict:
    return {
        "id": i.code, "orderId": order_code, "clientId": client_code, "name": i.name, "qty": i.qty,
        "price": i.price, "photo": i.photo, "shipmentId": ship_code,
    }


def _shipment(s: Shipment) -> dict:
    return {
        "id": s.code, "carrier": s.carrier, "track": s.track or "", "originCity": s.origin_city, "destCity": s.dest_city,
        "route": s.route, "stage": s.stage, "eta": s.eta or "", "delayed": s.delayed, "createdAt": s.created_at,
        "events": [{"stage": e.stage, "city": e.city, "at": e.at, "note": e.note or ""} for e in s.events],
    }


def build(clients, orders, items, shipments, demo: bool) -> dict:
    cmap = {c.id: c.code for c in clients}
    omap = {o.id: o.code for o in orders}
    smap = {s.id: s.code for s in shipments}
    return {
        "demo": demo,
        "clients": [_client(c) for c in clients],
        "orders": [_order(o, cmap.get(o.client_id, "")) for o in orders],
        "items": [_item(i, omap[i.order_id], cmap.get(i.client_id, ""), smap.get(i.shipment_id)) for i in items if i.order_id in omap],
        "shipments": [_shipment(s) for s in shipments],
    }


def user_snapshot(db: Session, user: User) -> dict:
    uid = user.id
    clients = db.scalars(select(Client).where(Client.user_id == uid).order_by(Client.id)).all()
    orders = db.scalars(select(Order).where(Order.user_id == uid).options(selectinload(Order.files)).order_by(Order.id)).all()
    items = db.scalars(select(Item).where(Item.user_id == uid).order_by(Item.id)).all()
    shipments = db.scalars(select(Shipment).where(Shipment.user_id == uid).options(selectinload(Shipment.events)).order_by(Shipment.id)).all()
    return build(clients, orders, items, shipments, user.demo)


def public_snapshot(db: Session, order: Order) -> dict:
    """Only what the public tracking page needs: one order, its items and shipments. No phone/supplier data."""
    items = sorted(order.items, key=lambda i: i.id)
    ship_ids = {i.shipment_id for i in items if i.shipment_id}
    shipments = db.scalars(select(Shipment).where(Shipment.id.in_(ship_ids)).options(selectinload(Shipment.events)).order_by(Shipment.id)).all() if ship_ids else []
    snap = build([order.client], [order], items, shipments, False)
    c = snap["clients"][0]
    c["name"] = (c["name"] or "").split(" ")[0]
    c["phone"] = ""
    o = snap["orders"][0]
    o.update({"supplier": "", "supplierContact": "", "notes": "", "files": []})
    for it in snap["items"]:
        it["price"] = 0
    return snap
