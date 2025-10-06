document.addEventListener('DOMContentLoaded', function() {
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
                        hideLoader(); // Скрываем лоадер перед редиректом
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

    // Обработка кнопок обновления количества в корзине
    document.querySelectorAll('.update-cart').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const guid = button.dataset.guid;
            const size = button.dataset.size || '';
            const row = button.closest('tr');
            const quantityInput = row.querySelector('.quantity');
            const quantity = quantityInput ? quantityInput.value : 1;
            const csrfToken = document.querySelector('input[name="csrf_token"]');
            if (!csrfToken) {
                alert('Ошибка: CSRF-токен отсутствует.');
                return;
            }
            fetch(`/update_cart/${guid}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'X-CSRF-Token': csrfToken.value,
                    'Accept': 'application/json'
                },
                body: new URLSearchParams({
                    size: size,
                    quantity: quantity,
                    csrf_token: csrfToken.value
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success && data.redirect) {
                    window.location.href = data.redirect;
                } else if (!data.success && data.error) {
                    alert('Ошибка: ' + data.error);
                }
            })
            .catch(err => {
                alert('Ошибка при обновлении корзины');
            });
        });
    });

    // Обработка кнопок удаления товара из корзины
    document.querySelectorAll('.remove-from-cart').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const guid = button.dataset.guid;
            const size = button.dataset.size || '';
            const url = `/remove_from_cart/${guid}?size=${encodeURIComponent(size)}`;
            fetch(url, {
                method: 'GET',
                headers: {
                    'Accept': 'application/json'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success && data.redirect) {
                    window.location.href = data.redirect;
                } else if (!data.success && data.error) {
                    alert('Ошибка: ' + data.error);
                }
            })
            .catch(err => {
                alert('Ошибка при удалении из корзины');
            });
        });
    });

    // Обновление счетчика после загрузки страницы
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

    // Вызываем обновление после загрузки
    updateCartCount();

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
