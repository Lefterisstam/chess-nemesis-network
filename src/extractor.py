from __future__ import annotations

import bz2
import gzip
import io
import logging
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Iterator

import chess.pgn

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GameResult:
    winner: str
    loser: str


@contextmanager
def _open_pgn(path: Path) -> Iterator[IO[str]]:
    # Stream bytes through a decompressor — never expands the .zst file to disk.
    suffix = path.suffix.lower()

    if suffix == ".zst":
        import zstandard as zstd
        raw = path.open("rb")
        try:
            ctx = zstd.ZstdDecompressor()
            yield io.TextIOWrapper(ctx.stream_reader(raw), encoding="utf-8", errors="replace")
        finally:
            raw.close()
    elif suffix == ".bz2":
        with bz2.open(path, "rt", encoding="utf-8", errors="replace") as f:
            yield f
    elif suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
            yield f
    else:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            yield f


class PgnExtractor:
    _WINS = {"1-0", "0-1"}

    def __init__(
        self,
        pgn_path: Path,
        log_every_n_games: int = 10_000,
        max_games: int | None = None,
    ) -> None:
        self._pgn_path = pgn_path
        self._log_every_n_games = log_every_n_games
        self._max_games = max_games

        self.games_seen = 0
        self.games_skipped_drawn = 0
        self.games_skipped_invalid = 0
        self.games_emitted = 0

    def __iter__(self) -> Iterator[GameResult]:
        if not self._pgn_path.exists():
            raise FileNotFoundError(f"PGN file not found: {self._pgn_path}")

        logger.info("Reading: %s", self._pgn_path)

        with _open_pgn(self._pgn_path) as handle:
            while True:
                if self._max_games is not None and self.games_seen >= self._max_games:
                    logger.info("Reached max_games cap (%s)", f"{self._max_games:,}")
                    break

                headers = chess.pgn.read_headers(handle)
                if headers is None:
                    break

                self.games_seen += 1
                if self.games_seen % self._log_every_n_games == 0:
                    logger.info(
                        "Progress: %s games | emitted=%s draws=%s invalid=%s",
                        f"{self.games_seen:,}",
                        f"{self.games_emitted:,}",
                        f"{self.games_skipped_drawn:,}",
                        f"{self.games_skipped_invalid:,}",
                    )

                game = self._parse(headers)
                if game is None:
                    continue

                self.games_emitted += 1
                yield game

        logger.info(
            "Done: %s games seen | %s emitted | %s draws | %s invalid",
            f"{self.games_seen:,}",
            f"{self.games_emitted:,}",
            f"{self.games_skipped_drawn:,}",
            f"{self.games_skipped_invalid:,}",
        )

    def _parse(self, headers: chess.pgn.Headers) -> GameResult | None:
        white = (headers.get("White") or "").strip()
        black = (headers.get("Black") or "").strip()
        result = (headers.get("Result") or "").strip()

        if not white or not black or white == "?" or black == "?":
            self.games_skipped_invalid += 1
            return None

        if result == "1/2-1/2":
            self.games_skipped_drawn += 1
            return None

        if result not in self._WINS:
            self.games_skipped_invalid += 1
            return None

        winner = white if result == "1-0" else black
        loser = black if result == "1-0" else white
        return GameResult(winner=winner, loser=loser)
