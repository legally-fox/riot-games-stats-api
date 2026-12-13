from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.services import StatsService

client = TestClient(app)


# доступность документации
def test_openapi_available():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/health" in response.json()["paths"]


# расчет статистики
def test_calculate_stats():
    # 2 матча: победа 10/2/5 и поражение 2/4/1
    matches = [
        SimpleNamespace(win=True, kills=10, deaths=2, assists=5),
        SimpleNamespace(win=False, kills=2, deaths=4, assists=1),
    ]
    stats = StatsService._calculate_stats(matches)
    assert stats.total_matches == 2
    assert stats.wins == 1
    assert stats.winrate_percent == 50.0
    assert stats.kda_ratio == 3.0


# доступность метрик
def test_metrics_available():
    # Prometheus забирает метрики именно отсюда
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text
