// Карта и боковая карточка заведения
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


// Заполнение карточки после получения данных от Django
function fillPlaceCard(place) {
    placeTitle.textContent = place.name || 'Без названия';
    placeAddress.textContent = place.address || 'Адрес не указан';
    placeDescription.textContent = place.description || 'Описание отсутствует';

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

    // Изображение штампа видно и гостю, и вошедшему пользователю
    if (place.stamp_image) {
        placeStamp.src = place.stamp_image;
        placeStamp.alt = `Штамп заведения ${place.name}`;
        placeStamp.hidden = false;
    } else {
        placeStamp.hidden = true;
        placeStamp.removeAttribute('src');
    }

    // У каждого заведения свой адрес отправки формы визита
    if (checkinForm) {
        checkinForm.action = `/places/${place.id}/checkin/`;
        checkinForm.reset();
        checkinForm.hidden = false;
    }

    // Django уже сформировал список, звёзды и форму через reviews.html
    placeReviews.innerHTML = place.reviews_html;
}


// Открытие карточки по нажатию на метку или после отправки отзыва
async function openPlaceCard(placeId) {
    if (!placePanel) return;

    // Если быстро нажали на другую метку, отменяем загрузку старой карточки
    placeRequest?.abort();

    const controller = new AbortController();
    placeRequest = controller;

    placePanel.classList.add('is-open');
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
        const response = await fetch(`/api/places/${placeId}/`, {
            signal: controller.signal
        });

        if (!response.ok) {
            throw new Error(`Ошибка загрузки карточки: HTTP ${response.status}`);
        }

        const place = await response.json();

        if (!controller.signal.aborted) {
            fillPlaceCard(place);
        }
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


function closePlaceCard() {
    placeRequest?.abort();
    placeRequest = null;
    placePanel?.classList.remove('is-open');
}

placePanelClose?.addEventListener('click', closePlaceCard);


// Яндекс Карты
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

    try {
        const response = await fetch('/api/places/');

        if (!response.ok) {
            throw new Error(`Ошибка загрузки заведений: HTTP ${response.status}`);
        }

        const places = await response.json();

        if (!Array.isArray(places)) {
            throw new Error('API вернул неверный формат списка заведений');
        }

        for (const place of places) {
            if (place.lat == null || place.lon == null) continue;

            const latitude = Number(place.lat);
            const longitude = Number(place.lon);

            if (
                !Number.isFinite(latitude) ||
                !Number.isFinite(longitude) ||
                Math.abs(latitude) > 90 ||
                Math.abs(longitude) > 180
            ) {
                console.warn('Некорректные координаты заведения:', place);
                continue;
            }

            const markerElement = document.createElement('div');
            markerElement.className = 'place-marker';

            const markerButton = document.createElement('button');
            markerButton.className = 'place-marker-button';
            markerButton.type = 'button';
            markerButton.title = place.name;

            markerButton.addEventListener('click', () => {
                openPlaceCard(place.id);
            });

            markerElement.append(markerButton);

            map.addChild(new YMapMarker({
                coordinates: [longitude, latitude]
            }, markerElement));
        }
    } catch (error) {
        console.error('Не удалось загрузить метки заведений:', error);
    }
}

if (mapElement) {
    initYandexMap().catch(error => {
        console.error('Ошибка загрузки Яндекс Карт:', error);
        mapElement.classList.add('map-error');
        mapElement.textContent =
            'Не удалось загрузить карту. Проверьте API-ключ и подключение к интернету.';
    });
}


// Модальные окна входа и регистрации
const loginModal = document.querySelector('.login-backdrop');
const registerModal = document.querySelector('.register-backdrop');

if (loginModal && registerModal) {
    const modals = [loginModal, registerModal];
    const openLoginButton = document.querySelector('.open-login');
    const checkinLoginButton = document.querySelector('.checkin-login');

    let returnFocus = null;

    function activeModal() {
        return modals.find(modal => modal.classList.contains('is-open'));
    }

    function showModal(modal, rememberFocus = true) {
        if (rememberFocus && !activeModal()) {
            returnFocus = document.activeElement;
        }

        for (const item of modals) {
            item.classList.toggle('is-open', item === modal);
        }

        document.body.classList.add('modal-open');

        const firstInput = modal.querySelector(
            'input:not([type="hidden"]):not([type="checkbox"])'
        );

        (firstInput || modal.querySelector('.modal-close'))?.focus();
    }

    function closeModal() {
        for (const modal of modals) {
            modal.classList.remove('is-open');
        }

        document.body.classList.remove('modal-open');

        if (returnFocus && returnFocus.isConnected && returnFocus !== document.body) {
            returnFocus.focus();
        } else {
            openLoginButton?.focus();
        }
    }

    openLoginButton?.addEventListener('click', () => showModal(loginModal));
    checkinLoginButton?.addEventListener('click', () => showModal(loginModal));

    document.querySelector('.switch-register')?.addEventListener('click', () => {
        showModal(registerModal, false);
    });

    document.querySelector('.switch-login')?.addEventListener('click', () => {
        showModal(loginModal, false);
    });

    for (const modal of modals) {
        modal.querySelector('.modal-close')?.addEventListener('click', closeModal);

        modal.addEventListener('click', event => {
            if (event.target === modal) closeModal();
        });
    }

    document.addEventListener('keydown', event => {
        const modal = activeModal();
        if (!modal) return;

        if (event.key === 'Escape') {
            closeModal();
            return;
        }

        if (event.key !== 'Tab') return;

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
    });

    if (registerModal.classList.contains('open-on-load')) {
        showModal(registerModal);
    } else if (loginModal.classList.contains('open-on-load')) {
        showModal(loginModal);
    }
}


// После публикации или изменения отзыва Django возвращает на /?place=5
const requestedPlace = new URLSearchParams(window.location.search).get('place');

if (requestedPlace && /^\d+$/.test(requestedPlace)) {
    openPlaceCard(requestedPlace);
}