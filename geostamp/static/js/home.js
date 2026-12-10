// 1. ЭЛЕМЕНТЫ КАРТЫ И КАРТОЧКИ ЗАВЕДЕНИЯ

const mapElement = document.querySelector('.map');

const placePanel = document.querySelector('.place-panel');
const placePanelClose = document.querySelector('.place-panel-close');

const placeTitle = document.querySelector('.place-title');
const placePhotos = document.querySelector('.place-photos');
const placeAddress = document.querySelector('.place-address');
const placeRating = document.querySelector('.place-rating');
const placeDescription = document.querySelector('.place-description');
const placeStamp = document.querySelector('.place-stamp');
const placeReviews = document.querySelector('.place-reviews');

const checkinForm = document.querySelector('.checkin-form');

let placeRequest = null;


// 2. ЗАПОЛНЕНИЕ КАРТОЧКИ ЗАВЕДЕНИЯ

function fillPlaceCard(place) {

    // Название, адрес, описание и рейтинг
    placeTitle.textContent = place.name || 'Без названия';

    placeAddress.textContent = place.address || 'Адрес не указан';

    placeDescription.textContent =
        place.description || 'Описание отсутствует';

    placeRating.textContent = Number(place.rating) > 0
        ? `Рейтинг: ${place.rating}`
        : 'Рейтинг: пока нет оценок';


    // Фотографии заведения
    placePhotos.replaceChildren();

    for (const photo of place.photos || []) {

        if (!photo.url) continue;

        const image = document.createElement('img');
        image.className = 'place-panel-photo';
        image.src = photo.url;
        image.alt = photo.description || place.name;
        image.loading = 'lazy';

        placePhotos.append(image);
    }

    // Изображение штампа
    if (place.stamp_image) {

        placeStamp.src = place.stamp_image;
        placeStamp.alt = `Штамп заведения ${place.name}`;
        placeStamp.hidden = false;

    } else {

        placeStamp.hidden = true;
        placeStamp.removeAttribute('src');

    }

    // Форма подтверждения посещения
    if (checkinForm) {

        checkinForm.action = `/places/${place.id}/checkin/`;
        checkinForm.reset();
        checkinForm.hidden = false;
    }

    // Отзывы и форма добавления/редактирования
    placeReviews.innerHTML = place.reviews_html;
}


// 3. ОТКРЫТИЕ КАРТОЧКИ ЗАВЕДЕНИЯ

async function openPlaceCard(placeId) {

    if (!placePanel) return;

    // Отменяем предыдущий запрос, если пользователь
    // быстро переключился на другое заведение
    placeRequest?.abort();

    const controller = new AbortController();

    placeRequest = controller;

    // Открываем карточку и включаем режим загрузки
    placePanel.classList.add('is-open');
    placePanel.classList.add('is-loading');

    placeTitle.textContent = 'Загрузка...';

    placeAddress.textContent = '';
    placeRating.textContent = '';
    placeDescription.textContent = '';

    placePhotos.replaceChildren();
    placeReviews.replaceChildren();

    placeStamp.hidden = true;
    placeStamp.removeAttribute('src');

    if (checkinForm) {
        checkinForm.hidden = true;
    }

    try {

        // Получаем информацию о заведении
        const response = await fetch(`/api/places/${placeId}/`, {
            signal: controller.signal
        });

        if (!response.ok) {
            throw new Error(
                `Ошибка загрузки карточки: HTTP ${response.status}`
            );
        }

        const place = await response.json();

        // Заполняем карточку только если запрос актуален
        if (!controller.signal.aborted) {

            fillPlaceCard(place);

            // После успешной загрузки показываем содержимое
            placePanel.classList.remove('is-loading');
        }

    } catch (error) {

        // Отмена предыдущего запроса не является ошибкой
        if (error.name === 'AbortError') return;

        console.error('Ошибка загрузки заведения:', error);

        if (!controller.signal.aborted) {

            placeTitle.textContent = 'Ошибка загрузки';

            // Оставляем только заголовок ошибки
            // Остальное содержимое остаётся скрытым
        }

    } finally {

        if (placeRequest === controller) {
            placeRequest = null;
        }
    }
}


// 4. ЗАКРЫТИЕ КАРТОЧКИ ЗАВЕДЕНИЯ

function closePlaceCard() {

    // Отменяем загрузку, если она ещё выполняется
    placeRequest?.abort();

    placeRequest = null;

    // Убираем классы открытия и загрузки
    placePanel?.classList.remove('is-loading');

    placePanel?.classList.remove('is-open');
}

placePanelClose?.addEventListener('click', closePlaceCard);


// 5. ЯНДЕКС КАРТЫ

async function initYandexMap() {

    if (typeof ymaps3 === 'undefined') {

        throw new Error(
            'JavaScript API Яндекс Карт не загрузился'
        );
    }

    await ymaps3.ready;

    const {
        YMap,
        YMapDefaultSchemeLayer,
        YMapDefaultFeaturesLayer,
        YMapMarker
    } = ymaps3;


    // Создаём карту Санкт-Петербурга
    const map = new YMap(mapElement, {

        location: {
            center: [30.3351, 59.9343],
            zoom: 13
        },

        behaviors: [
            'drag',
            'scrollZoom',
            'dblClick',
            'pinchZoom'
        ]

    });


    // Добавляем слой карты
    map.addChild(new YMapDefaultSchemeLayer());
    map.addChild(new YMapDefaultFeaturesLayer());


    try {

        // Получаем список заведений из Django
        const response = await fetch('/api/places/');

        if (!response.ok) {

            throw new Error(
                `Ошибка загрузки заведений: HTTP ${response.status}`
            );
        }

        const places = await response.json();

        if (!Array.isArray(places)) {

            throw new Error(
                'API вернул неверный формат списка заведений'
            );
        }


        // Создаём метки для каждого заведения
        for (const place of places) {

            if (place.lat == null || place.lon == null) continue;

            const latitude = Number(place.lat);

            const longitude = Number(place.lon);


            // Проверяем координаты
            if (
                !Number.isFinite(latitude) ||
                !Number.isFinite(longitude) ||
                Math.abs(latitude) > 90 ||
                Math.abs(longitude) > 180
            ) {

                console.warn(
                    'Некорректные координаты заведения:',
                    place
                );

                continue;
            }


            // Контейнер метки
            const markerElement = document.createElement('div');

            markerElement.className = 'place-marker';


            // Кнопка метки
            const markerButton = document.createElement('button');

            markerButton.className = 'place-marker-button';

            markerButton.type = 'button';

            markerButton.title = place.name;


            // При нажатии открываем карточку
            markerButton.addEventListener('click', () => {

                openPlaceCard(place.id);

            });


            markerElement.append(markerButton);


            // Добавляем метку на карту
            map.addChild(new YMapMarker({

                coordinates: [longitude, latitude]

            }, markerElement));

        }


    } catch (error) {

        console.error(
            'Не удалось загрузить метки заведений:',
            error
        );

    }
}


// Запуск карты
if (mapElement) {

    initYandexMap().catch(error => {

        console.error('Ошибка загрузки Яндекс Карт:', error);

        mapElement.classList.add('map-error');

        mapElement.textContent =
            'Не удалось загрузить карту. Проверьте API-ключ и подключение к интернету.';

    });

}

// 6. МОДАЛЬНЫЕ ОКНА АВТОРИЗАЦИИ И РЕГИСТРАЦИИ

const loginModal = document.querySelector('.login-backdrop');

const registerModal = document.querySelector('.register-backdrop');


if (loginModal && registerModal) {

    const modals = [
        loginModal,
        registerModal
    ];

    const openLoginButton = document.querySelector('.open-login');

    const checkinLoginButton = document.querySelector('.checkin-login');

    let returnFocus = null;


    // Получаем активное модальное окно
    function activeModal() {

        return modals.find(modal =>
            modal.classList.contains('is-open')
        );

    }


    // Открываем нужное окно
    function showModal(modal, rememberFocus = true) {

        if (rememberFocus && !activeModal()) {

            returnFocus = document.activeElement;

        }


        // Показываем только выбранное окно
        for (const item of modals) {

            item.classList.toggle(
                'is-open',
                item === modal
            );

        }


        document.body.classList.add('modal-open');


        // Переводим фокус на первое поле
        const firstInput = modal.querySelector(
            'input:not([type="hidden"]):not([type="checkbox"])'
        );

        (
            firstInput ||
            modal.querySelector('.modal-close')
        )?.focus();

    }


    // Закрываем модальные окна
    function closeModal() {

        for (const modal of modals) {

            modal.classList.remove('is-open');

        }

        document.body.classList.remove('modal-open');


        // Возвращаем фокус на предыдущий элемент
        if (
            returnFocus &&
            returnFocus.isConnected &&
            returnFocus !== document.body
        ) {

            returnFocus.focus();

        } else {

            openLoginButton?.focus();

        }

    }


    // Кнопка входа
    openLoginButton?.addEventListener('click', () => {

        showModal(loginModal);

    });


    // Кнопка входа при подтверждении посещения
    checkinLoginButton?.addEventListener('click', () => {

        showModal(loginModal);

    });


    // Переключение с авторизации на регистрацию
    document.querySelector('.switch-register')?.addEventListener(
        'click',
        () => {

            showModal(registerModal, false);

        }
    );


    // Переключение с регистрации на авторизацию
    document.querySelector('.switch-login')?.addEventListener(
        'click',
        () => {

            showModal(loginModal, false);

        }
    );


    // Обработчики закрытия окон
    for (const modal of modals) {

        modal.querySelector('.modal-close')?.addEventListener(
            'click',
            closeModal
        );

        // Закрытие при нажатии на затемнённую область
        modal.addEventListener('click', event => {
            if (event.target === modal) {
                closeModal();
            }
        });
    }

    // Закрытие по Escape и управление фокусом
    document.addEventListener('keydown', event => {
        const modal = activeModal();
        if (!modal) return;

        if (event.key === 'Escape') {
            closeModal();
            return;
        }

        if (event.key !== 'Tab') return;

        const elements = [
            ...modal.querySelectorAll(
                'button, a[href], input:not([type="hidden"]), select, textarea'
            )
        ].filter(element =>
            !element.disabled &&
            element.getClientRects().length
        );

        if (!elements.length) return;

        const first = elements[0];

        const last = elements[elements.length - 1];

        if (
            event.shiftKey &&
            document.activeElement === first
        ) {
            event.preventDefault();
            last.focus();
        } else if (
            !event.shiftKey &&
            document.activeElement === last
        ) {
            event.preventDefault();
            first.focus();
        }
    });

    // Автоматическое открытие после ошибок форм
    if (registerModal.classList.contains('open-on-load')) {
        showModal(registerModal);
    } else if (loginModal.classList.contains('open-on-load')) {
        showModal(loginModal);
    }

}

// 7. РЕЙТИНГ ПОЛЬЗОВАТЕЛЕЙ

const leaderboardOpenButton = document.querySelector(
    '.leaderboard-open-button'
);
const leaderboardPanel = document.querySelector(
    '.leaderboard-panel'
);
const leaderboardCloseButton = document.querySelector(
    '.leaderboard-panel-close'
);

// Открытие рейтинга
leaderboardOpenButton?.addEventListener('click', () => {
    leaderboardPanel?.classList.add('is-open');
    leaderboardOpenButton?.classList.add('is-hidden');
});

leaderboardCloseButton?.addEventListener('click', () => {
    leaderboardPanel?.classList.remove('is-open');
    leaderboardOpenButton?.classList.remove('is-hidden');
});

// Закрытие рейтинга
leaderboardCloseButton?.addEventListener('click', () => {
    leaderboardPanel?.classList.remove('is-open');
});

// Закрытие рейтинга клавишей Escape
document.addEventListener('keydown', event => {
    if (
        event.key === 'Escape' &&
        leaderboardPanel?.classList.contains('is-open')
    ) {
        leaderboardPanel.classList.remove('is-open');
        leaderboardOpenButton?.classList.remove('is-hidden');
    }
});

// 8. ВОЗВРАТ К ВЫБРАННОМУ ЗАВЕДЕНИЮ

// После отправки или редактирования отзыва Django
// возвращает пользователя на главную с параметром ?place=ID
const requestedPlace = new URLSearchParams(
    window.location.search
).get('place');

if (
    requestedPlace &&
    /^\d+$/.test(requestedPlace)
) {
    openPlaceCard(requestedPlace);
}
