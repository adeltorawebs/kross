"""Клиент для работы с 1С API"""
import requests
from functools import lru_cache
from flask import current_app
from const import API_BASE_URL
from retrying import retry
import re

class OneCClient:
    """Клиент для работы с 1С"""
    CROSSMI_GUID = "459c0040-d22f-11ee-8252-e87b52c35aff"  # GUID категории "Кроссовки"

    def __init__(self):
        self._uuid_pattern = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')

    def validate_uuid(self, guid):
        """Валидация UUID"""
        return bool(self._uuid_pattern.match(guid))

    def clear_cache(self):
        """Очистка кэша методов"""
        self.get_categories.cache_clear()
        self.get_products.cache_clear()
        self.get_product_details.cache_clear()

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    @lru_cache(maxsize=128)
    def get_categories(self):
        """Получение списка групп товаров"""
        try:
            response = requests.get(
                f"{API_BASE_URL}/categories",
                headers={"Accept": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C categories error: {str(e)}")
            return []

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    @lru_cache(maxsize=256)
    def get_products(self, guid_group=None, search_query=None):
        """Получение списка товаров"""
        if guid_group is None:
            guid_group = self.CROSSMI_GUID
        if guid_group and not self.validate_uuid(guid_group):
            current_app.logger.error(f"Invalid guid_group: {guid_group}")
            return []
        try:
            response = requests.get(
                f"{API_BASE_URL}/products",
                params={"guid_group": guid_group, "search": search_query},
                headers={"Accept": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C products error: {str(e)}")
            return []

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    @lru_cache(maxsize=512)
    def get_product_details(self, product_guid):
        """Получение детальной информации о товаре"""
        if not self.validate_uuid(product_guid):
            current_app.logger.error(f"Invalid product_guid: {product_guid}")
            return None
        try:
            response = requests.get(
                f"{API_BASE_URL}/product_details",
                params={"guid_product": product_guid},
                headers={"Accept": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C product details error: {str(e)}")
            return None

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def get_shop_address(self):
        """Получение адреса и координат магазина из API 1С"""
        try:
            response = requests.get(
                f"{API_BASE_URL}/shop_address",
                headers={"Accept": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C shop address error: {str(e)}")
            return None

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def get_products_by_guids(self, product_guids):
        """Получение товаров по списку GUID"""
        if not product_guids or not all(self.validate_uuid(guid) for guid in product_guids):
            current_app.logger.error(f"Invalid product_guids: {product_guids}")
            return []
        try:
            response = requests.post(
                f"{API_BASE_URL}/products/by_guids",
                json={"guids": product_guids},
                headers={"Accept": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C connection error: {str(e)}")
            return []

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def create_order(self, order_data):
        """Создание заказа в 1С"""
        try:
            response = requests.post(
                f"{API_BASE_URL}/orders",
                json=order_data,
                headers={"Content-Type": "application/json"},
                timeout=15
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C order error: {str(e)}")
            return None


    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def register_user(self, email, password_hash):
        """Регистрация пользователя в 1С"""
        try:
            response = requests.post(
                f"{API_BASE_URL}/users/register",
                json={"email": email, "password_hash": password_hash},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C user registration error: {str(e)}")
            return None

    '''@retry(stop_max_attempt_number=3, wait_fixed=2000)
    def login_user(self, email, password_hash):
        """Проверка учетных данных в 1С"""
        try:
            response = requests.post(
                f"{API_BASE_URL}/users/login",
                json={"email": email, "password_hash": password_hash},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C user login error: {str(e)}")
            return None
    '''

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def get_user_password_hash(self, email):
        """Проверка учетных данных в 1С"""
        try:
            response = requests.post(
                f"{API_BASE_URL}/users/login",
                json={"email": email},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C user login error: {str(e)}")
            return None

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def get_user_by_id(self, user_id):
        """Получение данных пользователя по ID"""
        current_app.logger.debug(f"Getting user data for ID: {user_id}")
        try:
            response = requests.get(
                f"{API_BASE_URL}/users/{user_id}",
                headers={"Accept": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            user_data = response.json()
            current_app.logger.debug(f"Received user data: {user_data}")
            email = user_data.get('email')
            if email:
                return {
                    'user_id': user_data.get('user_id'),
                    'email': user_data.get('email')
                }
            return None
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C get user error: {str(e)}")
            return None

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def request_password_reset(self, email):
        """Запрос восстановления пароля"""
        try:
            response = requests.post(
                f"{API_BASE_URL}/users/reset_password",
                json={"email": email},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C password reset request error: {str(e)}")
            return None

    @retry(stop_max_attempt_number=3, wait_fixed=2000)
    def confirm_password_reset(self, email, token, new_password_hash):
        """Подтверждение сброса пароля"""
        try:
            response = requests.post(
                f"{API_BASE_URL}/users/confirm_reset",
                json={"email": email, "token": token, "new_password_hash": new_password_hash},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"1C password reset confirm error: {str(e)}")
            return None

onec_client = OneCClient()
