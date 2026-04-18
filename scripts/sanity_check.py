from __future__ import annotations

import logging
import sys

from neo4j import GraphDatabase
from tabulate import tabulate

from src.config import Config, configure_logging

logger = logging.getLogger(__name__)

Q_COUNTS = """
MATCH (p:Player)
WITH count(p) AS players
MATCH ()-[r:WON_AGAINST]->()
RETURN players, count(r) AS rivalries
"""

Q_TOP_PLAYERS = """
MATCH (p:Player)
OPTIONAL MATCH (p)-[out:WON_AGAINST]->()
WITH p, coalesce(sum(out.wins), 0) AS wins_scored
OPTIONAL MATCH ()-[inc:WON_AGAINST]->(p)
WITH p.name AS player,
     wins_scored,
     coalesce(sum(inc.wins), 0) AS wins_conceded
RETURN player,
       wins_scored,
       wins_conceded,
       wins_scored + wins_conceded AS total
ORDER BY total DESC
LIMIT 10
"""

Q_WINS_DIST = """
MATCH ()-[r:WON_AGAINST]->()
RETURN r.wins AS wins, count(*) AS edges
ORDER BY wins
LIMIT 15
"""


def _run(session, cypher: str) -> list[dict]:
    return [dict(r) for r in session.run(cypher)]


def main() -> int:
    configure_logging()
    cfg = Config.from_env()
    driver = GraphDatabase.driver(cfg.neo4j_uri, auth=(cfg.neo4j_user, cfg.neo4j_password))
    try:
        driver.verify_connectivity()
        with driver.session(database=cfg.neo4j_database) as session:
            counts = _run(session, Q_COUNTS)
            print("\n== Graph size ==")
            print(tabulate(counts, headers="keys", tablefmt="github"))

            if not counts or counts[0]["players"] == 0:
                print("\nGraph is empty — did `python main.py` finish without errors?")
                return 1

            print("\n== Top 10 players by decisive games ==")
            print(tabulate(_run(session, Q_TOP_PLAYERS), headers="keys", tablefmt="github"))

            print("\n== Edge wins distribution ==")
            print(tabulate(_run(session, Q_WINS_DIST), headers="keys", tablefmt="github"))
    finally:
        driver.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
