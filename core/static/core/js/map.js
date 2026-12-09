/**
 * Карта и корзина FoodWay (doc/06-frontend.md §8.10–8.11).
 * Работает в двух режимах: страница карты (map.html) и страница маршрута
 * (route.html). Без ключа Яндекс.Карт карта не рисуется — данные корзины
 * приходят с сервера и показываются в панели.
 */
(function () {
    "use strict";

    var mapInstance = null;

    /** CSRF-токен для fetch-запросов. */
    function csrfToken() {
        return window.MAP_CSRF || "";
    }

    /** Показывает уведомление над списком магазинов. */
    function showNotice(text) {
        var el = document.getElementById("map-notice");
        if (!el) return;
        el.textContent = text;
        el.hidden = false;
    }

    function hideNotice() {
        var el = document.getElementById("map-notice");
        if (el) el.hidden = true;
    }

    /** Собирает отмеченные продукты корзины. */
    function collectProducts() {
        var boxes = document.querySelectorAll(".basket-check:checked");
        return Array.prototype.map.call(boxes, function (box) {
            return {
                product_id: parseInt(box.dataset.id, 10),
                amount: parseFloat(box.dataset.amount)
            };
        });
    }

    /** Форматирует сумму с префиксом «~» (цены справочные). */
    function formatTotal(value) {
        return "~" + Number(value).toLocaleString("ru-RU", {
            minimumFractionDigits: 0,
            maximumFractionDigits: 0
        }) + " ₽";
    }

    /** Форматирует расстояние до магазина (км/м). */
    function formatDistance(km) {
        if (km == null) return "";
        if (km < 1) {
            return Math.round(km * 1000) + " м";
        }
        return Number(km).toLocaleString("ru-RU", {
            minimumFractionDigits: 1,
            maximumFractionDigits: 1
        }) + " км";
    }

    /** Ссылка на страницу маршрута для магазина. */
    function routeHref(storeId) {
        var pattern = document.getElementById("map-config");
        if (!pattern) return "#";
        var config = JSON.parse(pattern.textContent);
        return config.routePattern.replace("/0/", "/" + storeId + "/");
    }

    /** Отрисовка списка магазинов в левой панели. */
    function renderStores(stores) {
        var panel = document.getElementById("stores-panel");
        var list = document.getElementById("store-list");
        if (!panel || !list) return;

        list.innerHTML = "";
        stores.forEach(function (store) {
            var item = document.createElement("li");
            item.className = "store-card" + (store.cheapest ? " store-card--cheapest" : "");

            var head = document.createElement("div");
            head.className = "store-card__head";

            var name = document.createElement("span");
            name.className = "store-card__name";
            name.textContent = store.name;
            head.appendChild(name);

            if (store.cheapest) {
                var badge = document.createElement("span");
                badge.className = "badge badge--success";
                badge.textContent = "выгодно";
                head.appendChild(badge);
            }

            if (store.distance_km != null) {
                var dist = document.createElement("span");
                dist.className = "store-card__distance";
                dist.textContent = formatDistance(store.distance_km);
                head.appendChild(dist);
            }
            item.appendChild(head);

            var address = document.createElement("div");
            address.className = "store-card__address";
            address.textContent = store.address;
            item.appendChild(address);

            var foot = document.createElement("div");
            foot.className = "store-card__foot";

            var total = document.createElement("span");
            total.className = "store-card__total";
            total.textContent = formatTotal(store.total);
            foot.appendChild(total);

            var link = document.createElement("a");
            link.className = "store-card__route";
            link.href = routeHref(store.id);
            link.textContent = "Маршрут →";
            foot.appendChild(link);

            item.appendChild(foot);

            if (store.has_missing) {
                var note = document.createElement("div");
                note.className = "store-card__note";
                note.textContent = "часть цен справочная";
                item.appendChild(note);
            }
            list.appendChild(item);
        });
        panel.hidden = false;
    }

    /** Последние данные для отрисовки (перерисовываем после готовности API). */
    var lastData = null;

    /** Отрисовка маркеров магазинов на Яндекс.Карте. */
    function drawMarkers(data) {
        if (!document.getElementById("ymap")) return;
        lastData = data;
        if (!window.ymaps) return;
        window.ymaps.ready(function () {
            if (!lastData) return;
            data = lastData;
            if (!mapInstance) {
                mapInstance = new window.ymaps.Map("ymap", {
                    center: data.center,
                    zoom: 13,
                    controls: ["zoomControl", "geolocationControl"]
                });
            }
            mapInstance.geoObjects.removeAll();

            // Метка адреса пользователя
            mapInstance.geoObjects.add(new window.ymaps.Placemark(
                data.center,
                {balloonContentHeader: "Ваш адрес"},
                {preset: "islands#blueHomeIcon"}
            ));

            data.stores.forEach(function (store) {
                var placemark = new window.ymaps.Placemark(
                    [store.lat, store.lng],
                    {
                        balloonContentHeader: store.name,
                        balloonContentBody:
                            store.address + "<br>Корзина: " + formatTotal(store.total)
                            + (store.distance_km != null
                                ? "<br>До вас: " + formatDistance(store.distance_km)
                                : "")
                    },
                    {
                        preset: store.cheapest
                            ? "islands#greenIcon"
                            : "islands#grayIcon"
                    }
                );
                mapInstance.geoObjects.add(placemark);
            });

            // Показываем адрес и магазины в радиусе; если рядом никого нет —
            // центрируемся на адресе, чтобы карта отражала введённую точку.
            var radiusKm = (data.radius_m || 3000) / 1000;
            var coords = [data.center];
            data.stores.forEach(function (store) {
                if (store.distance_km != null && store.distance_km <= radiusKm) {
                    coords.push([store.lat, store.lng]);
                }
            });
            if (coords.length > 1) {
                var lats = coords.map(function (c) { return c[0]; });
                var lngs = coords.map(function (c) { return c[1]; });
                mapInstance.setBounds(
                    [
                        [Math.min.apply(null, lats), Math.min.apply(null, lngs)],
                        [Math.max.apply(null, lats), Math.max.apply(null, lngs)]
                    ],
                    {checkZoomRange: true, zoomMargin: 60}
                );
            } else {
                mapInstance.setCenter(data.center, 13, {duration: 200});
            }
        });
    }

    /** Запрос расчёта корзины на сервер. */
    function search() {
        var configEl = document.getElementById("map-config");
        if (!configEl) return;
        var config = JSON.parse(configEl.textContent);
        var addressEl = document.getElementById("id_address");

        var body = new URLSearchParams();
        body.set("address", addressEl ? addressEl.value.trim() : "");
        body.set("products", JSON.stringify(collectProducts()));

        fetch(config.searchUrl, {
            method: "POST",
            headers: {"X-CSRFToken": csrfToken()},
            body: body
        })
            .then(function (resp) {
                return resp.json().then(function (data) {
                    return {ok: resp.ok, data: data};
                });
            })
            .then(function (result) {
                if (!result.ok) {
                    showNotice(result.data.error || "Не удалось рассчитать корзину.");
                    return;
                }
                if (result.data.notice) {
                    showNotice(result.data.notice);
                } else {
                    hideNotice();
                }
                renderStores(result.data.stores);
                drawMarkers(result.data);
            })
            .catch(function () {
                showNotice("Не удалось получить данные карты, попробуйте позже.");
            });
    }

    /** Расстояние по сфере между двумя точками [lat, lng] в км. */
    function haversineKm(a, b) {
        var R = 6371;
        var rad = Math.PI / 180;
        var dLat = (b[0] - a[0]) * rad;
        var dLng = (b[1] - a[1]) * rad;
        var s = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(a[0] * rad) * Math.cos(b[0] * rad) *
            Math.sin(dLng / 2) * Math.sin(dLng / 2);
        return 2 * R * Math.asin(Math.sqrt(s));
    }

    /** Заполняет плашку маршрута (расстояние, время, примечание). */
    function setRouteMeta(distanceText, timeText, noteText) {
        var d = document.getElementById("route-distance");
        var t = document.getElementById("route-time");
        var n = document.getElementById("route-note");
        if (d && distanceText) {
            d.textContent = distanceText;
            d.hidden = false;
        }
        if (t && timeText) {
            t.textContent = timeText;
            t.hidden = false;
        }
        if (n && noteText) {
            n.textContent = noteText;
            n.hidden = false;
        }
    }

    /** Режим страницы маршрута: прокладка маршрута до магазина. */
    function initRoute() {
        var route = window.ROUTE_DATA;
        if (!route || !window.ymaps) return;
        window.ymaps.ready(function () {
            var home = [route.userLat, route.userLng];
            var shop = [route.storeLat, route.storeLng];
            var map = new window.ymaps.Map("ymap-route", {
                center: home,
                zoom: 12,
                controls: ["zoomControl"]
            });

            var homePlacemark = new window.ymaps.Placemark(
                home,
                {balloonContentHeader: "Ваш адрес"},
                {preset: "islands#blueHomeIcon"}
            );
            var shopPlacemark = new window.ymaps.Placemark(
                shop,
                {balloonContentHeader: route.storeName, balloonContentBody: route.storeAddress},
                {preset: "islands#greenShopIcon"}
            );
            map.geoObjects.add(homePlacemark);
            map.geoObjects.add(shopPlacemark);

            function fitBounds(coords) {
                var lats = coords.map(function (c) { return c[0]; });
                var lngs = coords.map(function (c) { return c[1]; });
                map.setBounds(
                    [
                        [Math.min.apply(null, lats), Math.min.apply(null, lngs)],
                        [Math.max.apply(null, lats), Math.max.apply(null, lngs)]
                    ],
                    {checkZoomRange: true, zoomMargin: 60}
                );
            }
            fitBounds([home, shop]);

            var routeShown = false;

            // Фолбэк: сервис маршрутизации может быть недоступен на тарифе
            // ключа — рисуем прямое соединение и расстояние по прямой.
            function showFallback() {
                if (routeShown) return;
                routeShown = true;
                map.geoObjects.add(new window.ymaps.Polyline(
                    [home, shop],
                    {},
                    {strokeColor: "#2E7D32", strokeWidth: 4, strokeStyle: "dash"}
                ));
                var km = haversineKm(home, shop);
                var mins = Math.max(1, Math.round(km / 5 * 60));
                setRouteMeta(
                    "Расстояние: " + formatDistance(km) + " по прямой",
                    "Пешком: ~" + mins + " мин",
                    "Сервис маршрутизации Яндекса недоступен — показано прямое расстояние."
                );
            }

            try {
                var multiRoute = new window.ymaps.multiRouter.MultiRoute(
                    {
                        referencePoints: [home, shop],
                        params: {routingMode: "pedestrian"}
                    },
                    {boundsAutoApply: false, wayPointVisible: false}
                );
                map.geoObjects.add(multiRoute);

                multiRoute.model.events.add("update", function () {
                    if (routeShown) return;
                    var active = multiRoute.getActiveRoute();
                    if (!active) return;
                    var distance = active.properties.get("distance");
                    if (!distance) return;
                    var duration = active.properties.get("duration");
                    routeShown = true;
                    setRouteMeta(
                        "Расстояние: " + distance.text,
                        duration ? "В пути: " + duration.text : ""
                    );
                });
                multiRoute.events.add("error", showFallback);
                multiRoute.model.events.add("error", showFallback);
                // Если маршрут так и не построился — показываем фолбэк.
                window.setTimeout(showFallback, 8000);
            } catch (e) {
                showFallback();
            }
        });
    }

    document.addEventListener("DOMContentLoaded", function () {
        var form = document.getElementById("address-form");
        if (!form) {
            initRoute();
            return;
        }
        form.addEventListener("submit", function (event) {
            event.preventDefault();
            search();
        });
        document.querySelectorAll(".basket-check").forEach(function (box) {
            box.addEventListener("change", search);
        });
        search();
    });
})();
