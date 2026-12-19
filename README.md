# NiftyLens Pro: Indian Stock Market Analytics Platform

**Live demo:** https://niftylens-pro.streamlit.app

An automated data pipeline that collects daily NSE prices for 30 major Indian
companies, cleans and stores them in a cloud PostgreSQL database, calculates simple
insights (trend, risk, comparison with NIFTY 50) and shows them on a website that
anyone can understand.

## Features
- Home: NIFTY 50 chart, top gainers and losers, market mood, sector heatmap
- Sectors: index and every stock of Banking, IT, Auto, Pharma and more
- Stock: candlestick and line charts, 7 and 30 day averages, risk label, trend,
  plain-English summary, daily and minute time frames
- Compare: any two stocks, indices or ETFs, with return and risk side by side
- Search: any NSE or BSE company can be found live, even if it is not stored
- How it works: last pipeline run, status and data quality checks
- Light and dark mode

## How it works
Yahoo Finance -> Python (extract, transform) -> Neon PostgreSQL -> Streamlit website

The pipeline runs automatically on GitHub Actions at 6:30 PM IST on weekdays,
after the market closes.

## Tools
Python, Pandas, PostgreSQL (Neon), SQLAlchemy, Streamlit, Plotly, GitHub Actions

## Project structure
- src/: extract.py, transform.py, load.py, metrics.py, insights.py, run_pipeline.py
- sql/schema.sql: database tables
- app.py, ui.py, market_data.py: the website (pages, look, data access)

## Note
Prices come from Yahoo Finance (unofficial) and may differ slightly from NSE.
Data is end-of-day. This project is for learning, not investment advice.