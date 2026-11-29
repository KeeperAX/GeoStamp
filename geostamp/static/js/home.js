// Яндекс Карты
const mapElement = document.querySelector('.map');

// Боковая карточка заведения
const placePanel = document.querySelector('.place-panel');
const placeTitle = document.querySelector('.place-title');
const placePhotos = document.querySelector('.place-photos');
const placeAddress = document.querySelector('.place-address');
const placeRating = document.querySelector('.place-rating');
const placeDescription = document.querySelector('.place-description');
const placeStamp = document.querySelector('.place-stamp');
const placeReviews = document.querySelector('.place-reviews');
const placePanelClose = document.querySelector('.place-panel-close');

let placeRequest = null;


// Заполнение карточки информацией о заведении
function fillPlaceCard(place) {
    // Основная информация
    placeTitle.textContent = place.name || 'Без названия';
    placeAddress.textContent = place.address || 'Адрес не указан';
    placeRating.textContent = Number(place.rating) > 0
        ? `Рейтинг: ${place.rating}`
        : 'Рейтинг: пока нет оценок';

    placeDescription.textContent = place.description || 'Описание отсутствует';

    // Фотографии заведения
    placePhotos.replaceChildren();

    if (Array.isArray(place.photos)) {
        place.photos.forEach(photo => {
            if (!photo.url) return;

            const image = document.createElement('img');
            image.className = 'place-panel-photo';
            image.src = photo.url;
            image.alt = photo.description || place.name;
            image.loading = 'lazy';

            placePhotos.append(image);
        });
    }

    // Штамп заведения
    if (place.stamp_image) {
        placeStamp.src = place.stamp_image;
        placeStamp.alt = `Штамп заведения ${place.name}`;
        placeStamp.hidden = false;
    } else {
        placeStamp.removeAttribute('src');
        placeStamp.hidden = true;
    }

    // Отзывы
    placeReviews.replaceChildren();

    if (Array.isArray(place.reviews) && place.reviews.length > 0) {
        place.reviews.forEach(review => {
            const reviewElement = document.createElement('div');
            reviewElement.className = 'place-panel-review';

            const author = document.createElement('strong');
            author.textContent = review.user_name || 'Пользователь';

            const rating = document.createElement('p');
            rating.textContent = `Оценка: ${review.rating}/5`;

            const text = document.createElement('p');
            text.textContent = review.text || '';

            const date = document.createElement('p');
            date.textContent = review.created_at || '';

            reviewElement.append(author, rating, text, date);
            placeReviews.append(reviewElement);
        });
    } else {
        const message = document.createElement('p');
        message.textContent = 'Отзывов пока нет';
        placeReviews.append(message);
    }
}


// Открытие карточки заведения
async function openPlaceCard(placeId) {
    if (!placePanel) return;

    // Отменяем предыдущий запрос
    placeRequest?.abort();

    const controller = new AbortController();
    placeRequest = controller;

    placePanel.classList.add('is-open');
    placeTitle.textContent = 'Загрузка...';

    // Очищаем информацию о предыдущем заведении
    placeAddress.textContent = '';
    placeRating.textContent = '';
    placeDescription.textContent = '';
    placePhotos.replaceChildren();
    placeReviews.replaceChildren();
    placeStamp.hidden = true;
    placeStamp.removeAttribute('src');

    try {
        const response = await fetch(`/api/places/${placeId}/`, {
            signal: controller.signal
        });

        if (!response.ok) {
            throw new Error(`Ошибка API: ${response.status}`);
        }

        const place = await response.json();

        if (controller.signal.aborted) return;

        fillPlaceCard(place);

    } catch (error) {
        if (error.name === 'AbortError') return;

        console.error('Ошибка загрузки заведения:', error);
        placeTitle.textContent = 'Ошибка загрузки';
        placeDescription.textContent = 'Не удалось получить информацию о заведении.';
    } finally {
        if (placeRequest === controller) {
            placeRequest = null;
        }
    }
}


// Закрытие карточки
function closePlaceCard() {
    placeRequest?.abort();
    placeRequest = null;
    placePanel?.classList.remove('is-open');
}

placePanelClose?.addEventListener('click', closePlaceCard);


// Инициализация карты
if (mapElement) {
    initYandexMap().catch(error => {
        console.error('Ошибка загрузки Яндекс Карт:', error);
        mapElement.classList.add('map-error');
        mapElement.textContent = 'Не удалось загрузить карту. Проверьте API-ключ и подключение к интернету.';
    });
}

async function initYandexMap() {
    if (typeof ymaps3 === 'undefined') {
        throw new Error('JavaScript API Яндекс Карт не загрузился');
    }

    await ymaps3.ready;

    const {
        YMap,
        YMapDefaultSchemeLayer,
        YMapDefaultFeaturesLayer,
        YMapMarker
    } = ymaps3;

    const map = new YMap(mapElement, {
        location: {
            center: [30.3351, 59.9343],
            zoom: 13
        },
        behaviors: ['drag', 'scrollZoom', 'dblClick', 'pinchZoom']
    });

    map.addChild(new YMapDefaultSchemeLayer());
    map.addChild(new YMapDefaultFeaturesLayer());

    // Получаем список заведений из Django
    try {
        const response = await fetch('/api/places/');

        if (!response.ok) {
            throw new Error(`Ошибка API: ${response.status}`);
        }

        const places = await response.json();

        if (!Array.isArray(places)) {
            throw new Error('Неверный формат данных API');
        }

        places.forEach(place => {
            if (place.lat == null || place.lon == null) return;

            const latitude = Number(place.lat);
            const longitude = Number(place.lon);

            if (
                !Number.isFinite(latitude) ||
                !Number.isFinite(longitude) ||
                Math.abs(latitude) > 90 ||
                Math.abs(longitude) > 180
            ) {
                console.warn('Некорректные координаты:', place);
                return;
            }

            // Создаём элемент метки
            const markerElement = document.createElement('div');
            markerElement.className = 'place-marker';

            const markerButton = document.createElement('button');
            markerButton.className = 'place-marker-button';
            markerButton.type = 'button';
            markerButton.title = place.name;

            markerElement.append(markerButton);

            // Открываем боковую карточку по нажатию
            markerButton.addEventListener('click', () => {
                openPlaceCard(place.id);
            });

            // Добавляем метку на карту
            map.addChild(new YMapMarker({
                coordinates: [longitude, latitude]
            }, markerElement));
        });

        console.log(`Получено заведений: ${places.length}`);

    } catch (error) {
        console.error('Ошибка загрузки заведений:', error);
    }
}

// Модальные окна входа и регистрации
const loginModal = document.querySelector('.login-backdrop');
const registerModal = document.querySelector('.register-backdrop');

if (loginModal && registerModal) {
    const modals = [loginModal, registerModal];
    const openLoginButton = document.querySelector('.open-login');
    let returnFocus = null;

    function activeModal() {
        return modals.find(modal => modal.classList.contains('is-open'));
    }

    function showModal(modal, rememberFocus = true) {
        if (!modal) return;

        if (rememberFocus && !activeModal()) {
            returnFocus = document.activeElement;
        }

        modals.forEach(item => {
            item.classList.toggle('is-open', item === modal);
        });

        document.body.classList.add('modal-open');

        const firstInput = modal.querySelector(
            'input:not([type="hidden"]):not([type="checkbox"])'
        );
        (firstInput || modal.querySelector('.modal-close'))?.focus();
    }

    function closeModal() {
        modals.forEach(modal => {
            modal.classList.remove('is-open');
        });

        document.body.classList.remove('modal-open');

        if (returnFocus && returnFocus.isConnected && returnFocus !== document.body) {
            returnFocus.focus();
        } else {
            openLoginButton?.focus();
        }
    }

    openLoginButton?.addEventListener('click', () => showModal(loginModal));

    document.querySelector('.switch-register')?.addEventListener('click', () => {
        showModal(registerModal, false);
    });

    document.querySelector('.switch-login')?.addEventListener('click', () => {
        showModal(loginModal, false);
    });

    document.querySelectorAll('.modal-close').forEach(button => {
        button.addEventListener('click', closeModal);
    });

    modals.forEach(modal => {
        modal.addEventListener('click', event => {
            if (event.target === modal) closeModal();
        });
    });

    document.addEventListener('keydown', event => {
        const modal = activeModal();
        if (!modal) return;

        if (event.key === 'Escape') {
            closeModal();
            return;
        }

        if (event.key === 'Tab') {
            const elements = [...modal.querySelectorAll(
                'button, a[href], input:not([type="hidden"]), select, textarea'
            )].filter(element => !element.disabled && element.getClientRects().length);

            if (!elements.length) return;

            const first = elements[0];
            const last = elements[elements.length - 1];

            if (event.shiftKey && document.activeElement === first) {
                event.preventDefault();
                last.focus();
            } else if (!event.shiftKey && document.activeElement === last) {
                event.preventDefault();
                first.focus();
            }
        }
    });

    if (registerModal.classList.contains('open-on-load')) {
        showModal(registerModal);
    } else if (loginModal.classList.contains('open-on-load')) {
        showModal(loginModal);
    }
}
