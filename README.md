# Chess Nemesis Network

A data engineering portfolio project that parses real Lichess game archives, builds a directed rivalry graph, and runs social-network-style analytics on it using Neo4j.

**Graph model:** `(:Player)-[:WON_AGAINST {wins: N}]->(:Player)`

---

## What it does

1. **Extracts** game results from compressed PGN files (`.pgn.zst`) — header-only parsing, ~10x faster than reading full moves
2. **Aggregates** win counts per `(winner, loser)` pair in memory, dropping noise below a configurable threshold
3. **Loads** the rivalry graph into Neo4j using batched `UNWIND` transactions (50–200x faster than row-by-row inserts)
4. **Queries** the graph to find nemeses, one-sided rivalries, and rock-paper-scissors cycles

---

## Tech stack

| Layer | Technology |
|---|---|
| Data source | [Lichess Open Database](https://database.lichess.org/) |
| Parsing | `python-chess` — streams headers only, no move parsing |
| Decompression | `zstandard` — streams bytes without expanding to disk |
| Graph database | Neo4j 5.20 (Docker) |
| Driver | `neo4j` Python driver |
| CLI / output | `argparse` + `tabulate` |

---

## Project layout

```
chess/
├── main.py                     entry point — run this
├── docker-compose.yml          spins up Neo4j
├── requirements.txt
├── .env.example                copy to .env before first run
├── src/
│   ├── config.py               env-based config dataclass
│   ├── extractor.py            streams PGN headers + decompression
│   ├── transformer.py          in-memory win-count aggregation
│   ├── loader.py               batched UNWIND writes to Neo4j
│   └── pipeline.py             wires E → T → L together
├── scripts/
│   ├── download_data.py        fetch Lichess monthly dumps
│   ├── sanity_check.py         post-load verification
│   └── run_queries.py          run the analytics queries
├── cypher/
│   ├── 01_find_nemesis.cypher
│   ├── 02_one_sided_rivalries.cypher
│   └── 03_triangle_of_doom.cypher
└── data/                       downloaded files (git-ignored)
```

---

## Quick start

### 1. Start Neo4j

```bash
docker compose up -d
```

Wait ~20 seconds. Open [http://localhost:7474](http://localhost:7474) — login `neo4j` / `chessnemesis123`.

### 2. Set up Python

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure

```bash
cp .env.example .env
```

The defaults work out of the box. See [Config reference](#config-reference) below.

### 4. Download data

Pick a size that fits your goals:

| Command | Compressed | Games | Notes |
|---|---|---|---|
| `--year 2013 --month 1` | <20 MB | ~120k | Quick smoke test |
| `--year 2016 --month 1` | <1.3 GB | ~4M | **Recommended** |
| `--year 2018 --month 1` | <4 GB | ~25M | Larger scale demo |
| `--year 2020 --month 1` | <8 GB | ~55M | Max under 8 GB |

```bash
python -m scripts.download_data --year 2016 --month 1
```

The file saves to `data/`. Update `PGN_FILE_PATH` in `.env` if you chose a different month.

> For a first run, keep `MAX_GAMES=100000` in `.env` — it caps extraction at 100k games so the full pipeline validates in under a minute. Remove the cap for the full load.

### 5. Run the pipeline

```bash
python main.py
```

### 6. Verify

```bash
python -m scripts.sanity_check
```

### 7. Run analytics

```bash
# Replace with a real username from your dataset
python -m scripts.run_queries --player "Lefteris"
```

---

## Analytics queries

### Graph summary

Total players, rivalries, and decisive games loaded.

### Nemesis lookup (`--player`)

Who beats a given player most often.

```
nemesis          | times_beaten
-----------------|-------------
nad767           | 16
SomeOtherPlayer  | 12
```

### One-sided rivalries (`--min-games`)

Pairs with the biggest win gap — one player dominates almost every time.

```
dominator     | victim       | dominator_wins | victim_wins | dominance | total
--------------|--------------|----------------|-------------|-----------|------
Cocorichess   | zenica2003   | 29             | 0           | 29        | 29
```

### Triangles of Doom (`--min-wins`)

Rock-paper-scissors cycles: A beats B, B beats C, C beats A.

```
player_a             | player_b   | player_c        | total_wins
---------------------|------------|-----------------|------------
Philipp_Stuttgart    | keyvanyk   | DrRobotvinnik   | 14
```

You can also paste the files in `cypher/` directly into the Neo4j Browser.

---

## Config reference

| Variable | Default | Description |
|---|---|---|
| `PGN_FILE_PATH` | `data/lichess_db_standard_rated_2016-01.pgn.zst` | Input file |
| `MAX_GAMES` | *(unset)* | Stop after N games. Leave blank for full file. |
| `MIN_GAMES_THRESHOLD` | `2` | Drop rivalries below this win count |
| `BATCH_SIZE` | `5000` | Rows per Cypher UNWIND transaction |
| `LOG_EVERY_N_GAMES` | `10000` | Progress log frequency |
| `NEO4J_URI` | `bolt://localhost:7687` | Neo4j connection URI |
| `NEO4J_USER` | `neo4j` | Neo4j username |
| `NEO4J_PASSWORD` | `chessnemesis123` | Neo4j password |

---

## Architecture

```
PGN file (.zst)
    │
    ▼
PgnExtractor          streams headers only — skips move parsing (~10x faster)
    │                 transparently decompresses .zst / .bz2 / .gz
    ▼
RivalryAggregator     counts wins per (winner, loser) pair in memory
    │                 drops pairings below the threshold (noise reduction)
    ▼
Neo4jLoader           batched UNWIND inserts — one query per 5,000 rows
    │                 vs. one query per row (50–200x fewer round-trips)
    ▼
Neo4j graph
```




