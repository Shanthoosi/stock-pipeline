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