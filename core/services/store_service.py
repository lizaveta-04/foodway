"""
Сервис геолокации и расчёта корзины (doc/07-algorithms.md §3).

Внешние вызовы — только официальные API Яндекса (геокодер, Справочник).
При отсутствии ключей или недоступности API используется оффлайн-фолбэк:
магазины из локальной таблицы Store (doc/07 §3.7). Цены справочные,
в UI выводятся с префиксом «~».
"""

import math
from decimal import Decimal

import requests
from django.conf import settings

from core import constants
from core.models import Price, Store


class GeoError(Exception):
    """Ошибка геокодирования адреса."""


def geocode(address):
    """Преобразует адрес в координаты (lat, lng) через Яндекс Geocoder.

    Бросает GeoError при отсутствии ключа, пустом адресе или ошибке API.
    """
    if not settings.YANDEX_GEOCODER_API_KEY:
        raise GeoError("Ключ геокодера не настроен.")
    if not address or not address.strip():
        raise GeoError("Пустой адрес.")

    url = "https://geocode-maps.yandex.ru/1.x/"
    params = {
        "apikey": settings.YANDEX_GEOCODER_API_KEY,
        "geocode": address,
        "format": "json",
    }
    # Если ключ ограничен по HTTP Referer, геокодер требует его и на сервере
    headers = {"Referer": settings.YANDEX_REFERER}
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=10).json()
        members = resp["response"]["GeoObjectCollection"]["featureMember"]
        if not members:
            raise GeoError("Адрес не найден.")
        pos = members[0]["GeoObject"]["Point"]["pos"].split()
        # Яндекс отдаёт "lng lat"
        return float(pos[1]), float(pos[0])
    except (KeyError, IndexError, ValueError, requests.RequestException) as exc:
        raise GeoError(f"Не удалось распознать адрес: {exc}")


def _haversine_km(lat1, lng1, lat2, lng2):
    """Расстояние между двумя точками по сфере (км), формула гаверсинуса."""
    radius_earth = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius_earth * math.asin(math.sqrt(a))


def _store_row(store, distance_km=None):
    """Представление магазина из БД в виде словаря для карты."""
    return {
        "id": store.id,
        "name": store.name,
        "chain": store.chain,
        "address": store.address,
        "lat": float(store.lat),
        "lng": float(store.lng),
        "distance_km": distance_km,
    }


def nearby_stores(lat, lng, radius_m=None):
    """Возвращает ближайшие магазины относительно точки (doc/07 §3.2).

    Сначала пробует Яндекс Справочник; при отсутствии ключа, ошибке или
    пустом ответе — оффлайн-фолбэк: магазины из локальной таблицы ``Store``,
    отфильтрованные и отсортированные по расстоянию от точки. Если в радиусе
    никого нет — возвращаются ближайшие магазины (дальше радиуса), чтобы
    пользователь всё же увидел варианты.
    """
    radius_m = radius_m or constants.STORE_RADIUS_M
    if lat is not None and lng is not None and settings.YANDEX_DIRECTORY_API_KEY:
        try:
            found = _nearby_from_yandex(lat, lng, radius_m)
            if found:
                return found
        except (requests.RequestException, KeyError, ValueError, TypeError):
            pass
    return _offline_stores(lat, lng, radius_m)


def _match_chain(name):
    """Сопоставляет название организации с известной сетью из ``Store``."""
    low = (name or "").lower()
    for chain in Store.objects.values_list("chain", flat=True).distinct():
        if chain and chain.lower() in low:
            return chain
    return None


def _nearby_from_yandex(lat, lng, radius_m):
    """Поиск продуктовых магазинов вокруг точки через Яндекс Справочник.

    Возвращает список магазинов (словари). Найденные организации
    сопоставляются с таблицей ``Store`` по ``yandex_org_id`` или по сети
    (``chain``), чтобы подтянуть цены. Если организация не найдена в БД —
    магазин всё равно показывается, а корзина считается по средним ценам.
    """
    # Приблизительный радиус в градусах (1° ≈ 111 км) для параметра spn.
    delta = max(radius_m / 111000.0, 0.01)
    params = {
        "apikey": settings.YANDEX_DIRECTORY_API_KEY,
        "text": "продуктовый магазин",
        "type": "biz",
        "lang": "ru_RU",
        "ll": f"{lng},{lat}",
        "spn": f"{delta},{delta}",
        "rspn": "1",
        "results": 30,
    }
    resp = requests.get(
        "https://search-maps.yandex.ru/v1/",
        params=params,
        headers={"Referer": settings.YANDEX_REFERER},
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()

    rows = []
    for feature in data.get("features", []):
        meta = feature.get("properties", {}).get("CompanyMetaData", {})
        coords = feature.get("geometry", {}).get("coordinates") or []
        if len(coords) != 2:
            continue
        s_lng, s_lat = float(coords[0]), float(coords[1])
        distance = _haversine_km(lat, lng, s_lat, s_lng)
        if distance * 1000 > radius_m:
            continue

        yandex_id = str(meta.get("id", ""))
        db_store = None
        if yandex_id:
            db_store = Store.objects.filter(yandex_org_id=yandex_id).first()
        if db_store is None:
            chain = _match_chain(meta.get("name", ""))
            if chain:
                db_store = Store.objects.filter(chain=chain).first()

        rows.append(
            {
                "id": db_store.id if db_store else None,
                "name": meta.get("name") or (db_store.name if db_store else "Магазин"),
                "chain": db_store.chain if db_store else "",
                "address": meta.get("address") or (db_store.address if db_store else ""),
                "lat": s_lat,
                "lng": s_lng,
                "distance_km": round(distance, 2),
            }
        )

    rows.sort(key=lambda row: row["distance_km"])
    return rows[:10]


def _offline_stores(lat=None, lng=None, radius_m=None):
    """Магазины из локальной БД с расстоянием от точки (оффлайн-фолбэк)."""
    rows = []
    for store in Store.objects.all():
        distance = None
        if lat is not None and lng is not None:
            distance = round(
                _haversine_km(lat, lng, float(store.lat), float(store.lng)), 2
            )
        rows.append(_store_row(store, distance))

    if lat is not None and lng is not None:
        rows.sort(key=lambda row: row["distance_km"])
        if radius_m:
            within = [
                row for row in rows
                if row["distance_km"] is not None and row["distance_km"] * 1000 <= radius_m
            ]
            # В радиусе есть магазины — показываем их; иначе ближайшие.
            rows = within or rows[:5]
    return rows


def _basket_total(products, store_id):
    """Сумма корзины для магазина (store_id=None → средние цены)."""
    unit = Decimal(constants.PRICE_UNIT)
    total = Decimal("0")
    has_missing = False
    for entry in products:
        product = entry["product"]
        amount = Decimal(entry["amount"])
        price_row = None
        if store_id is not None:
            price_row = Price.objects.filter(product=product, store_id=store_id).first()
        if price_row:
            unit_price = price_row.price
        else:
            unit_price = product.default_price
            has_missing = True
        total += unit_price * (amount / unit)
    return total, has_missing


def basket_cost(products, stores=None):
    """Считает стоимость корзины по каждому магазину (doc/07 §3.4).

    products: список {"product": Product, "amount": г/мл}.
    stores: список магазинов из ``nearby_stores`` (словари с ``id`` и
    ``distance_km``); по умолчанию — все магазины из БД.
    Возвращает список с ``total`` (отсортированный по возрастанию),
    первый имеет ``cheapest=True``. Цена за 100 г/мл → amount/100.
    При отсутствии цены в магазине — fallback на ``default_price``,
    ``has_missing=True``.
    """
    if stores is None:
        stores = [_store_row(store) for store in Store.objects.all()]

    results = []
    for store in stores:
        total, has_missing = _basket_total(products, store.get("id"))
        row = dict(store)
        row["total"] = round(float(total), 2)
        row["has_missing"] = has_missing
        results.append(row)

    results.sort(key=lambda row: row["total"])
    if results:
        results[0]["cheapest"] = True
    return results
