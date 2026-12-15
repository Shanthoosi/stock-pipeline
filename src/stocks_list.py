# One place to manage every stock in the project (30 companies + the NIFTY 50 index).
# To add a company later: add one line here, then run the pipeline.
# To remove one: delete its line, then run the pipeline (it is cleaned from the database too).
# Format: (Yahoo symbol, company name, sector)

INDEX = "^NSEI"

STOCK_INFO = [
    # IT (5)
    ("TCS.NS", "Tata Consultancy Services", "IT"),
    ("INFY.NS", "Infosys", "IT"),
    ("WIPRO.NS", "Wipro", "IT"),
    ("HCLTECH.NS", "HCL Technologies", "IT"),
    ("TECHM.NS", "Tech Mahindra", "IT"),
    # Banking (6)
    ("HDFCBANK.NS", "HDFC Bank", "Banking"),
    ("ICICIBANK.NS", "ICICI Bank", "Banking"),
    ("SBIN.NS", "State Bank of India", "Banking"),
    ("AXISBANK.NS", "Axis Bank", "Banking"),
    ("KOTAKBANK.NS", "Kotak Mahindra Bank", "Banking"),
    ("INDUSINDBK.NS", "IndusInd Bank", "Banking"),
    # Auto (3)
    ("MARUTI.NS", "Maruti Suzuki", "Auto"),
        ("TMPV.NS", "Tata Motors Passenger Vehicles", "Auto"),
    ("M&M.NS", "Mahindra & Mahindra", "Auto"),
    # Energy and power (3)
    ("RELIANCE.NS", "Reliance Industries", "Energy"),
    ("ONGC.NS", "ONGC", "Energy"),
    ("NTPC.NS", "NTPC", "Energy"),
    # FMCG (3)
    ("ITC.NS", "ITC", "FMCG"),
    ("HINDUNILVR.NS", "Hindustan Unilever", "FMCG"),
    ("NESTLEIND.NS", "Nestle India", "FMCG"),
    # Finance (2)
    ("BAJFINANCE.NS", "Bajaj Finance", "Finance"),
    ("BAJAJFINSV.NS", "Bajaj Finserv", "Finance"),
    # Pharma (2)
    ("SUNPHARMA.NS", "Sun Pharma", "Pharma"),
    ("DRREDDY.NS", "Dr Reddy's", "Pharma"),
    # Metals (2)
    ("TATASTEEL.NS", "Tata Steel", "Metals"),
    ("JSWSTEEL.NS", "JSW Steel", "Metals"),
    # Infra and cement (2)
    ("LT.NS", "Larsen & Toubro", "Infra"),
    ("ULTRACEMCO.NS", "UltraTech Cement", "Cement"),
    # Telecom (1)
    ("BHARTIARTL.NS", "Bharti Airtel", "Telecom"),
    # Consumer (1)
    ("TITAN.NS", "Titan", "Consumer"),
    # Index
    (INDEX, "NIFTY 50", "Index"),
]