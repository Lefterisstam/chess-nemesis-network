from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    neo4j_uri: str
    neo4j_user: str
    neo4j_password: str
    neo4j_database: str
    pgn_file_path: Path
    batch_size: int
    log_every_n_games: int
    max_games: int | None
    min_games_threshold: int

    @classmethod
    def from_env(cls) -> "Config":
        raw_max = os.getenv("MAX_GAMES", "").strip()
        return cls(
            neo4j_uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            neo4j_user=os.getenv("NEO4J_USER", "neo4j"),
            neo4j_password=os.getenv("NEO4J_PASSWORD", "chessnemesis123"),
            neo4j_database=os.getenv("NEO4J_DATABASE", "neo4j"),
            pgn_file_path=Path(os.getenv("PGN_FILE_PATH", "data/games.pgn.zst")),
            batch_size=int(os.getenv("BATCH_SIZE", "5000")),
            log_every_n_games=int(os.getenv("LOG_EVERY_N_GAMES", "10000")),
            max_games=int(raw_max) if raw_max else None,
            min_games_threshold=int(os.getenv("MIN_GAMES_THRESHOLD", "2")),
        )


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Neo4j driver emits INFO/WARNING notifications for schema ops and deprecated
    # functions. We only want to hear about actual errors from that logger.
    logging.getLogger("neo4j.notifications").setLevel(logging.ERROR)
