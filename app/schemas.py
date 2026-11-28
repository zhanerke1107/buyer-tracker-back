from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# ---------- auth ----------
class RegisterIn(CamelModel):
    name: str
    email: str
    password: str
    role: str = "buyer"


class LoginIn(CamelModel):
    email: str
    password: str


class UserOut(CamelModel):
    name: str
    email: str
    role: str


class AuthOut(CamelModel):
    token: str
    user: UserOut


# ---------- orders ----------
class ItemIn(CamelModel):
    id: str | None = None
    name: str
    qty: int = Field(ge=1)
    price: float = Field(default=0, ge=0)
    photo: str | None = None


class OrderIn(CamelModel):
    client_id: str  # client code or "__new"
    new_client_name: str = ""
    new_client_phone: str = ""
    supplier: str
    supplier_contact: str = ""
    origin_country: str
    origin_city: str
    dest_city: str
    eta: str = ""
    notes: str = ""
    items: list[ItemIn] = Field(min_length=1)


class OrderPatch(CamelModel):
    archived: bool | None = None
    base_stage: int | None = Field(default=None, ge=0, le=1)
    notes: str | None = None


class FileIn(CamelModel):
    name: str
    size: int = 0
    kind: str = "Документ"
    data: str | None = None


# ---------- shipments ----------
class ShipmentIn(CamelModel):
    carrier: str = "cargo"
    track: str = ""
    origin_city: str
    dest_city: str
    eta: str = ""
    item_ids: list[str] = []


class EventIn(CamelModel):
    stage: int = Field(ge=0, le=7)
    city: str
    at: int
    note: str = ""
    delayed: bool = False


class ItemIdsIn(CamelModel):
    item_ids: list[str]


# ---------- responses ----------
class DataOut(BaseModel):
    """Full snapshot in exactly the shape the frontend keeps in state.data."""
    data: dict[str, Any]
    id: str | None = None
    message: str | None = None
