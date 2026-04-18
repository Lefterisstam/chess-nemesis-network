from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Iterable, Iterator, Sequence

from neo4j import Driver, GraphDatabase, Session

logger = logging.getLogger(__name__)


_CONSTRAINT = """
CREATE CONSTRAINT player_name_unique IF NOT EXISTS
FOR (p:Player) REQUIRE p.name IS UNIQUE
"""

# UNWIND lets us send one query with N rows instead of N separate queries.
# Each query pays a round-trip + plan + fsync; batching here cuts that cost
# from O(rows) to O(rows / batch_size).
_MERGE_PLAYERS = """
UNWIND $players AS row
MERGE (p:Player {name: row.name})
"""

_MERGE_RIVALRIES = """
UNWIND $rivalries AS row
MATCH (winner:Player {name: row.winner})
MATCH (loser:Player  {name: row.loser})
MERGE (winner)-[r:WON_AGAINST]->(loser)
SET r.wins = row.wins
"""


def _chunks(items: Sequence, size: int) -> Iterator[Sequence]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


class Neo4jLoader:
    def __init__(
        self,
        uri: str,
        user: str,
        password: str,
        database: str = "neo4j",
        batch_size: int = 5_000,
    ) -> None:
        self._uri = uri
        self._auth = (user, password)
        self._database = database
        self._batch_size = batch_size
        self._driver: Driver | None = None

    def connect(self) -> None:
        logger.info("Connecting to Neo4j: %s", self._uri)
        self._driver = GraphDatabase.driver(self._uri, auth=self._auth)
        self._driver.verify_connectivity()
        logger.info("Connected")

    def close(self) -> None:
        if self._driver:
            self._driver.close()
            self._driver = None

    def __enter__(self) -> "Neo4jLoader":
        self.connect()
        return self

    def __exit__(self, *_) -> None:
        self.close()

    @contextmanager
    def _session(self) -> Iterator[Session]:
        assert self._driver, "call connect() first"
        with self._driver.session(database=self._database) as s:
            yield s

    def ensure_schema(self) -> None:
        with self._session() as s:
            s.run(_CONSTRAINT).consume()
        logger.info("Schema ready")

    def load_players(self, players: Iterable[str]) -> int:
        rows = [{"name": n} for n in players]
        logger.info("Loading %s Player nodes", f"{len(rows):,}")
        with self._session() as s:
            for chunk in _chunks(rows, self._batch_size):
                s.execute_write(lambda tx, c=chunk: tx.run(_MERGE_PLAYERS, players=c))
        return len(rows)

    def load_rivalries(self, rivalries: Iterable[dict]) -> int:
        rows = list(rivalries)
        logger.info("Loading %s WON_AGAINST edges", f"{len(rows):,}")
        with self._session() as s:
            for chunk in _chunks(rows, self._batch_size):
                s.execute_write(lambda tx, c=chunk: tx.run(_MERGE_RIVALRIES, rivalries=c))
        return len(rows)
