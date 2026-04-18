// Who has beaten a specific player the most? Replace the name below.

MATCH (nemesis:Player)-[r:WON_AGAINST]->(victim:Player {name: "Lefteris"})
RETURN nemesis.name AS nemesis,
       r.wins        AS times_beaten
ORDER BY r.wins DESC
LIMIT 5;
