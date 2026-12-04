
import os
import logging

from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message

from sqlalchemy import select

from app.database import SessionLocal
from app.models.users import User


BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")

dp = Dispatcher()


@dp.message(CommandStart())
async def start_command(message: Message):
    telegram_id = str(message.from_user.id)
    args = message.text.split(maxsplit=1)

    if len(args) < 2:
        await message.answer(
            "Вітаю! Отримайте код у своєму особистому кабінеті "
            "та надішліть команду /start КОД."
        )
        return

    code = args[1].strip()

    with SessionLocal() as db:
        user = db.scalars(
            select(User).where(User.telegram_link_code == code)
        ).first()

        if not user:
            await message.answer("Неправильний код.")
            return

        if not user.is_active:
            await message.answer("Ваш акаунт неактивний.")
            return

        expires_at = user.telegram_link_expires_at

        if not expires_at:
            await message.answer("Код прострочений.")
            return

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at < datetime.now(timezone.utc):
            user.telegram_link_code = None
            user.telegram_link_expires_at = None
            db.commit()
            await message.answer("Код прострочений.")
            return

        user.telegram_id = telegram_id
        user.telegram_link_code = None
        user.telegram_link_expires_at = None
        db.commit()

    await message.answer(
        "Готово! Telegram успішно прив'язаний до ServiceDesk Plus."
    )


async def run_telegram_bot():
    if not BOT_TOKEN:
        logger.error("Не задано BOT_TOKEN. Telegram-бот не запущений.")
        return

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    try:
        logger.info("Telegram-бот запускається...")
        await dp.start_polling(bot)

    except Exception:
        logger.exception("Помилка роботи Telegram-бота")

    finally:
        await bot.session.close()
        logger.info("Telegram-бот зупинений")


async def notify_ticket_status_changes(
    telegram_id: str | None,
    ticket_id: int,
    subject: str,
    old_status: str,
    new_status: str,
) -> bool:

    if not telegram_id or not BOT_TOKEN:
        logger.warning(
            "Немає Telegram ID або BOT_TOKEN для заявки #%s",
            ticket_id
        )
        return False

    text = (
        f"<b>Статус замовлення #{ticket_id} змінено</b>\n"
        f"Тема: {subject}\n"
        f"Статус: <b>{old_status}</b> → <b>{new_status}</b>"
    )

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    try:
        await bot.send_message(chat_id=telegram_id, text=text)
        logger.info("Сповіщення надіслано для заявки #%s", ticket_id)
        return True

    except Exception:
        logger.exception("Не вдалося надіслати сповіщення")
        return False

    finally:
        await bot.session.close()
