"""Регистрация маршрутов приложения"""
from flask import render_template, request, session, redirect, url_for, jsonify, abort, flash, current_app
from flask_caching import Cache
from flask_login import login_user, logout_user, login_required, current_user
from onec_client import onec_client
from forms import LoginForm, RegisterForm, ResetPasswordForm, ConfirmResetForm
from models import User
from const import API_KEY_YANDEX_MAP
import bcrypt
from redis import Redis

def check_login_attempts(email, redis_client):
    """Проверка ограничения попыток входа"""
    if not redis_client:
        return True
    try:
        key = f"login_attempts:{email}"
        attempts = redis_client.get(key)
        if attempts and int(attempts) >= 5:
            return False
        return True
    except Exception as e:
        current_app.logger.error(f"Redis error in check_login_attempts: {str(e)}")
        return True

def increment_login_attempts(email, redis_client):
    """Увеличение счетчика попыток входа"""
    if not redis_client:
        return
    try:
        key = f"login_attempts:{email}"
        attempts = redis_client.get(key)
        if attempts:
            redis_client.incr(key)
        else:
            redis_client.setex(key, 900, 1)  # 15 минут
    except Exception as e:
        current_app.logger.error(f"Redis error in increment_login_attempts: {str(e)}")

def reset_login_attempts(email, redis_client):
    """Сброс счетчика попыток входа"""
    if not redis_client:
        return
    try:
        redis_client.delete(f"login_attempts:{email}")
    except Exception as e:
        current_app.logger.error(f"Redis error in reset_login_attempts: {str(e)}")

def register_routes(app):
    cache = Cache(app)
    redis_client = None
    try:
        redis_client = Redis(host='localhost', port=6379, db=0, socket_timeout=5)
        redis_client.ping()
    except Exception as e:
        app.logger.error(f"Failed to connect to Redis in routes: {str(e)}")

    @app.route('/')
    def home():
        try:
            shop_data = onec_client.get_shop_address()
            if not shop_data:
                raise ValueError("Не удалось получить данные о магазине")
            return render_template('home.html',
                                shop_address=shop_data.get('shop_address'),
                                coords=shop_data.get('coords'),
                                yandex_map_api_key=API_KEY_YANDEX_MAP)
        except Exception as e:
            app.logger.error(f"Error in home route: {str(e)}")
            abort(500, description="Internal Server Error")

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        app.logger.debug(f"Login route called. Current user: {current_user.is_authenticated}")
        if current_user.is_authenticated:
            app.logger.debug("User already authenticated, redirecting to home")
            return redirect(url_for('home'))
        form = LoginForm()
        if form.validate_on_submit():
            email = form.email.data.strip()
            password = form.password.data
            app.logger.debug(f"Login attempt for email: {email}")

            if not check_login_attempts(email, redis_client):
                app.logger.debug(f"Too many login attempts for {email}")
                flash('Слишком много попыток входа. Попробуйте позже.', 'danger')
                return render_template('login.html', form=form)

            # Получаем хешированный пароль из базы данных
            result = onec_client.get_user_password_hash(email)
            app.logger.debug(f"Password hash result: {result}")
            stored_password_hash = result.get('password_hash')

            if stored_password_hash and bcrypt.checkpw(password.encode('utf-8'), stored_password_hash.encode('utf-8')):
                reset_login_attempts(email, redis_client)
                user = User(user_id=result['user_id'], email=email)
                app.logger.debug(f"Creating user object: {user.__dict__}")
                login_user(user, remember=True)
                app.logger.debug(f"User {email} logged in, user_id: {result['user_id']}")
                app.logger.debug(f"Current user after login: {current_user.is_authenticated}, {current_user.email if current_user.is_authenticated else 'None'}")
                return redirect(url_for('home'))
            else:
                increment_login_attempts(email, redis_client)
                app.logger.debug(f"Invalid password for {email}")
                flash('Неверный email или пароль', 'danger')
                return render_template('login.html', form=form)

        return render_template('login.html', form=form)


    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('home'))
        form = RegisterForm()
        if form.validate_on_submit():
            email = form.email.data.strip()
            password = form.password.data

            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            result = onec_client.register_user(email, password_hash)

            if result and result.get('success'):
                user = User(user_id=result['user_id'], email=email)
                login_user(user, remember=True)
                app.logger.debug(f"User {email} registered and logged in")
                flash('Регистрация успешна!', 'success')
                return redirect(url_for('home'))
            else:
                flash(result.get('error', 'Ошибка регистрации'), 'danger')
                return render_template('register.html', form=form)

        return render_template('register.html', form=form)

    @app.route('/logout')
    @login_required
    def logout():
        # Очищаем данные пользователя из сессии
        if 'user_data' in session:
            del session['user_data']
            app.logger.debug("Cleared user data from session")

        logout_user()
        flash('Вы вышли из системы', 'success')
        return redirect(url_for('home'))

    @app.route('/reset_password', methods=['GET', 'POST'])
    def reset_password():
        if current_user.is_authenticated:
            return redirect(url_for('home'))
        form = ResetPasswordForm()
        if form.validate_on_submit():
            email = form.email.data.strip()

            result = onec_client.request_password_reset(email)
            if result and result.get('success'):
                flash('Инструкции по восстановлению пароля отправлены на ваш email', 'success')
                return redirect(url_for('login'))
            else:
                flash(result.get('error', 'Ошибка при запросе восстановления пароля'), 'danger')
                return render_template('reset_password.html', form=form)

        return render_template('reset_password.html', form=form)

    @app.route('/reset_password/<token>', methods=['GET', 'POST'])
    def reset_password_confirm(token):
        if current_user.is_authenticated:
            return redirect(url_for('home'))
        form = ConfirmResetForm()
        if form.validate_on_submit():
            email = form.email.data.strip()
            password = form.password.data

            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            result = onec_client.confirm_password_reset(email, token, password_hash)

            if result and result.get('success'):
                flash('Пароль успешно изменен', 'success')
                return redirect(url_for('login'))
            else:
                flash(result.get('error', 'Ошибка при смене пароля'), 'danger')
                return render_template('reset_confirm.html', form=form, token=token)

        return render_template('reset_confirm.html', form=form, token=token)

    @app.route('/catalog')
    @cache.cached(timeout=300, query_string=True, unless=lambda: session.get('cart') is not None and len(session.get('cart', {})) > 0)
    def catalog():
        try:
            guid_group = request.args.get('guid_group', onec_client.CROSSMI_GUID)
            search_query = request.args.get('search')
            min_price = request.args.get('min_price', type=float)
            max_price = request.args.get('max_price', type=float)
            in_stock = request.args.get('in_stock', type=bool)

            app.logger.debug(f"current guid_group: {guid_group}")

            categories = onec_client.get_categories()
            app.logger.debug(f"Categories fetched: {len(categories)}")
            products = onec_client.get_products(guid_group=guid_group, search_query=search_query)
            app.logger.debug(f"Products fetched: {len(products)}")

            filtered_products = [p for p in products if
                               (min_price is None or p['price'] >= min_price) and
                               (max_price is None or p['price'] <= max_price) and
                               (not in_stock or p['stock'] > 0)]
            app.logger.debug(f"Filtered products: {len(filtered_products)}")

            app.logger.debug(f"Session cart: {session.get('cart', {})}")

            return render_template('catalog.html',
                                 products=filtered_products,
                                 categories=categories,
                                 current_category=guid_group,
                                 search_query=search_query,
                                 min_price=min_price,
                                 max_price=max_price,
                                 in_stock=in_stock)
        except Exception as e:
            app.logger.error(f"Error in catalog route: {str(e)}")
            return render_template('catalog.html',
                                 products=[],
                                 categories=categories if 'categories' in locals() else [],
                                 current_category=guid_group,
                                 search_query=search_query,
                                 min_price=min_price,
                                 max_price=max_price,
                                 in_stock=in_stock,
                                 error_message="Не удалось загрузить каталог. Попробуйте позже.")

    @app.route('/checkout', methods=['GET', 'POST'])
    def checkout():
        if request.method == 'GET':
            cart = session.get('cart', {})
            if not cart:
                return redirect(url_for('view_cart'))

            product_guids = list({key.split('_')[0] for key in cart.keys()})
            products = onec_client.get_products_by_guids(product_guids)
            products_dict = {p['guid_product']: p for p in products}

            cart_items = []
            for key, item in cart.items():
                parts = key.split('_')
                guid_product = parts[0]
                size = parts[1] if len(parts) > 1 else None

                product = products_dict.get(guid_product)
                if product:
                    cart_items.append({
                        'product': product,
                        'quantity': item['quantity'],
                        'size': size,
                        'total_price': product['price'] * item['quantity']
                    })

            return render_template('checkout.html', cart_items=cart_items)

        elif request.method == 'POST':
            try:
                cart = session.get('cart', {})
                if not cart:
                    return jsonify({"success": False, "error": "Корзина пуста"}), 400

                order_data = {
                    "client": {
                        "full_name": request.form.get('full_name', '').strip(),
                        "phone": request.form.get('phone', '').strip(),
                        "email": request.form.get('email', '').strip()
                    },
                    "delivery": {
                        "type": request.form.get('delivery_type', 'pickup'),
                        "address": request.form.get('delivery_address', 'Самовывоз').strip()
                    },
                    "payment_type": request.form.get('payment_type', 'cash'),
                    "comment": request.form.get('comment', '').strip(),
                    "items": []
                }

                # Валидация
                if not all([order_data['client']['full_name'],
                           order_data['client']['phone'],
                           order_data['client']['email']]):
                    return jsonify({"success": False, "error": "Заполните все обязательные поля"}), 400
                if not validate_full_name(order_data['client']['full_name']):
                    return jsonify({"success": False, "error": "Некорректное ФИО"}), 400
                if not validate_email(order_data['client']['email']):
                    return jsonify({"success": False, "error": "Некорректный email"}), 400
                if not validate_phone(order_data['client']['phone']):
                    return jsonify({"success": False, "error": "Некорректный номер телефона"}), 400
                if order_data['delivery']['type'] == 'delivery' and not order_data['delivery']['address']:
                    return jsonify({"success": False, "error": "Укажите адрес доставки"}), 400
                if len(order_data['comment']) > 500:
                    return jsonify({"success": False, "error": "Комментарий слишком длинный"}), 400

                product_guids = list({key.split('_')[0] for key in cart.keys()})
                products = onec_client.get_products_by_guids(product_guids)
                products_dict = {p['guid_product']: p for p in products}

                for key, item in cart.items():
                    parts = key.split('_')
                    guid_product = parts[0]
                    size = parts[1] if len(parts) > 1 else ''

                    product = products_dict.get(guid_product)
                    if not product:
                        continue

                    order_data["items"].append({
                        "guid_product": guid_product,
                        "quantity": item['quantity'],
                        "price": product['price'],
                        "size": size
                    })

                result = onec_client.create_order(order_data)
                if not result or not result.get('success'):
                    return jsonify({
                        "success": False,
                        "error": result.get('error', 'Ошибка при создании заказа в 1С')
                    }), 500

                session.pop('cart', None)
                return jsonify({
                    "success": True,
                    "order_id": result['order_id'],
                    "redirect": url_for('order_success', order_id=result['order_id'])
                })

            except Exception as e:
                app.logger.error(f"Checkout error: {str(e)}")
                return jsonify({
                    "success": False,
                    "error": f"Системная ошибка: {str(e)}"
                }), 500

    @app.route('/order_success/<order_id>')
    def order_success(order_id):
        payment_url = request.args.get('payment_url')
        return render_template('order_success.html',
                             order_id=order_id,
                             payment_url=payment_url)

    @app.route('/add_to_cart/<guid_product>', methods=['GET', 'POST'])
    def add_to_cart(guid_product):
        try:
            size = request.form.get('size', '') if request.method == 'POST' else request.args.get('size', '')
            current_category = request.form.get('from_category', onec_client.CROSSMI_GUID) if request.method == 'POST' else request.args.get('from_category', onec_client.CROSSMI_GUID)
            app.logger.debug(f"add_to_cart: guid_product={guid_product}, size={size}, from_category={current_category}")

            product_data = onec_client.get_product_details(guid_product)
            if not product_data:
                app.logger.error(f"Product not found: {guid_product}")
                return jsonify({"success": False, "error": "Товар не найден"}), 404

            product = product_data.get('product')
            sizes = product_data.get('details', {}).get('sizes', [])
            has_sizes = any(s.get('size', '').strip() for s in sizes)

            if has_sizes:
                if not size:
                    return jsonify({"success": False, "error": "Для этого товара нужно выбрать размер"}), 400
                if not any(s.get('size', '') == size and s.get('stock', 0) > 0 for s in sizes):
                    return jsonify({"success": False, "error": "Выбранный размер недоступен"}), 400
            elif product.get('stock', 0) <= 0:
                return jsonify({"success": False, "error": "Товар отсутствует на складе"}), 400

            if 'cart' not in session:
                session['cart'] = {}

            cart_key = f"{guid_product}_{size}" if has_sizes else guid_product
            session['cart'][cart_key] = {
                'quantity': session['cart'].get(cart_key, {}).get('quantity', 0) + 1,
                'size': size if has_sizes else None
            }
            session.modified = True

            app.logger.debug(f"Cart updated: {session['cart']}")
            return jsonify({
                "success": True,
                "cart_count": len(session['cart']),
                "redirect": url_for('catalog', guid_group=current_category)
            })

        except Exception as e:
            app.logger.error(f"add_to_cart error: {str(e)}")
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route('/update_cart/<guid_product>', methods=['POST'])
    def update_cart(guid_product):
        try:
            size = request.form.get('size', '')
            quantity = int(request.form.get('quantity', 1))

            product_data = onec_client.get_product_details(guid_product)
            if not product_data:
                return jsonify({"success": False, "error": "Товар не найден"}), 404

            product = product_data.get('product')
            sizes = product_data.get('details', {}).get('sizes', [])
            has_sizes = any(s.get('size', '').strip() for s in sizes)

            cart_key = f"{guid_product}_{size}" if has_sizes else guid_product

            if 'cart' not in session or cart_key not in session['cart']:
                return jsonify({"success": False, "error": "Товар не найден в корзине"}), 404

            max_quantity = product['stock']
            if has_sizes and size:
                size_info = next((s for s in sizes if s.get('size', '') == size), None)
                if size_info:
                    max_quantity = size_info.get('stock', 0)

            if quantity <= 0:
                session['cart'].pop(cart_key)
            else:
                session['cart'][cart_key]['quantity'] = min(quantity, max_quantity)

            session.modified = True

            return jsonify({
                "success": True,
                "cart_count": len(session['cart']),
                "redirect": url_for('view_cart')
            })

        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route('/remove_from_cart/<guid_product>')
    def remove_from_cart(guid_product):
        try:
            size = request.args.get('size', '')

            product_data = onec_client.get_product_details(guid_product)
            if product_data:
                sizes = product_data.get('details', {}).get('sizes', [])
                has_sizes = any(s.get('size', '').strip() for s in sizes)
            else:
                has_sizes = False

            cart_key = f"{guid_product}_{size}" if has_sizes else guid_product

            if 'cart' in session and cart_key in session['cart']:
                session['cart'].pop(cart_key)
                session.modified = True

            return jsonify({
                "success": True,
                "cart_count": len(session.get('cart', {})),
                "redirect": url_for('view_cart')
            })

        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route('/cart')
    def view_cart():
        cart = session.get('cart', {})
        if not cart:
            return render_template('cart.html', cart_items=[])

        product_guids = list({key.split('_')[0] for key in cart.keys()})
        products = onec_client.get_products_by_guids(product_guids)
        products_dict = {p['guid_product']: p for p in products}

        cart_items = []
        for key, item in cart.items():
            parts = key.split('_')
            guid_product = parts[0]
            size = parts[1] if len(parts) > 1 else None

            product = products_dict.get(guid_product)
            if not product:
                app.logger.warning(f"Товар {guid_product} не найден в 1С")
                continue

            if size and product.get('details', {}).get('sizes'):
                size_info = next((s for s in product['details']['sizes'] if s['size'] == size), None)
                stock = size_info['stock'] if size_info else 0
            else:
                stock = product['stock']

            cart_items.append({
                'product': {
                    'guid_product': product['guid_product'],
                    'product_name': product['product_name'],
                    'price': product['price'],
                    'stock': stock,
                    'image_url': product['image_url'],
                    'product_code': product['product_code']
                },
                'quantity': item['quantity'],
                'size': size,
                'total_price': product['price'] * item['quantity']
            })

        return render_template('cart.html', cart_items=cart_items)

    @app.route('/product/<string:product_guid>')
    @cache.cached(timeout=300, unless=lambda: session.get('cart') is not None and len(session.get('cart', {})) > 0)
    def product_details(product_guid):
        """Получение деталей товара по идентификатору"""
        current_category = request.args.get('from_category', onec_client.CROSSMI_GUID)
        app.logger.debug(f"product_details: guid_product={product_guid}, from_category={current_category}")

        product_data = onec_client.get_product_details(product_guid)
        if not product_data:
            app.logger.error(f"Product not found: {product_guid}")
            return render_template('product_details.html', error_message="Товар не найден")

        app.logger.debug(f"Session cart: {session.get('cart', {})}")
        return render_template('product_details.html',
                             product=product_data['product'],
                             details=product_data['details'],
                             current_category=current_category,
                             onec_client=onec_client)

    @app.route('/get_cart_count', methods=['GET'])
    def get_cart_count():
        try:
            cart_count = len(session.get('cart', {}))
            app.logger.debug(f"Cart count requested: {cart_count}")
            return jsonify({"success": True, "cart_count": cart_count})
        except Exception as e:
            app.logger.error(f"Error getting cart count: {str(e)}")
            return jsonify({"success": False, "error": str(e)}), 500

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('404.html'), 404

def validate_email(email):
    """Валидация email"""
    import re
    return re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email)

def validate_phone(phone):
    """Валидация телефона"""
    import re
    return re.match(r'^\+?\d{10,15}$', phone)

def validate_full_name(name):
    """Валидация ФИО"""
    import re
    return len(name) >= 2 and len(name) <= 100 and re.match(r'^[\w\s\-\']+$', name)
