from abc import ABC, abstractmethod

class RiotClient(ABC):
    @abstractmethod
    def get_account(self, riot_id: str) -> dict:
        pass

    @abstractmethod
    def get_match_ids(self, puuid: str, n: int) -> list:
        pass

    @abstractmethod
    def get_match(self, match_id: str) -> dict:
        pass
