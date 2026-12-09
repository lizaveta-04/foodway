# Makefile — быстрые команды для проекта FoodWay.
# Все команды выполняются через docker compose (см. doc/08-deployment.md).
#
# Использование: `make` или `make help` — список команд.
# Если `make` не установлен (Windows), команды можно выполнять вручную —
# они полностью совпадают с тем, что написано в каждой цели ниже.

COMPOSE ?= docker compose
MANAGE  = $(COMPOSE) exec web python manage.py
FIXTURES = data/products.json data/stores.json data/dishes.json data/users.json data/prices.json

.DEFAULT_GOAL := help
.PHONY: help up down restart build rebuild ps logs shell dbshell \
	migrate makemigrations loaddata superuser check test flush \
	reset-db

## ---- Общее ----

help: ## Показать список доступных команд
	@echo "FoodWay — доступные команды:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| sort \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

## ---- Запуск и остановка ----

up: ## Запустить контейнеры в фоне (миграции и фикстуры применятся сами)
	$(COMPOSE) up -d

build: ## Собрать образ и запустить контейнеры в фоне
	$(COMPOSE) up -d --build

rebuild: ## Пересобрать образ с нуля (без кэша)
	$(COMPOSE) build --no-cache
	$(COMPOSE) up -d

down: ## Остановить контейнеры (данные БД сохраняются)
	$(COMPOSE) down

restart: ## Перезапустить сервис web (перечитывает .env)
	$(COMPOSE) up -d --force-recreate web

ps: ## Показать статус контейнеров
	$(COMPOSE) ps

logs: ## Показать логи сервиса web (следить: Ctrl+C)
	$(COMPOSE) logs -f web

## ---- Django / база ----

shell: ## Открыть Django shell
	$(MANAGE) shell

dbshell: ## Открыть psql-консоль базы данных
	$(COMPOSE) exec db psql -U $${POSTGRES_USER} -d $${POSTGRES_DB}

migrate: ## Применить миграции
	$(MANAGE) migrate

makemigrations: ## Создать миграции по изменениям моделей
	$(MANAGE) makemigrations core

loaddata: ## Загрузить все фикстуры в правильном порядке
	$(MANAGE) loaddata $(FIXTURES)

superuser: ## Создать суперпользователя админки
	$(MANAGE) createsuperuser

check: ## Проверить проект (django system check)
	$(MANAGE) check

test: ## Запустить тесты
	$(MANAGE) test

flush: ## Очистить данные БД (сохраняет схему); затем loaddata
	$(MANAGE) flush --no-input

## ---- Опасные команды ----

reset-db: ## Удалить контейнеры и данные БД (осторожно!)
	$(COMPOSE) down -v
