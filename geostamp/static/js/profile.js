
document.addEventListener("DOMContentLoaded", () => {

    // 1. Кнопки навигации
    const editButton = document.querySelector('[aria-controls="profile-editor"]');
    const profileEditor = document.getElementById("profile-editor");

    if (editButton && profileEditor) {
        editButton.addEventListener("click", () => {
            profileEditor.hidden = !profileEditor.hidden;
            editButton.setAttribute("aria-expanded", String(!profileEditor.hidden));
        });
    }
    const profileButton = document.querySelector(".profile_button");
    const loginButton = document.querySelector(".login_button");

    // Возвращение на главную страницу с картой.
    profileButton?.addEventListener("click", () => {
        window.location.href = "/";
    });

    // Выход из аккаунта.
    loginButton?.addEventListener("click", () => {
        window.location.href = "/logout/";
    });


    // 2. Получение элементов меню фонов

    const notebookSettings = document.querySelector(".notebook_settings");
    const backgroundButton = document.querySelector(".notebook_background_button");
    const backgroundMenu = document.querySelector(".notebook_background_menu");
    const backgroundOptions = Array.from(
        document.querySelectorAll(".notebook_background_option")
    );

    const notebookPages = document.querySelector(".notebook_pages");

    // Получаем названия CSS-классов из HTML.
    const backgroundClasses = backgroundOptions
        .map(option => option.dataset.background)
        .filter(Boolean);

    // Ключ для сохранения выбранного фона.
    const backgroundStorageKey = "geostamp.notebook.background";


    // 3. Изменение фона блокнота

    function setBackground(backgroundName, save = true) {

        // Проверяем существование блокнота и выбранного фона.
        if (
            !notebookPages ||
            !backgroundClasses.includes(backgroundName)
        ) {
            return;
        }

        // Удаляем предыдущий фон.
        notebookPages.classList.remove(...backgroundClasses);

        // Устанавливаем новый фон.
        notebookPages.classList.add(backgroundName);

        // Обновляем активный вариант в меню.
        backgroundOptions.forEach(option => {

            option.classList.toggle(
                "active",
                option.dataset.background === backgroundName
            );

        });

        // Сохраняем выбранный фон.
        if (save) {

            try {
                localStorage.setItem(
                    backgroundStorageKey,
                    backgroundName
                );
            } catch {
                // Фон продолжит работать до перезагрузки страницы.
            }

        }
    }


    // 4. Восстановление сохранённого фона

    if (
        notebookSettings &&
        backgroundButton &&
        backgroundMenu &&
        notebookPages
    ) {

        // По умолчанию используется линейка.
        let savedBackground = "notebook_lined";

        try {

            const storedBackground = localStorage.getItem(
                backgroundStorageKey
            );

            // Проверяем, существует ли сохранённый вариант.
            if (backgroundClasses.includes(storedBackground)) {
                savedBackground = storedBackground;
            }

        } catch {
            // Используется фон по умолчанию.
        }

        // Устанавливаем сохранённый фон.
        setBackground(savedBackground, false);


        // 5. Открытие и закрытие меню

        backgroundButton.addEventListener("click", () => {

            backgroundMenu.hidden = !backgroundMenu.hidden;

        });


        // 6. Выбор нового фона

        backgroundOptions.forEach(option => {

            option.addEventListener("click", () => {

                // Получаем название выбранного CSS-класса.
                const background = option.dataset.background;

                // Меняем фон.
                setBackground(background);

                // Закрываем меню.
                backgroundMenu.hidden = true;

            });

        });


        // Закрытие меню при нажатии за его пределами.
        document.addEventListener("click", event => {

            if (!notebookSettings.contains(event.target)) {
                backgroundMenu.hidden = true;
            }

        });


        // Закрытие меню клавишей Escape.
        document.addEventListener("keydown", event => {

            if (
                event.key === "Escape" &&
                !backgroundMenu.hidden
            ) {

                backgroundMenu.hidden = true;
                backgroundButton.focus();

            }

        });

    }


    // 7. Перелистывание блокнота

    function initNotebookPagination() {

        const notebook = document.querySelector(".notebook_pages");

        const prevButton = document.querySelector(".notebook_prev_button");
        const nextButton = document.querySelector(".notebook_next_button");
        const pageNumber = document.querySelector(".notebook_page_number");

        // Проверяем наличие всех элементов.
        if (!notebook || !prevButton || !nextButton || !pageNumber) {
            return;
        }

        // Получаем все штампы из HTML.
        const stamps = Array.from(
            notebook.querySelectorAll(".notebook_stamp")
        );

        // Количество штампов на одной странице.
        const stampsPerPage = 4;

        // Если штампов нет, оставляем сообщение из HTML.
        if (stamps.length === 0) {

            prevButton.disabled = true;
            nextButton.disabled = true;
            pageNumber.textContent = "1";

            return;
        }

        // После каждых четырёх штампов
        // создаётся возможность перейти на следующую страницу.
        const totalPages = Math.floor(
            stamps.length / stampsPerPage
        ) + 1;

        // Текущая страница.
        let currentPage = 0;


        // 8. Переход к заведению по нажатию на штамп

        stamps.forEach(stamp => {

            stamp.addEventListener("click", () => {

                // Получаем ID заведения из ID штампа.
                const match = /^stamp-(\d+)$/.exec(stamp.id);

                if (match) {

                    // Переходим на карту и открываем заведение.
                    window.location.href = `/?place=${match[1]}`;

                }

            });

        });


        // 9. Отображение текущей страницы

        function renderPage() {

            // Удаляем содержимое предыдущей страницы.
            notebook.replaceChildren();

            // Определяем начало и конец выборки.
            const start = currentPage * stampsPerPage;
            const end = start + stampsPerPage;

            // Получаем штампы текущей страницы.
            const pageStamps = stamps.slice(start, end);


            // Создаём ровно четыре ячейки.
            for (let i = 0; i < stampsPerPage; i++) {

                if (pageStamps[i]) {

                    // Если штамп существует, добавляем его.
                    notebook.appendChild(pageStamps[i]);

                } else {

                    // Если штампа нет, создаём пустую ячейку.
                    const emptyCell = document.createElement("div");

                    emptyCell.setAttribute("aria-hidden", "true");

                    notebook.appendChild(emptyCell);

                }

            }


            // Обновляем номер страницы.
            pageNumber.textContent = currentPage + 1;


            // На первой странице нет стрелки назад.
            prevButton.disabled = currentPage === 0;


            // На последней странице нет стрелки вперёд.
            nextButton.disabled = currentPage >= totalPages - 1;

        }


        // 10. Переход на предыдущую страницу

        prevButton.addEventListener("click", () => {

            if (currentPage > 0) {

                currentPage--;

                renderPage();

            }

        });

        // 11. Переход на следующую страницу

        nextButton.addEventListener("click", () => {

            if (currentPage < totalPages - 1) {

                currentPage++;

                renderPage();

            }

        });
        // Отображаем первую страницу при загрузке.
        renderPage();

    }
    // Запускаем перелистывание блокнота.
    initNotebookPagination();

});
