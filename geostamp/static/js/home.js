// 1. ЭЛЕМЕНТЫ КАРТЫ И КАРТОЧКИ ЗАВЕДЕНИЯ

const mapElement = document.querySelector('.map');

const placePanel = document.querySelector('.place_panel');
const placePanelClose = document.querySelector('.place_panel_close');

const placeTitle = document.querySelector('.place_title');
const placePhotos = document.querySelector('.place_photos');
const placeAddress = document.querySelector('.place_address');
const placeRating = document.querySelector('.place_rating');
const placeDescription = document.querySelector('.place_description');
const placeStamp = document.querySelector('.place_stamp');
const placeReviews = document.querySelector('.place_reviews');

const checkinForm = document.querySelector('.checkin_form');

let placeRequest = null;

// Горизонтальная галерея фотографий
const placeGallery = document.querySelector('.place_gallery');
const photoControls = document.querySelector('.place_photo_controls');
const photoCount = document.querySelector('.place_photo_count');

function currentPhotoIndex() {
    return Math.round(placePhotos.scrollLeft / (placePhotos.clientWidth || 1));
}

function changePhoto(step) {
    const total = placePhotos.childElementCount;
    if (total < 2) return;

    const index = (currentPhotoIndex() + step + total) % total;
    placePhotos.scrollTo({
        left: index * placePhotos.clientWidth,
        behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'
    });
}

document.querySelector('.place_photo_prev').addEventListener('click', () => changePhoto(-1));
document.querySelector('.place_photo_next').addEventListener('click', () => changePhoto(1));

placePhotos.addEventListener('scroll', () => {
    const total = placePhotos.childElementCount;
    if (total < 2) return;

    const label = `${currentPhotoIndex() + 1} / ${total}`;
    if (photoCount.textContent !== label) photoCount.textContent = label;
});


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
        image.className = 'place_panel_photo';
        image.src = photo.url;
        image.alt = photo.description || place.name;
        image.loading = 'lazy';

        placePhotos.append(image);
    }

    const total = placePhotos.childElementCount;
    placeGallery.hidden = total === 0;
    photoControls.hidden = total < 2;
    photoCount.textContent = total > 1 ? `1 / ${total}` : '';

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

    // Отменяется предыдущий запрос, если пользователь быстро переключился на другое заведение
    placeRequest?.abort();

    const controller = new AbortController();

    placeRequest = controller;

    // Открывается карточка и включается режим загрузки
    placeGallery.hidden = true;
    placePanel.classList.add('is_open');
    placePanel.classList.add('is_loading');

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

        // Получение информации о заведении
        const response = await fetch(`/api/places/${placeId}/`, {
            signal: controller.signal
        });

        if (!response.ok) {
            throw new Error(
                `Ошибка загрузки карточки: HTTP ${response.status}`
            );
        }

        const place = await response.json();

        // Заполняется карточка только если запрос актуален
        if (!controller.signal.aborted) {

            fillPlaceCard(place);

            // После успешной загрузки показывается содержимое
            placePanel.classList.remove('is_loading');
            placePhotos.scrollLeft = 0;
        }

    } catch (error) {

        // Отмена предыдущего запроса не является ошибкой
        if (error.name === 'AbortError') return;

        console.error('Ошибка загрузки заведения:', error);

        if (!controller.signal.aborted) {

            placeTitle.textContent = 'Ошибка загрузки';


        }

    } finally {

        if (placeRequest === controller) {
            placeRequest = null;
        }
    }
}


// 4. ЗАКРЫТИЕ КАРТОЧКИ ЗАВЕДЕНИЯ

function closePlaceCard() {

    // Отмена загрузки, если она ещё выполняется
    placeRequest?.abort();

    placeRequest = null;

    // Убираются классы открытия и загрузки
    placePanel?.classList.remove('is_loading');

    placePanel?.classList.remove('is_open');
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


    // Создание карты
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


    // Добавление слоя карты
    map.addChild(new YMapDefaultSchemeLayer());
    map.addChild(new YMapDefaultFeaturesLayer());


    try {

        // Получение списка заведений из Django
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


        // Создание метки для каждого заведения
        for (const place of places) {

            if (place.lat == null || place.lon == null) continue;

            const latitude = Number(place.lat);

            const longitude = Number(place.lon);


            // Проверка координаты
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

            markerElement.className = 'place_marker';


            // Кнопка метки
            const markerButton = document.createElement('button');

            markerButton.className = 'place_marker_button';

            markerButton.type = 'button';

            markerButton.title = place.name;


            // При нажатии открывается карточка
            markerButton.addEventListener('click', () => {

                openPlaceCard(place.id);

            });


            markerElement.append(markerButton);


            // Добавление метки на карту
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

        mapElement.classList.add('map_error');

        mapElement.textContent =
            'Не удалось загрузить карту. Проверьте API-ключ и подключение к интернету.';

    });

}

// 6. МОДАЛЬНЫЕ ОКНА АВТОРИЗАЦИИ И РЕГИСТРАЦИИ

const loginModal = document.querySelector('.login_backdrop');

const registerModal = document.querySelector('.register_backdrop');


if (loginModal && registerModal) {

    const modals = [
        loginModal,
        registerModal
    ];

    const openLoginButton = document.querySelector('.open_login');

    const checkinLoginButton = document.querySelector('.checkin_login');

    let returnFocus = null;


    // Получение активного модального окна
    function activeModal() {

        return modals.find(modal =>
            modal.classList.contains('is_open')
        );

    }



    function showModal(modal, rememberFocus = true) {

        if (rememberFocus && !activeModal()) {

            returnFocus = document.activeElement;

        }


        // Показывается только выбранное окно
        for (const item of modals) {

            item.classList.toggle(
                'is_open',
                item === modal
            );

        }


        document.body.classList.add('modal_open');


        // Перевод фокуса на первое поле
        const firstInput = modal.querySelector(
            'input:not([type="hidden"]):not([type="checkbox"])'
        );

        (
            firstInput ||
            modal.querySelector('.modal_close')
        )?.focus();

    }


    // Закрытие модального окна
    function closeModal() {

        for (const modal of modals) {

            modal.classList.remove('is_open');

        }

        document.body.classList.remove('modal_open');


        // Возвращение фокус на предыдущий элемент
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
    document.querySelector('.switch_register')?.addEventListener(
        'click',
        () => {

            showModal(registerModal, false);

        }
    );


    // Переключение с регистрации на авторизацию
    document.querySelector('.switch_login')?.addEventListener(
        'click',
        () => {

            showModal(loginModal, false);

        }
    );


    // Обработчики закрытия окон
    for (const modal of modals) {

        modal.querySelector('.modal_close')?.addEventListener(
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
    if (registerModal.classList.contains('open_on_load')) {
        showModal(registerModal);
    } else if (loginModal.classList.contains('open_on_load')) {
        showModal(loginModal);
    }

}

// 7. РЕЙТИНГ ПОЛЬЗОВАТЕЛЕЙ

const leaderboardOpenButton = document.querySelector(
    '.leaderboard_open_button'
);
const leaderboardPanel = document.querySelector(
    '.leaderboard_panel'
);
const leaderboardCloseButton = document.querySelector(
    '.leaderboard_panel_close'
);

// Открытие рейтинга
leaderboardOpenButton?.addEventListener('click', () => {
    leaderboardPanel?.classList.add('is_open');
    leaderboardOpenButton?.classList.add('is_hidden');
});

leaderboardCloseButton?.addEventListener('click', () => {
    leaderboardPanel?.classList.remove('is_open');
    leaderboardOpenButton?.classList.remove('is_hidden');
});

// Закрытие рейтинга
leaderboardCloseButton?.addEventListener('click', () => {
    leaderboardPanel?.classList.remove('is_open');
});

// Закрытие рейтинга клавишей Escape
document.addEventListener('keydown', event => {
    if (
        event.key === 'Escape' &&
        leaderboardPanel?.classList.contains('is_open')
    ) {
        leaderboardPanel.classList.remove('is_open');
        leaderboardOpenButton?.classList.remove('is_hidden');
    }
});

// 8. ВОЗВРАТ К ВЫБРАННОМУ ЗАВЕДЕНИЮ

// После отправки или редактирования отзыва Django возвращает пользователя на главную с параметром ?place=ID
const requestedPlace = new URLSearchParams(
    window.location.search
).get('place');

if (
    requestedPlace &&
    /^\d+$/.test(requestedPlace)
) {
    openPlaceCard(requestedPlace);
}

