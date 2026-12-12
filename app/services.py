
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Match, Player, PlayerMatchStat
from app.riot_client import riot_client
from app.schemas import (
    MatchDetailResponse,
    MatchStatResponse,
    PlayerAggregatedStats,
    PlayerProfileResponse,
    PlayerSyncRequest,
)


class StatsService:

    @staticmethod
    def _calculate_stats(
        match_stats: list[PlayerMatchStat]
    ) -> PlayerAggregatedStats:

        total = len(match_stats)

        if total == 0:
            return PlayerAggregatedStats(
                total_matches=0,
                wins=0,
                losses=0,
                winrate_percent=0.0,
                avg_kills=0.0,
                avg_deaths=0.0,
                avg_assists=0.0,
                kda_ratio=0.0
            )

        wins = sum(1 for m in match_stats if m.win)
        losses = total - wins

        total_kills = sum(m.kills for m in match_stats)
        total_deaths = sum(m.deaths for m in match_stats)
        total_assists = sum(m.assists for m in match_stats)

        winrate = round(wins / total * 100, 2)

        avg_kills = round(total_kills / total, 2)
        avg_deaths = round(total_deaths / total, 2)
        avg_assists = round(total_assists / total, 2)

        # KDA = (Kills + Assists) / Deaths
        kda = round(
            (total_kills + total_assists) /
            max(1, total_deaths),
            2
        )

        return PlayerAggregatedStats(
            total_matches=total,
            wins=wins,
            losses=losses,
            winrate_percent=winrate,
            avg_kills=avg_kills,
            avg_deaths=avg_deaths,
            avg_assists=avg_assists,
            kda_ratio=kda
        )

    @staticmethod
    def _get_match_participant(
        raw_match: dict,
        puuid: str
    ):
        return next(
            (
                participant
                for participant in raw_match["info"]["participants"]
                if participant["puuid"] == puuid
            ),
            None
        )

    @classmethod
    def sync_player_and_matches(
        cls,
        db: Session,
        payload: PlayerSyncRequest
    ) -> PlayerProfileResponse:

        try:
            # 1. Получаем аккаунт по Riot ID
            account_data = riot_client.get_account_by_riot_id(
                region=payload.region.value,
                game_name=payload.game_name,
                tag_line=payload.tag_line
            )

            puuid = account_data["puuid"]
            canonical_name = account_data["gameName"]
            canonical_tag = account_data["tagLine"]

            # 2. Получаем дополнительную информацию об аккаунте
            summoner_data = riot_client.get_summoner_by_puuid(
                platform=payload.platform.value,
                puuid=puuid
            )

            # 3. Ищем игрока в PostgreSQL
            player = db.execute(
                select(Player).where(Player.puuid == puuid)
            ).scalar_one_or_none()

            # 4. Создаём или обновляем профиль
            if player is None:
                player = Player(
                    puuid=puuid,
                    game_name=canonical_name,
                    tag_line=canonical_tag,
                    region=payload.region.value,
                    platform=payload.platform.value,
                    summoner_level=summoner_data.get("summonerLevel"),
                    profile_icon_id=summoner_data.get("profileIconId")
                )

                db.add(player)
                db.flush()

            else:
                player.game_name = canonical_name
                player.tag_line = canonical_tag
                player.region = payload.region.value
                player.platform = payload.platform.value
                player.summoner_level = summoner_data.get("summonerLevel")
                player.profile_icon_id = summoner_data.get("profileIconId")

            # 5. Получаем ID последних матчей
            match_ids = riot_client.get_match_ids(
                region=payload.region.value,
                puuid=puuid,
                count=payload.matches_count
            )

            # 6. Обрабатываем каждый матч
            for match_id in match_ids:

                match_obj = db.execute(
                    select(Match).where(Match.match_id == match_id)
                ).scalar_one_or_none()

                # Если матча нет в БД — получаем его из Riot API
                if match_obj is None:

                    raw_match = riot_client.get_match_details(
                        region=payload.region.value,
                        match_id=match_id
                    )

                    info = raw_match["info"]

                    match_obj = Match(
                        match_id=match_id,
                        game_mode=info.get("gameMode", "UNKNOWN"),
                        game_duration=info.get("gameDuration", 0),
                        game_creation=info.get("gameCreation", 0),
                        raw_data=raw_match
                    )

                    db.add(match_obj)
                    db.flush()

                else:
                    # Используем сохранённые данные
                    raw_match = match_obj.raw_data

                    # Если старый матч ещё не содержит JSON,
                    # загружаем его один раз
                    if raw_match is None:

                        raw_match = riot_client.get_match_details(
                            region=payload.region.value,
                            match_id=match_id
                        )

                        match_obj.raw_data = raw_match

                # 7. Получаем статистику игрока в матче
                participant = cls._get_match_participant(
                    raw_match,
                    puuid
                )

                if participant is None:
                    continue

                # 8. Проверяем, сохранена ли статистика
                existing_stat = db.execute(
                    select(PlayerMatchStat).where(
                        PlayerMatchStat.player_id == player.id,
                        PlayerMatchStat.match_id == match_obj.id
                    )
                ).scalar_one_or_none()

                # 9. Сохраняем статистику, если её ещё нет
                if existing_stat is None:

                    stat = PlayerMatchStat(
                        player_id=player.id,
                        match_id=match_obj.id,
                        champion_name=participant.get(
                            "championName", "Unknown"
                        ),
                        kills=participant.get("kills", 0),
                        deaths=participant.get("deaths", 0),
                        assists=participant.get("assists", 0),
                        win=participant.get("win", False)
                    )

                    db.add(stat)

            # 10. Сохраняем изменения
            db.commit()

            # 11. Возвращаем результат из PostgreSQL
            return cls.get_player_from_db(
                db,
                canonical_name,
                canonical_tag
            )

        except Exception:
            db.rollback()
            raise

    @classmethod
    def get_player_from_db(
        cls,
        db: Session,
        game_name: str,
        tag_line: str
    ) -> PlayerProfileResponse:

        # Только PostgreSQL. Riot API здесь не вызывается.
        stmt = (
            select(Player)
            .options(
                selectinload(Player.match_stats)
                .selectinload(PlayerMatchStat.match)
            )
            .where(
                func.lower(Player.game_name) == game_name.lower(),
                func.lower(Player.tag_line) == tag_line.lower()
            )
        )

        player = db.execute(stmt).scalar_one_or_none()

        if player is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    f"Игрок {game_name}#{tag_line} не найден "
                    "в PostgreSQL. Сначала выполните синхронизацию."
                )
            )

        # Сортировка матчей от новых к старым
        sorted_stats = sorted(
            player.match_stats,
            key=lambda stat: stat.match.game_creation,
            reverse=True
        )

        # Расчёт статистики по сохранённым матчам
        aggregated = cls._calculate_stats(sorted_stats)

        recent_matches = [
            MatchStatResponse(
                match_id=stat.match.match_id,
                game_mode=stat.match.game_mode,
                game_duration=stat.match.game_duration,
                champion_name=stat.champion_name,
                kills=stat.kills,
                deaths=stat.deaths,
                assists=stat.assists,
                win=stat.win
            )
            for stat in sorted_stats
        ]

        return PlayerProfileResponse(
            id=player.id,
            puuid=player.puuid,
            game_name=player.game_name,
            tag_line=player.tag_line,
            region=player.region,
            platform=player.platform,
            summoner_level=player.summoner_level,
            profile_icon_id=player.profile_icon_id,
            updated_at=player.updated_at,
            stats=aggregated,
            recent_matches=recent_matches
        )

    @staticmethod
    def get_all_players(db: Session) -> list[dict]:

        players = db.execute(
            select(Player).order_by(Player.updated_at.desc())
        ).scalars().all()

        return [
            {
                "id": player.id,
                "riot_id": (
                    f"{player.game_name}#{player.tag_line}"
                ),
                "puuid": player.puuid,
                "region": player.region,
                "platform": player.platform,
                "summoner_level": player.summoner_level,
                "updated_at": player.updated_at
            }
            for player in players
        ]

    @staticmethod
    def get_match_detail(
        db: Session,
        match_id: str,
        region: str = "europe"
    ) -> MatchDetailResponse:

        # 1. Сначала ищем матч в PostgreSQL
        match_obj = db.execute(
            select(Match).where(Match.match_id == match_id)
        ).scalar_one_or_none()

        # 2. Если матча нет или отсутствует исходный JSON,
        # обращаемся к Riot API
        if match_obj is None or match_obj.raw_data is None:

            raw = riot_client.get_match_details(
                region=region,
                match_id=match_id
            )

            info = raw["info"]

            if match_obj is None:
                match_obj = Match(
                    match_id=match_id,
                    game_mode=info.get("gameMode", "UNKNOWN"),
                    game_duration=info.get("gameDuration", 0),
                    game_creation=info.get("gameCreation", 0),
                    raw_data=raw
                )

                db.add(match_obj)

            else:
                match_obj.raw_data = raw

            db.commit()

        else:
            # 3. Если матч есть в БД — используем его JSON
            raw = match_obj.raw_data

        info = raw["info"]

        # 4. Формируем подробную информацию
        participants = [
            {
                "riot_id": (
                    f"{participant.get('riotIdGameName', 'Unknown')}"
                    f"#{participant.get('riotIdTagline', '')}"
                ),
                "champion": participant.get("championName"),
                "kills": participant.get("kills", 0),
                "deaths": participant.get("deaths", 0),
                "assists": participant.get("assists", 0),
                "win": participant.get("win", False)
            }
            for participant in info.get("participants", [])
        ]

        return MatchDetailResponse(
            match_id=match_id,
            game_mode=info.get("gameMode", "UNKNOWN"),
            game_duration=info.get("gameDuration", 0),
            game_creation=info.get("gameCreation", 0),
            stored_participants=participants
        )
