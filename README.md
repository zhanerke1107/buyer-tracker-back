# BuyerTrack — Back (FastAPI + SQLite)

Бэкенд для фронта `../Buyer-Track-front`. База — файл `buyertrack.db` (SQLite), создаётся автоматически при первом запуске.

## Запуск

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --port 8000 --reload
```

Swagger: http://127.0.0.1:8000/docs

Фронт (`npm run dev` в `Buyer-Track-front`) проксирует `/api` на `http://127.0.0.1:8000` (см. `vite.config.js`).
Для другого адреса бэкенда задайте `VITE_API_URL`, а в бэкенде — `CORS_ORIGINS`.
Новый байер при регистрации получает демо-данные; их можно очистить в интерфейсе.

## Эндпоинты

Все, кроме auth и `/api/track`, требуют `Authorization: Bearer <token>`.
Мутации возвращают `{ data, id, message }`, где `data` — полный снимок `{ demo, clients, orders, items, shipments }`
в той же форме, что использует фронт.

| Метод | Путь | Назначение |
|---|---|---|
| POST | `/api/auth/register` | регистрация `{name, email, password, role}` → `{token, user}` |
| POST | `/api/auth/login` | вход `{email, password}` → `{token, user}` |
| GET | `/api/auth/me` | текущий пользователь |
| POST | `/api/auth/logout` | завершить сессию |
| GET | `/api/data` | все данные кабинета |
| POST | `/api/demo` | загрузить демо-данные |
| DELETE | `/api/data` | очистить все данные |
| GET | `/api/clients`, `/api/orders`, `/api/shipments` | списки |
| POST | `/api/orders` | создать заказ с товарами (`clientId: "__new"` + `newClientName` — новый клиент) |
| PUT | `/api/orders/{id}` | изменить заказ и его товары |
| PATCH | `/api/orders/{id}` | `archived`, `baseStage` (0/1), `notes` |
| DELETE | `/api/orders/{id}` | удалить заказ |
| POST | `/api/orders/{id}/token` | новая публичная ссылка |
| POST | `/api/orders/{id}/files` | прикрепить файл |
| DELETE | `/api/orders/{id}/files/{fileId}` | удалить файл |
| POST | `/api/shipments` | создать отправление (+ `itemIds`) |
| PUT | `/api/shipments/{id}` | изменить отправление |
| DELETE | `/api/shipments/{id}` | удалить (товары возвращаются в нераспределённые) |
| POST | `/api/shipments/{id}/events` | обновить статус `{stage, city, at, note, delayed}` |
| POST | `/api/shipments/{id}/items` | добавить товары `{itemIds}` |
| POST | `/api/items/unassign` | вернуть товары в нераспределённые `{itemIds}` |
| GET | `/api/track/{token}` | публичное отслеживание (без телефона, цен, поставщика) |

## Структура

```
app/
  main.py        приложение, CORS, обработка ошибок
  database.py    SQLite engine/session
  models.py      таблицы: users, auth_tokens, clients, orders, items, shipments, shipment_events, order_files
  schemas.py     pydantic-схемы (camelCase, как на фронте)
  domain.py      этапы, города, маршруты (как core.js)
  security.py    хэширование паролей (PBKDF2), bearer-токены
  seed.py        демо-данные
  snapshot.py    сериализация в формат фронта
  routers/       auth, data, orders, shipments, track
```
