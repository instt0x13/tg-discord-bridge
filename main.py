import logging
from app import polling_bot

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True
    )

if __name__ == "__main__":
    setup_logging()
    polling_bot()