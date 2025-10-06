// Универсальный обработчик загрузки
(function() {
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

    // Функция показа лоадера
    function showLoader() {
        const loader = document.getElementById('global-loader');
        if (loader) {
            loader.style.display = 'block';
        }
    }

    // Обработчик для всех ссылок
    document.addEventListener('click', function(e) {
        const target = e.target.closest('a');
        if (target && target.href && !target.classList.contains('no-loader')) {
            showLoader();
        }
    });

    // Обработчик для кнопок
    document.addEventListener('click', function(e) {
        if (e.target.closest('button') && !e.target.closest('.no-loader')) {
            showLoader();
        }
    });

    // Обработчик для форм
    document.addEventListener('submit', function(e) {
        showLoader();
    });

    // Скрытие при полной загрузке
    window.addEventListener('load', hideLoader);

    // Обработчик "Назад" в браузере
    window.addEventListener('pageshow', function(event) {
        if (event.persisted) {
            hideLoader();
        }
    });

    // Защита от залипания
    setTimeout(hideLoader, 4000);
})();
