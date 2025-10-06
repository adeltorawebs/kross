"""Главный файл приложения"""
import os
import logging
from datetime import datetime
from flask import Flask, send_from_directory, request, jsonify, session, g
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_caching import Cache
from flask_session import Session
from flask_login import LoginManager
from redis import Redis
from dotenv import load_dotenv
from routes import register_routes
from forms import LoginForm, RegisterForm, ResetPasswordForm, ConfirmResetForm
from models import User

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
log_path = os.getenv('LOG_PATH', 'app.log')
logging.basicConfig(
    filename=log_path,
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), 'templates')))
app.secret_key = os.getenv('APP_SECRET_KEY')

# Настройка Redis для сессий и кэширования
redis_client = None
try:
    redis_client = Redis(host='localhost', port=6379, db=0, socket_timeout=5)
    redis_client.ping()
    logger.debug("Successfully connected to Redis")

    # Настройка Redis для сессий
    app.config.update(
        SESSION_TYPE='redis',
        SESSION_REDIS=redis_client,
        SESSION_PERMANENT=True,
        PERMANENT_SESSION_LIFETIME=86400,
        SESSION_USE_SIGNER=True,
        SESSION_KEY_PREFIX='session:',
        CACHE_TYPE='redis',
        CACHE_REDIS_HOST='localhost',
        CACHE_REDIS_PORT=6379,
        CACHE_REDIS_DB=0,
        CACHE_DEFAULT_TIMEOUT=300
    )
except Exception as e:
    logger.error(f"Failed to connect to Redis: {str(e)}")
    # Fallback на файловую систему
    session_dir = os.path.join(os.path.dirname(__file__), 'flask_session')
    if not os.path.exists(session_dir):
        os.makedirs(session_dir)
    
    app.config.update(
        SESSION_TYPE='filesystem',
        SESSION_FILE_DIR=session_dir,
        SESSION_FILE_THRESHOLD=500,
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_PERMANENT=True,
        PERMANENT_SESSION_LIFETIME=86400,
        CACHE_TYPE='SimpleCache',
        CACHE_DEFAULT_TIMEOUT=300
    )

# Инициализация сессий и кэша
Session(app)
csrf = CSRFProtect(app)
cache = Cache(app)

# Инициализация Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    from onec_client import onec_client
    logger.debug(f"Loading user with ID: {user_id}")
    user_data = onec_client.get_user_by_id(user_id)
    if user_data:
        logger.debug(f"User data found: {user_data}")
        return User(user_id=user_data['user_id'], email=user_data['email'])
    logger.debug("No user data found")
    return None

# Инициализация корзины в контексте запроса
@app.before_request
def initialize_session():
    if not hasattr(g, 'cart_initialized'):
        try:
            if 'cart' not in session:
                session['cart'] = {}
                logger.debug("Initialized new cart in session")
            g.cart_initialized = True
        except RuntimeError as e:
            logger.error(f"Session access failed: {str(e)}")
            return None

# Регистрация кастомного фильтра strftime
def strftime_filter(value, format='%Y'):
    if isinstance(value, str) and value == 'now':
        value = datetime.now()
    return value.strftime(format)

app.jinja_env.filters['strftime'] = strftime_filter

# Регистрация маршрутов
register_routes(app)

@app.route('/favicon.ico')
def favicon():
    """Фавиконка"""
    return send_from_directory(
        os.path.join(app.root_path, 'static'),
        'favicon.ico',
        mimetype='image/vnd.microsoft.icon'
    )

@app.after_request
def add_header(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

@app.route('/log', methods=['POST'])
def log_handler():
    """Обработчик логов"""
    try:
        data = request.get_json()
        if not data or not all(key in data for key in ['timestamp', 'level', 'message']):
            raise ValueError("Некорректный формат JSON")
        app.logger.debug(f"{data['timestamp']} - {data['level']} - {data['message']}")
        return "", 200
    except Exception as e:
        app.logger.error(f"Log handler error: {str(e)}")
        return jsonify({"error": "Ошибка обработки лога"}), 400

@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    return jsonify({"success": False, "error": "Ошибка CSRF: неверный токен"}), 403

if __name__ == '__main__':
    app.run(debug=True)
