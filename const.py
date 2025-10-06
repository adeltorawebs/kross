"""Константы"""
import os
from dotenv import load_dotenv

load_dotenv()

# Проверка обязательных переменных окружения
required_vars = ['APP_SECRET_KEY', 'API_KEY_YANDEX_MAP', 'API_BASE_URL']
for var in required_vars:
    if not os.getenv(var):
        raise EnvironmentError(f"Переменная окружения {var} не задана")

APP_SECRET_KEY = os.getenv('APP_SECRET_KEY')
API_KEY_YANDEX_MAP = os.getenv('API_KEY_YANDEX_MAP')
API_BASE_URL = os.getenv('API_BASE_URL')
