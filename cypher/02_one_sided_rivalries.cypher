// Top 5 most lopsided rivalries — high win count on one side, near zero on the other.
// OPTIONAL MATCH for the reverse edge so pairs with 0 wins on one side still appear.

MATCH (a:Player)-[ab:WON_AGAINST]->(b:Player)
WHERE a.name < b.name
OPTIONAL MATCH (b)-[ba:WON_AGAINST]->(a)
WITH a, b,
     ab.wins              AS a_wins,
     coalesce(ba.wins, 0) AS b_wins
WITH a, b, a_wins, b_wins,
     abs(a_wins - b_wins) AS dominance,
     a_wins + b_wins      AS total
WHERE total >= 5
RETURN
    CASE WHEN a_wins >= b_wins THEN a.name ELSE b.name END AS dominator,
    CASE WHEN a_wins >= b_wins THEN b.name ELSE a.name END AS victim,
    CASE WHEN a_wins >= b_wins THEN a_wins ELSE b_wins END AS dominator_wins,
    CASE WHEN a_wins >= b_wins THEN b_wins ELSE a_wins END AS victim_wins,
    dominance,
    total
ORDER BY dominance DESC, total DESC
LIMIT 5;
