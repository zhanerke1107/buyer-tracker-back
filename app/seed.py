"""Demo data — Python port of seed() from the frontend's core.js. Dates are relative to "now"."""
from datetime import date, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from .domain import build_route, now_ms, public_token
from .models import Client, Item, Order, Shipment, ShipmentEvent, User

DAY_MS = 86_400_000


def clear_user_data(db: Session, user: User) -> None:
    uid = user.id
    # events/files cascade via FK
    db.execute(delete(Item).where(Item.user_id == uid))
    db.execute(delete(Shipment).where(Shipment.user_id == uid))
    db.execute(delete(Order).where(Order.user_id == uid))
    db.execute(delete(Client).where(Client.user_id == uid))
    db.flush()


def load_demo(db: Session, user: User) -> None:
    clear_user_data(db, user)
    n = now_ms()

    def t(d: float, h: int | None = None) -> int:
        x = datetime.fromtimestamp((n - d * DAY_MS) / 1000).replace(hour=10 if h is None else h, minute=15, second=0, microsecond=0)
        return min(int(x.timestamp() * 1000), n - 600_000)

    def f(d: int) -> str:
        return (date.today() + timedelta(days=d)).isoformat()

    P = {"tan": "assets/sneaker-tan.png", "blue": "assets/sneaker-blue.png", "red": "assets/sneaker-red.png",
         "white": "assets/sneaker-white.png", "cam": "assets/camera.png"}

    clients = {}
    for code, name, phone, city in [
        ("C-01", "Айгерим Сапарова", "+7 701 000 00 01", "Алматы"),
        ("C-02", "Данияр Ахметов", "+7 701 000 00 02", "Астана"),
        ("C-03", "Мадина Ким", "+7 701 000 00 03", "Алматы"),
        ("C-04", "Ержан Тулегенов", "+7 701 000 00 04", "Шымкент"),
        ("C-05", "Алина Ли", "+7 701 000 00 05", "Караганда"),
    ]:
        clients[code] = Client(user_id=user.id, code=code, name=name, phone=phone, city=city)
    db.add_all(clients.values())

    orders = {}
    for code, c, co, oc, dc, cr, eta, base, sup, cont in [
        ("BT-1038", "C-02", "Корея", "Сеул", "Астана", 16, -8, 1, "Демо-поставщик · Сеул", "—"),
        ("BT-1041", "C-01", "Китай", "Гуанчжоу", "Алматы", 9, 4, 1, "Демо-поставщик · рынок Байюнь", "WeChat: demo_gz"),
        ("BT-1042", "C-02", "Китай", "Иу", "Астана", 8, 6, 1, "Демо-поставщик · Иу", "WeChat: demo_yw"),
        ("BT-1043", "C-03", "Корея", "Сеул", "Алматы", 6, 1, 1, "Демо-поставщик · Тондэмун", "KakaoTalk: demo_kr"),
        ("BT-1044", "C-04", "Турция", "Стамбул", "Шымкент", 14, -2, 1, "Демо-поставщик · Лалели", "WhatsApp: demo_tr"),
        ("BT-1045", "C-05", "Казахстан", "Алматы", "Караганда", 3, 2, 1, "Демо-шоурум · Алматы", "—"),
        ("BT-1046", "C-01", "Китай", "Гуанчжоу", "Алматы", 2, 14, 1, "Демо-поставщик · рынок Байюнь", "WeChat: demo_gz"),
        ("BT-1047", "C-03", "Турция", "Стамбул", "Алматы", 1, 18, 0, "Демо-поставщик · Лалели", "WhatsApp: demo_tr"),
        ("BT-1048", "C-05", "Великобритания", "Лондон", "Алматы", 7, 5, 1, "Демо-бутик Givenchy · Лондон", "WhatsApp: demo_uk"),
        ("BT-1049", "C-03", "Испания", "Барселона", "Алматы", 2, 12, 1, "Демо-магазин Arena · Барселона", "WhatsApp: demo_es"),
        ("BT-1050", "C-02", "ОАЭ", "Дубай", "Астана", 5, 2, 1, "Демо-магазин Apple · Dubai Mall", "WhatsApp: demo_ae"),
    ]:
        orders[code] = Order(user_id=user.id, code=code, client=clients[c], origin_country=co, origin_city=oc, dest_city=dc,
                             created_at=t(cr), eta=f(eta), base_stage=base, supplier=sup, supplier_contact=cont,
                             notes="", archived=False, token=public_token())
    db.add_all(orders.values())

    ships = {}
    E = lambda stage, city, at, note="": ShipmentEvent(stage=stage, city=city, at=at, note=note)  # noqa: E731
    for code, carrier, track, o, d, stage, eta, ev in [
        ("SH-299", "dhl", "DEMO-1Z-48210", "Сеул", "Астана", 7, -8, [E(1, "Сеул", t(15)), E(2, "Сеул", t(14)), E(3, "Инчхон", t(13)), E(5, "Алматы", t(12)), E(6, "Алматы", t(11)), E(7, "Астана", t(9), "Получено клиентом")]),
        ("SH-301", "cargo", "DEMO-GZ-55812", "Гуанчжоу", "Алматы", 4, 4, [E(1, "Гуанчжоу", t(7)), E(2, "Гуанчжоу", t(6)), E(3, "Гуанчжоу", t(5)), E(4, "Урумчи", t(3)), E(4, "Хоргос", t(0, 9), "Ожидает таможенного оформления")]),
        ("SH-302", "kazpost", "DEMO-RR-30917", "Иу", "Астана", 2, 6, [E(1, "Иу", t(4)), E(2, "Иу", t(2))]),
        ("SH-305", "dhl", "DEMO-1Z-77104", "Сеул", "Алматы", 5, 1, [E(1, "Сеул", t(5)), E(2, "Сеул", t(4)), E(3, "Инчхон", t(3)), E(5, "Алматы", t(0, 7), "Таможенное оформление")]),
        ("SH-306", "cargo", "DEMO-IST-2204", "Стамбул", "Шымкент", 4, -2, [E(1, "Стамбул", t(13)), E(2, "Стамбул", t(12)), E(3, "Стамбул", t(11)), E(4, "Баку", t(7))]),
        ("SH-307", "kazpost", "DEMO-KZ-88410", "Алматы", "Караганда", 6, 2, [E(1, "Алматы", t(2)), E(2, "Алматы", t(1)), E(6, "Алматы", t(0, 8))]),
        ("SH-308", "cargo", "", "Гуанчжоу", "Алматы", 1, 14, [E(1, "Гуанчжоу", t(1), "Посылка формируется на складе")]),
        ("SH-309", "dhl", "DEMO-1Z-90231", "Лондон", "Алматы", 4, 5, [E(1, "Лондон", t(6)), E(2, "Лондон", t(5)), E(3, "Лондон", t(4)), E(4, "Стамбул", t(1, 14), "Транзит через хаб в Стамбуле")]),
        ("SH-310", "dhl", "DEMO-1Z-90544", "Дубай", "Астана", 5, 2, [E(1, "Дубай", t(4)), E(2, "Дубай", t(3)), E(3, "Дубай", t(2)), E(5, "Алматы", t(0, 9), "Таможенное оформление")]),
    ]:
        ships[code] = Shipment(user_id=user.id, code=code, carrier=carrier, track=track, origin_city=o, dest_city=d,
                               route=build_route(o, d), stage=stage, eta=f(eta), delayed=False, created_at=ev[0].at, events=ev)
    db.add_all(ships.values())
    db.flush()

    for code, o, c, name, qty, price, photo, sh in [
        ("IT-0101", "BT-1038", "C-02", "Кроссовки белые", 1, 38900, P["white"], "SH-299"),
        ("IT-0102", "BT-1041", "C-01", "Кроссовки замшевые, бежевые", 2, 21500, P["tan"], "SH-301"),
        ("IT-0103", "BT-1042", "C-02", "Кроссовки беговые, синие", 1, 18900, P["blue"], "SH-301"),
        ("IT-0104", "BT-1042", "C-02", "Рюкзак городской, чёрный", 1, 12400, None, "SH-302"),
        ("IT-0105", "BT-1043", "C-03", "Плёночная камера", 1, 64000, P["cam"], "SH-305"),
        ("IT-0106", "BT-1044", "C-04", "Кеды кожаные, красные", 3, 16700, P["red"], "SH-306"),
        ("IT-0107", "BT-1045", "C-05", "Кроссовки белые", 1, 27500, P["white"], "SH-307"),
        ("IT-0108", "BT-1046", "C-01", "Платье льняное", 2, 9800, None, None),
        ("IT-0109", "BT-1046", "C-01", "Ремень кожаный", 1, 6500, None, None),
        ("IT-0110", "BT-1047", "C-03", "Сумка кожаная, коньячная", 1, 42000, None, None),
        ("IT-0111", "BT-1048", "C-05", "Сапоги Givenchy, чёрные кожаные", 1, 650000, None, "SH-309"),
        ("IT-0112", "BT-1049", "C-03", "Купальник Arena для плавания", 1, 35000, None, None),
        ("IT-0113", "BT-1049", "C-03", "Очки для плавания Arena", 2, 12000, None, None),
        ("IT-0114", "BT-1050", "C-02", "Apple iPhone 16 Pro, 256 ГБ", 1, 620000, None, "SH-310"),
        ("IT-0115", "BT-1050", "C-02", "Apple MacBook Air 13 M3", 1, 560000, None, "SH-310"),
        ("IT-0116", "BT-1050", "C-02", "Apple AirPods Pro 2", 1, 120000, None, "SH-310"),
    ]:
        db.add(Item(user_id=user.id, code=code, order_id=orders[o].id, client_id=clients[c].id, name=name, qty=qty,
                    price=price, photo=photo, shipment_id=ships[sh].id if sh else None))
    user.demo = True
    db.flush()
