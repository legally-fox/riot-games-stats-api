# Riot Games Stats API
Backend-сервис для получения и хранения игровой статистики League of Legends. Позволяет находить игроков по Riot ID (Game Name и Tag Line), получать информацию об аккаунте и последних матчах через Riot Games API, сохранять игровые данные в PostgreSQL, а также рассчитывать агрегированную статистику: количество побед и поражений, Win Rate, KDA и средние игровые показатели.

Приложение использует локальное хранилище для сохранения информации об игроках и матчах. Полные JSON-ответы матчей сохраняются в базе данных, что позволяет повторно использовать ранее полученные данные без необходимости каждый раз запрашивать полную информацию у Riot Games API.

## Содержание
- [Стек технологий](#стек-технологий)
- [Структура проекта](#структура-проекта)
- [Быстрый старт через Docker Compose](#быстрый-старт-через-docker-compose)
- [Эндпоинты API](#эндпоинты-api)
- [Переменные окружения и секреты](#переменные-окружения-и-секреты)
- [Тесты и линтер](#тесты-и-линтер)
- [CI/CD](#cicd)
- [Мониторинг](#мониторинг)

## Стек технологий
- **Язык и фреймворк:** Python 3.13, FastAPI
- **База данных и ORM:** PostgreSQL 16, SQLAlchemy 2.0
- **Валидация и конфигурация:** Pydantic v2, pydantic-settings
- **HTTP-клиент:** requests
- **Внешний API:** Riot Games API
- **ASGI-сервер:** Uvicorn
- **Контейнеризация:** Docker, Docker Compose
- **CI/CD:** GitLab CI/CD, GitLab Container Registry
- **Мониторинг:** Prometheus, Grafana, prometheus-fastapi-instrumentator
- **Тесты и качество кода:** pytest, flake8

## Структура проекта
```
riot-game-stats-api/
├── app/
│   ├── main.py             # Точка входа FastAPI, регистрация маршрутов, healthcheck и метрики /metrics
│   ├── config.py           # Настройки приложения и загрузка переменных окружения
│   ├── database.py         # Подключение к PostgreSQL и управление сессиями SQLAlchemy
│   ├── models.py           # ORM-модели Player, Match и PlayerMatchStat
│   ├── schemas.py          # Pydantic-схемы запросов и ответов API
│   ├── router.py           # REST API endpoints
│   ├── services.py         # Бизнес-логика поиска, синхронизации и расчёта статистики
│   └── riot_client.py      # Клиент для взаимодействия с Riot Games API
│
├── tests/
│   └── test_app.py         # Автотесты (pytest)
│
├── monitoring/
│   ├── prometheus.yml              # Конфигурация Prometheus (откуда собирать метрики)
│   ├── grafana-datasource.yml      # Автоподключение Prometheus к Grafana
│   ├── grafana-dashboards.yml      # Провайдер дашбордов Grafana
│   └── grafana-dashboards/
│       └── riot-api.json           # Готовый дашборд «Riot Stats API»
│
├── .gitlab-ci.yml          # Описание CI/CD-пайплайна
├── .flake8                 # Настройки линтера
├── .env.example            # Шаблон переменных окружения
├── .gitignore              # Исключения Git
│
├── Dockerfile              # Сборка Docker-образа приложения
├── docker-compose.yml      # Совместный запуск API, PostgreSQL, Prometheus и Grafana
├── requirements.txt        # Зависимости приложения
└── requirements-dev.txt    # Зависимости для тестов и линтера
```

**Основные возможности:**
1. Поиск игрока по Riot ID (Game Name + Tag Line).
2. Получение информации об игровом аккаунте через Riot API.
3. Получение списка последних матчей игрока.
4. Получение подробной информации о конкретном матче.
5. Расчет статистики игрока: победы, поражения, KDA, процент побед, среднее кол-во убийств и смертей.
6. Сохранение информации об игроках и матчах в PostgreSQL.
7. Получение ранее сохраненной статистики без повторного обращения к Riot API.
8. Экспорт метрик работы сервиса для Prometheus и их визуализация в Grafana.

## Быстрый старт через Docker Compose
1. Клонируйте репозиторий и перейдите в директорию проекта:
```
git clone <REPOSITORY_URL>
cd riot-game-stats-api
```

2. Создайте файл ```.env``` на основе шаблона ```.env.example``` и заполните учетные данные базы данных, пароль Grafana и API-ключ:
```
cp .env.example .env
```
Для работы приложения необходимо получить API-ключ Riot Games Developer Portal.

3. Соберите образ и запустите контейнеры в фоновом режиме:
```
docker compose up --build -d
```

Порядок запуска контролируется healthcheck-ами: контейнер api дожидается готовности PostgreSQL (```service_healthy```), Prometheus стартует после того, как api стал «здоровым».

4. После запуска доступны:

| Сервис | Адрес | Примечание |
| - | - | - |
| Swagger UI | http://localhost:8000/docs | интерактивная документация OpenAPI |
| ReDoc | http://localhost:8000/redoc | |
| Prometheus | http://localhost:9090 | раздел Status → Targets |
| Grafana | http://localhost:3000 | логин `admin`, пароль из `GRAFANA_PASSWORD` |

5. Остановка контейнеров:
```
docker compose down # Остановить контейнеры, сохранив данные в volume
docker compose down -v # Остановить контейнеры и удалить volume с базой данных
```

## Эндпоинты API

| **Метод** | **Путь** | **Описание** |
| - | - | - |
| GET | /health | Проверка работоспособности приложения и подключения к PostgreSQL |
| GET | /metrics | Метрики в формате Prometheus (не входит в Swagger) |
| POST | /api/v1/players/sync | Поиск игрока и синхронизация последних матчей |
| GET | /api/v1/players/{game_name}/{tag_line} | Получение сохраненного профиля и статистики игрока |
| GET | /api/v1/players | Получение списка сохраненных игроков |
| GET | /api/v1/matches/{match_id} | Получение подробной информации о матче |

## Переменные окружения и секреты
Пароли, токены и ключи API **не хранятся в репозитории**:
- файл `.env` добавлен в `.gitignore`;
- в репозитории лежит только шаблон `.env.example` с заглушками;
- при деплое через CI/CD содержимое `.env` берётся из защищённой переменной GitLab CI/CD `ENV_FILE` (тип File).

| Переменная | Назначение |
| - | - |
| `RIOT_API_KEY` | ключ Riot Games API |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | учётные данные и имя базы данных |
| `POSTGRES_HOST`, `POSTGRES_PORT` | адрес базы (в compose хост `db`) |
| `DATABASE_URL` | строка подключения SQLAlchemy (пароль должен совпадать с `POSTGRES_PASSWORD`) |
| `GRAFANA_PASSWORD` | пароль администратора Grafana |

## Тесты и линтер
Запуск локально (переменные нужны только для того, чтобы приложение могло импортироваться, реальные секреты в тестах не используются):
```
pip install -r requirements-dev.txt
export RIOT_API_KEY=test DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/test_db
pytest -v
flake8 app tests
```
Тесты проверяют доступность OpenAPI-схемы, эндпоинт `/metrics` и расчёт статистики (винрейт и KDA).

## CI/CD
Для сборки и деплоя используется **GitLab CI/CD**. Пайплайн описан в файле `.gitlab-ci.yml` и состоит из пяти стадий:

```mermaid
flowchart LR
    A[lint<br/>flake8] --> B[test<br/>pytest] --> C[build<br/>docker build + push] --> D[deploy<br/>docker compose up -d] --> E[smoke<br/>GET /health]
```

| Стадия | Что делает | Где выполняется |
| - | - | - |
| `lint` | проверка кода линтером flake8 | машина №1 (тег `build`) |
| `test` | автотесты pytest | машина №1 (тег `build`) |
| `build` | сборка Docker-образа и отправка в GitLab Container Registry | машина №1 (тег `build`) |
| `deploy` | загрузка образа из реестра и запуск `docker compose up -d` | машина №2 (тег `deploy`) |
| `smoke` | проверка запущенного сервиса запросом к `/health` | машина №2 (тег `deploy`) |

Основные решения:
- **Две машины.** Сборка и деплой выполняются на разных машинах с помощью двух GitLab Runner: на машине №1 (ноутбук, WSL) работает раннер с тегом `build` (executor `docker`), на машине №2 (виртуальная машина Ubuntu в VMware) — раннер с тегом `deploy` (executor `shell`). Образ приложения передаётся между ними через GitLab Container Registry.
- **Остановка при ошибках.** Стадии выполняются последовательно: если не прошёл линтер или тесты, пайплайн останавливается, образ не собирается и деплой не выполняется.
- **Сборка и деплой только из основной ветки.** Для остальных веток выполняются только `lint` и `test`.
- **Секреты** передаются через GitLab CI/CD Variables (переменная `ENV_FILE`), в репозитории их нет.
- **Healthcheck и smoke-проверка.** В `docker-compose.yml` у контейнеров `db` и `api` настроены healthcheck, зависимости описаны через `depends_on` с условием `service_healthy`. После деплоя стадия `smoke` до 12 раз с паузой 5 секунд обращается к `/health`; если сервис не ответил, пайплайн завершается с ошибкой.

### Настройка CI/CD с нуля
1. Создайте проект в GitLab и отправьте в него код: `git remote add gitlab <URL>`, `git push gitlab main`. В Settings → CI/CD → Runners отключите общие (instance) раннеры.
2. На каждой машине установите Docker и GitLab Runner (на машине деплоя дополнительно плагин `docker compose` и `curl`), добавьте пользователя `gitlab-runner` в группу `docker`.
3. В GitLab (Settings → CI/CD → Runners → New project runner) создайте два раннера с тегами `build` и `deploy` и зарегистрируйте их, подставив полученный токен:
```
# машина №1 (сборка), тег build
sudo gitlab-runner register --non-interactive --url https://gitlab.com --token <TOKEN> \
  --executor docker --docker-image docker:27 \
  --docker-volumes /var/run/docker.sock:/var/run/docker.sock

# машина №2 (деплой), тег deploy
sudo gitlab-runner register --non-interactive --url https://gitlab.com --token <TOKEN> --executor shell
```
4. В Settings → CI/CD → Variables создайте переменную `ENV_FILE` с типом **File** и содержимым боевого `.env`. Флажок Protect variable снимите, иначе переменная не попадёт в пайплайн незащищённой ветки.
5. Отправьте коммит в `main`: пайплайн запустится автоматически, после стадии `deploy` сервисы будут доступны на портах 8000 (API), 9090 (Prometheus) и 3000 (Grafana) машины деплоя.

## Мониторинг
Развёрнута система мониторинга из двух компонентов, которые запускаются вместе с приложением через Docker Compose:
- **Prometheus** каждые 15 секунд собирает метрики с эндпоинта `/metrics` сервиса api (метрики формирует библиотека prometheus-fastapi-instrumentator). Состояние источников видно на странице Status → Targets.
- **Grafana** автоматически подключается к Prometheus и загружает дашборд **«Riot Stats API»** (настройки лежат в `monitoring/`).

Панели дашборда:
1. Запросы в секунду по эндпоинтам (`http_requests_total`).
2. Время ответа, 95-й процентиль (`http_request_duration_highr_seconds`).
3. Ответы по группам кодов 2xx / 4xx / 5xx.
4. Доступность API (метрика `up`).

Чтобы на графиках появились данные, выполните несколько запросов через Swagger UI и подождите 15–30 секунд.
