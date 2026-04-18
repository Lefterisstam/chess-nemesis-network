// Find rock-paper-scissors cycles: A beats B, B beats C, C beats A.
// id(a) < id(b) < id(c) deduplicates so each triangle only appears once.

MATCH (a:Player)-[ab:WON_AGAINST]->(b:Player),
      (b)-[bc:WON_AGAINST]->(c:Player),
      (c)-[ca:WON_AGAINST]->(a)
WHERE elementId(a) < elementId(b) AND elementId(b) < elementId(c)
  AND ab.wins >= 3
  AND bc.wins >= 3
  AND ca.wins >= 3
RETURN a.name AS player_a,
       b.name AS player_b,
       c.name AS player_c,
       ab.wins AS a_beats_b,
       bc.wins AS b_beats_c,
       ca.wins AS c_beats_a,
       ab.wins + bc.wins + ca.wins AS total_wins
ORDER BY total_wins DESC
LIMIT 10;
