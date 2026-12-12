# Часть Б: CI/CD и мониторинг — инструкция по запуску

## 0. Что изменилось в проекте
| Файл | Что сделано |
|---|---|
| `.gitlab-ci.yml` | пайплайн lint → test → build → deploy → smoke |
| `docker-compose.yml` | healthcheck у api, Prometheus, Grafana; порт БД не публикуется |
| `monitoring/` | настройки Prometheus и Grafana, готовый дашборд |
| `app/main.py` | добавлен эндпоинт `/metrics` |
| `tests/`, `requirements-dev.txt`, `.flake8` | автотесты и линтер |
| `.env.example` | ключ заменён на заглушку, добавлен `GRAFANA_PASSWORD` |
| `.gitignore` | добавлены `.mypy_cache/`, `.pytest_cache/` |

Скопируйте файлы поверх проекта, затем проверьте локально:
```bash
cp .env.example .env        # впишите свои значения
docker compose up --build -d
```
Проверьте: http://localhost:8000/docs, http://localhost:9090/targets (api должен быть UP),
http://localhost:3000 (логин `admin`, пароль из `GRAFANA_PASSWORD`, дашборд «Riot Stats API»).

## 1. Репозиторий в GitLab
1. Создайте пустой проект на gitlab.com.
2. `git remote add gitlab <URL_проекта>` и `git push gitlab main`.
3. Settings → CI/CD → Runners: **выключите** «Enable shared runners», чтобы задачи шли только на ваши машины.

## 2. Машина №1 (сборка): раннер с тегом `build`
На Ubuntu:
```bash
sudo apt update && sudo apt install -y docker.io
curl -L "https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh" | sudo bash
sudo apt install -y gitlab-runner
```
В GitLab: Settings → CI/CD → Runners → **New project runner**, тег `build`, скопируйте токен (`glrt-...`).
```bash
sudo gitlab-runner register --non-interactive \
  --url https://gitlab.com --token <ТОКЕН> \
  --executor docker --docker-image docker:27 \
  --docker-volumes /var/run/docker.sock:/var/run/docker.sock
```
Docker-executor запускает lint и test в контейнерах `python:3.13-slim`.
Проброс `docker.sock` позволяет задаче build собирать образы демоном этой машины.

## 3. Машина №2 (деплой): раннер с тегом `deploy`
```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 curl
curl -L "https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh" | sudo bash
sudo apt install -y gitlab-runner
sudo usermod -aG docker gitlab-runner
```
Новый раннер в GitLab: тег `deploy`, токен `glrt-...`.
```bash
sudo gitlab-runner register --non-interactive \
  --url https://gitlab.com --token <ТОКЕН> --executor shell
```
Порты 8000 (API), 9090 (Prometheus), 3000 (Grafana) должны быть доступны вам с вашего компьютера.

## 4. Секреты (Б4)
Settings → CI/CD → Variables → Add variable:
- Key: `ENV_FILE`, Type: **File**, Value: полное содержимое боевого `.env`
  (`RIOT_API_KEY`, `POSTGRES_*`, `DATABASE_URL`, `GRAFANA_PASSWORD`).
- Флаги: Masked / Protected по возможности (для File-переменной Masked может быть недоступен — это нормально).

## 5. Запуск и проверка
1. `git push gitlab main` → CI/CD → Pipelines: должны позеленеть все 5 стадий.
2. На машине №2: `docker compose ps` — все сервисы `healthy`/`running`.
3. Откройте `http://<IP_машины_2>:8000/docs` и `:3000`.

## 6. Как показать остановку пайплайна
Сломайте тест (например, в `tests/test_app.py` поменяйте `== 50.0` на `== 51.0`), сделайте push:
стадия `test` покраснеет, `build`, `deploy` и `smoke` не запустятся. Затем верните как было.

## 7. Соответствие требованиям
| Пункт | Где выполнено |
|---|---|
| Б1 | GitLab CI, файл `.gitlab-ci.yml` |
| Б2 | сборка на машине с тегом `build`, деплой на машине с тегом `deploy` |
| Б3 | стадии lint (flake8) → test (pytest) → build → deploy; падение останавливает пайплайн |
| Б4 | секреты в GitLab CI/CD Variables (`ENV_FILE`), в репозитории только `.env.example` |
| Б5 | `healthcheck` у db и api, `depends_on: condition: service_healthy`, стадия `smoke` (запрос к `/health`) |
| Б6 | Prometheus (`/metrics` приложения) + Grafana с дашбордом из `monitoring/` |

## 8. Частые проблемы
- **Задача висит в Pending:** у раннера не совпал тег, либо раннер не запущен (`sudo gitlab-runner status`).
- **`permission denied` на docker.sock в deploy:** пользователь `gitlab-runner` не в группе docker; после `usermod` выполните `sudo systemctl restart gitlab-runner`.
- **Падает test с ошибкой про `riot_api_key`:** не заданы тестовые переменные в блоке `variables` задачи test.
- **В Grafana нет данных:** сделайте несколько запросов в Swagger и подождите 15–30 секунд.
