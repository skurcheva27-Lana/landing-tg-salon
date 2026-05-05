import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN     = os.getenv("BOT_TOKEN")
OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID", "0"))
SALON_NAME    = os.getenv("SALON_NAME", "Beauty Studio")
SALON_ADDRESS = os.getenv("SALON_ADDRESS", "Уточните у администратора")
SALON_PHONE   = os.getenv("SALON_PHONE", "Уточните у администратора")
SALON_HOURS   = os.getenv("SALON_HOURS", "Пн–Пт 10:00–21:00, Сб–Вс 10:00–19:00")

SERVICES = {
    # Ногти и красота
    "Маникюр":             {"price": "от 1 500 ₽", "duration": "60–90 мин"},
    "Педикюр":             {"price": "от 2 000 ₽", "duration": "60–90 мин"},
    "Наращивание ресниц":  {"price": "от 2 500 ₽", "duration": "90–120 мин"},
    "Косметология":        {"price": "от 3 000 ₽", "duration": "60–90 мин"},
    "Дизайн ногтей":       {"price": "от 500 ₽",   "duration": "30–60 мин"},
    "Уход за бровями":     {"price": "от 800 ₽",   "duration": "30–45 мин"},
    # Парикмахерские услуги
    "Стрижка женская":          {"price": "от 1 500 ₽", "duration": "45–60 мин"},
    "Стрижка мужская":          {"price": "от 800 ₽",   "duration": "30–45 мин"},
    "Детская стрижка":          {"price": "от 600 ₽",   "duration": "30–40 мин"},
    "Укладка волос":             {"price": "от 1 000 ₽", "duration": "30–60 мин"},
    "Окрашивание волос":         {"price": "от 3 000 ₽", "duration": "120–180 мин"},
    "Мелирование":               {"price": "от 2 500 ₽", "duration": "90–150 мин"},
    "Кератиновое выпрямление":   {"price": "от 5 000 ₽", "duration": "150–210 мин"},
    "Ламинирование волос":       {"price": "от 3 500 ₽", "duration": "90–120 мин"},
    "Биозавивка":                {"price": "от 3 000 ₽", "duration": "120–180 мин"},
}

WORK_HOURS = [
    "10:00", "11:00", "12:00", "13:00", "14:00",
    "15:00", "16:00", "17:00", "18:00", "19:00", "20:00",
]
