import logging
import os
import subprocess
import sys

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL"))

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/pipeline.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

STEPS = ["extract", "transform", "load", "metrics", "insights"]


def run_step(name):
    result = subprocess.run(
        [sys.executable, f"src/{name}.py"], capture_output=True, text=True
    )
    if result.returncode == 0:
        logging.info("%s finished OK", name)
        print(f"OK      {name}")
        return True, ""
    lines = result.stderr.strip().splitlines()
    error = lines[-1] if lines else "unknown error"
    logging.error("%s FAILED: %s", name, error)
    print(f"FAILED  {name}: {error}")
    return False, f"{name}: {error}"


def quality_checks():
    """Simple data quality checks. Returns (rows, latest_date, problems)."""
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT COUNT(*) FROM daily_prices")).scalar()
        latest = conn.execute(text("SELECT MAX(date) FROM daily_prices")).scalar()
        bad_prices = conn.execute(
            text("SELECT COUNT(*) FROM daily_prices WHERE close <= 0")
        ).scalar()
        symbols = conn.execute(
            text("SELECT COUNT(DISTINCT symbol) FROM daily_prices")
        ).scalar()
    problems = []
    if bad_prices:
        problems.append(f"{bad_prices} rows with zero or negative price")
    if symbols < 13:
        problems.append(f"only {symbols} symbols have data")
    return rows, latest, problems


def save_run(status, steps_ok, rows, latest, message):
    with engine.begin() as conn:
        conn.execute(
            text("""INSERT INTO pipeline_runs
                    (status, steps_ok, rows_in_db, latest_date, message)
                    VALUES (:st, :ok, :r, :d, :m)"""),
            {"st": status, "ok": steps_ok, "r": rows, "d": latest, "m": message},
        )


def main():
    # make sure the pipeline_runs table exists
    with open("sql/schema.sql") as f:
        schema = f.read()
    with engine.begin() as conn:
        conn.execute(text(schema))

    logging.info("Pipeline started")
    steps_ok = 0
    failure = ""
    for step in STEPS:
        ok, error = run_step(step)
        if not ok:
            failure = error
            break
        steps_ok += 1

    rows, latest, problems = quality_checks()

    if failure:
        status, message = "Failed", failure
    elif problems:
        status, message = "Warning", "; ".join(problems)
    else:
        status, message = "Success", "All steps and quality checks passed"

    save_run(status, steps_ok, rows, latest, message)
    logging.info("Pipeline finished: %s", status)
    print(f"\nStatus: {status} | {steps_ok}/{len(STEPS)} steps | {rows} rows | latest date {latest}")


if __name__ == "__main__":
    main()