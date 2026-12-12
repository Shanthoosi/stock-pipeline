CREATE TABLE IF NOT EXISTS stocks (
    symbol       TEXT PRIMARY KEY,
    company_name TEXT,
    sector       TEXT
);

CREATE TABLE IF NOT EXISTS daily_prices (
    symbol  TEXT REFERENCES stocks(symbol),
    date    DATE,
    open    NUMERIC(12,2),
    high    NUMERIC(12,2),
    low     NUMERIC(12,2),
    close   NUMERIC(12,2),
    volume  BIGINT,
    PRIMARY KEY (symbol, date)
);

CREATE TABLE IF NOT EXISTS metrics (
    symbol       TEXT REFERENCES stocks(symbol),
    date         DATE,
    close        NUMERIC(12,2),
    daily_return NUMERIC(8,3),
    ma7          NUMERIC(12,2),
    ma30         NUMERIC(12,2),
    volatility   NUMERIC(8,2),
    risk_label   TEXT,
    PRIMARY KEY (symbol, date)
);

CREATE TABLE IF NOT EXISTS insights (
    symbol       TEXT PRIMARY KEY REFERENCES stocks(symbol),
    date         DATE,
    month_return NUMERIC(8,2),
    vs_nifty     NUMERIC(8,2),
    result       TEXT,
    insight      TEXT
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id      SERIAL PRIMARY KEY,
    run_time    TIMESTAMP DEFAULT NOW(),
    status      TEXT,
    steps_ok    INT,
    rows_in_db  BIGINT,
    latest_date DATE,
    message     TEXT
);