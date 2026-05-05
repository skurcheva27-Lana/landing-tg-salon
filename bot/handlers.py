import logging
import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
import anthropic

from bot.config import (OWNER_CHAT_ID, SALON_NAME, SALON_ADDRESS,
                         SALON_PHONE, SALON_HOURS, SERVICES, WORK_HOURS)
from bot.states import *
from bot.keyboards import (main_menu_keyboard, services_keyboard, dates_keyboard,
                            times_keyboard, confirm_keyboard, faq_keyboard,
                            back_to_menu_keyboard)
from bot.database import (get_booked_slots, create_booking,
                           cancel_last_booking, get_client_bookings)

logger = logging.getLogger(__name__)

_ai_client = anthropic.AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def _build_system_prompt() -> str:
    services_text = "\n".join(
        f"- {name}: {info['price']}, {info['duration']}"
        for name, info in SERVICES.items()
    )
    return (
        f"Ты — приветливый помощник салона красоты «{SALON_NAME}» в Telegram.\n"
        f"Отвечай коротко, по-русски, дружелюбно.\n\n"
        f"Информация о салоне:\n"
        f"Адрес: {SALON_ADDRESS}\n"
        f"Телефон: {SALON_PHONE}\n"
        f"Режим работы: {SALON_HOURS}\n\n"
        f"Услуги и цены:\n{services_text}\n\n"
        f"Если клиент спрашивает о записи — предложи воспользоваться кнопкой «Записаться» в меню.\n"
        f"Если вопрос не по теме салона — вежливо объясни, что ты помогаешь только с вопросами о салоне."
    )

MONTHS = ["января","февраля","марта","апреля","мая","июня",
          "июля","августа","сентября","октября","ноября","декабря"]
WEEKDAYS = ["понедельник","вторник","среда","четверг","пятница","суббота","воскресенье"]


def fmt_date(date_str: str) -> str:
    d = datetime.strptime(date_str, "%Y-%m-%d")
    return f"{d.day} {MONTHS[d.month-1]} {d.year} ({WEEKDAYS[d.weekday()]})"


async def notify_owner(context: ContextTypes.DEFAULT_TYPE, booking_id: int, d: dict):
    text = (
        f"🔔 <b>Новая запись #{booking_id}</b>\n\n"
        f"👤 <b>Клиент:</b> {d['name']}\n"
        f"📱 <b>Телефон:</b> {d['phone']}\n"
        f"✂️ <b>Услуга:</b> {d['service']}\n"
        f"📅 <b>Дата:</b> {fmt_date(d['date'])}\n"
        f"🕐 <b>Время:</b> {d['time']}\n\n"
        f"<i>Запись принята автоматически через бота.</i>"
    )
    try:
        await context.bot.send_message(chat_id=OWNER_CHAT_ID, text=text, parse_mode=ParseMode.HTML)
    except Exception as e:
        logger.error(f"Не удалось уведомить владельца: {e}")


# ── СТАРТ И ГЛАВНОЕ МЕНЮ ──────────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    name = update.effective_user.first_name or "дорогой гость"

    if context.args and context.args[0] == "book":
        await update.message.reply_text(
            f"Привет, {name}! 👋\n\n"
            f"Добро пожаловать в <b>{SALON_NAME}</b>.\n\n"
            f"✂️ <b>Выберите услугу:</b>",
            reply_markup=services_keyboard(),
            parse_mode=ParseMode.HTML,
        )
        return CHOOSING_SERVICE

    text = (
        f"Привет, {name}! 👋\n\n"
        f"Добро пожаловать в <b>{SALON_NAME}</b>.\n"
        f"Я помогу вам записаться на процедуру, отвечу на вопросы и пришлю подтверждение.\n\n"
        f"Что вас интересует?"
    )
    if update.message:
        await update.message.reply_text(text, reply_markup=main_menu_keyboard(), parse_mode=ParseMode.HTML)
    else:
        await update.callback_query.edit_message_text(text, reply_markup=main_menu_keyboard(), parse_mode=ParseMode.HTML)
    return MAIN_MENU


async def main_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer()
    return await start(update, context)


# ── ЗАПИСЬ: ШАГ 1 — ВЫБОР УСЛУГИ ─────────────────────────────────────────────

async def start_booking(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    await query.edit_message_text(
        "✂️ <b>Выберите услугу:</b>",
        reply_markup=services_keyboard(),
        parse_mode=ParseMode.HTML,
    )
    return CHOOSING_SERVICE


async def choose_service(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    service_name = query.data.replace("service_", "")

    if service_name not in SERVICES:
        await query.answer("Услуга не найдена. Попробуйте ещё раз.", show_alert=True)
        return CHOOSING_SERVICE

    context.user_data["service"] = service_name
    info = SERVICES[service_name]
    await query.edit_message_text(
        f"✅ <b>{service_name}</b>\n"
        f"💰 Стоимость: {info['price']}\n"
        f"⏱ Длительность: {info['duration']}\n\n"
        f"📅 <b>Выберите удобный день:</b>",
        reply_markup=dates_keyboard(),
        parse_mode=ParseMode.HTML,
    )
    return CHOOSING_DATE


# ── ЗАПИСЬ: ШАГ 2 — ВЫБОР ДАТЫ ───────────────────────────────────────────────

async def choose_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    if query.data in ("choose_another_date", "book"):
        service = context.user_data.get("service", "")
        await query.edit_message_text(
            f"✂️ Услуга: <b>{service}</b>\n\n📅 <b>Выберите удобный день:</b>",
            reply_markup=dates_keyboard(),
            parse_mode=ParseMode.HTML,
        )
        return CHOOSING_DATE

    date_str = query.data.replace("date_", "")
    context.user_data["date"] = date_str
    booked = await get_booked_slots(date_str)
    available = [t for t in WORK_HOURS if t not in booked]

    if not available:
        await query.edit_message_text(
            f"😔 На <b>{fmt_date(date_str)}</b> нет свободных мест.\n\nВыберите другой день:",
            reply_markup=dates_keyboard(),
            parse_mode=ParseMode.HTML,
        )
        return CHOOSING_DATE

    await query.edit_message_text(
        f"📅 <b>{fmt_date(date_str)}</b>\n\n"
        f"🕐 <b>Выберите удобное время:</b>\n"
        f"<i>Свободно: {len(available)} слотов</i>",
        reply_markup=times_keyboard(available),
        parse_mode=ParseMode.HTML,
    )
    return CHOOSING_TIME


# ── ЗАПИСЬ: ШАГ 3 — ВЫБОР ВРЕМЕНИ ────────────────────────────────────────────

async def choose_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["time"] = query.data.replace("time_", "")
    await query.edit_message_text(
        f"🕐 Время: <b>{context.user_data['time']}</b>\n\n"
        f"👤 <b>Введите ваше имя:</b>\n<i>(имя и фамилия)</i>",
        parse_mode=ParseMode.HTML,
    )
    return ENTERING_NAME


# ── ЗАПИСЬ: ШАГ 4 — ИМЯ ──────────────────────────────────────────────────────

async def enter_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = update.message.text.strip()

    if len(name) < 2 or not any(c.isalpha() for c in name):
        await update.message.reply_text(
            "⚠️ Введите ваше настоящее имя (минимум 2 буквы).\n\nКак вас зовут?"
        )
        return ENTERING_NAME

    if len(name) > 60:
        await update.message.reply_text("⚠️ Слишком длинное имя. Попробуйте ещё раз.")
        return ENTERING_NAME

    context.user_data["name"] = name
    await update.message.reply_text(
        f"✅ Отлично, {name}!\n\n"
        f"📱 <b>Введите ваш номер телефона:</b>\n"
        f"<i>Пример: +79001234567 или 89001234567</i>",
        parse_mode=ParseMode.HTML,
    )
    return ENTERING_PHONE


# ── ЗАПИСЬ: ШАГ 5 — ТЕЛЕФОН ──────────────────────────────────────────────────

async def enter_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw = update.message.text.strip()
    digits = "".join(c for c in raw if c.isdigit() or c == "+")
    pure = digits.replace("+", "")

    if len(pure) < 10 or len(pure) > 12:
        await update.message.reply_text(
            "⚠️ Неверный формат телефона.\n\n"
            "Введите номер в формате: <b>+79001234567</b>",
            parse_mode=ParseMode.HTML,
        )
        return ENTERING_PHONE

    context.user_data["phone"] = digits
    d = context.user_data
    await update.message.reply_text(
        "📋 <b>Проверьте данные записи:</b>\n\n"
        f"✂️ <b>Услуга:</b> {d['service']}\n"
        f"👤 <b>Имя:</b> {d['name']}\n"
        f"📱 <b>Телефон:</b> {d['phone']}\n"
        f"📅 <b>Дата:</b> {fmt_date(d['date'])}\n"
        f"🕐 <b>Время:</b> {d['time']}\n\n"
        f"Всё верно?",
        reply_markup=confirm_keyboard(),
        parse_mode=ParseMode.HTML,
    )
    return CONFIRMING


# ── ЗАПИСЬ: ШАГ 6 — ПОДТВЕРЖДЕНИЕ ────────────────────────────────────────────

async def confirm_booking(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    if query.data == "confirm_no":
        context.user_data.clear()
        await query.edit_message_text(
            "❌ Запись отменена.\n\nЕсли хотите записаться снова — используйте меню ниже.",
            reply_markup=main_menu_keyboard(),
        )
        return MAIN_MENU

    d = context.user_data
    try:
        booking_id = await create_booking(
            client_id=update.effective_user.id,
            name=d["name"], phone=d["phone"],
            service=d["service"], date=d["date"], time=d["time"],
        )
    except Exception as e:
        logger.error(f"Ошибка создания записи: {e}")
        await query.edit_message_text(
            "⚠️ Ошибка при сохранении записи. Попробуйте ещё раз или позвоните:\n"
            f"📞 {SALON_PHONE}",
            reply_markup=back_to_menu_keyboard(),
        )
        return MAIN_MENU

    await notify_owner(context, booking_id, d)

    await query.edit_message_text(
        f"🎉 <b>Вы записаны!</b>\n\n"
        f"✂️ {d['service']}\n"
        f"📅 {fmt_date(d['date'])}\n"
        f"🕐 {d['time']}\n\n"
        f"📍 <b>Адрес:</b> {SALON_ADDRESS}\n"
        f"📞 <b>Телефон:</b> {SALON_PHONE}\n\n"
        f"<i>Ждём вас! Если планы изменятся — напишите /cancel</i>",
        reply_markup=back_to_menu_keyboard(),
        parse_mode=ParseMode.HTML,
    )
    context.user_data.clear()
    return MAIN_MENU


# ── МОИ ЗАПИСИ ───────────────────────────────────────────────────────────────

async def my_bookings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    bookings = await get_client_bookings(update.effective_user.id)

    if not bookings:
        await query.edit_message_text(
            "📋 У вас нет активных записей.\n\nЗапишитесь на удобное время!",
            reply_markup=main_menu_keyboard(),
        )
        return MAIN_MENU

    text = "📋 <b>Ваши активные записи:</b>\n\n"
    for b in bookings:
        text += f"• <b>{b['service']}</b>\n  📅 {fmt_date(b['booking_date'])}, 🕐 {b['booking_time']}\n\n"
    await query.edit_message_text(text, reply_markup=back_to_menu_keyboard(), parse_mode=ParseMode.HTML)
    return MAIN_MENU


# ── ОТМЕНА ЗАПИСИ ────────────────────────────────────────────────────────────

async def cancel_booking_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    cancelled = await cancel_last_booking(update.effective_user.id)
    text = (
        "✅ Последняя запись отменена.\n\nЗапишитесь снова в любое время."
        if cancelled else
        f"ℹ️ Активных записей нет.\n\nЕсли нужна помощь — позвоните: {SALON_PHONE}"
    )
    await query.edit_message_text(text, reply_markup=main_menu_keyboard())
    return MAIN_MENU


# ── FAQ ───────────────────────────────────────────────────────────────────────

async def faq_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "❓ <b>Частые вопросы</b>\n\nВыберите тему:",
        reply_markup=faq_keyboard(),
        parse_mode=ParseMode.HTML,
    )
    return MAIN_MENU


async def faq_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    answers = {
        "faq_prices": (
            "💰 <b>Цены на услуги:</b>\n\n"
            + "\n".join(f"• {n}: {i['price']}" for n, i in SERVICES.items())
            + "\n\n<i>Точная стоимость зависит от сложности работы.</i>"
        ),
        "faq_duration": (
            "⏱ <b>Длительность процедур:</b>\n\n"
            + "\n".join(f"• {n}: {i['duration']}" for n, i in SERVICES.items())
        ),
        "faq_address": (
            f"📍 <b>Адрес:</b> {SALON_ADDRESS}\n\n"
            f"🕐 <b>Режим работы:</b> {SALON_HOURS}\n\n"
            f"<i>Точный маршрут отправим после записи.</i>"
        ),
        "faq_payment": (
            "💳 <b>Способы оплаты:</b>\n\n"
            "• Наличные\n"
            "• Банковская карта (Visa, MasterCard, МИР)\n"
            "• СБП (по номеру телефона)\n\n"
            "<i>Предоплата не требуется.</i>"
        ),
        "faq_cancel": (
            "🔄 <b>Перенос и отмена записи:</b>\n\n"
            "• Нажмите «Отменить запись» в главном меню\n"
            "• Или введите команду /cancel\n"
            f"• Или позвоните: {SALON_PHONE}\n\n"
            "<i>Просим предупреждать не позднее чем за 2 часа до визита.</i>"
        ),
    }

    text = answers.get(query.data, "ℹ️ Информация временно недоступна.")
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Назад к вопросам", callback_data="faq")],
            [InlineKeyboardButton("🏠 Главное меню",      callback_data="main_menu")],
        ]),
        parse_mode=ParseMode.HTML,
    )
    return MAIN_MENU


# ── КОНТАКТЫ ──────────────────────────────────────────────────────────────────

async def contacts(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        f"📞 <b>Контакты {SALON_NAME}:</b>\n\n"
        f"📱 Телефон: {SALON_PHONE}\n"
        f"📍 Адрес: {SALON_ADDRESS}\n"
        f"🕐 Режим работы: {SALON_HOURS}\n\n"
        f"<i>Для записи используйте кнопку ниже — это быстрее!</i>",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Записаться",   callback_data="book")],
            [InlineKeyboardButton("⬅️ Главное меню", callback_data="main_menu")],
        ]),
        parse_mode=ParseMode.HTML,
    )
    return MAIN_MENU


# ── КОМАНДА /cancel И НЕИЗВЕСТНЫЕ СООБЩЕНИЯ ──────────────────────────────────

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "⬅️ Действие прервано. Возвращаемся в главное меню.",
        reply_markup=main_menu_keyboard(),
    )
    return MAIN_MENU


async def unknown_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_text = update.message.text or ""

    if not user_text.strip():
        await update.message.reply_text(
            "Используйте кнопки меню или задайте вопрос текстом.",
            reply_markup=main_menu_keyboard(),
        )
        return MAIN_MENU

    try:
        response = await _ai_client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            system=[
                {
                    "type": "text",
                    "text": _build_system_prompt(),
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_text}],
        )
        answer = response.content[0].text
    except Exception as e:
        logger.error(f"Claude API error: {e}")
        answer = "Извините, не смогла ответить прямо сейчас. Позвоните нам: " + SALON_PHONE

    await update.message.reply_text(answer, reply_markup=main_menu_keyboard())
    return MAIN_MENU
