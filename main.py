import logging
import sys

from src.config import Config, configure_logging
from src.pipeline import ChessNemesisPipeline

logger = logging.getLogger(__name__)


def main() -> int:
    configure_logging()
    config = Config.from_env()
    try:
        ChessNemesisPipeline(config).run()
    except FileNotFoundError as e:
        logger.error("%s", e)
        return 1
    except Exception:
        logger.exception("Pipeline failed")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
