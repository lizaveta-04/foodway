// calculator.js — переключение шагов wizard и клиентская валидация (doc/06 §10)
(function () {
    "use strict";

    var form = document.getElementById("calc-form");
    if (!form) {
        return;
    }

    var panels = form.querySelectorAll(".calc-step-panel");
    var steps = form.querySelectorAll(".calc-step");
    var nextBtn = form.querySelector("[data-next]");
    var backBtn = form.querySelector("[data-back]");
    var hint = document.getElementById("calc-hint");

    // Если сервер вернул ошибки — показываем оба шага, чтобы их было видно
    var hasErrors = form.querySelector(".field__error, .alert--error");

    /** Показывает/скрывает подсказку об обязательных полях. */
    function setHint(text) {
        if (!hint) return;
        if (text) {
            hint.textContent = text;
            hint.hidden = false;
        } else {
            hint.textContent = "";
            hint.hidden = true;
        }
    }

    /**
     * Проверяет заполнение обязательных полей панели.
     * Возвращает список подписей незаполненных полей.
     */
    function missingFields(panel) {
        var missing = [];
        var checkedNames = {};

        // Радио-группы (пол, активность, цель): нужен хотя бы один выбор
        panel.querySelectorAll("input[type=radio][required]").forEach(function (r) {
            if (r.checked) {
                checkedNames[r.name] = true;
            }
        });
        panel.querySelectorAll("input[type=radio][required]").forEach(function (r) {
            if (!checkedNames[r.name] && missing.indexOf(r.dataset.label) === -1) {
                missing.push(r.dataset.label);
            }
        });

        // Числовые поля (возраст, рост, вес)
        panel.querySelectorAll("input[type=number][required]").forEach(function (inp) {
            if (!inp.value) {
                missing.push(inp.dataset.label || "обязательное поле");
                inp.classList.add("input-error");
            } else {
                inp.classList.remove("input-error");
            }
        });

        return missing;
    }

    /** Показывает подсказку по списку пропущенных полей. */
    function reportMissing(missing) {
        if (!missing.length) {
            setHint("");
            return true;
        }
        setHint("Заполните все поля: " + missing.join(", ") + ".");
        return false;
    }

    function showStep(step) {
        panels.forEach(function (p) {
            p.hidden = p.dataset.panel !== String(step);
        });
        steps.forEach(function (s) {
            s.classList.toggle("calc-step--active", s.dataset.step === String(step));
        });
    }

    if (hasErrors) {
        panels.forEach(function (p) { p.hidden = false; });
        steps.forEach(function (s) { s.classList.add("calc-step--active"); });
        return;
    }

    if (nextBtn) {
        nextBtn.addEventListener("click", function () {
            var panel1 = form.querySelector("[data-panel='1']");
            if (!reportMissing(missingFields(panel1))) {
                return;
            }
            showStep(2);
        });
    }

    if (backBtn) {
        backBtn.addEventListener("click", function () {
            setHint("");
            showStep(1);
        });
    }

    // Перед отправкой проверяем шаг 2 (активность, цель) и шаг 1
    form.addEventListener("submit", function (event) {
        var panel1 = form.querySelector("[data-panel='1']");
        var panel2 = form.querySelector("[data-panel='2']");
        var missing = missingFields(panel1).concat(missingFields(panel2));
        if (!reportMissing(missing)) {
            event.preventDefault();
            // Показываем оба шага, чтобы пользователь увидел незаполненное
            panels.forEach(function (p) { p.hidden = false; });
        }
    });
})();
