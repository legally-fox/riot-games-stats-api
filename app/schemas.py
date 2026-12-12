
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


# Региональные кластеры Riot API.
# Используются для Account-V1 и Match-V5.
class RegionRoute(str, Enum):
    EUROPE = "europe"
    AMERICAS = "americas"
    ASIA = "asia"
    SEA = "sea"


# Игровые платформы Riot API.
# Используются для Summoner-V4.
class PlatformRoute(str, Enum):
    RU = "ru"
    EUW1 = "euw1"
    EUN1 = "eun1"
    NA1 = "na1"
    KR = "kr"


# Запрос на поиск и синхронизацию игрока.
class PlayerSyncRequest(BaseModel):
    game_name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        examples=["Faker"],
        description="Имя игрока в Riot ID",
    )

    tag_line: str = Field(
        ...,
        min_length=1,
        max_length=20,
        examples=["KR1"],
        description="Тег игрока без символа #",
    )

    region: RegionRoute = Field(
        default=RegionRoute.EUROPE,
        description="Региональный кластер для Account-V1 и Match-V5",
    )

    platform: PlatformRoute = Field(
        default=PlatformRoute.EUW1,
        description="Игровая платформа для Summoner-V4",
    )

    matches_count: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Количество последних матчей для загрузки",
    )


# Статистика игрока в одном матче.
class MatchStatResponse(BaseModel):
    match_id: str
    game_mode: str
    game_duration: int

    champion_name: str

    kills: int
    deaths: int
    assists: int

    win: bool

    model_config = ConfigDict(from_attributes=True)


# Агрегированная статистика игрока.
class PlayerAggregatedStats(BaseModel):
    total_matches: int
    wins: int
    losses: int

    winrate_percent: float

    avg_kills: float
    avg_deaths: float
    avg_assists: float

    kda_ratio: float


# Полный профиль игрока.
class PlayerProfileResponse(BaseModel):
    id: int

    puuid: str

    game_name: str
    tag_line: str

    region: str
    platform: str

    summoner_level: int | None
    profile_icon_id: int | None

    updated_at: datetime

    stats: PlayerAggregatedStats

    recent_matches: list[MatchStatResponse]

    model_config = ConfigDict(from_attributes=True)


# Подробная информация о матче.
class MatchDetailResponse(BaseModel):
    match_id: str

    game_mode: str
    game_duration: int

    # Unix timestamp в миллисекундах
    game_creation: int

    # Список участников матча,
    # для которых сформирована информация
    stored_participants: list[dict]
