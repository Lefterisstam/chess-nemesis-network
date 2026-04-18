from __future__ import annotations

import logging
from collections import defaultdict
from typing import Iterable, Iterator

from .extractor import GameResult

logger = logging.getLogger(__name__)


class RivalryAggregator:
    def __init__(self, min_games_threshold: int = 2) -> None:
        self._wins: dict[tuple[str, str], int] = defaultdict(int)
        self._threshold = min_games_threshold

    def ingest(self, games: Iterable[GameResult]) -> None:
        for game in games:
            self._wins[(game.winner, game.loser)] += 1

        logger.info("%s directed pairs found", f"{len(self._wins):,}")

    @property
    def unique_players(self) -> list[str]:
        players: set[str] = set()
        for (winner, loser), wins in self._wins.items():
            if wins >= self._threshold:
                players.add(winner)
                players.add(loser)
        return sorted(players)

    def iter_rivalries(self) -> Iterator[dict]:
        kept = dropped = 0
        for (winner, loser), wins in self._wins.items():
            if wins < self._threshold:
                dropped += 1
                continue
            kept += 1
            yield {"winner": winner, "loser": loser, "wins": wins}

        logger.info("min=%s wins: kept %s, dropped %s", self._threshold, f"{kept:,}", f"{dropped:,}")
