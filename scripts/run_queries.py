from __future__ import annotations

import argparse
import logging
import sys

from neo4j import GraphDatabase
from tabulate import tabulate

from src.config import Config, configure_logging

logger = logging.getLogger(__name__)

Q_SUMMARY = """
MATCH (p:Player)
WITH count(p) AS players
MATCH ()-[r:WON_AGAINST]->()
RETURN players, count(r) AS rivalries, sum(r.wins) AS total_decisive_games
"""

Q_NEMESIS = """
MATCH (nemesis:Player)-[r:WON_AGAINST]->(victim:Player {name: $player})
RETURN nemesis.name AS nemesis, r.wins AS times_beaten
ORDER BY r.wins DESC
LIMIT 5
"""

Q_ONE_SIDED = """
MATCH (a:Player)-[ab:WON_AGAINST]->(b:Player)
WHERE a.name < b.name
OPTIONAL MATCH (b)-[ba:WON_AGAINST]->(a)
WITH a, b,
     ab.wins              AS a_wins,
     coalesce(ba.wins, 0) AS b_wins
WITH a, b, a_wins, b_wins,
     abs(a_wins - b_wins) AS dominance,
     a_wins + b_wins      AS total
WHERE total >= $minGames
RETURN
    CASE WHEN a_wins >= b_wins THEN a.name ELSE b.name END AS dominator,
    CASE WHEN a_wins >= b_wins THEN b.name ELSE a.name END AS victim,
    CASE WHEN a_wins >= b_wins THEN a_wins ELSE b_wins END AS dominator_wins,
    CASE WHEN a_wins >= b_wins THEN b_wins ELSE a_wins END AS victim_wins,
    dominance,
    total
ORDER BY dominance DESC, total DESC
LIMIT 5
"""

Q_TRIANGLE = """
MATCH (a:Player)-[ab:WON_AGAINST]->(b:Player),
      (b)-[bc:WON_AGAINST]->(c:Player),
      (c)-[ca:WON_AGAINST]->(a)
WHERE elementId(a) < elementId(b) AND elementId(b) < elementId(c)
  AND ab.wins >= $minWins
  AND bc.wins >= $minWins
  AND ca.wins >= $minWins
RETURN a.name AS player_a,
       b.name AS player_b,
       c.name AS player_c,
       ab.wins AS a_beats_b,
       bc.wins AS b_beats_c,
       ca.wins AS c_beats_a,
       ab.wins + bc.wins + ca.wins AS total_wins
ORDER BY total_wins DESC
LIMIT 10
"""


def _section(title: str) -> None:
    print(f"\n{'=' * 70}\n  {title}\n{'=' * 70}")


def _run(session, cypher: str, **params) -> list[dict]:
    return [dict(r) for r in session.run(cypher, **params)]


def main() -> int:
    configure_logging()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--player", help="Player name for nemesis lookup.")
    p.add_argument("--min-wins", type=int, default=3, help="Min wins per edge in triangle query.")
    p.add_argument("--min-games", type=int, default=5, help="Min total games for rivalry query.")
    args = p.parse_args()

    cfg = Config.from_env()
    driver = GraphDatabase.driver(cfg.neo4j_uri, auth=(cfg.neo4j_user, cfg.neo4j_password))
    try:
        driver.verify_connectivity()
        with driver.session(database=cfg.neo4j_database) as session:
            _section("Graph summary")
            print(tabulate(_run(session, Q_SUMMARY), headers="keys", tablefmt="github"))

            if args.player:
                _section(f"Nemesis of '{args.player}'")
                rows = _run(session, Q_NEMESIS, player=args.player)
                if rows:
                    print(tabulate(rows, headers="keys", tablefmt="github"))
                else:
                    print(f"No losses found for '{args.player}'. Check the name is exact (case-sensitive).")

            _section("Top 5 most one-sided rivalries")
            rows = _run(session, Q_ONE_SIDED, minGames=args.min_games)
            if rows:
                print(tabulate(rows, headers="keys", tablefmt="github"))
            else:
                print(f"No rivalries with >= {args.min_games} total games. Try --min-games 2")

            _section("Triangles of Doom (A beats B beats C beats A)")
            rows = _run(session, Q_TRIANGLE, minWins=args.min_wins)
            if rows:
                print(tabulate(rows, headers="keys", tablefmt="github"))
            else:
                print(f"No triangles with >= {args.min_wins} wins per edge. Try --min-wins 2")
    finally:
        driver.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
