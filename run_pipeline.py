"""Step 6: orchestrate the whole pipeline in order, with logging and error handling.
Run: python run_pipeline.py
"""
import logging
import sys
import time

sys.path.insert(0, "src")

from bronze_silver import TABLES, to_bronze, to_silver  # noqa: E402
from gold import build_gold  # noqa: E402
from quality import run_checks  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pipeline")


def run_step(name, fn):
    start = time.time()
    log.info(">>> START %s", name)
    fn()
    log.info("<<< DONE  %s (%.1fs)", name, time.time() - start)


def bronze_and_silver():
    for t in TABLES:
        to_silver(t, to_bronze(t))


def main():
    try:
        run_step("bronze + silver", bronze_and_silver)
        run_step("gold (star schema)", build_gold)
        run_step("data quality checks", run_checks)
    except Exception:
        log.exception("Pipeline FAILED - stopping so bad data is not published")
        sys.exit(1)
    log.info("Pipeline finished successfully")


if __name__ == "__main__":
    main()
