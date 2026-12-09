// add_dish.js — динамическое добавление строк ингредиентов (doc/06 §10)
(function () {
    "use strict";

    var container = document.getElementById("ingredients");
    var addBtn = document.getElementById("add-ingredient");
    if (!container || !addBtn) {
        return;
    }

    var totalForms = container.querySelector("input[name$='-TOTAL_FORMS']");
    if (!totalForms) {
        return;
    }
    // Префикс набора, например "ingredients"
    var prefix = totalForms.name.replace("-TOTAL_FORMS", "");

    addBtn.addEventListener("click", function () {
        var rows = container.querySelectorAll(".formset-row");
        if (!rows.length) {
            return;
        }
        var lastIndex = rows.length - 1;
        var count = parseInt(totalForms.value, 10);

        // Клонируем последнюю строку и переиндексируем её поля
        var row = rows[lastIndex].cloneNode(true);
        var re = new RegExp(prefix + "-" + lastIndex + "-", "g");
        row.innerHTML = row.innerHTML.replace(re, prefix + "-" + count + "-");

        // Очищаем значения склонированных полей
        row.querySelectorAll("select").forEach(function (el) { el.selectedIndex = 0; });
        row.querySelectorAll("input[type='number']").forEach(function (el) { el.value = ""; });
        row.querySelectorAll("input[type='text']").forEach(function (el) { el.value = ""; });
        row.querySelectorAll("input[type='checkbox']").forEach(function (el) { el.checked = false; });
        row.querySelectorAll("input[type='hidden']").forEach(function (el) {
            if (el.name.indexOf("-id") === -1) {
                el.value = "";
            } else {
                el.value = "";
            }
        });

        container.appendChild(row);
        totalForms.value = count + 1;
    });
})();
