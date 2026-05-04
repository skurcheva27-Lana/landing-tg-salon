from datetime import date, timedelta
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from bot.config import SERVICES, WORK_HOURS

RU_DAYS = {"Mon": "пн", "Tue": "вт", "Wed": "ср",
           "Thu": "чт", "Fri": "пт", "Sat": "сб", "Sun": "вс"}


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Записаться на услугу",  callback_data="book")],
        [InlineKeyboardButton("📋 Мои записи",            callback_data="my_bookings")],
        [InlineKeyboardButton("❌ Отменить запись",        callback_data="cancel_booking")],
        [InlineKeyboardButton("❓ Частые вопросы",         callback_data="faq")],
        [InlineKeyboardButton("📞 Контакты",               callback_data="contacts")],
    ])


def services_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(f"{name} — {info['price']}", callback_data=f"service_{name}")]
        for name, info in SERVICES.items()
    ]
    buttons.append([InlineKeyboardButton("⬅️ Главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(buttons)


def dates_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    current = date.today() + timedelta(days=1)
    days_shown = 0
    while days_shown < 7:
        label = current.strftime("%d.%m (%a)")
        for eng, ru in RU_DAYS.items():
            label = label.replace(eng, ru)
        buttons.append([InlineKeyboardButton(label, callback_data=f"date_{current.strftime('%Y-%m-%d')}")])
        days_shown += 1
        current += timedelta(days=1)
    buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="book")])
    return InlineKeyboardMarkup(buttons)


def times_keyboard(available: list[str]) -> InlineKeyboardMarkup:
    if not available:
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Выбрать другой день", callback_data="choose_another_date")]
        ])
    buttons, row = [], []
    for i, t in enumerate(available):
        row.append(InlineKeyboardButton(t, callback_data=f"time_{t}"))
        if len(row) == 3 or i == len(available) - 1:
            buttons.append(row)
            row = []
    buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="choose_another_date")])
    return InlineKeyboardMarkup(buttons)


def confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Подтвердить", callback_data="confirm_yes"),
        InlineKeyboardButton("❌ Отменить",   callback_data="confirm_no"),
    ]])


def faq_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💰 Цены на услуги",         callback_data="faq_prices")],
        [InlineKeyboardButton("⏱ Длительность процедур",   callback_data="faq_duration")],
        [InlineKeyboardButton("📍 Адрес и как добраться",  callback_data="faq_address")],
        [InlineKeyboardButton("💳 Способы оплаты",          callback_data="faq_payment")],
        [InlineKeyboardButton("🔄 Перенос и отмена записи", callback_data="faq_cancel")],
        [InlineKeyboardButton("⬅️ Главное меню",            callback_data="main_menu")],
    ])


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Главное меню", callback_data="main_menu")]
    ])
