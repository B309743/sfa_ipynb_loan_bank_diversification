from pathlib import Path
import wrds


# Output directory for data files
out_dir = Path(__file__).resolve().parent / "data"
out_dir.mkdir(exist_ok=True)

# WRDS connection
db = wrds.Connection()

# cross section data is used for:
# regression analysis: variables that contributes to the dependent variable (z-score)
# loan distribution analysis
# hence, we will only take the data by end of period only:

dates = """
    '2003-12-31','2006-12-31','2022-12-31'
"""


# checking columns in the database, to see which tables contain the variables we need

columns = db.raw_sql("""
    SELECT table_name, column_name
    FROM information_schema.columns
    WHERE table_schema = 'bank_all'
      AND table_name LIKE 'wrds_call_%%'
      AND column_name IN (
        'rssd9017','rssd9200',
        'rcon2170','rcfd2170','rcon3210','rcfd3210',
        'rcon2122','rcfd2122','rcon2200',
        'rcon1415','rconf158','rconf159','rcon1420','rcon1797','rcon5367','rcon5368',
        'rcon1460','rcon1480','rconf160','rconf161',
        'rcon1590','rcon1766','rcon1763','rcon1764',
        'rconb538','rconb539','rcon2011','rconk137','rconk207',
        'rcfd1415','rcfdf158','rcfdf159','rcfd1420','rcfd1797','rcfd5367','rcfd5368',
        'rcfd1460','rcfd1480','rcfdf160','rcfdf161',
        'rcfd1590','rcfd1763','rcfd1764',
        'rcfdb538','rcfdb539','rcfd2011','rcfdk137','rcfdk207',
        'rcon0081','rcfd0081','rcon0071','rcfd0071',
        'rcon1754','rcfd1754','rcon1773','rcfd1773'
      )
    ORDER BY column_name, table_name
""")

# columns.to_csv(out_dir / "columns.csv", index=False)
# print(f"Saved {len(columns)} rows to {out_dir / 'columns.csv'}")


# cols = columns.loc[columns["table_name"] == "wrds_call_rcon_1", "column_name"].tolist()
# print(cols)   
# ['rcon0071', 'rcon1590', 'rcon1754', 'rcon1763', 'rcon1764', 'rcon1766', 'rcon1773', 
# 'rcon5367', 'rcon5368', 'rconb538', 'rconf158', 'rconf159', 'rconf160', 'rconf161', 
# 'rconk137', 'rconk207', 'rssd9017', 'rssd9200']

rcon1 = db.raw_sql(f"""
    SELECT
        bank_all.wrds_call_rcon_1.rssd9001                          AS bank_id,
        CAST(bank_all.wrds_call_rcon_1.rssd9999 AS TEXT)            AS report_date,
        CAST(bank_all.wrds_call_rcon_1.rssdsubmissiondate AS TEXT)  AS submission_date,
        bank_all.wrds_call_rcon_1.rcon0071,
        bank_all.wrds_call_rcon_1.rcon1590,
        bank_all.wrds_call_rcon_1.rcon1754,
        bank_all.wrds_call_rcon_1.rcon1763,
        bank_all.wrds_call_rcon_1.rcon1764,
        bank_all.wrds_call_rcon_1.rcon1766,
        bank_all.wrds_call_rcon_1.rcon1773,
        bank_all.wrds_call_rcon_1.rcon5367,
        bank_all.wrds_call_rcon_1.rcon5368,
        bank_all.wrds_call_rcon_1.rconb538,
        bank_all.wrds_call_rcon_1.rconf158,
        bank_all.wrds_call_rcon_1.rconf159,
        bank_all.wrds_call_rcon_1.rconf160,
        bank_all.wrds_call_rcon_1.rconf161,
        bank_all.wrds_call_rcon_1.rconk137,
        bank_all.wrds_call_rcon_1.rconk207,
        bank_all.wrds_call_rcon_1.rssd9017,
        bank_all.wrds_call_rcon_1.rssd9200
    FROM bank_all.wrds_call_rcon_1
    WHERE bank_all.wrds_call_rcon_1.rssd9999 IN ({dates})
""")

# cols = columns.loc[columns["table_name"] == "wrds_call_rcon_2", "column_name"].tolist()
# print(cols)   

#['rcon0081', 'rcon1415', 'rcon1420', 'rcon1460', 'rcon1480', 'rcon1797', 'rcon2011', 'rcon2122', 'rcon2170', 
# 'rcon2200', 'rcon3210', 'rconb539', 'rssd9017', 'rssd9200']

rcon2 = db.raw_sql(f"""
    SELECT
        bank_all.wrds_call_rcon_2.rssd9001                          AS bank_id,
        CAST(bank_all.wrds_call_rcon_2.rssd9999 AS TEXT)            AS report_date,
        CAST(bank_all.wrds_call_rcon_2.rssdsubmissiondate AS TEXT)  AS submission_date,
        bank_all.wrds_call_rcon_2.rcon0081,
        bank_all.wrds_call_rcon_2.rcon1415,
        bank_all.wrds_call_rcon_2.rcon1420,
        bank_all.wrds_call_rcon_2.rcon1460,
        bank_all.wrds_call_rcon_2.rcon1480,
        bank_all.wrds_call_rcon_2.rcon1797,
        bank_all.wrds_call_rcon_2.rcon2011,
        bank_all.wrds_call_rcon_2.rcon2122,
        bank_all.wrds_call_rcon_2.rcon2170,
        bank_all.wrds_call_rcon_2.rcon2200,
        bank_all.wrds_call_rcon_2.rcon3210,
        bank_all.wrds_call_rcon_2.rconb539,
        bank_all.wrds_call_rcon_2.rssd9017,
        bank_all.wrds_call_rcon_2.rssd9200
    FROM bank_all.wrds_call_rcon_2
    WHERE bank_all.wrds_call_rcon_2.rssd9999 IN ({dates})
""")

# cols = columns.loc[columns["table_name"] == "wrds_call_rcfd_1", "column_name"].tolist()
# print(cols)   

# ['rcfd0071', 'rcfd0081', 'rcfd1590', 'rcfd1754', 'rcfd1763', 'rcfd1764', 'rcfd1773',
#   'rcfd2011', 'rcfd5367', 'rcfd5368', 'rcfdb538', 'rcfdb539', 'rcfdf158', 'rcfdf159', 
#   'rcfdf160', 'rcfdf161', 'rcfdk137', 'rcfdk207', 'rssd9017', 'rssd9200']

rcfd1 = db.raw_sql(f"""
    SELECT
        bank_all.wrds_call_rcfd_1.rssd9001                          AS bank_id,
        CAST(bank_all.wrds_call_rcfd_1.rssd9999 AS TEXT)            AS report_date,
        CAST(bank_all.wrds_call_rcfd_1.rssdsubmissiondate AS TEXT)  AS submission_date,
        bank_all.wrds_call_rcfd_1.rcfd0071,
        bank_all.wrds_call_rcfd_1.rcfd0081,
        bank_all.wrds_call_rcfd_1.rcfd1590,
        bank_all.wrds_call_rcfd_1.rcfd1754,
        bank_all.wrds_call_rcfd_1.rcfd1763,
        bank_all.wrds_call_rcfd_1.rcfd1764,
        bank_all.wrds_call_rcfd_1.rcfd1773,
        bank_all.wrds_call_rcfd_1.rcfd2011,
        bank_all.wrds_call_rcfd_1.rcfd5367,
        bank_all.wrds_call_rcfd_1.rcfd5368,
        bank_all.wrds_call_rcfd_1.rcfdb538,
        bank_all.wrds_call_rcfd_1.rcfdb539,
        bank_all.wrds_call_rcfd_1.rcfdf158,
        bank_all.wrds_call_rcfd_1.rcfdf159,
        bank_all.wrds_call_rcfd_1.rcfdf160,
        bank_all.wrds_call_rcfd_1.rcfdf161,
        bank_all.wrds_call_rcfd_1.rcfdk137,
        bank_all.wrds_call_rcfd_1.rcfdk207,
        bank_all.wrds_call_rcfd_1.rssd9017,
        bank_all.wrds_call_rcfd_1.rssd9200
    FROM bank_all.wrds_call_rcfd_1
    WHERE bank_all.wrds_call_rcfd_1.rssd9999 IN ({dates})
""")

# cols = columns.loc[columns["table_name"] == "wrds_call_rcfd_2", "column_name"].tolist()
# print(cols)   

# ['rcfd1420', 'rcfd1460', 'rcfd1797', 'rcfd2122', 'rcfd2170', 'rcfd3210', 'rssd9017', 'rssd9200']

rcfd2 = db.raw_sql(f"""
    SELECT
        bank_all.wrds_call_rcfd_2.rssd9001                          AS bank_id  ,
        CAST(bank_all.wrds_call_rcfd_2.rssd9999 AS TEXT)            AS report_date,
        CAST(bank_all.wrds_call_rcfd_2.rssdsubmissiondate AS TEXT)  AS submission_date,
        bank_all.wrds_call_rcfd_2.rcfd1420,
        bank_all.wrds_call_rcfd_2.rcfd1460,
        bank_all.wrds_call_rcfd_2.rcfd1797,
        bank_all.wrds_call_rcfd_2.rcfd2122,
        bank_all.wrds_call_rcfd_2.rcfd2170,
        bank_all.wrds_call_rcfd_2.rcfd3210,
        bank_all.wrds_call_rcfd_2.rssd9017,
        bank_all.wrds_call_rcfd_2.rssd9200
    FROM bank_all.wrds_call_rcfd_2
    WHERE bank_all.wrds_call_rcfd_2.rssd9999 IN ({dates})
""")
keys = ["bank_id", "report_date", "submission_date"]
id_cols = ["rssd9017", "rssd9200"]          # bank name & state: in every table, keep once

parts = []
for i, p in enumerate((rcon1, rcon2, rcfd1, rcfd2)):   # rcon1 first: nearly every bank files it, so ids are kept
    p["report_date"] = p["report_date"].str[:10]
    if i > 0:
        p = p.drop(columns=id_cols)
    parts.append(p.drop_duplicates(keys, keep="last"))

cross_section = parts[0]
for p in parts[1:]:
    cross_section = cross_section.merge(p, on=keys, how="outer")

cross_section = cross_section.sort_values(keys).reset_index(drop=True)


cross_section.to_csv(out_dir / "cross_section.csv", index=False)
print(f"Saved {len(cross_section)} rows to {out_dir / 'cross_section.csv'}")