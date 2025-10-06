document.addEventListener('DOMContentLoaded', function() {
    // Обработка форм добавления в корзину
    const addToCartForms = document.querySelectorAll('.add-to-cart-form');
    console.log('Найдено форм:', addToCartForms.length);

    addToCartForms.forEach(form => {
        console.log('Обработка формы:', form);
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            console.log('Форма отправлена:', form.action);

            const formData = new FormData(form);
            const csrfToken = document.querySelector('input[name="csrf_token"]');
            if (!csrfToken) {
                console.error('CSRF-токен не найден!');
                alert('Ошибка: CSRF-токен отсутствует.');
                hideLoader();
                return;
            }
            console.log('CSRF-токен:', csrfToken.value);

            fetch(form.action, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRF-Token': csrfToken.value,
                    'Accept': 'application/json'
                }
            })
            .then(response => {
                console.log('Ответ сервера:', response.status);
                return response.json();
            })
            .then(data => {
                console.log('Данные ответа:', data);
                if (data.success) {
                    const cartCounter = document.getElementById('cart-counter');
                    if (cartCounter) {
                        cartCounter.textContent = data.cart_count;
                        cartCounter.classList.add('animate__animated', 'animate__bounce');
                        setTimeout(() => {
                            cartCounter.classList.remove('animate__animated', 'animate__bounce');
                        }, 1000);
                    } else if (data.cart_count > 0) {
                        const cartLink = document.querySelector('a[href="/cart"]');
                        const newCounter = document.createElement('span');
                        newCounter.id = 'cart-counter';
                        newCounter.className = 'badge bg-danger';
                        newCounter.textContent = data.cart_count;
                        cartLink.appendChild(newCounter);
                    }
                    if (data.redirect) {
                        hideLoader();
                        window.location.href = data.redirect;
                    }
                } else {
                    alert('Ошибка: ' + data.error);
                    hideLoader();
                }
            })
            .catch(error => {
                console.error('Ошибка:', error);
                alert('Произошла ошибка при добавлении товара');
                hideLoader();
            });
        });
    });

    // Обновление счетчика корзины
    function updateCartCount() {
        fetch('/get_cart_count', {
            method: 'GET',
            headers: {
                'Accept': 'application/json'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const cartCounter = document.getElementById('cart-counter');
                if (cartCounter) {
                    cartCounter.textContent = data.cart_count;
                } else if (data.cart_count > 0) {
                    const cartLink = document.querySelector('a[href="/cart"]');
                    const newCounter = document.createElement('span');
                    newCounter.id = 'cart-counter';
                    newCounter.className = 'badge bg-danger';
                    newCounter.textContent = data.cart_count;
                    cartLink.appendChild(newCounter);
                }
            }
        })
        .catch(error => console.error('Ошибка обновления счетчика:', error));
    }

    updateCartCount();

    // Валидация форм авторизации
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', function(e) {
            const email = loginForm.querySelector('#email').value;
            const password = loginForm.querySelector('#password').value;
            if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
                e.preventDefault();
                alert('Введите корректный email');
                hideLoader();
            } else if (!password) {
                e.preventDefault();
                alert('Введите пароль');
                hideLoader();
            }
        });
    }

    const registerForm = document.getElementById('registerForm');
    if (registerForm) {
        registerForm.addEventListener('submit', function(e) {
            const email = registerForm.querySelector('#email').value;
            const password = registerForm.querySelector('#password').value;
            const confirmPassword = registerForm.querySelector('#confirm_password').value;
            if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
                e.preventDefault();
                alert('Введите корректный email');
                hideLoader();
            } else if (!password || password.length < 8) {
                e.preventDefault();
                alert('Пароль должен быть не менее 8 символов');
                hideLoader();
            } else if (password !== confirmPassword) {
                e.preventDefault();
                alert('Пароли не совпадают');
                hideLoader();
            }
        });
    }

    const resetPasswordForm = document.getElementById('resetPasswordForm');
    if (resetPasswordForm) {
        resetPasswordForm.addEventListener('submit', function(e) {
            const email = resetPasswordForm.querySelector('#email').value;
            if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
                e.preventDefault();
                alert('Введите корректный email');
                hideLoader();
            }
        });
    }

    const resetConfirmForm = document.getElementById('resetConfirmForm');
    if (resetConfirmForm) {
        resetConfirmForm.addEventListener('submit', function(e) {
            const email = resetConfirmForm.querySelector('#email').value;
            const password = resetConfirmForm.querySelector('#password').value;
            const confirmPassword = resetConfirmForm.querySelector('#confirm_password').value;
            if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
                e.preventDefault();
                alert('Введите корректный email');
                hideLoader();
            } else if (!password || password.length < 8) {
                e.preventDefault();
                alert('Пароль должен быть не менее 8 символов');
                hideLoader();
            } else if (password !== confirmPassword) {
                e.preventDefault();
                alert('Пароли не совпадают');
                hideLoader();
            }
        });
    }

    // Функция скрытия лоадера
    function hideLoader() {
        const loader = document.getElementById('global-loader');
        if (loader) {
            loader.classList.add('hide');
            setTimeout(() => {
                loader.style.display = 'none';
                loader.classList.remove('hide');
            }, 300);
        }
    }
});