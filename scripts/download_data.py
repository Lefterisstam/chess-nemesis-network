from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import requests

from src.config import configure_logging

logger = logging.getLogger(__name__)

_LICHESS_URL = (
    "https://database.lichess.org/standard/"
    "lichess_db_standard_rated_{year:04d}-{month:02d}.pgn.zst"
)
_OUTPUT_DIR = Path("data")


def _lichess_url(year: int, month: int) -> str:
    if not (2013 <= year <= 2030):
        raise ValueError(f"Year out of range: {year}")
    if not (1 <= month <= 12):
        raise ValueError(f"Month out of range: {month}")
    return _LICHESS_URL.format(year=year, month=month)


def _filename(url: str) -> str:
    return url.rstrip("/").rsplit("/", 1)[-1] or "games.pgn.zst"


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    logger.info("Downloading -> %s", dest)

    chunk_size = 1024 * 1024  # 1 MB
    logged_at = 0

    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        total_mb = int(resp.headers.get("Content-Length", 0)) / 1_000_000
        downloaded = 0

        with dest.open("wb") as f:
            for chunk in resp.iter_content(chunk_size=chunk_size):
                if not chunk:
                    continue
                f.write(chunk)
                downloaded += len(chunk)
                downloaded_mb = downloaded / 1_000_000

                if downloaded_mb - logged_at >= 50:
                    if total_mb:
                        logger.info("  %.0f / %.0f MB (%.0f%%)", downloaded_mb, total_mb, 100 * downloaded_mb / total_mb)
                    else:
                        logger.info("  %.0f MB", downloaded_mb)
                    logged_at = downloaded_mb

    logger.info("Saved: %s (%.0f MB)", dest, downloaded / 1_000_000)


def main() -> int:
    configure_logging()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", help="Direct download URL.")
    p.add_argument("--year", type=int, help="Lichess dump year.")
    p.add_argument("--month", type=int, help="Lichess dump month (1-12).")
    p.add_argument("--out-dir", type=Path, default=_OUTPUT_DIR)
    args = p.parse_args()

    if args.url:
        url = args.url
    elif args.year and args.month:
        url = _lichess_url(args.year, args.month)
    else:
        p.print_help()
        return 1

    dest = args.out_dir / _filename(url)

    if dest.exists():
        logger.info("Already downloaded: %s", dest)
        logger.info("Update PGN_FILE_PATH=%s in .env and run: python main.py", dest)
        return 0

    try:
        download(url, dest)
    except requests.HTTPError as e:
        logger.error("HTTP %s: %s", e.response.status_code, url)
        if e.response.status_code == 404:
            logger.error("That month isn't available. Check database.lichess.org for what's published.")
        return 2
    except requests.RequestException:
        logger.exception("Download failed")
        return 2

    logger.info("Done. Set in .env:  PGN_FILE_PATH=%s", dest)
    logger.info("Then run:  python main.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
