
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    MatchDetailResponse,
    PlayerProfileResponse,
    PlayerSyncRequest,
    RegionRoute
)
from app.services import StatsService


router = APIRouter(
    prefix="/api/v1",
    tags=["Riot Stats"]
)


@router.post(
    "/players/sync",
    response_model=PlayerProfileResponse,
    summary="Найти игрока и синхронизировать матчи"
)
def sync_player(
    payload: PlayerSyncRequest,
    db: Session = Depends(get_db)
):
    return StatsService.sync_player_and_matches(
        db,
        payload
    )


@router.get(
    "/players/{game_name}/{tag_line}",
    response_model=PlayerProfileResponse,
    summary="Получить сохранённую статистику игрока"
)
def get_player_stats(
    game_name: str,
    tag_line: str,
    db: Session = Depends(get_db)
):
    return StatsService.get_player_from_db(
        db,
        game_name,
        tag_line
    )


@router.get(
    "/players",
    summary="Получить список сохранённых игроков"
)
def list_saved_players(
    db: Session = Depends(get_db)
):
    return StatsService.get_all_players(db)


@router.get(
    "/matches/{match_id}",
    response_model=MatchDetailResponse,
    summary="Получить подробную информацию о матче"
)
def get_match_info(
    match_id: str,
    region: RegionRoute = Query(
        default=RegionRoute.EUROPE
    ),
    db: Session = Depends(get_db)
):
    return StatsService.get_match_detail(
        db,
        match_id,
        region.value
    )
