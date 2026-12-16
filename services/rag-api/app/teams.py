"""Team API keys and daily token budgets.

The teams file holds only SHA-256 hashes of the keys, so the Secret it comes from never
contains a usable credential:

    {"teams": [{"name": "payments", "key_sha256": "<hex>", "daily_token_budget": 50000}]}
"""
import hashlib
import hmac
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Team:
    name: str
    key_sha256: str
    daily_token_budget: int


class TeamRegistry:
    def __init__(self, teams: list[Team]):
        self.teams = teams

    @classmethod
    def from_file(cls, path: str) -> "TeamRegistry":
        data = json.loads(Path(path).read_text())
        return cls([Team(t["name"], t["key_sha256"].lower(), int(t["daily_token_budget"])) for t in data["teams"]])

    def authenticate(self, api_key: str | None) -> Team | None:
        if not api_key:
            return None
        digest = hashlib.sha256(api_key.encode()).hexdigest()
        match = None
        for team in self.teams:
            # Compare against every team in constant time, so timing reveals nothing
            if hmac.compare_digest(digest, team.key_sha256):
                match = team
        return match
