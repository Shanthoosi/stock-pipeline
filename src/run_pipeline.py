import logging
import os
import subprocess
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from stocks_list import STOCK_INFO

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


def expected_date():
    """The last weekday whose market session is over (checked after 6 PM Indian time)."""
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    day = now.date() if now.hour >= 18 else now.date() - timedelta(days=1)
    while day.weekday() >= 5:  # Saturday or Sunday
        day -= timedelta(days=1)
    return day


def quality_checks():
    """Data quality checks. Returns (rows, latest_date, problems)."""
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT COUNT(*) FROM daily_prices")).scalar()
        latest = conn.execute(text("SELECT MAX(date) FROM daily_prices")).scalar()
        bad_prices = conn.execute(
            text("SELECT COUNT(*) FROM daily_prices WHERE close <= 0")
        ).scalar()
        recent = conn.execute(
            text("""SELECT date, symbol FROM daily_prices WHERE date IN
                    (SELECT DISTINCT date FROM daily_prices ORDER BY date DESC LIMIT 5)""")
        ).all()
        previous = conn.execute(
            text("SELECT rows_in_db, latest_date FROM pipeline_runs ORDER BY run_id DESC LIMIT 1")
        ).first()

    problems = []
    if latest is None:
        return rows, latest, ["no prices in the database"]
    if bad_prices:
        problems.append(f"{bad_prices} rows with zero or negative price")

    # every stock should have a price on each of the last 5 market days
    for day in sorted({row.date for row in recent}, reverse=True):
        have = {row.symbol for row in recent if row.date == day}
        missing = [s for s, _, _ in STOCK_INFO if s not in have]
        if missing:
            names = ", ".join(missing[:5]) + (" ..." if len(missing) > 5 else "")
            problems.append(f"{len(missing)} symbols have no price for {day}: {names}")

    # the database should never go backwards
    if previous and previous.rows_in_db and rows < previous.rows_in_db:
        problems.append(f"rows fell from {previous.rows_in_db} to {rows}")
    if previous and previous.latest_date and latest < previous.latest_date:
        problems.append(f"latest date went back from {previous.latest_date} to {latest}")

    # the newest finished market day should be there
    if latest < expected_date():
        problems.append(f"no prices for {expected_date()} yet (market holiday or Yahoo delay)")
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