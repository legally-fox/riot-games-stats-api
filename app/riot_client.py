
from urllib.parse import quote

import requests
from fastapi import HTTPException, status

from app.config import settings


class RiotAPIClient:

    def __init__(self):
        self.headers = {
            "X-Riot-Token": settings.riot_api_key
        }
        self.timeout = 15.0

    def _request(self, url: str, params: dict | None = None):
        try:
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                timeout=self.timeout
            )

        except requests.Timeout:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Riot Games API не ответил вовремя."
            )

        except requests.RequestException:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Не удалось подключиться к Riot Games API."
            )

        if response.status_code == 404:
            raise HTTPException(
                status_code=404,
                detail="Игрок или матч не найден."
            )

        if response.status_code in (401, 403):
            raise HTTPException(
                status_code=502,
                detail="Недействительный или просроченный RIOT_API_KEY."
            )

        if response.status_code == 429:
            raise HTTPException(
                status_code=429,
                detail="Превышен лимит запросов Riot Games API."
            )

        if not response.ok:
            raise HTTPException(
                status_code=502,
                detail=f"Ошибка Riot API: HTTP {response.status_code}"
            )

        return response.json()

    def get_account_by_riot_id(
        self,
        region: str,
        game_name: str,
        tag_line: str
    ):
        game_name = quote(game_name, safe="")
        tag_line = quote(tag_line, safe="")

        url = (
            f"https://{region}.api.riotgames.com/"
            f"riot/account/v1/accounts/by-riot-id/"
            f"{game_name}/{tag_line}"
        )

        return self._request(url)

    def get_summoner_by_puuid(
        self,
        platform: str,
        puuid: str
    ):
        puuid = quote(puuid, safe="")

        url = (
            f"https://{platform}.api.riotgames.com/"
            f"lol/summoner/v4/summoners/by-puuid/{puuid}"
        )

        return self._request(url)

    def get_match_ids(
        self,
        region: str,
        puuid: str,
        count: int = 5
    ):
        puuid = quote(puuid, safe="")

        url = (
            f"https://{region}.api.riotgames.com/"
            f"lol/match/v5/matches/by-puuid/{puuid}/ids"
        )

        return self._request(
            url,
            params={
                "start": 0,
                "count": count
            }
        )

    def get_match_details(
        self,
        region: str,
        match_id: str
    ):
        match_id = quote(match_id, safe="")

        url = (
            f"https://{region}.api.riotgames.com/"
            f"lol/match/v5/matches/{match_id}"
        )

        return self._request(url)


riot_client = RiotAPIClient()
