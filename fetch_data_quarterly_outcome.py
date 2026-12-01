from pathlib import Path
import wrds


# Output directory for data files
out_dir = Path(__file__).resolve().parent / "data"
out_dir.mkdir(exist_ok=True)

# WRDS connection
db = wrds.Connection()

# dates to pull, quarterly (end of quarter)
dates = """
    '2004-03-31','2004-06-30','2004-09-30','2004-12-31',
    '2005-03-31','2005-06-30','2005-09-30','2005-12-31',
    '2006-03-31','2006-06-30','2006-09-30','2006-12-31',
    '2007-03-31','2007-06-30','2007-09-30','2007-12-31',
    '2008-03-31','2008-06-30','2008-09-30','2008-12-31',
    '2009-03-31','2009-06-30','2009-09-30','2009-12-31',
    '2023-03-31','2023-06-30','2023-09-30','2023-12-31',
    '2024-03-31','2024-06-30','2024-09-30','2024-12-31',
    '2025-03-31','2025-06-30','2025-09-30','2025-12-31'
"""

# Net income, year to date
riad = db.raw_sql(f"""
    SELECT
        bank_all.wrds_call_riad_1.rssd9001                          AS bank_id,
        CAST(bank_all.wrds_call_riad_1.rssd9999 AS TEXT)            AS report_date,
        CAST(bank_all.wrds_call_riad_1.rssdsubmissiondate AS TEXT)  AS submission_date,
        bank_all.wrds_call_riad_1.riad4340

    FROM bank_all.wrds_call_riad_1

    WHERE bank_all.wrds_call_riad_1.rssd9999 IN ({dates})
""")


# Total assets + equity, domestic offices
rcon = db.raw_sql(f"""
    SELECT
        bank_all.wrds_call_rcon_2.rssd9001                          AS bank_id,
        CAST(bank_all.wrds_call_rcon_2.rssd9999 AS TEXT)            AS report_date,
        CAST(bank_all.wrds_call_rcon_2.rssdsubmissiondate AS TEXT)  AS submission_date,
        bank_all.wrds_call_rcon_2.rcon2170,
        bank_all.wrds_call_rcon_2.rcon3210

    FROM bank_all.wrds_call_rcon_2

    WHERE bank_all.wrds_call_rcon_2.rssd9999 IN ({dates})
""")

# Total assets + equity, consolidated (031 filers)
rcfd = db.raw_sql(f"""
    SELECT
        bank_all.wrds_call_rcfd_2.rssd9001                          AS bank_id,
        CAST(bank_all.wrds_call_rcfd_2.rssd9999 AS TEXT)            AS report_date,
        CAST(bank_all.wrds_call_rcfd_2.rssdsubmissiondate AS TEXT)  AS submission_date,
        bank_all.wrds_call_rcfd_2.rcfd2170,
        bank_all.wrds_call_rcfd_2.rcfd3210

    FROM bank_all.wrds_call_rcfd_2

    WHERE bank_all.wrds_call_rcfd_2.rssd9999 IN ({dates})
""")

keys = ["bank_id", "report_date", "submission_date"]
parts = []
for p in (rcfd, rcon, riad):          # sorted table order, same as pull()
    p["report_date"] = p["report_date"].str[:10]
    parts.append(p.drop_duplicates(keys, keep="last"))

quarterly = parts[0].merge(parts[1], on=keys, how="outer").merge(parts[2], on=keys, how="outer")
quarterly = quarterly.sort_values(keys).reset_index(drop=True)

quarterly.to_csv(out_dir / "quarterly.csv", index=False)
print(f"Saved {len(quarterly)} rows to {out_dir / 'quarterly.csv'}")