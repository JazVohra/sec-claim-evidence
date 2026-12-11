import requests, time, os

os.makedirs("data/raw", exist_ok=True)

# SEC asks for a user agent with contact info
UA = {"User-Agent": "IS4200 course project admin@example.com"}

filings = [
    ("NVDA", 1045810, "0001045810-24-000029", "nvda-20240128.htm", "FY2024"),
    ("NVDA", 1045810, "0001045810-25-000023", "nvda-20250126.htm", "FY2025"),
    ("INTC", 50863, "0000050863-24-000010", "intc-20231230.htm", "FY2023"),
    ("INTC", 50863, "0000050863-25-000009", "intc-20241228.htm", "FY2024"),
    ("AAPL", 320193, "0000320193-23-000106", "aapl-20230930.htm", "FY2023"),
    ("AAPL", 320193, "0000320193-24-000123", "aapl-20240928.htm", "FY2024"),
    ("AMD", 2488, "0000002488-24-000012", "amd-20231230.htm", "FY2023"),
    ("AMD", 2488, "0000002488-25-000012", "amd-20241228.htm", "FY2024"),
    ("COST", 909832, "0000909832-23-000042", "cost-20230903.htm", "FY2023"),
    ("COST", 909832, "0000909832-24-000049", "cost-20240901.htm", "FY2024"),
    ("TGT", 27419, "0000027419-24-000032", "tgt-20240203.htm", "FY2023"),
    ("TGT", 27419, "0000027419-25-000018", "tgt-20250201.htm", "FY2024"),
    ("NKE", 320187, "0000320187-23-000039", "nke-20230531.htm", "FY2023"),
    ("NKE", 320187, "0000320187-24-000044", "nke-20240531.htm", "FY2024"),
    ("SBUX", 829224, "0000829224-23-000058", "sbux-20231001.htm", "FY2023"),
    ("SBUX", 829224, "0000829224-24-000057", "sbux-20240929.htm", "FY2024"),
]

for tick, cik, acc, doc, fy in filings:
    out = "data/raw/%s_10-K_%s.htm" % (tick, fy)
    if os.path.exists(out):
        continue
    url = "https://www.sec.gov/Archives/edgar/data/%d/%s/%s" % (cik, acc.replace("-", ""), doc)
    r = requests.get(url, headers=UA)
    print(out, r.status_code, len(r.text))
    open(out, "w").write(r.text)
    time.sleep(0.5)
