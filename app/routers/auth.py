from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..domain import EMAIL_RE, now_ms
from ..models import AuthToken, User
from ..schemas import AuthOut, LoginIn, RegisterIn, UserOut
from ..security import _bearer, current_user, hash_password, new_token, verify_password
from ..seed import load_demo

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _err(field: str, msg: str, code: int = status.HTTP_422_UNPROCESSABLE_CONTENT):
    raise HTTPException(code, {"field": field, "message": msg})


def _issue(db: Session, user: User) -> AuthOut:
    tok = new_token()
    db.add(AuthToken(token=tok, user_id=user.id, created_at=now_ms()))
    db.commit()
    return AuthOut(token=tok, user=UserOut(name=user.name, email=user.email, role=user.role))


@router.post("/register", response_model=AuthOut, response_model_by_alias=True)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        _err("email", "Введите корректный e-mail")
    if len(body.name.strip()) < 2:
        _err("name", "Укажите имя")
    if len(body.password) < 8:
        _err("password", "Минимум 8 символов")
    if body.role not in ("buyer", "client"):
        _err("role", "Неизвестная роль")
    if db.scalar(select(User).where(User.email == email)):
        _err("email", "Пользователь с таким e-mail уже зарегистрирован", status.HTTP_409_CONFLICT)
    user = User(name=body.name.strip(), email=email, password_hash=hash_password(body.password), role=body.role, created_at=now_ms())
    db.add(user)
    db.flush()
    if user.role == "buyer":
        load_demo(db, user)  # new buyers start with demo data, like the prototype
    return _issue(db, user)


@router.post("/login", response_model=AuthOut, response_model_by_alias=True)
def login(body: LoginIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        _err("email", "Введите корректный e-mail")
    if not body.password:
        _err("password", "Введите пароль")
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(body.password, user.password_hash):
        _err("password", "Неверный e-mail или пароль", status.HTTP_401_UNAUTHORIZED)
    return _issue(db, user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return UserOut(name=user.name, email=user.email, role=user.role)


@router.post("/logout", status_code=204)
def logout(creds: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)):
    if creds:
        row = db.get(AuthToken, creds.credentials)
        if row:
            db.delete(row)
            db.commit()
