
from fastapi import FastAPI, Depends
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.router import router


app = FastAPI(
    title="Riot Game Stats API",
    description=(
        "REST API для получения, расчёта и хранения "
        "игровой статистики League of Legends."
    ),
    version="1.0.0"
)

# Метрики для Prometheus: счётчик запросов, время ответа и т.д.
# Доступны по адресу /metrics
Instrumentator().instrument(app).expose(app, include_in_schema=False)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)


app.include_router(router)


@app.get(
    "/health",
    tags=["System"],
    summary="Проверка работоспособности сервиса"
)
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))

    return {
        "status": "ok",
        "database": "connected"
    }
