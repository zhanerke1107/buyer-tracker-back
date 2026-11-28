"""Domain constants and helpers — mirrors src/lib/core.js on the frontend."""
import re
import secrets
import string
import time

STAGES = [
    "Заказ оформлен", "Ожидает отправки", "Передан перевозчику", "Отправлен из страны покупки",
    "В транзите", "Прибыл в Казахстан", "Внутренняя доставка", "Доставлен клиенту",
]
MAX_STAGE = len(STAGES) - 1

COUNTRIES = {
    "Китай": ["Гуанчжоу", "Иу", "Пекин"],
    "Турция": ["Стамбул"],
    "Корея": ["Сеул", "Инчхон"],
    "Катар": ["Доха"],
    "Испания": ["Мадрид", "Барселона"],
    "Великобритания": ["Лондон", "Манчестер"],
    "ОАЭ": ["Дубай", "Абу-Даби"],
    "Казахстан": ["Алматы", "Астана", "Шымкент", "Караганда", "Актау", "Атырау"],
}
TRANSIT_CITIES = ["Урумчи", "Хоргос", "Баку"]
ALL_CITIES = {c for cities in COUNTRIES.values() for c in cities} | set(TRANSIT_CITIES)
KZ_CITIES = COUNTRIES["Казахстан"]

CARRIERS = ["cargo", "kazpost", "dhl", "fedex", "ups", "other"]

TRACK_RE = re.compile(r"^[\w\- ]{4,40}$")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def now_ms() -> int:
    return int(time.time() * 1000)


def country_of(city: str) -> str:
    for k, v in COUNTRIES.items():
        if city in v:
            return k
    return ""


def build_route(origin: str, dest: str) -> list[str]:
    c = country_of(origin)
    r = [origin]
    if c == "Китай":
        r += ["Урумчи", "Хоргос", "Алматы"]
    elif c == "Турция":
        r += ["Баку", "Актау"]
    elif c == "Корея":
        r += ["Инчхон", "Алматы"]
    elif c in ("Испания", "Великобритания"):
        r += ["Стамбул", "Алматы"]  # air cargo via Istanbul hub
    elif c in ("Катар", "ОАЭ"):
        r += ["Алматы"]  # direct flight
    r.append(dest)
    out: list[str] = []
    for x in r:
        if x not in out:
            out.append(x)
    return out


def public_token() -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(16))


def next_num(codes, start: int) -> int:
    m = start - 1
    for x in codes:
        digits = re.sub(r"\D", "", str(x))
        if digits and int(digits) > m:
            m = int(digits)
    return m + 1
