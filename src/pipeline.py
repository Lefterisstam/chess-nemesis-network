from __future__ import annotations

import logging
import time

from .config import Config
from .extractor import PgnExtractor
from .loader import Neo4jLoader
from .transformer import RivalryAggregator

logger = logging.getLogger(__name__)


class ChessNemesisPipeline:
    def __init__(self, config: Config) -> None:
        self._config = config

    def run(self) -> None:
        t0 = time.perf_counter()
        logger.info("Starting")

        extractor = PgnExtractor(
            pgn_path=self._config.pgn_file_path,
            log_every_n_games=self._config.log_every_n_games,
            max_games=self._config.max_games,
        )

        aggregator = RivalryAggregator(
            min_games_threshold=self._config.min_games_threshold,
        )
        aggregator.ingest(extractor)

        with Neo4jLoader(
            uri=self._config.neo4j_uri,
            user=self._config.neo4j_user,
            password=self._config.neo4j_password,
            database=self._config.neo4j_database,
            batch_size=self._config.batch_size,
        ) as loader:
            loader.ensure_schema()
            loader.load_players(aggregator.unique_players)
            loader.load_rivalries(aggregator.iter_rivalries())

        logger.info("Done in %.1fs", time.perf_counter() - t0)
