import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from app.database import init_db
from app.routers import orders, user, admin
from app.tg_service.telegram_notify import run_telegram_bot

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "app" / "static"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s | %(filename)s - %(message)s",
    handlers=[
        logging.FileHandler(
            BASE_DIR / "project_logger.log",
            mode="a",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()

    bot_task = asyncio.create_task(run_telegram_bot())

    yield

    bot_task.cancel()

    try:
        await bot_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="ServiceDesk Plus",
    description="Система керування заявками",
    version="1.0.0",
    lifespan=lifespan
)


app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)


app.add_middleware(
    SessionMiddleware,
    secret_key="my-secret-key-for-servicedesk-project"
)


app.include_router(orders.router)
app.include_router(user.router)
app.include_router(admin.router)


@app.get("/")
def home():
    return RedirectResponse(
        url="/orders/",
        status_code=303
    )


@app.get("/health_check")
def main_health_check():
    return {"message": "working"}