from app.services.riot_base import RiotClient
from app.config import settings

class LiveRiotClient(RiotClient):
    def get_account(self, riot_id: str) -> dict:
        raise NotImplementedError("TODO: Implement live riot API calls")

    def get_match_ids(self, puuid: str, n: int) -> list:
        raise NotImplementedError("TODO: Implement live riot API calls")

    def get_match(self, match_id: str) -> dict:
        raise NotImplementedError("TODO: Implement live riot API calls")
