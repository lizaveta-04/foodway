// likes.js — лайк блюда через fetch без перезагрузки (doc/06-frontend.md §10)
(function () {
    "use strict";

    // Чтение токена CSRF из cookie
    function getCsrf() {
        var match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
        return match ? match[1] : "";
    }

    document.querySelectorAll(".like-btn").forEach(function (btn) {
        btn.addEventListener("click", function () {
            var url = btn.dataset.url;
            fetch(url, {
                method: "POST",
                headers: {
                    "X-CSRFToken": getCsrf(),
                    "X-Requested-With": "XMLHttpRequest",
                },
                credentials: "same-origin",
            })
                .then(function (resp) {
                    if (!resp.ok) {
                        throw new Error("Ошибка запроса");
                    }
                    return resp.json();
                })
                .then(function (data) {
                    btn.classList.toggle("like-btn--active", data.liked);
                    btn.dataset.liked = data.liked ? "1" : "0";
                    btn.setAttribute("aria-pressed", data.liked ? "true" : "false");
                    var counter = btn.querySelector(".like-btn__count");
                    if (counter) {
                        counter.textContent = data.count;
                    }
                })
                .catch(function () {
                    window.alert("Не удалось изменить лайк. Попробуйте ещё раз.");
                });
        });
    });
})();
