# Loan Bank Diversification vs Bank Stability

## 1. Introduction

Does the average of bank stability differ across loan-diversification groups, and does the difference vary across periods: pre-crisis, during the financial crisis and the recent period? Is loan diversification associated with bank stability (measured by ln(Z-score)) after adding other bank characteristics? Does this association vary across periods? **These are the questions this Python notebook will try to address.**

**Research Questions**

| Research question | Method |
|---|---|
| **RQ1.** Does the bank stability ln(Z) mean differ accros diversification quartiles and does the pattern change between period | One-way ANOVA (Welch ANOVA as a check, Bonferroni pairwise comparisons (section 5.1)|
| **RQ2.** Is loan diversification (Div) associated with bank stability, ln (Z) after controlling for size, liquidity, deposit share and region? | Multiple Regression: Model 1 (Div only); Model 2 (Div + Control), fitted per period (Section 5.2)|
| **RQ2b.** Does the loan diversification-ln(Z) association differ between period, especially in the 2007-2009 crisis| Pooled regression with diversification x period interaction, t-test and partial F-test (Section 5.1) |


**Structure.**

1. Introduction
2. Brief Data Explanation
    - 2.1 Quarterly Data
    - 2.2 Cross-Section Data
3. Data Preprocessing
    - 3.0 Some Predefinitions
    - 3.1 Recent Filing: use each bank's most recent filing for each reporting quarter
    - 3.2 Use RCFD numbers for banks with foreign offices and RCON for others
    - 3.3 Bank Stability Measurement (Z-Score)
        - 3.3.1 Calculate Quarterly Income and ROA
        - 3.3.2 Z-Score Calculation
    - 3.4 Cross-Sectional Data: Loan-Mix Distribution and Other Bank Characteristics
        - 3.4.1 Loan-Mix Distribution
        - 3.4.2 Bank Profile
    - 3.5 Filter Data
    - 3.6 Clean Data
    - 3.7 ANOVA Conditions: normality (Q–Q plots) and equal spread (quartile SDs)
4. Exploratory Data Analysis
    - 4.1 Descriptive Statistics
    - 4.2 Distribution of Z-Score and ln(Z-Score)
    - 4.3 Loan Mix and Diversification
    - 4.4 Stability by Diversification Quartile
    - 4.5 Correlation for Variables in Linear Regression
5. Analysis
    - 5.1 One-Way ANOVA of ln(Z) by Diversification Quartile
        - 5.1.1 One-Way ANOVA (pre-crisis, crisis, recent)
        - 5.1.2 Welch ANOVA (check)
        - 5.1.3 Which Quartiles Differ? Bonferroni Pairwise Comparisons
        - 5.1.4 Mean Plot
    - 5.2 Multiple Regression of ln(Z) on Diversification and Controls
        - 5.2.1 Tests for the Multiple Regression (Model 1 and Model 2)
        - 5.2.2 Diagnostics
        - 5.2.3 Linearity Check
        - 5.2.4 Unusual Observations: Outliers, High Leverage, Influential Banks
    - 5.3 Is the Diversification Slope Different in the Crisis? (interaction model)
6. Summary of All the Tests

**Period.**

|Period| Stability ln(Z) measured over | Loan-mix distribution and other controls measured at|
|---|---|---|
| Pre-crisis | 2004-2006| Q4 2003|
| Crisis | 2007-2009 | Q4 2006 |
| Recent | 2023-2025 | Q4 2022 |


```python
from matplotlib.lines import Line2D

BLUE, GREY = "#1f5fa8", "#333333"
GAP = 0.9  # width of the gap between 2010 and 2022

def pos(yr):
    # We shorten the years 2010-2022 so the three periods fit on one axis
    return yr - 2003 if yr <= 2010 else 7 + GAP + (yr - 2022)

fig, ax = plt.subplots(figsize=(13, 4.0))
ax.set_xlim(-0.4, pos(2026) + 0.4)
ax.set_ylim(-1.0, 1.0)
ax.axis("off")

# Time axis, broken between 2010 and 2022
y0 = 0
ax.plot([pos(2003), pos(2010) + 0.25], [y0, y0], color=GREY, lw=1.4)
ax.plot([pos(2022) - 0.25, pos(2026)], [y0, y0], color=GREY, lw=1.4)
for xb in (pos(2010) + 0.3, pos(2022) - 0.3):
    ax.plot([xb - 0.06, xb + 0.06], [-0.08, 0.08], color=GREY, lw=1.4)

# Tick marks at the start of each year, year labels in the middle
for yr in list(range(2003, 2011)) + list(range(2022, 2027)):
    ax.plot([pos(yr)] * 2, [-0.05, 0.05], color=GREY, lw=1)
for yr in list(range(2003, 2010)) + list(range(2022, 2026)):
    ax.text(pos(yr + 0.5), -0.17, str(yr), ha="center", va="top", fontsize=10, color=GREY)

# The three 12-quarter windows used to compute Z
yl = 0.14
periods = [(2004, 2007, "Pre-crisis\n2004Q1–2006Q4\nn = 7,267"),
           (2007, 2010, "Crisis\n2007Q1–2009Q4\nn = 6,821"),
           (2023, 2026, "Recent\n2023Q1–2025Q4\nn = 4,259")]
for a, b, lab in periods:
    ax.plot([pos(a) + 0.04, pos(b) - 0.04], [yl, yl], color=BLUE, lw=5, solid_capstyle="butt")
    ax.text((pos(a) + pos(b)) / 2, yl + 0.12, lab, ha="center", va="bottom",
            fontsize=10, color=BLUE, linespacing=1.3)

# Dates at which we measure loan mix and controls
snaps = [(2004, "31 Dec 2003 (2003Q4)"), (2007, "31 Dec 2006 (2006Q4)"), (2023, "31 Dec 2022 (2022Q4)")]
for yr, lab in snaps:
    ax.plot(pos(yr), y0, marker="x", ms=11, mew=2.4, color="black", zorder=5)
    ax.text(pos(yr), -0.55, lab + "\npredictors measured", ha="center", va="top",
            fontsize=9.5, color=GREY, linespacing=1.3)
    ax.annotate("", xy=(pos(yr), -0.1), xytext=(pos(yr), -0.5),
                arrowprops=dict(arrowstyle="-", color="#999999", lw=0.8, ls=":"))


handles = [Line2D([], [], color=BLUE, lw=5),
           Line2D([], [], color="black", marker="x", ls="", ms=9, mew=2.2)]
labels = [r"$\bf{Outcome\ data:}$ ln(Z), Z = (ROA + CAR) / SD(ROA) over 12 quarters",
          r"$\bf{Predictor\ data:}$ Loan diversification, ln(assets), liquidity (%), deposit share (%), region"]
fig.legend(handles, labels, loc="lower center", ncol=1, frameon=False, fontsize=11,
           bbox_to_anchor=(0.5, 0.04))
plt.subplots_adjust(top=0.9, bottom=0.28, left=0.02, right=0.98)
save_fig(fig, "figure_1_data_structure")
```


    
![png](README_files/README_2_0.png)
    





    PosixPath('output/figures/figure_1_data_structure.png')



## 2. Brief Data Explanation



Data are taken from the **Bank Regulatory** database on [Wharton Research Data Services (WRDS)](https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/vendor-partner-bank-regulatory), specifically the **Call Report** files.Call Reports, or **Consolidated Reports of Condition and Income** are *quarter-end* regulatory filings for banks in United States that are insured by Federal Deposit Insurance Corporation (FDIC).

Data are taken via Python scripts (`fetch_data_quarterly.py` and `fetch_data_cross-section.py`) and stored in the `data` folder in this GitHub repository, as of 20 Nov 2026. 

**Citation.**
> Wharton Research Data Services (WRDS). *Bank Regulatory – Call Reports* (FFIEC 031/041/051). Retrieved 20 November 2026 from https://wrds.wharton.upenn.edu.

### 2.1. Quarterly Data

**What is this data used for?**
We use this data to calculate the Z-score: quarterly ROA, the capital ratio (CAR) and the standard deviation of ROA over each period's 12 quarters.

**Variables in the data**
Call Report item definitions: [source](https://www.bankregreports.com/call-report-codes)
* `bank_id`: unique bank identifier (RSSD ID)
* `report_date`: quarter-end reporting date
* `submission_date`: date the Call Report was submitted (amended filings have a later date)
* `rcfd2170` / `rcon2170`: total assets
* `rcfd3210` / `rcon3210`: total equity capital
* `riad4340`: net income, year to date (resets every Q1)

RCFD items include foreign offices (filed by FFIEC 031 banks); RCON items cover domestic offices only. Section 3.2 explains which one we use.


```python
import pandas as pd
import warnings
import matplotlib.pyplot as plt
warnings.filterwarnings("ignore", message=".*ChainedAssignmentError.*")

quarterly = pd.read_csv("data/quarterly.csv")

print(" Quarterly data: shape ".center(64, "="))
print(f"quarterly:     {len(quarterly):>8,} rows, {quarterly['bank_id'].nunique():,} banks, "
      f"{quarterly['report_date'].nunique()} quarter-ends\n")

print(" Quarterly data: first 5 rows ".center(64, "="))
display(quarterly.head(5))


```

    ==================== Quarterly data: shape =====================
    quarterly:      251,690 rows, 9,616 banks, 36 quarter-ends
    
    ================= Quarterly data: first 5 rows =================



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>bank_id</th>
      <th>report_date</th>
      <th>submission_date</th>
      <th>rcfd2170</th>
      <th>rcfd3210</th>
      <th>rcon2170</th>
      <th>rcon3210</th>
      <th>riad4340</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>37</td>
      <td>2004-03-31</td>
      <td>2005-08-17 18:46:16</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>81219.0</td>
      <td>13355.0</td>
      <td>175</td>
    </tr>
    <tr>
      <th>1</th>
      <td>37</td>
      <td>2004-06-30</td>
      <td>2005-08-19 18:43:53</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>81816.0</td>
      <td>13432.0</td>
      <td>348</td>
    </tr>
    <tr>
      <th>2</th>
      <td>37</td>
      <td>2004-09-30</td>
      <td>2005-08-21 12:15:26</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>80657.0</td>
      <td>13611.0</td>
      <td>527</td>
    </tr>
    <tr>
      <th>3</th>
      <td>37</td>
      <td>2004-12-31</td>
      <td>2005-08-24 00:57:08</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>78534.0</td>
      <td>13705.0</td>
      <td>717</td>
    </tr>
    <tr>
      <th>4</th>
      <td>37</td>
      <td>2005-03-31</td>
      <td>2005-08-30 15:36:01</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>79758.0</td>
      <td>13877.0</td>
      <td>173</td>
    </tr>
  </tbody>
</table>
</div>


### 2.2 Cross-Section Data

**What's this data used for?**
We use this data to calculate the loan mix and the other bank characteristics (the controls). We take one snapshot per period, at the year-end just before the stability window opens: 2003Q4 for the pre-crisis period (2004–2006), 2006Q4 for the crisis (2007–2009) and 2022Q4 for the recent period (2023–2025).

**Variable Explanation of the data**

**Loan-mix distribution**


```python
cross_section = pd.read_csv("data/cross_section.csv")

print(" Cross-section data: shape ".center(64, "="))
print(f"cross_section: {len(cross_section):>8,} rows, {cross_section['bank_id'].nunique():,} banks")

print(" Cross-section data: first 5 rows ".center(64, "="))
display(cross_section.head(5))

print(" Fillings and Unique banks by report date ".center(64, "="))
display(cross_section.groupby("report_date")["bank_id"].agg(filings="size", banks="nunique"))
```

    ================== Cross-section data: shape ===================
    cross_section:   21,768 rows, 9,472 banks
    =============== Cross-section data: first 5 rows ===============



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>bank_id</th>
      <th>report_date</th>
      <th>submission_date</th>
      <th>rcon0071</th>
      <th>rcon1590</th>
      <th>rcon1754</th>
      <th>rcon1763</th>
      <th>rcon1764</th>
      <th>rcon1766</th>
      <th>rcon1773</th>
      <th>...</th>
      <th>rcfdf160</th>
      <th>rcfdf161</th>
      <th>rcfdk137</th>
      <th>rcfdk207</th>
      <th>rcfd1420</th>
      <th>rcfd1460</th>
      <th>rcfd1797</th>
      <th>rcfd2122</th>
      <th>rcfd2170</th>
      <th>rcfd3210</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>37</td>
      <td>2003-12-31</td>
      <td>2005-08-15 03:09:06</td>
      <td>0.0</td>
      <td>168</td>
      <td>22974.0</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>1762.0</td>
      <td>0.0</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>1</th>
      <td>37</td>
      <td>2006-12-31</td>
      <td>2007-01-30 16:55:00</td>
      <td>0.0</td>
      <td>32</td>
      <td>0.0</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>888.0</td>
      <td>27506.0</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>2</th>
      <td>37</td>
      <td>2022-12-31</td>
      <td>2023-01-18 09:55:15</td>
      <td>7810.0</td>
      <td>14</td>
      <td>0.0</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>4612.0</td>
      <td>50548.0</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>3</th>
      <td>242</td>
      <td>2003-12-31</td>
      <td>2005-08-15 03:09:06</td>
      <td>100.0</td>
      <td>2622</td>
      <td>0.0</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>1085.0</td>
      <td>4850.0</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>4</th>
      <td>242</td>
      <td>2006-12-31</td>
      <td>2007-05-15 11:25:16</td>
      <td>100.0</td>
      <td>2744</td>
      <td>0.0</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>1583.0</td>
      <td>8297.0</td>
      <td>...</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
<p>5 rows × 57 columns</p>
</div>


    =========== Fillings and Unique banks by report date ===========



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>filings</th>
      <th>banks</th>
    </tr>
    <tr>
      <th>report_date</th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2003-12-31</th>
      <td>8348</td>
      <td>8348</td>
    </tr>
    <tr>
      <th>2006-12-31</th>
      <td>7922</td>
      <td>7922</td>
    </tr>
    <tr>
      <th>2022-12-31</th>
      <td>5498</td>
      <td>4757</td>
    </tr>
  </tbody>
</table>
</div>


## 3. Data Preprocessing

### 3.0 Some PreDefinition

Some predefined variables:
1. **Period:** date period library for quarterly vs cross-section data.
    1. Min Quarters in each period = 10 quarters.
2. **Loan Types**
3. **State to Region**
4. **Quartiles**


```python
# import libraries
import numpy as np 
from pathlib import Path
from scipy import stats
# Period
MD = ("03-31", "06-30", "09-30", "12-31")
quarters = lambda y0: [f"{y}-{m}" for y in range(y0, y0 + 3) for m in MD]
# period: (date of the loan mix and controls, the 12 quarter-ends of the Z-score)
PERIODS = {"2004-06 Pre-crisis": ("2003-12-31", quarters(2004)),
           "2007-09 Crisis":     ("2006-12-31", quarters(2007)),
           "2023-25 Recent":     ("2022-12-31", quarters(2023))}
P = list(PERIODS)

MIN_QUARTERS = 10

# Loan Types
TYPES = ["CRE", "Residential", "Agricultural", "C&I", "Consumer", "Other"]

# State to Region Mapping. Source = https://www2.census.gov/geo/pdfs/maps-data/maps/reference/us_regdiv.pdf
REGIONS = {"Northeast": "CT ME MA NH RI VT NJ NY PA",
           "Midwest":   "IL IN MI OH WI IA KS MN MO NE ND SD",
           "South":     "DE DC FL GA MD NC SC VA WV AL KY MS TN AR LA OK TX",
           "West":      "AZ CO ID MT NV NM UT WY AK CA HI OR WA"}
STATE_TO_REGION = {s: r for r, states in REGIONS.items() for s in states.split()}

# Linear Regression Independent Variables 
CONTROLS = ["log_assets", "liquidity", "deposit_share"]   # numeric controls; region added as C(region)

# Quartiles
QUARTILES = ["Q1 (least)", "Q2", "Q3", "Q4 (most)"]


# Save tables and figures to the `output` directory
from tex_tables import df_to_tex   # house-style LaTeX tables (tex_tables.py, same folder)

PROCESSED = Path("output/data")      # CSV for each report table
TEX = Path("output/tex")             # LaTeX version (tex_tables.py house style)
FIGURES = Path("output/figures")     # PNG at 300 dpi

COLORS = dict(zip(P, ["#4C72B0", "#C44E52", "#55A868"]))   # one colour per period, used by every figure

def save_table(table, name, decimals=3, caption=None, label=None, notes=None,
               show_tex=False, **tex_options):
    """Display a table (rounded) and save it at full precision to output/data/<name>.csv.
    With a caption, also write a LaTeX version to output/tex/<name>.tex
    (use \\input{tex/<name>} in Overleaf). Extra options go to df_to_tex,
    e.g. index_header="Step", panels=True, size="footnotesize", appendix="A5"."""
    PROCESSED.mkdir(parents=True, exist_ok=True)
    table.to_csv(PROCESSED / f"{name}.csv")
    display(table.round(decimals))
    if caption is None:
        return PROCESSED / f"{name}.csv"
    tex = df_to_tex(table, caption=caption, label=label or f"tab:{name}", notes=notes,
                    decimals=decimals, out=TEX / f"{name}.tex", **tex_options)
    if show_tex:
        print(tex)
    return TEX / f"{name}.tex"

def save_fig(fig, name, dpi=300):
    """Save a figure to output/figures/<name>.png, then show it."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / f"{name}.png"
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.show()
    return path
```

### 3.1 Recent Filling: Use each bank’s most recent filing for each reporting quarter

A bank can amend its Call Report; in the data, the bank will appear more than once for the same `report_date`. The amended report with the latest `submission_date` will replace the previous one. 


```python
# quarterly data -> name changed to 'bank_quarters'
## quarter: data will be use to count ROA volatility for Z-Score, etc.

bank_quarters = quarterly.copy()
bank_quarters = bank_quarters.sort_values(["bank_id","report_date","submission_date"])
bank_quarters = bank_quarters.drop_duplicates(["bank_id","report_date"], keep="last").drop(columns="submission_date")

# cross data -> name changed to 'bank_periods'
## period: data will be use to count loan mix (HHI), controls, etc.

bank_periods = cross_section.copy()
bank_periods = bank_periods.sort_values(["bank_id","report_date","submission_date"])
bank_periods = bank_periods.drop_duplicates(["bank_id","report_date"], keep="last").drop(columns="submission_date")

amend_data_before_after = pd.DataFrame({"Original data rows": [len(quarterly), len(cross_section)],
                          "Rows retained": [len(bank_quarters), len(bank_periods)]},
                         index=["quarterly", "cross_section"])
amend_data_before_after["Amended rows removed"] = amend_data_before_after["Original data rows"] - amend_data_before_after["Rows retained"]
save_table(amend_data_before_after, "table_A1_amended_filings", decimals=0,
           caption="Amended filings replaced by the latest submission", label="app:A1", appendix="A1")
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Original data rows</th>
      <th>Rows retained</th>
      <th>Amended rows removed</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>quarterly</th>
      <td>251690</td>
      <td>241675</td>
      <td>10015</td>
    </tr>
    <tr>
      <th>cross_section</th>
      <td>21768</td>
      <td>21027</td>
      <td>741</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_A1_amended_filings.tex')



### 3.2 Use RCFD numbers for Banks with Foreign Office and RCON for others.

Banks with foreign offices are required to file FFIEC 031, and their data are reflected in variables with RCFD prefixes. Other banks file FFIEC 041/051, which correspond to variables with RCON prefixes. 

Consequently, the same variable (for example, ‘Total Assets’) appears under two columns: RCON2170 and RCFD2170.


```python
bank_quarters["has_rcfd_assets"] = bank_quarters["rcfd2170"].notna()
bank_quarters["assets"] = np.where(bank_quarters["has_rcfd_assets"], bank_quarters["rcfd2170"], bank_quarters["rcon2170"]).astype(float)
bank_quarters["equity"] = np.where(bank_quarters["has_rcfd_assets"], bank_quarters["rcfd3210"], bank_quarters["rcon3210"]).astype(float)

cons = bank_periods["rcfd2170"].notna()
filer_type = (bank_periods.assign(has_rcfd_assets=cons).groupby("report_date")["has_rcfd_assets"]
              .agg(**{"031 filers (RCFD)": "sum", "Share (%)": lambda s: 100 * s.mean()}))
save_table(filer_type, "table_A1_filer_type", decimals=1,
           caption="Banks filing consolidated (031) reports at each start date", label="app:A1_filer_type")
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>031 filers (RCFD)</th>
      <th>Share (%)</th>
    </tr>
    <tr>
      <th>report_date</th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2003-12-31</th>
      <td>128</td>
      <td>1.5</td>
    </tr>
    <tr>
      <th>2006-12-31</th>
      <td>116</td>
      <td>1.5</td>
    </tr>
    <tr>
      <th>2022-12-31</th>
      <td>83</td>
      <td>1.7</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_A1_filer_type.tex')



### 3.3 Bank Stability Measurement (Z-Score)

Following other studies, we use Z-score to measure bank financial stability <sup>1,2</sup>. The Z-score is a standard proxy for bank-level financial stability ([Shim, 2019](https://doi.org/10.1016/j.jbankfin.2019.04.006); [Boyd and De Nicolo, 2005](https://www.jstor.org/stable/3694928)<sup>2</sup> ).

For each bank *i* and period *p*, we compute

$$\text{Bank Z-Score}_{i,p} = \frac{\text{ROA}_{i,T} + \text{CAR}_{i,T}}{\sigma(\text{ROA})_{i,p}},$$

where ROA is return on assets, CAR is the ratio of equity to total assets,<sup>3</sup> both taken in the last quarter *T* of the period, and σ(ROA) is the standard deviation of quarterly ROA over the period's twelve quarters (at least 10 valid).<sup>4</sup> 

> **A higher Z-score indicates greater stability.**

---
<sup>1</sup> The Z-score is based on Roy's (1952) safety-first approach, which measures how far returns are from a level that could lead to financial failure. For banks, this level is reached when losses exceed their equity.

<sup>2</sup> Reference: The Oxford Handbook of Banking, 4th Edition, p. 289.

<sup>3</sup> CAR refers to the equity-to-total-assets ratio

<sup>4</sup> We use one fixed 12-quarter window per period (2004–2006, 2007–2009, 2023–2025), not a rolling window.

#### 3.3.1      Calculate Quarterly Income and ROA

$$ \text{ROA} = \frac{\text{Net Income}}{\text{Total Assets}} \times 100 $$

* Net income (`RIAD4340`) is reported year to date. Therefore, current quarterly income is the YTD value minus the previous quarter in the same year; Q1 does not need to be processed. 

* If the previous quarter's data is missing, the quarterly net income should be set to missing rather than subtracting zero.


```python
# check code

# select one bank id
#bank_quarters["bank_id"].drop_duplicates().head(10)
#print(bank_quarters.loc[bank_quarters["bank_id"] == 457, ["report_date", "assets", "equity"]].sort_values("report_date").head(10))


# >> result 
#     report_date   assets  equity
# 169  2004-03-31  24775.0  2685.0
# 170  2004-06-30  25422.0  2762.0
# 171  2004-09-30  26105.0  2871.0
# 172  2004-12-31  27079.0  2891.0
# 173  2005-03-31  26981.0  3036.0
# 174  2005-06-30  26897.0  2955.0
# 175  2005-09-30  28292.0  3049.0
# 176  2005-12-31  28773.0  3239.0
# 177  2006-03-31  27685.0  2635.0
# 178  2006-06-30  28814.0  2629.0

# bank_quarters["year"] = bank_quarters["report_date"].str[:4].astype(int)
# bank_quarters["qtr"] = bank_quarters["report_date"].str[5:7].astype(int) // 3
# bank_quarters = bank_quarters.sort_values(["bank_id", "report_date"]).reset_index(drop=True)

# print(bank_quarters.loc[bank_quarters["bank_id"] == 457, ["report_date", "year", "qtr", "assets", "equity"]].head(10))

# >> result 
# report_date  year  qtr   assets  equity
# 157  2004-03-31  2004    1  24775.0  2685.0
# 158  2004-06-30  2004    2  25422.0  2762.0
# 159  2004-09-30  2004    3  26105.0  2871.0
# 160  2004-12-31  2004    4  27079.0  2891.0
# 161  2005-03-31  2005    1  26981.0  3036.0
# 162  2005-06-30  2005    2  26897.0  2955.0
# 163  2005-09-30  2005    3  28292.0  3049.0
# 164  2005-12-31  2005    4  28773.0  3239.0
# 165  2006-03-31  2006    1  27685.0  2635.0
# 166  2006-06-30  2006    2  28814.0  2629.0

# prev_ytd = bank_quarters.groupby(["bank_id", "year"])["riad4340"].shift(1)
# # print(prev_ytd.head(10)) #The first row for each bank-year has no previous row, so its value is missing (NaN).

# prev_qtr = bank_quarters.groupby(["bank_id", "year"])["qtr"].shift(1)
# bank_quarters["ni_q"] = np.where(bank_quarters["qtr"] == 1, bank_quarters["riad4340"],
#                                   np.where(prev_qtr == bank_quarters["qtr"] - 1, bank_quarters["riad4340"] - prev_ytd, np.nan))
# bank_quarters["roa_q"] = 100 * bank_quarters["ni_q"] / bank_quarters["assets"].where(bank_quarters["assets"] > 0)

# print(bank_quarters.loc[bank_quarters["bank_id"] == 457, ["report_date", "year", "qtr", "riad4340", "ni_q","assets", "roa_q"]].head(10))

# >> result 
# # report_date  year  qtr  riad4340   ni_q   assets     roa_q
# # 157  2004-03-31  2004    1       162  162.0  24775.0  0.653885
# # 158  2004-06-30  2004    2       359  197.0  25422.0  0.774919
# # 159  2004-09-30  2004    3       528  169.0  26105.0  0.647386
# # 160  2004-12-31  2004    4       683  155.0  27079.0  0.572399
# # 161  2005-03-31  2005    1       145  145.0  26981.0  0.537415
# # 162  2005-06-30  2005    2       319  174.0  26897.0  0.646912
# # 163  2005-09-30  2005    3       503  184.0  28292.0  0.650361
# # 164  2005-12-31  2005    4       693  190.0  28773.0  0.660341
# # 165  2006-03-31  2006    1       147  147.0  27685.0  0.530973
# # 166  2006-06-30  2006    2       234   87.0  28814.0  0.301937

```


```python
bank_quarters["year"] = bank_quarters["report_date"].str[:4].astype(int)
bank_quarters["qtr"] = bank_quarters["report_date"].str[5:7].astype(int) // 3
bank_quarters = bank_quarters.sort_values(["bank_id", "report_date"]).reset_index(drop=True)

prev_ytd = bank_quarters.groupby(["bank_id", "year"])["riad4340"].shift(1)
prev_qtr = bank_quarters.groupby(["bank_id", "year"])["qtr"].shift(1)

bank_quarters["ni_q"] = np.where(bank_quarters["qtr"] == 1, bank_quarters["riad4340"],
                                  np.where(prev_qtr == bank_quarters["qtr"] - 1, bank_quarters["riad4340"] - prev_ytd, np.nan))
bank_quarters["roa_q"] = 100 * bank_quarters["ni_q"] / bank_quarters["assets"].where(bank_quarters["assets"] > 0)


# example: one bank's YTD income and the derived quarterly income
print(" Calculation Sample: bank_id = 457 ".center(100, "="))
print(" - quarterly income (ni_q) is derived from YTD income (riad4340) ")
print(" - quarterly ROA (roa_q)    = quarterly income / assets * 100 ")

example = bank_quarters.loc[bank_quarters["bank_id"] == 457]
display(bank_quarters.loc[bank_quarters["bank_id"] == 457, ["bank_id","report_date", "riad4340","qtr","year", "ni_q", "assets","roa_q"]].head(8))

# summary by quarter
print(" Summary by quarter: Bank Count and Mean ROA ".center(100, "="))
print(" - banks         = number of banks reporting in each quarter (count of bank_id)")
print(" - mean_roa      = mean of quarterly ROA (roa_q) in percent")
print(" - quarters relabelled as YYYY-Qn from report_date ")

summary = bank_quarters.groupby("report_date").agg(
    banks=("bank_id", "count"),
    mean_roa=("roa_q", "mean")
).T

summary_display = summary.astype(object)
summary_display.loc["banks"] = summary.loc["banks"].map("{:.0f}".format)
summary_display.loc["mean_roa"] = summary.loc["mean_roa"].map("{:.3f}".format)
summary_display.columns = (
    pd.to_datetime(summary_display.columns)
      .to_period("Q")
      .strftime("%Y-Q%q")
)
display(summary_display)
```

    ================================ Calculation Sample: bank_id = 457 =================================
     - quarterly income (ni_q) is derived from YTD income (riad4340) 
     - quarterly ROA (roa_q)    = quarterly income / assets * 100 



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>bank_id</th>
      <th>report_date</th>
      <th>riad4340</th>
      <th>qtr</th>
      <th>year</th>
      <th>ni_q</th>
      <th>assets</th>
      <th>roa_q</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>157</th>
      <td>457</td>
      <td>2004-03-31</td>
      <td>162</td>
      <td>1</td>
      <td>2004</td>
      <td>162.0</td>
      <td>24775.0</td>
      <td>0.653885</td>
    </tr>
    <tr>
      <th>158</th>
      <td>457</td>
      <td>2004-06-30</td>
      <td>359</td>
      <td>2</td>
      <td>2004</td>
      <td>197.0</td>
      <td>25422.0</td>
      <td>0.774919</td>
    </tr>
    <tr>
      <th>159</th>
      <td>457</td>
      <td>2004-09-30</td>
      <td>528</td>
      <td>3</td>
      <td>2004</td>
      <td>169.0</td>
      <td>26105.0</td>
      <td>0.647386</td>
    </tr>
    <tr>
      <th>160</th>
      <td>457</td>
      <td>2004-12-31</td>
      <td>683</td>
      <td>4</td>
      <td>2004</td>
      <td>155.0</td>
      <td>27079.0</td>
      <td>0.572399</td>
    </tr>
    <tr>
      <th>161</th>
      <td>457</td>
      <td>2005-03-31</td>
      <td>145</td>
      <td>1</td>
      <td>2005</td>
      <td>145.0</td>
      <td>26981.0</td>
      <td>0.537415</td>
    </tr>
    <tr>
      <th>162</th>
      <td>457</td>
      <td>2005-06-30</td>
      <td>319</td>
      <td>2</td>
      <td>2005</td>
      <td>174.0</td>
      <td>26897.0</td>
      <td>0.646912</td>
    </tr>
    <tr>
      <th>163</th>
      <td>457</td>
      <td>2005-09-30</td>
      <td>503</td>
      <td>3</td>
      <td>2005</td>
      <td>184.0</td>
      <td>28292.0</td>
      <td>0.650361</td>
    </tr>
    <tr>
      <th>164</th>
      <td>457</td>
      <td>2005-12-31</td>
      <td>693</td>
      <td>4</td>
      <td>2005</td>
      <td>190.0</td>
      <td>28773.0</td>
      <td>0.660341</td>
    </tr>
  </tbody>
</table>
</div>


    =========================== Summary by quarter: Bank Count and Mean ROA ============================
     - banks         = number of banks reporting in each quarter (count of bank_id)
     - mean_roa      = mean of quarterly ROA (roa_q) in percent
     - quarters relabelled as YYYY-Qn from report_date 



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th>report_date</th>
      <th>2004-Q1</th>
      <th>2004-Q2</th>
      <th>2004-Q3</th>
      <th>2004-Q4</th>
      <th>2005-Q1</th>
      <th>2005-Q2</th>
      <th>2005-Q3</th>
      <th>2005-Q4</th>
      <th>2006-Q1</th>
      <th>2006-Q2</th>
      <th>...</th>
      <th>2023-Q3</th>
      <th>2023-Q4</th>
      <th>2024-Q1</th>
      <th>2024-Q2</th>
      <th>2024-Q3</th>
      <th>2024-Q4</th>
      <th>2025-Q1</th>
      <th>2025-Q2</th>
      <th>2025-Q3</th>
      <th>2025-Q4</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>banks</th>
      <td>8286</td>
      <td>8261</td>
      <td>8219</td>
      <td>8179</td>
      <td>8141</td>
      <td>8083</td>
      <td>5935</td>
      <td>8056</td>
      <td>8019</td>
      <td>8009</td>
      <td>...</td>
      <td>4669</td>
      <td>4640</td>
      <td>4621</td>
      <td>4592</td>
      <td>4571</td>
      <td>4542</td>
      <td>4518</td>
      <td>4476</td>
      <td>4433</td>
      <td>4391</td>
    </tr>
    <tr>
      <th>mean_roa</th>
      <td>0.281</td>
      <td>0.296</td>
      <td>0.313</td>
      <td>0.257</td>
      <td>0.300</td>
      <td>0.315</td>
      <td>0.311</td>
      <td>0.258</td>
      <td>0.268</td>
      <td>0.318</td>
      <td>...</td>
      <td>0.325</td>
      <td>0.272</td>
      <td>0.306</td>
      <td>0.335</td>
      <td>0.321</td>
      <td>0.309</td>
      <td>0.339</td>
      <td>0.379</td>
      <td>0.394</td>
      <td>0.337</td>
    </tr>
  </tbody>
</table>
<p>2 rows × 36 columns</p>
</div>


#### 3.3.2      Z-Score Calculation




```python
zs, nvalid = [], {}
for period, (_, qs) in PERIODS.items():
    w = bank_quarters[bank_quarters["report_date"].isin(qs)]
    n_ok = w.groupby("bank_id")["roa_q"].count()
    nvalid[period] = n_ok.value_counts().sort_index()
    ok = n_ok.index[n_ok >= MIN_QUARTERS]
    last = bank_quarters[(bank_quarters["report_date"] == qs[-1]) & bank_quarters["bank_id"].isin(ok)].set_index("bank_id")
    z = pd.DataFrame({"roa": last["roa_q"],
                      "car": 100 * last["equity"] / last["assets"],
                      "sd_roa": w[w["bank_id"].isin(ok)].groupby("bank_id")["roa_q"].std(ddof=1)})
    z["z"] = (z["roa"] + z["car"]) / z["sd_roa"]
    zs.append(z.dropna().reset_index().assign(period=period))
zdf = pd.concat(zs, ignore_index=True)



print(" Summary of Valid Quarters with >= 10 Quarters ".center(100, "="))
valid_q = pd.DataFrame(nvalid).fillna(0).astype(int).rename_axis("Valid quarters (of 12)")
save_table(valid_q, "table_A3_valid_quarters", decimals=0,
           caption="Banks by number of valid quarterly ROA values (of 12)", label="app:valid_quarter", appendix="A3")

print(" Descriptive Statistics of z-score, roa, car, sd_roa per period ".center(100, "="))
display(zdf.groupby("period")[["roa", "car", "sd_roa", "z"]].median().reindex(P).rename_axis("Median"))

print(" Sample of first 10 data of z-score".center(100, "="))
display(zdf.head(10))
```

    ========================== Summary of Valid Quarters with >= 10 Quarters ===========================



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>2004-06 Pre-crisis</th>
      <th>2007-09 Crisis</th>
      <th>2023-25 Recent</th>
    </tr>
    <tr>
      <th>Valid quarters (of 12)</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>49</td>
      <td>7</td>
      <td>1</td>
    </tr>
    <tr>
      <th>1</th>
      <td>109</td>
      <td>87</td>
      <td>29</td>
    </tr>
    <tr>
      <th>2</th>
      <td>139</td>
      <td>107</td>
      <td>35</td>
    </tr>
    <tr>
      <th>3</th>
      <td>80</td>
      <td>73</td>
      <td>30</td>
    </tr>
    <tr>
      <th>4</th>
      <td>192</td>
      <td>115</td>
      <td>27</td>
    </tr>
    <tr>
      <th>5</th>
      <td>142</td>
      <td>89</td>
      <td>31</td>
    </tr>
    <tr>
      <th>6</th>
      <td>154</td>
      <td>105</td>
      <td>24</td>
    </tr>
    <tr>
      <th>7</th>
      <td>72</td>
      <td>88</td>
      <td>34</td>
    </tr>
    <tr>
      <th>8</th>
      <td>157</td>
      <td>143</td>
      <td>29</td>
    </tr>
    <tr>
      <th>9</th>
      <td>118</td>
      <td>94</td>
      <td>50</td>
    </tr>
    <tr>
      <th>10</th>
      <td>2042</td>
      <td>133</td>
      <td>45</td>
    </tr>
    <tr>
      <th>11</th>
      <td>67</td>
      <td>76</td>
      <td>43</td>
    </tr>
    <tr>
      <th>12</th>
      <td>5463</td>
      <td>7055</td>
      <td>4368</td>
    </tr>
  </tbody>
</table>
</div>


    ================== Descriptive Statistics of z-score, roa, car, sd_roa per period ==================



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>roa</th>
      <th>car</th>
      <th>sd_roa</th>
      <th>z</th>
    </tr>
    <tr>
      <th>Median</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>0.248476</td>
      <td>9.800325</td>
      <td>0.074209</td>
      <td>140.260865</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>0.109915</td>
      <td>9.731113</td>
      <td>0.150639</td>
      <td>71.772708</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>0.282409</td>
      <td>10.407689</td>
      <td>0.071130</td>
      <td>152.318893</td>
    </tr>
  </tbody>
</table>
</div>


    ================================ Sample of first 10 data of z-score=================================



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>bank_id</th>
      <th>roa</th>
      <th>car</th>
      <th>sd_roa</th>
      <th>z</th>
      <th>period</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>37</td>
      <td>0.321015</td>
      <td>18.715438</td>
      <td>0.036189</td>
      <td>526.024779</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
    <tr>
      <th>1</th>
      <td>242</td>
      <td>0.300954</td>
      <td>11.442193</td>
      <td>0.065845</td>
      <td>178.346522</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
    <tr>
      <th>2</th>
      <td>279</td>
      <td>0.186294</td>
      <td>15.547345</td>
      <td>0.036290</td>
      <td>433.550105</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
    <tr>
      <th>3</th>
      <td>354</td>
      <td>-0.439346</td>
      <td>11.557237</td>
      <td>0.957342</td>
      <td>11.613286</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
    <tr>
      <th>4</th>
      <td>439</td>
      <td>0.393386</td>
      <td>15.948657</td>
      <td>0.037855</td>
      <td>431.698132</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
    <tr>
      <th>5</th>
      <td>457</td>
      <td>0.500290</td>
      <td>9.835412</td>
      <td>0.216470</td>
      <td>47.746586</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
    <tr>
      <th>6</th>
      <td>505</td>
      <td>0.166516</td>
      <td>7.384292</td>
      <td>0.045945</td>
      <td>164.345009</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
    <tr>
      <th>7</th>
      <td>1146</td>
      <td>-0.047255</td>
      <td>7.859980</td>
      <td>0.133128</td>
      <td>58.685916</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
    <tr>
      <th>8</th>
      <td>1155</td>
      <td>0.297605</td>
      <td>7.279991</td>
      <td>0.031374</td>
      <td>241.521463</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
    <tr>
      <th>9</th>
      <td>1351</td>
      <td>0.316573</td>
      <td>13.832938</td>
      <td>0.463761</td>
      <td>30.510349</td>
      <td>2004-06 Pre-crisis</td>
    </tr>
  </tbody>
</table>
</div>


### 3.4 Data Preprocessing of Cross-Sectional Data: Loan-Mix Distribution and Other Bank Characteristics



#### 3.4.1 Loan-Mix Distribution

**Source and filer type.** 

Loan-Mix Information come from Schedule RC-C, Part I (Loans and Leases) of the FFIEC Call Report. 

**Six loan types.** Total loans are split into five named categories plus a residual:

**Changes to the codes over time.** Some items were split into finer codes between the sample dates. 




```python
def col(name):
    return bank_periods[name] if name in bank_periods else pd.Series(np.nan, index=bank_periods.index)

# RCFD for 031 filers when reported, RCON otherwise
def item(code, fill=0):
    rcon, rcfd = col(f"rcon{code}"), col(f"rcfd{code}")
    v = pd.Series(np.where(cons & rcfd.notna(), rcfd, rcon), index=bank_periods.index).astype(float)
    return v.fillna(fill) if fill is not None else v

# the old total code if the bank reported it on that date, otherwise the sum of the new split codes
def old_or_new(old, new_parts):
    reported = col(f"rcon{old}").notna() | col(f"rcfd{old}").notna()
    return pd.Series(np.where(reported, item(old), sum(item(c) for c in new_parts)), index=bank_periods.index)

loans = bank_periods[["bank_id", "report_date"]].copy()
loans["total_loans"] = pd.Series(np.where(cons, bank_periods["rcfd2122"], bank_periods["rcon2122"]), index=bank_periods.index).astype(float)
loans["Construction"] = old_or_new("1415", ["f158", "f159"])
loans["CRE"] = loans["Construction"] + item("1460") + old_or_new("1480", ["f160", "f161"])
loans["Residential"] = item("1797") + item("5367") + item("5368")
loans["Agricultural"] = item("1420") + item("1590")
loans["C&I"] = np.where(cons, item("1763") + item("1764"), item("1766"))
loans["Consumer"] = item("b538") + item("b539") + old_or_new("2011", ["k137", "k207"])
named = loans[TYPES[:-1]].sum(axis=1)
loans["Other"] = (loans["total_loans"] - named).clip(lower=0)

tot = loans[TYPES].sum(axis=1)
shares = loans[TYPES].div(tot.where(tot > 0), axis=0)
for t in TYPES + ["Construction"]:
    loans[f"s_{t}"] = loans[t] / tot.where(tot > 0)
loans["div"] = 1 - (shares ** 2).sum(axis=1, min_count=1)

# check: the five named types should not exceed total loans
excess = named > 1.001 * loans["total_loans"]
print(f"Filings where named types exceed total loans by > 0.1%: {excess.sum():,} ({100 * excess.mean():.1f}%)")
loan_shares = loans.groupby("report_date")[[f"s_{t}" for t in TYPES] + ["div"]].mean()
display(loan_shares.round(3))
```

    Filings where named types exceed total loans by > 0.1%: 1,485 (7.1%)



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>s_CRE</th>
      <th>s_Residential</th>
      <th>s_Agricultural</th>
      <th>s_C&amp;I</th>
      <th>s_Consumer</th>
      <th>s_Other</th>
      <th>div</th>
    </tr>
    <tr>
      <th>report_date</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2003-12-31</th>
      <td>0.299</td>
      <td>0.287</td>
      <td>0.136</td>
      <td>0.155</td>
      <td>0.104</td>
      <td>0.019</td>
      <td>0.628</td>
    </tr>
    <tr>
      <th>2006-12-31</th>
      <td>0.353</td>
      <td>0.266</td>
      <td>0.131</td>
      <td>0.150</td>
      <td>0.082</td>
      <td>0.018</td>
      <td>0.609</td>
    </tr>
    <tr>
      <th>2022-12-31</th>
      <td>0.362</td>
      <td>0.291</td>
      <td>0.146</td>
      <td>0.128</td>
      <td>0.054</td>
      <td>0.020</td>
      <td>0.589</td>
    </tr>
  </tbody>
</table>
</div>



```python
# Appendix A5: share of filings reporting each old and new loan item at each start date
print(" Appendix A5: Coverage of changed loan codes ".center(64, "="))
codes = {"Construction": ["1415", "f158", "f159"], "Non-farm non-res.": ["1480", "f160", "f161"],
         "Consumer other": ["2011", "k137", "k207"]}
cov = {}
for group, items in codes.items():
    for code in items:
        cols = [col for col in (f"rcon{code}", f"rcfd{code}") if col in bank_periods]
        reported = bank_periods[cols].notna().any(axis=1)
        cov[(group, code.upper())] = reported.groupby(bank_periods["report_date"]).mean() * 100
cov = pd.DataFrame(cov).T
cov.index.names = ["Loan category", "Item"]
save_table(cov, "table_A5_code_coverage", decimals=1,
           caption="Share of filings reporting each old and new loan item (\\%)",
           label="app:A5", appendix="A5")
```

    ========= Appendix A5: Coverage of changed loan codes ==========



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>report_date</th>
      <th>2003-12-31</th>
      <th>2006-12-31</th>
      <th>2022-12-31</th>
    </tr>
    <tr>
      <th>Loan category</th>
      <th>Item</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th rowspan="3" valign="top">Construction</th>
      <th>1415</th>
      <td>100.0</td>
      <td>100.0</td>
      <td>0.0</td>
    </tr>
    <tr>
      <th>F158</th>
      <td>0.0</td>
      <td>0.0</td>
      <td>100.0</td>
    </tr>
    <tr>
      <th>F159</th>
      <td>0.0</td>
      <td>0.0</td>
      <td>100.0</td>
    </tr>
    <tr>
      <th rowspan="3" valign="top">Non-farm non-res.</th>
      <th>1480</th>
      <td>100.0</td>
      <td>100.0</td>
      <td>0.0</td>
    </tr>
    <tr>
      <th>F160</th>
      <td>0.0</td>
      <td>0.0</td>
      <td>100.0</td>
    </tr>
    <tr>
      <th>F161</th>
      <td>0.0</td>
      <td>0.0</td>
      <td>100.0</td>
    </tr>
    <tr>
      <th rowspan="3" valign="top">Consumer other</th>
      <th>2011</th>
      <td>100.0</td>
      <td>100.0</td>
      <td>0.0</td>
    </tr>
    <tr>
      <th>K137</th>
      <td>0.0</td>
      <td>0.0</td>
      <td>100.0</td>
    </tr>
    <tr>
      <th>K207</th>
      <td>0.0</td>
      <td>0.0</td>
      <td>100.0</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_A5_code_coverage.tex')



#### 3.4.2 Bank Profile

> Taken from `cross_section.csv` with the same period as loan-mix distribution


```python
# bank_profile = Bank characteristics at the start date of period. 

period_start_date = {start: p for p, (start, _) in PERIODS.items()}
bank_profile = bank_periods[["bank_id", "report_date", "rssd9017", "rssd9200"]].rename(columns={"rssd9017": "bank_name", "rssd9200": "state"})
bank_profile["period"] = bank_profile["report_date"].map(period_start_date)
bank_profile["assets"] = np.where(cons, bank_periods["rcfd2170"], bank_periods["rcon2170"]).astype(float)
bank_profile["equity_start"] = np.where(cons, bank_periods["rcfd3210"], bank_periods["rcon3210"]).astype(float)
bank_profile["log_assets"] = np.log(bank_profile["assets"].where(bank_profile["assets"] > 0))

bank_profile["liquidity"] = 100 * (item("0081", None) + item("0071", None) + item("1754", None) + item("1773", None)) / bank_profile["assets"]

bank_profile["deposit_share"] = 100 * bank_periods["rcon2200"].astype(float) / bank_profile["assets"]
bank_profile["region"] = bank_profile["state"].map(STATE_TO_REGION)
bank_profile = bank_profile.join(loans.drop(columns=["bank_id", "report_date"]))
bank_profile = bank_profile.merge(zdf, on=["bank_id", "period"], how="left")      # attach the Z-score of the following period
df_all = bank_profile.copy()                                           # before the filters (used for survivorship below)
display(bank_profile.groupby("period")[CONTROLS].median().reindex(P))
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>log_assets</th>
      <th>liquidity</th>
      <th>deposit_share</th>
    </tr>
    <tr>
      <th>period</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>11.532566</td>
      <td>28.175226</td>
      <td>84.513443</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>11.701353</td>
      <td>22.814451</td>
      <td>83.767265</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>12.680849</td>
      <td>30.791981</td>
      <td>87.148634</td>
    </tr>
  </tbody>
</table>
</div>


### 3.5 Filter Data


```python
# Start with an empty log.
steps = []

# Raw filings at each start date, before amended filings are removed.
counts = cross_section.groupby("report_date").size()
counts.index = counts.index.map(period_start_date)
counts.name = "Raw extract of Call Report filings"
steps.append(counts)

# Keep each bank's latest filing (bank_profile is built from bank_periods).
d = bank_profile.copy()
counts = d.groupby("period").size()
counts.name = "Keep each bank's latest filing"
steps.append(counts)

# Keep banks with loans, deposits and equity above zero.
d = d[(d["total_loans"] > 0) & (d["deposit_share"] > 0) & (d["equity_start"] > 0)]
counts = d.groupby("period").size()
counts.name = "Drop banks with no loans, deposits or equity"
steps.append(counts)

# Keep banks with a Census region (drops US territories).
d = d[d["region"].notna()]
counts = d.groupby("period").size()
counts.name = "Drop banks outside the four Census regions"
steps.append(counts)

# Drop banks missing the loan mix or any control variable.
d = d.dropna(subset=["div"] + CONTROLS)
counts = d.groupby("period").size()
counts.name = "Drop missing loan mix or controls"
steps.append(counts)

# Keep banks with a Z-score (enough valid quarters).
d = d[d["z"].notna()]
counts = d.groupby("period").size()
counts.name = f"Drop banks with fewer than {MIN_QUARTERS} of 12 valid quarters"
steps.append(counts)

# Keep banks with positive Z and positive ROA volatility.
d = d[(d["z"] > 0) & (d["sd_roa"] > 0)].copy()
counts = d.groupby("period").size()
counts.name = "Drop banks with Z ≤ 0 (losses larger than equity)"
steps.append(counts)

# Final sample row, repeated as the bold total in the report table.
counts = d.groupby("period").size()
counts.name = "Final sample (bank-periods)"
steps.append(counts)

# Combine the counts: steps as rows, periods as columns, in the order given by P.
cleaning_log = pd.concat(steps, axis=1).T.reindex(columns=P)
cleaning_log = cleaning_log.rename(columns={"2004-06 Pre-crisis": "Pre-crisis 2004-06",
                                            "2007-09 Crisis": "Crisis 2007-09",
                                            "2023-25 Recent": "Recent 2023-25"})
cleaning_log.index.name = "Step"
save_table(cleaning_log, "table_1_sample_construction", decimals=0,
           caption="Sample construction", label="tab:sample", index_header="Step",
           notes="Each row gives the number of banks remaining after that step.")
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Pre-crisis 2004-06</th>
      <th>Crisis 2007-09</th>
      <th>Recent 2023-25</th>
    </tr>
    <tr>
      <th>Step</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Raw extract of Call Report filings</th>
      <td>8348</td>
      <td>7922</td>
      <td>5498</td>
    </tr>
    <tr>
      <th>Keep each bank's latest filing</th>
      <td>8348</td>
      <td>7922</td>
      <td>4757</td>
    </tr>
    <tr>
      <th>Drop banks with no loans, deposits or equity</th>
      <td>8195</td>
      <td>7789</td>
      <td>4645</td>
    </tr>
    <tr>
      <th>Drop banks outside the four Census regions</th>
      <td>8178</td>
      <td>7772</td>
      <td>4637</td>
    </tr>
    <tr>
      <th>Drop missing loan mix or controls</th>
      <td>8178</td>
      <td>7772</td>
      <td>4637</td>
    </tr>
    <tr>
      <th>Drop banks with fewer than 10 of 12 valid quarters</th>
      <td>7269</td>
      <td>6894</td>
      <td>4261</td>
    </tr>
    <tr>
      <th>Drop banks with Z ≤ 0 (losses larger than equity)</th>
      <td>7267</td>
      <td>6821</td>
      <td>4259</td>
    </tr>
    <tr>
      <th>Final sample (bank-periods)</th>
      <td>7267</td>
      <td>6821</td>
      <td>4259</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_1_sample_construction.tex')



### 3.6 Clean Data


```python
# Variables we want to check for outliers.
FLAG = [
    "z", "roa", "car", "sd_roa",
    "div", "log_assets", "liquidity", "deposit_share"
]

# Calculate the percentage of values outside the 1.5 × IQR range.
def iqr_outlier_share(values):
    first_quartile = values.quantile(0.25)
    third_quartile = values.quantile(0.75)
    iqr = third_quartile - first_quartile

    lower_fence = first_quartile - 1.5 * iqr
    upper_fence = third_quartile + 1.5 * iqr

    below_lower_fence = values < lower_fence
    above_upper_fence = values > upper_fence
    outside_fences = below_lower_fence | above_upper_fence

    # The mean of True/False values is the share that is True.
    percentage_outside = outside_fences.mean() * 100
    return percentage_outside


# Make an empty table for the outlier results.
outliers = pd.DataFrame()

# Calculate the outlier percentage for each variable in each period.
for column in FLAG:
    percentages = d.groupby("period")[column].agg(iqr_outlier_share)
    outliers[column] = percentages

# Put periods in the requested order.
outliers = outliers.reindex(P)

# Calculate log Z-scores in a temporary copy of the data.
temporary_data = d.copy()
temporary_data["ln_z"] = np.log(temporary_data["z"])

# Calculate outlier percentages for log Z-scores by period.
ln_z_percentages = temporary_data.groupby("period")["ln_z"].agg(iqr_outlier_share)
outliers["ln_z (after log)"] = ln_z_percentages.reindex(P)

# Save and display the outlier table.
outliers.index.name = "% of banks outside the 1.5×IQR fences"
display(outliers.round(1))


# Add log Z-scores to the main data.
d["ln_z"] = np.log(d["z"])

# Set the order for periods and regions.
d["period"] = pd.Categorical(d["period"], categories=P)
region_order = ["Midwest", "Northeast", "South", "West"]
d["region"] = pd.Categorical(d["region"], categories=region_order)

# Assign each bank to a diversification quartile within its period.
# qcut divides the values into four groups.
d["div_q"] = d.groupby("period", observed=True)["div"].transform(
    lambda values: pd.qcut(values, 4, labels=QUARTILES).astype(str)
)

# Store the quartile labels in the requested order.
d["div_q"] = pd.Categorical(d["div_q"], categories=QUARTILES)

# Reset the row numbers and make a separate DataFrame for export.
df = d.reset_index(drop=True)

# Save the cleaned data as a CSV file.
out_dir = Path("data")
out_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(out_dir / "clean.csv", index=False)

print(f"Saved data/clean.csv: {len(df):,}")

# Show summary statistics for each period.
summary = df.groupby("period", observed=True).agg(
    banks=("bank_id", "size"),
    skew_z=("z", lambda values: stats.skew(values)),
    skew_ln_z=("ln_z", lambda values: stats.skew(values))
)

display(summary.round(3))

# Appendix A6: outlier shares (rows = variables) with the skewness rows underneath
iqr_table = pd.concat([outliers, summary.set_axis(summary.index.astype(str))], axis=1).T
save_table(iqr_table, "table_A6_iqr_outliers",
           caption=r"Share of banks outside the 1.5$\times$IQR fences (\%), and skewness of Z and $\ln(Z)$",
           label="app:A6", appendix="A6",
           notes=r"Fences are $Q_1 - 1.5\,\text{IQR}$ and $Q_3 + 1.5\,\text{IQR}$ within each period. Flagged banks are kept.")
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>z</th>
      <th>roa</th>
      <th>car</th>
      <th>sd_roa</th>
      <th>div</th>
      <th>log_assets</th>
      <th>liquidity</th>
      <th>deposit_share</th>
      <th>ln_z (after log)</th>
    </tr>
    <tr>
      <th>% of banks outside the 1.5×IQR fences</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>4.5</td>
      <td>6.6</td>
      <td>5.9</td>
      <td>8.8</td>
      <td>5.6</td>
      <td>2.8</td>
      <td>1.1</td>
      <td>5.0</td>
      <td>1.7</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>5.1</td>
      <td>12.1</td>
      <td>6.2</td>
      <td>9.8</td>
      <td>4.3</td>
      <td>2.4</td>
      <td>2.1</td>
      <td>4.9</td>
      <td>2.7</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>3.5</td>
      <td>6.2</td>
      <td>5.5</td>
      <td>11.4</td>
      <td>5.1</td>
      <td>3.3</td>
      <td>1.0</td>
      <td>4.1</td>
      <td>3.7</td>
    </tr>
  </tbody>
</table>
</div>


    Saved data/clean.csv: 18,347



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>banks</th>
      <th>skew_z</th>
      <th>skew_ln_z</th>
    </tr>
    <tr>
      <th>period</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>7267</td>
      <td>1.900</td>
      <td>-0.629</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>6821</td>
      <td>2.117</td>
      <td>-1.132</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>4259</td>
      <td>1.893</td>
      <td>-1.127</td>
    </tr>
  </tbody>
</table>
</div>



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>2004-06 Pre-crisis</th>
      <th>2007-09 Crisis</th>
      <th>2023-25 Recent</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>z</th>
      <td>4.500</td>
      <td>5.073</td>
      <td>3.522</td>
    </tr>
    <tr>
      <th>roa</th>
      <td>6.591</td>
      <td>12.051</td>
      <td>6.222</td>
    </tr>
    <tr>
      <th>car</th>
      <td>5.890</td>
      <td>6.172</td>
      <td>5.494</td>
    </tr>
    <tr>
      <th>sd_roa</th>
      <td>8.766</td>
      <td>9.764</td>
      <td>11.388</td>
    </tr>
    <tr>
      <th>div</th>
      <td>5.628</td>
      <td>4.340</td>
      <td>5.119</td>
    </tr>
    <tr>
      <th>log_assets</th>
      <td>2.821</td>
      <td>2.360</td>
      <td>3.264</td>
    </tr>
    <tr>
      <th>liquidity</th>
      <td>1.142</td>
      <td>2.082</td>
      <td>1.033</td>
    </tr>
    <tr>
      <th>deposit_share</th>
      <td>5.036</td>
      <td>4.882</td>
      <td>4.109</td>
    </tr>
    <tr>
      <th>ln_z (after log)</th>
      <td>1.693</td>
      <td>2.727</td>
      <td>3.733</td>
    </tr>
    <tr>
      <th>banks</th>
      <td>7267.000</td>
      <td>6821.000</td>
      <td>4259.000</td>
    </tr>
    <tr>
      <th>skew_z</th>
      <td>1.900</td>
      <td>2.117</td>
      <td>1.893</td>
    </tr>
    <tr>
      <th>skew_ln_z</th>
      <td>-0.629</td>
      <td>-1.132</td>
      <td>-1.127</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_A6_iqr_outliers.tex')




```python
# Appendix G1: were banks without a usable Z-score less diversified? (Welch t-test, Week 7)
print(" Appendix G1: Div of banks with vs without a Z-score ".center(64, "="))
# banks that pass every cleaning step before the Z-score steps (Table 1, up to "missing loan mix")
base = df_all[(df_all["total_loans"] > 0) & (df_all["deposit_share"] > 0) & (df_all["equity_start"] > 0)
              & df_all["region"].notna()].dropna(subset=["div"] + CONTROLS)
rows = []
for p in P:
    s = base[base["period"] == p]
    valid = s["z"].notna() & (s["z"] > 0) & (s["sd_roa"] > 0)            # in the final sample
    for definition, without in [("No usable Z (missing or Z <= 0)", ~valid),
                                ("Missing Z only", s["z"].isna())]:
        a, b = s.loc[valid, "div"], s.loc[without, "div"]
        t = stats.ttest_ind(a, b, equal_var=False)
        va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
        df_w = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
        diff, se = a.mean() - b.mean(), np.sqrt(va + vb)
        h = stats.t.ppf(0.975, df_w) * se
        rows.append({"Period": p, "Without Z means": definition, "n with Z": len(a), "n without Z": len(b),
                     "Div with Z": a.mean(), "Div without Z": b.mean(), "Difference": diff,
                     "Welch t": t.statistic, "df": df_w, "p": t.pvalue, "CI low": diff - h, "CI high": diff + h})
surv = pd.DataFrame(rows).set_index(["Period", "Without Z means"])
save_table(surv, "table_G1_survivorship", decimals=4, size="footnotesize",
           caption="Diversification of banks with and without a usable Z-score (Welch t-test)",
           label="app:G1", appendix="G1",
           notes="Banks pass every Table 1 step before the Z-score steps. Difference = with $-$ without; "
                 "95\\% Welch confidence interval.")
```

    ===== Appendix G1: Div of banks with vs without a Z-score ======



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th></th>
      <th>n with Z</th>
      <th>n without Z</th>
      <th>Div with Z</th>
      <th>Div without Z</th>
      <th>Difference</th>
      <th>Welch t</th>
      <th>df</th>
      <th>p</th>
      <th>CI low</th>
      <th>CI high</th>
    </tr>
    <tr>
      <th>Period</th>
      <th>Without Z means</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th rowspan="2" valign="top">2004-06 Pre-crisis</th>
      <th>No usable Z (missing or Z &lt;= 0)</th>
      <td>7267</td>
      <td>911</td>
      <td>0.6312</td>
      <td>0.6039</td>
      <td>0.0273</td>
      <td>4.8936</td>
      <td>1106.1241</td>
      <td>0.0000</td>
      <td>0.0164</td>
      <td>0.0382</td>
    </tr>
    <tr>
      <th>Missing Z only</th>
      <td>7267</td>
      <td>909</td>
      <td>0.6312</td>
      <td>0.6036</td>
      <td>0.0276</td>
      <td>4.9414</td>
      <td>1103.1483</td>
      <td>0.0000</td>
      <td>0.0166</td>
      <td>0.0386</td>
    </tr>
    <tr>
      <th rowspan="2" valign="top">2007-09 Crisis</th>
      <th>No usable Z (missing or Z &lt;= 0)</th>
      <td>6821</td>
      <td>951</td>
      <td>0.6160</td>
      <td>0.5596</td>
      <td>0.0563</td>
      <td>9.8709</td>
      <td>1172.9763</td>
      <td>0.0000</td>
      <td>0.0451</td>
      <td>0.0675</td>
    </tr>
    <tr>
      <th>Missing Z only</th>
      <td>6821</td>
      <td>878</td>
      <td>0.6160</td>
      <td>0.5651</td>
      <td>0.0509</td>
      <td>8.6852</td>
      <td>1070.8678</td>
      <td>0.0000</td>
      <td>0.0394</td>
      <td>0.0623</td>
    </tr>
    <tr>
      <th rowspan="2" valign="top">2023-25 Recent</th>
      <th>No usable Z (missing or Z &lt;= 0)</th>
      <td>4259</td>
      <td>378</td>
      <td>0.5899</td>
      <td>0.5730</td>
      <td>0.0168</td>
      <td>2.1587</td>
      <td>453.9730</td>
      <td>0.0314</td>
      <td>0.0015</td>
      <td>0.0322</td>
    </tr>
    <tr>
      <th>Missing Z only</th>
      <td>4259</td>
      <td>376</td>
      <td>0.5899</td>
      <td>0.5749</td>
      <td>0.0150</td>
      <td>1.9378</td>
      <td>453.5281</td>
      <td>0.0533</td>
      <td>-0.0002</td>
      <td>0.0301</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_G1_survivorship.tex')



### 3.7 ANOVA Condition: normality (Q–Q plots) and equal spread (quartile SDs)


```python
# 3.7 ANOVA conditions: normality (Q–Q plots) and equal spread (quartile SDs)
# Normality: Q–Q plot of ln(Z) for each period and quartile 
print(" Normal Q–Q plots of ln(Z) by quartile ".center(64, "="))
fig, axes = plt.subplots(3, 4, figsize=(11, 7.5), sharex=True)
for i, p in enumerate(P):
    for j, q in enumerate(QUARTILES):
        ax = axes[i, j]
        group = df.loc[(df["period"] == p) & (df["div_q"] == q), "ln_z"]
        stats.probplot(group, plot=ax)
        ax.get_lines()[0].set(markersize=2, alpha=0.4, color=COLORS[p])
        ax.set_title(f"{p[:7]}, {q}", fontsize=8.5)
        ax.set_xlabel(""); ax.set_ylabel("")
fig.supxlabel("Theoretical normal quantiles"); fig.supylabel("Ordered ln(Z)")
fig.tight_layout()
save_fig(fig, "figure_5_qq_lnz")

# Equal spread: SD of ln(Z) by quartile, largest/smallest ratio, F-test
rows = []
for p in P:
    groups = {q: df.loc[(df["period"] == p) & (df["div_q"] == q), "ln_z"] for q in QUARTILES}
    sds = {q: g.std() for q, g in groups.items()}
    big, small = max(sds, key=sds.get), min(sds, key=sds.get)
    F = sds[big] ** 2 / sds[small] ** 2                       # larger variance on top (Week 8)
    p_F = min(1, 2 * stats.f.sf(F, len(groups[big]) - 1, len(groups[small]) - 1))
    rows.append({"Period": p, **sds, "SD ratio (max/min)": sds[big] / sds[small],
                 "F": F, "p (two-tailed)": p_F})
conditions = pd.DataFrame(rows).set_index("Period")
print(" Spread of ln(Z) by quartile ".center(64, "="))
save_table(conditions, "table_C2_quartile_spread",
           caption=r"Spread of $\ln(Z)$ by quartile: group SDs, SD ratio and variance F-test",
           label="app:C3", appendix="C2")
```

    ============ Normal Q–Q plots of ln(Z) by quartile =============



    
![png](README_files/README_33_1.png)
    


    ================= Spread of ln(Z) by quartile ==================



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Q1 (least)</th>
      <th>Q2</th>
      <th>Q3</th>
      <th>Q4 (most)</th>
      <th>SD ratio (max/min)</th>
      <th>F</th>
      <th>p (two-tailed)</th>
    </tr>
    <tr>
      <th>Period</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>0.846</td>
      <td>0.824</td>
      <td>0.779</td>
      <td>0.768</td>
      <td>1.101</td>
      <td>1.213</td>
      <td>0.0</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>1.411</td>
      <td>1.177</td>
      <td>1.069</td>
      <td>0.938</td>
      <td>1.504</td>
      <td>2.263</td>
      <td>0.0</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>0.868</td>
      <td>0.797</td>
      <td>0.724</td>
      <td>0.771</td>
      <td>1.199</td>
      <td>1.438</td>
      <td>0.0</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_C2_quartile_spread.tex')



## 4. Exploratory Data Analysis

## 4.1 Descriptive Statistics


```python
LAB = {"ln_z": "ln(Z)", "z": "Z-score", "roa": "ROA, last quarter (%)", "sd_roa": "SD of quarterly ROA (pp)",
       "car": "Capital ratio (%)", "div": "Diversification (1 - HHI)", "s_Construction": "Construction share",
       "s_CRE": "CRE share", "s_Residential": "Residential share", "s_Agricultural": "Agricultural share",
       "s_C&I": "C&I share", "s_Consumer": "Consumer share", "s_Other": "Other share",
       "log_assets": "ln(total assets, $000)", "liquidity": "Liquid assets (% of assets)",
       "deposit_share": "Deposits (% of assets)"}
g = df.groupby("period", observed=True)[list(LAB)]
table1 = pd.concat({"Mean": g.mean().T, "SD": g.std().T, "Median": g.median().T}, axis=1)
table1 = table1.swaplevel(axis=1).reindex(columns=P, level=0).rename(index=LAB)
# "$000" would be read as LaTeX maths, so the saved copies escape it
tex_safe = {LAB["log_assets"]: r"ln(total assets, \$000)"}
TABLE5_ROWS = ["ln_z", "z", "roa", "sd_roa", "car", "div", "s_CRE", "s_Construction",
               "log_assets", "liquidity", "deposit_share"]
table5 = table1.loc[[LAB[k] for k in TABLE5_ROWS]]
save_table(table5.rename(index=tex_safe), "table_5_descriptives", caption="Descriptive statistics by period",
           label="tab:descriptives", size="footnotesize")
save_table(table1.rename(index=tex_safe), "table_B1_descriptives_full",
           caption="Descriptive statistics by period, all variables", label="app:B3",
           appendix="B1", size="footnotesize")
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead tr th {
        text-align: left;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr>
      <th>period</th>
      <th colspan="3" halign="left">2004-06 Pre-crisis</th>
      <th colspan="3" halign="left">2007-09 Crisis</th>
      <th colspan="3" halign="left">2023-25 Recent</th>
    </tr>
    <tr>
      <th></th>
      <th>Mean</th>
      <th>SD</th>
      <th>Median</th>
      <th>Mean</th>
      <th>SD</th>
      <th>Median</th>
      <th>Mean</th>
      <th>SD</th>
      <th>Median</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>ln(Z)</th>
      <td>4.884</td>
      <td>0.805</td>
      <td>4.962</td>
      <td>4.106</td>
      <td>1.189</td>
      <td>4.300</td>
      <td>4.892</td>
      <td>0.793</td>
      <td>5.040</td>
    </tr>
    <tr>
      <th>Z-score</th>
      <td>175.254</td>
      <td>133.824</td>
      <td>142.824</td>
      <td>101.531</td>
      <td>98.511</td>
      <td>73.731</td>
      <td>171.199</td>
      <td>116.138</td>
      <td>154.461</td>
    </tr>
    <tr>
      <th>ROA, last quarter (%)</th>
      <td>0.242</td>
      <td>0.437</td>
      <td>0.248</td>
      <td>-0.090</td>
      <td>1.163</td>
      <td>0.114</td>
      <td>0.272</td>
      <td>0.371</td>
      <td>0.280</td>
    </tr>
    <tr>
      <th>SD of quarterly ROA (pp)</th>
      <td>0.123</td>
      <td>0.264</td>
      <td>0.073</td>
      <td>0.272</td>
      <td>0.456</td>
      <td>0.143</td>
      <td>0.125</td>
      <td>0.212</td>
      <td>0.070</td>
    </tr>
    <tr>
      <th>Capital ratio (%)</th>
      <td>10.887</td>
      <td>4.715</td>
      <td>9.755</td>
      <td>10.527</td>
      <td>4.442</td>
      <td>9.713</td>
      <td>11.306</td>
      <td>4.574</td>
      <td>10.371</td>
    </tr>
    <tr>
      <th>Diversification (1 - HHI)</th>
      <td>0.631</td>
      <td>0.145</td>
      <td>0.673</td>
      <td>0.616</td>
      <td>0.150</td>
      <td>0.657</td>
      <td>0.590</td>
      <td>0.152</td>
      <td>0.628</td>
    </tr>
    <tr>
      <th>CRE share</th>
      <td>0.293</td>
      <td>0.203</td>
      <td>0.258</td>
      <td>0.341</td>
      <td>0.220</td>
      <td>0.321</td>
      <td>0.360</td>
      <td>0.212</td>
      <td>0.359</td>
    </tr>
    <tr>
      <th>Construction share</th>
      <td>0.067</td>
      <td>0.085</td>
      <td>0.037</td>
      <td>0.104</td>
      <td>0.119</td>
      <td>0.061</td>
      <td>0.072</td>
      <td>0.068</td>
      <td>0.056</td>
    </tr>
    <tr>
      <th>ln(total assets, \$000)</th>
      <td>11.652</td>
      <td>1.279</td>
      <td>11.523</td>
      <td>11.822</td>
      <td>1.314</td>
      <td>11.689</td>
      <td>12.897</td>
      <td>1.496</td>
      <td>12.713</td>
    </tr>
    <tr>
      <th>Liquid assets (% of assets)</th>
      <td>30.483</td>
      <td>15.676</td>
      <td>28.404</td>
      <td>25.859</td>
      <td>14.983</td>
      <td>23.120</td>
      <td>32.361</td>
      <td>16.586</td>
      <td>30.390</td>
    </tr>
    <tr>
      <th>Deposits (% of assets)</th>
      <td>82.485</td>
      <td>9.683</td>
      <td>84.714</td>
      <td>81.527</td>
      <td>10.621</td>
      <td>84.047</td>
      <td>85.688</td>
      <td>7.766</td>
      <td>87.257</td>
    </tr>
  </tbody>
</table>
</div>



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead tr th {
        text-align: left;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr>
      <th>period</th>
      <th colspan="3" halign="left">2004-06 Pre-crisis</th>
      <th colspan="3" halign="left">2007-09 Crisis</th>
      <th colspan="3" halign="left">2023-25 Recent</th>
    </tr>
    <tr>
      <th></th>
      <th>Mean</th>
      <th>SD</th>
      <th>Median</th>
      <th>Mean</th>
      <th>SD</th>
      <th>Median</th>
      <th>Mean</th>
      <th>SD</th>
      <th>Median</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>ln(Z)</th>
      <td>4.884</td>
      <td>0.805</td>
      <td>4.962</td>
      <td>4.106</td>
      <td>1.189</td>
      <td>4.300</td>
      <td>4.892</td>
      <td>0.793</td>
      <td>5.040</td>
    </tr>
    <tr>
      <th>Z-score</th>
      <td>175.254</td>
      <td>133.824</td>
      <td>142.824</td>
      <td>101.531</td>
      <td>98.511</td>
      <td>73.731</td>
      <td>171.199</td>
      <td>116.138</td>
      <td>154.461</td>
    </tr>
    <tr>
      <th>ROA, last quarter (%)</th>
      <td>0.242</td>
      <td>0.437</td>
      <td>0.248</td>
      <td>-0.090</td>
      <td>1.163</td>
      <td>0.114</td>
      <td>0.272</td>
      <td>0.371</td>
      <td>0.280</td>
    </tr>
    <tr>
      <th>SD of quarterly ROA (pp)</th>
      <td>0.123</td>
      <td>0.264</td>
      <td>0.073</td>
      <td>0.272</td>
      <td>0.456</td>
      <td>0.143</td>
      <td>0.125</td>
      <td>0.212</td>
      <td>0.070</td>
    </tr>
    <tr>
      <th>Capital ratio (%)</th>
      <td>10.887</td>
      <td>4.715</td>
      <td>9.755</td>
      <td>10.527</td>
      <td>4.442</td>
      <td>9.713</td>
      <td>11.306</td>
      <td>4.574</td>
      <td>10.371</td>
    </tr>
    <tr>
      <th>Diversification (1 - HHI)</th>
      <td>0.631</td>
      <td>0.145</td>
      <td>0.673</td>
      <td>0.616</td>
      <td>0.150</td>
      <td>0.657</td>
      <td>0.590</td>
      <td>0.152</td>
      <td>0.628</td>
    </tr>
    <tr>
      <th>Construction share</th>
      <td>0.067</td>
      <td>0.085</td>
      <td>0.037</td>
      <td>0.104</td>
      <td>0.119</td>
      <td>0.061</td>
      <td>0.072</td>
      <td>0.068</td>
      <td>0.056</td>
    </tr>
    <tr>
      <th>CRE share</th>
      <td>0.293</td>
      <td>0.203</td>
      <td>0.258</td>
      <td>0.341</td>
      <td>0.220</td>
      <td>0.321</td>
      <td>0.360</td>
      <td>0.212</td>
      <td>0.359</td>
    </tr>
    <tr>
      <th>Residential share</th>
      <td>0.288</td>
      <td>0.192</td>
      <td>0.255</td>
      <td>0.267</td>
      <td>0.185</td>
      <td>0.233</td>
      <td>0.292</td>
      <td>0.209</td>
      <td>0.251</td>
    </tr>
    <tr>
      <th>Agricultural share</th>
      <td>0.143</td>
      <td>0.196</td>
      <td>0.042</td>
      <td>0.140</td>
      <td>0.194</td>
      <td>0.040</td>
      <td>0.147</td>
      <td>0.202</td>
      <td>0.048</td>
    </tr>
    <tr>
      <th>C&amp;I share</th>
      <td>0.155</td>
      <td>0.112</td>
      <td>0.133</td>
      <td>0.152</td>
      <td>0.112</td>
      <td>0.130</td>
      <td>0.127</td>
      <td>0.106</td>
      <td>0.105</td>
    </tr>
    <tr>
      <th>Consumer share</th>
      <td>0.104</td>
      <td>0.111</td>
      <td>0.077</td>
      <td>0.084</td>
      <td>0.104</td>
      <td>0.056</td>
      <td>0.054</td>
      <td>0.102</td>
      <td>0.025</td>
    </tr>
    <tr>
      <th>Other share</th>
      <td>0.017</td>
      <td>0.053</td>
      <td>0.005</td>
      <td>0.017</td>
      <td>0.054</td>
      <td>0.004</td>
      <td>0.020</td>
      <td>0.054</td>
      <td>0.004</td>
    </tr>
    <tr>
      <th>ln(total assets, \$000)</th>
      <td>11.652</td>
      <td>1.279</td>
      <td>11.523</td>
      <td>11.822</td>
      <td>1.314</td>
      <td>11.689</td>
      <td>12.897</td>
      <td>1.496</td>
      <td>12.713</td>
    </tr>
    <tr>
      <th>Liquid assets (% of assets)</th>
      <td>30.483</td>
      <td>15.676</td>
      <td>28.404</td>
      <td>25.859</td>
      <td>14.983</td>
      <td>23.120</td>
      <td>32.361</td>
      <td>16.586</td>
      <td>30.390</td>
    </tr>
    <tr>
      <th>Deposits (% of assets)</th>
      <td>82.485</td>
      <td>9.683</td>
      <td>84.714</td>
      <td>81.527</td>
      <td>10.621</td>
      <td>84.047</td>
      <td>85.688</td>
      <td>7.766</td>
      <td>87.257</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_B1_descriptives_full.tex')




```python
# Table 6: banks by Census region and period, with mean ln(Z) (the categorical variable)
print(" Table 6: Banks by Census region and period ".center(64, "="))
d6 = df.assign(period=df["period"].astype(str), region=df["region"].astype(str))
g = d6.groupby(["period", "region"])["ln_z"].agg(n="size", mean="mean", sd="std")
g["pct"] = 100 * g["n"] / g.groupby(level="period")["n"].transform("sum")
total = d6.groupby("period")["ln_z"].agg(n="size", mean="mean", sd="std").assign(pct=100.0)
total.index = pd.MultiIndex.from_product([total.index, ["Total"]], names=["period", "region"])
STATS6 = {"n": "n", "pct": "% of banks", "mean": "Mean ln(Z)", "sd": "SD ln(Z)"}
region_table = (pd.concat([g, total])[list(STATS6)].unstack("period")
                  .swaplevel(axis=1)
                  .reindex(columns=pd.MultiIndex.from_product([P, list(STATS6)]))
                  .reindex(["Midwest", "Northeast", "South", "West", "Total"])
                  .rename(columns=STATS6, level=1))
region_table.index.name = "Region"
save_table(region_table, "table_6_region", size="footnotesize",
           caption=r"Banks by Census region and period, with mean $\ln(Z)$", label="tab:region")
```

    ========== Table 6: Banks by Census region and period ==========



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead tr th {
        text-align: left;
    }

    .dataframe thead tr:last-of-type th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th colspan="4" halign="left">2004-06 Pre-crisis</th>
      <th colspan="4" halign="left">2007-09 Crisis</th>
      <th colspan="4" halign="left">2023-25 Recent</th>
    </tr>
    <tr>
      <th></th>
      <th>n</th>
      <th>% of banks</th>
      <th>Mean ln(Z)</th>
      <th>SD ln(Z)</th>
      <th>n</th>
      <th>% of banks</th>
      <th>Mean ln(Z)</th>
      <th>SD ln(Z)</th>
      <th>n</th>
      <th>% of banks</th>
      <th>Mean ln(Z)</th>
      <th>SD ln(Z)</th>
    </tr>
    <tr>
      <th>Region</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Midwest</th>
      <td>3212</td>
      <td>44.200</td>
      <td>4.875</td>
      <td>0.784</td>
      <td>2973</td>
      <td>43.586</td>
      <td>4.242</td>
      <td>1.073</td>
      <td>1896</td>
      <td>44.517</td>
      <td>4.919</td>
      <td>0.710</td>
    </tr>
    <tr>
      <th>Northeast</th>
      <td>689</td>
      <td>9.481</td>
      <td>5.191</td>
      <td>0.814</td>
      <td>631</td>
      <td>9.251</td>
      <td>4.399</td>
      <td>1.175</td>
      <td>441</td>
      <td>10.355</td>
      <td>4.981</td>
      <td>0.832</td>
    </tr>
    <tr>
      <th>South</th>
      <td>2604</td>
      <td>35.833</td>
      <td>4.853</td>
      <td>0.808</td>
      <td>2468</td>
      <td>36.182</td>
      <td>4.051</td>
      <td>1.197</td>
      <td>1525</td>
      <td>35.807</td>
      <td>4.857</td>
      <td>0.837</td>
    </tr>
    <tr>
      <th>West</th>
      <td>762</td>
      <td>10.486</td>
      <td>4.746</td>
      <td>0.812</td>
      <td>749</td>
      <td>10.981</td>
      <td>3.503</td>
      <td>1.380</td>
      <td>397</td>
      <td>9.321</td>
      <td>4.804</td>
      <td>0.927</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>7267</td>
      <td>100.000</td>
      <td>4.884</td>
      <td>0.805</td>
      <td>6821</td>
      <td>100.000</td>
      <td>4.106</td>
      <td>1.189</td>
      <td>4259</td>
      <td>100.000</td>
      <td>4.892</td>
      <td>0.793</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_6_region.tex')



### 4.2 Distribution of Z-Score and ln(Z-Score)



```python
import matplotlib.pyplot as plt
print("Histograms of Z-scores and log Z-scores by period".center(100, "="))
fig, axes = plt.subplots(2, 3, figsize=(11, 5.5), sharey="row")


for j, p in enumerate(P):
    s = df[df["period"] == p]
    axes[0, j].hist(s["z"], bins=50, color=COLORS[p]); axes[0, j].set_title(p)
    axes[1, j].hist(s["ln_z"], bins=50, color=COLORS[p])
    axes[0, j].set_xlabel(f"Z (skew {stats.skew(s['z']):.2f})")
    axes[1, j].set_xlabel(f"ln(Z) (skew {stats.skew(s['ln_z']):.2f})")
axes[0, 0].set_ylabel("Banks"); axes[1, 0].set_ylabel("Banks")
fig.tight_layout()
save_fig(fig, "figure_2_z_vs_lnz")

```

    =========================Histograms of Z-scores and log Z-scores by period==========================



    
![png](README_files/README_39_1.png)
    





    PosixPath('output/figures/figure_2_z_vs_lnz.png')



### 4.3 Loan Mix and Diversification


```python
mix = df.groupby("period", observed=True)[[f"s_{t}" for t in TYPES]].mean().reindex(P) * 100
mix.columns = TYPES
fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
mix.plot(kind="barh", stacked=True, ax=axes[0], colormap="tab10", width=0.7)
axes[0].set_xlabel("Mean share of loans (%)"); axes[0].set_ylabel(""); axes[0].invert_yaxis()
axes[0].legend(ncol=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.18))
for p in P:
    axes[1].hist(df.loc[df["period"] == p, "div"], bins=40, histtype="step", lw=1.6, color=COLORS[p], label=p)
axes[1].set_xlabel("Diversification (1 - HHI)"); axes[1].set_ylabel("Banks"); axes[1].legend(fontsize=8)
fig.tight_layout()
save_fig(fig, "figure_3_loan_mix")

display(mix.round(1))
```


    
![png](README_files/README_41_0.png)
    



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>CRE</th>
      <th>Residential</th>
      <th>Agricultural</th>
      <th>C&amp;I</th>
      <th>Consumer</th>
      <th>Other</th>
    </tr>
    <tr>
      <th>period</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>29.3</td>
      <td>28.8</td>
      <td>14.3</td>
      <td>15.5</td>
      <td>10.4</td>
      <td>1.7</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>34.1</td>
      <td>26.7</td>
      <td>14.0</td>
      <td>15.2</td>
      <td>8.4</td>
      <td>1.7</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>36.0</td>
      <td>29.2</td>
      <td>14.7</td>
      <td>12.7</td>
      <td>5.4</td>
      <td>2.0</td>
    </tr>
  </tbody>
</table>
</div>


### 4.4 Stability by Diversification quartile


```python
fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), sharey=True)
for ax, p in zip(axes, P):
    s = df[df["period"] == p]
    ax.boxplot([s.loc[s["div_q"] == q, "ln_z"] for q in QUARTILES], showfliers=False,
               patch_artist=True, boxprops=dict(facecolor=COLORS[p], alpha=0.4))
    ax.set_xticks(range(1, 5), ["Q1", "Q2", "Q3", "Q4"]); ax.set_title(p); ax.set_xlabel("Diversification quartile")
axes[0].set_ylabel("ln(Z)"); fig.tight_layout()
save_fig(fig, "figure_4_lnz_by_quartile")
```


    
![png](README_files/README_43_0.png)
    





    PosixPath('output/figures/figure_4_lnz_by_quartile.png')




```python
# Table 7: components of Z by diversification quartile
print(" Table 7: Components of Z by diversification quartile ".center(64, "="))
comp = df.groupby(["period", "div_q"], observed=True)[["roa", "car", "sd_roa", "ln_z"]].mean()
comp.insert(2, "roa_plus_car", comp["roa"] + comp["car"])
comp = comp.rename(columns={"roa": "ROA (%)", "car": "Capital ratio (%)", "roa_plus_car": "ROA + CAR",
                            "sd_roa": "SD of ROA (pp)", "ln_z": "Mean ln(Z)"})
comp.index.names = ["Period", "Quartile"]
save_table(comp, "table_7_components",
           caption="Components of Z by diversification quartile (period means)", label="tab:components",
           notes="Means of the components, so ROA + CAR divided by SD of ROA does not equal mean Z exactly.")
```

    ===== Table 7: Components of Z by diversification quartile =====



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th></th>
      <th>ROA (%)</th>
      <th>Capital ratio (%)</th>
      <th>ROA + CAR</th>
      <th>SD of ROA (pp)</th>
      <th>Mean ln(Z)</th>
    </tr>
    <tr>
      <th>Period</th>
      <th>Quartile</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th rowspan="4" valign="top">2004-06 Pre-crisis</th>
      <th>Q1 (least)</th>
      <td>0.244</td>
      <td>12.088</td>
      <td>12.332</td>
      <td>0.155</td>
      <td>4.855</td>
    </tr>
    <tr>
      <th>Q2</th>
      <td>0.246</td>
      <td>10.450</td>
      <td>10.697</td>
      <td>0.122</td>
      <td>4.877</td>
    </tr>
    <tr>
      <th>Q3</th>
      <td>0.239</td>
      <td>10.505</td>
      <td>10.744</td>
      <td>0.107</td>
      <td>4.919</td>
    </tr>
    <tr>
      <th>Q4 (most)</th>
      <td>0.241</td>
      <td>10.503</td>
      <td>10.744</td>
      <td>0.107</td>
      <td>4.884</td>
    </tr>
    <tr>
      <th rowspan="4" valign="top">2007-09 Crisis</th>
      <th>Q1 (least)</th>
      <td>-0.317</td>
      <td>11.023</td>
      <td>10.706</td>
      <td>0.402</td>
      <td>3.740</td>
    </tr>
    <tr>
      <th>Q2</th>
      <td>-0.112</td>
      <td>10.176</td>
      <td>10.065</td>
      <td>0.280</td>
      <td>4.032</td>
    </tr>
    <tr>
      <th>Q3</th>
      <td>-0.009</td>
      <td>10.283</td>
      <td>10.274</td>
      <td>0.225</td>
      <td>4.228</td>
    </tr>
    <tr>
      <th>Q4 (most)</th>
      <td>0.078</td>
      <td>10.625</td>
      <td>10.702</td>
      <td>0.180</td>
      <td>4.425</td>
    </tr>
    <tr>
      <th rowspan="4" valign="top">2023-25 Recent</th>
      <th>Q1 (least)</th>
      <td>0.247</td>
      <td>13.212</td>
      <td>13.459</td>
      <td>0.151</td>
      <td>4.930</td>
    </tr>
    <tr>
      <th>Q2</th>
      <td>0.257</td>
      <td>10.998</td>
      <td>11.255</td>
      <td>0.122</td>
      <td>4.921</td>
    </tr>
    <tr>
      <th>Q3</th>
      <td>0.292</td>
      <td>10.464</td>
      <td>10.757</td>
      <td>0.107</td>
      <td>4.903</td>
    </tr>
    <tr>
      <th>Q4 (most)</th>
      <td>0.292</td>
      <td>10.550</td>
      <td>10.843</td>
      <td>0.121</td>
      <td>4.815</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_7_components.tex')



### 4.5 Correlation for Variables in Linear Regression


```python
VARS = ["ln_z", "div"] + CONTROLS
corr = pd.concat({p: df[df["period"] == p][VARS].corr().loc["ln_z"] for p in P}, axis=1)
save_table(corr.rename_axis("Correlation with ln(Z)"), "table_B2_correlations",
           caption=r"Correlation of each regression variable with $\ln(Z)$, by period",
           label="app:B4", appendix="B2")
corr_crisis = df[df["period"] == P[1]][VARS].corr().rename_axis("Crisis period")
save_table(corr_crisis, "table_B2_correlations_crisis", size="footnotesize",
           caption="Correlation matrix of regression variables, crisis period", label="app:B4_crisis")
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>2004-06 Pre-crisis</th>
      <th>2007-09 Crisis</th>
      <th>2023-25 Recent</th>
    </tr>
    <tr>
      <th>Correlation with ln(Z)</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>ln_z</th>
      <td>1.000</td>
      <td>1.000</td>
      <td>1.000</td>
    </tr>
    <tr>
      <th>div</th>
      <td>0.028</td>
      <td>0.184</td>
      <td>-0.021</td>
    </tr>
    <tr>
      <th>log_assets</th>
      <td>0.264</td>
      <td>-0.071</td>
      <td>0.130</td>
    </tr>
    <tr>
      <th>liquidity</th>
      <td>0.077</td>
      <td>0.248</td>
      <td>-0.060</td>
    </tr>
    <tr>
      <th>deposit_share</th>
      <td>0.004</td>
      <td>0.096</td>
      <td>0.011</td>
    </tr>
  </tbody>
</table>
</div>



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>ln_z</th>
      <th>div</th>
      <th>log_assets</th>
      <th>liquidity</th>
      <th>deposit_share</th>
    </tr>
    <tr>
      <th>Crisis period</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>ln_z</th>
      <td>1.000</td>
      <td>0.184</td>
      <td>-0.071</td>
      <td>0.248</td>
      <td>0.096</td>
    </tr>
    <tr>
      <th>div</th>
      <td>0.184</td>
      <td>1.000</td>
      <td>-0.107</td>
      <td>0.168</td>
      <td>0.271</td>
    </tr>
    <tr>
      <th>log_assets</th>
      <td>-0.071</td>
      <td>-0.107</td>
      <td>1.000</td>
      <td>-0.150</td>
      <td>-0.179</td>
    </tr>
    <tr>
      <th>liquidity</th>
      <td>0.248</td>
      <td>0.168</td>
      <td>-0.150</td>
      <td>1.000</td>
      <td>0.058</td>
    </tr>
    <tr>
      <th>deposit_share</th>
      <td>0.096</td>
      <td>0.271</td>
      <td>-0.179</td>
      <td>0.058</td>
      <td>1.000</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_B2_correlations_crisis.tex')



## 5. Analysis


### 5.1 One-Way ANOVA of ln(Z) by Diversification Quartile 


#### 5.1.1 One-Way ANOVA

**The ANOVA Hypothesis**

H₀: μ₁ = μ₂ = μ₃ = μ₄ *mean ln(Z) is equal across the four quartiles; tested seperately in each period*

H₁: not all population means are equal.


```python
def anova_table(groups):
    allv = np.concatenate(groups)
    k, n, grand = len(groups), len(allv), allv.mean()
    ssg = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)          # Step 2: between groups
    sst = ((allv - grand) ** 2).sum()                                    # Step 3: total
    sse = sst - ssg                                                      # Step 4: within groups
    dfg, dfe = k - 1, n - k                                              # Step 1
    msg, mse = ssg / dfg, sse / dfe                                      # Step 5
    f = msg / mse
    return pd.DataFrame({"df": [dfg, dfe, n - 1], "SS": [ssg, sse, sst], "MS": [msg, mse, np.nan],
                         "F": [f, np.nan, np.nan], "p": [stats.f.sf(f, dfg, dfe), np.nan, np.nan]},
                        index=["Between (quartiles)", "Within (error)", "Total"])
```

**Pre-crisis Period (2004–2006)**

This section examines whether bank financial stability, measured by ln(Z), 
differs across loan diversification quartiles during the pre-crisis period.


```python
s = df[df["period"] == "2004-06 Pre-crisis"] # 2007-09 Crisis # 2023-25 Recent

groups = []
for q in QUARTILES:
    g = s.loc[s["div_q"] == q, "ln_z"].to_numpy()
    groups.append(g)

anova_recent = anova_table(groups)
display(anova_recent)
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>df</th>
      <th>SS</th>
      <th>MS</th>
      <th>F</th>
      <th>p</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Between (quartiles)</th>
      <td>3</td>
      <td>3.753034</td>
      <td>1.251011</td>
      <td>1.930178</td>
      <td>0.122359</td>
    </tr>
    <tr>
      <th>Within (error)</th>
      <td>7263</td>
      <td>4707.386572</td>
      <td>0.648133</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>7266</td>
      <td>4711.139606</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
</div>


**Analysis** *At $\alpha = 5%$ we fail to reject the H₀, as the p-value (0.1223) is greater than 0.05.*

> This indicates that there is no statistically significant difference in mean ln(Z) across the four loan diversification quartiles during the pre-crisis period.

**Financial Crisis Period (2007–2009)**

This section investigates whether the relationship between loan 
diversification and bank financial stability changed during the 
2007–2009 financial crisis.


```python
s = df[df["period"] == "2007-09 Crisis"]

groups = []
for q in QUARTILES:
    g = s.loc[s["div_q"] == q, "ln_z"].to_numpy()
    groups.append(g)

anova_recent = anova_table(groups)
display(anova_recent)
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>df</th>
      <th>SS</th>
      <th>MS</th>
      <th>F</th>
      <th>p</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Between (quartiles)</th>
      <td>3</td>
      <td>436.370497</td>
      <td>145.456832</td>
      <td>107.736435</td>
      <td>3.775745e-68</td>
    </tr>
    <tr>
      <th>Within (error)</th>
      <td>6817</td>
      <td>9203.750139</td>
      <td>1.350117</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>6820</td>
      <td>9640.120636</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
</div>


**Analysis** *At $\alpha = 5%$ we reject the null hypothesis (H₀), as the* $\text{p-value}=3.78 \times 10^{-68}$ *is significantly smaller than 0.05.*

> This indicates a statistically significant difference in mean ln(Z) across the four loan diversification quartiles during the 2007–2009 financial crisis. Therefore, bank financial stability differed significantly across diversification groups during this period.

**Recent Period (2023–2025)**

This section examines whether differences in bank financial stability 
across loan diversification quartiles remain evident in the recent period.


```python
s = df[df["period"] == "2023-25 Recent"]

groups = []
for q in QUARTILES:
    g = s.loc[s["div_q"] == q, "ln_z"].to_numpy()
    groups.append(g)

anova_recent = anova_table(groups)
display(anova_recent)
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>df</th>
      <th>SS</th>
      <th>MS</th>
      <th>F</th>
      <th>p</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Between (quartiles)</th>
      <td>3</td>
      <td>8.821325</td>
      <td>2.940442</td>
      <td>4.689787</td>
      <td>0.002841</td>
    </tr>
    <tr>
      <th>Within (error)</th>
      <td>4255</td>
      <td>2667.835167</td>
      <td>0.626988</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>4258</td>
      <td>2676.656492</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
</div>


**Analysis** *At $\alpha = 5%$ we reject the null hypothesis (H₀), as the* $\text{p-value}=0.002841$ *is smaller than 0.05.*

> This indicates a statistically significant difference in mean ln(Z) across the four loan diversification quartiles during the 2023–2025 recent period. Therefore, bank financial stability differed significantly across diversification groups during this period.

#### 5.1.2 Welch ANOVA 

Welch’s one-way ANOVA tests whether mean ln(Z) differs across the four
diversification quartiles in the pre-crisis period. Unlike standard ANOVA,
it does not assume equal variances across quartiles.

- **Null hypothesis:** all four quartile means are equal.
- **Alternative hypothesis:** at least one quartile mean differs

Based on Section 3.7 We see that group SDs fall as diversification rises, most clearly in 2007–09 (ratio 1.50; 1.10 and 1.20 in the other periods). The F-test rejects equal variances in every period, but with ~1,700 banks per group it is sensitive to small differences and it assumes normality, which our Q–Q plots do not fully support, so we treat the ratio as the better guide. With equal-sized groups and a ratio below 2 , we use classical ANOVA as the main test and report Welch's ANOVA in 4.1 as a check that does not rely on equal variances.


```python
def welch_anova(groups):
    k = len(groups)
    n = np.array([len(g) for g in groups]); m = np.array([g.mean() for g in groups])
    w = n / np.array([g.var(ddof=1) for g in groups])
    mw = (w * m).sum() / w.sum()
    tmp = ((1 - w / w.sum()) ** 2 / (n - 1)).sum()
    f = ((w * (m - mw) ** 2).sum() / (k - 1)) / (1 + 2 * (k - 2) / (k ** 2 - 1) * tmp)
    df2 = (k ** 2 - 1) / (3 * tmp)
    return f, k - 1, df2, stats.f.sf(f, k - 1, df2)

```


```python
welch_rows = []

for p in P:
    s = df[df["period"] == p]

    groups = [
        s.loc[s["div_q"] == q, "ln_z"].dropna().to_numpy()
        for q in QUARTILES
    ]

    if any(len(g) < 2 for g in groups):
        raise ValueError(
            f"Each quartile needs at least two observations for Welch's ANOVA ({p})."
        )

    wf, d1, d2, pw = welch_anova(groups)

    welch_rows.append({
        "Period": p,
        "n": sum(len(g) for g in groups),
        "Welch F": wf,
        "df1": d1,
        "df2": d2,
        "p": pw,
    })

welch_results = pd.DataFrame(welch_rows).set_index("Period")
display(welch_results)
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>n</th>
      <th>Welch F</th>
      <th>df1</th>
      <th>df2</th>
      <th>p</th>
    </tr>
    <tr>
      <th>Period</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>7267</td>
      <td>1.926479</td>
      <td>3</td>
      <td>4032.246031</td>
      <td>1.230309e-01</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>6821</td>
      <td>104.021120</td>
      <td>3</td>
      <td>3753.410108</td>
      <td>1.095128e-64</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>4259</td>
      <td>4.728524</td>
      <td>3</td>
      <td>2359.640448</td>
      <td>2.712885e-03</td>
    </tr>
  </tbody>
</table>
</div>



```python
anova_rows, tables, means = [], {}, {}
for p in P:
    s = df[df["period"] == p]
    groups = [s.loc[s["div_q"] == q, "ln_z"].to_numpy() for q in QUARTILES]
    tab = anova_table(groups); tables[p] = tab
    assert np.isclose(tab.loc["Between (quartiles)", "F"], stats.f_oneway(*groups).statistic)
    wf, d1, d2, pw = welch_anova(groups)
    anova_rows.append({"Period": p, "n": int(tab.loc["Total", "df"]) + 1,
                       "F": tab.loc["Between (quartiles)", "F"],
                       "df": f"(3, {int(tab.loc['Within (error)', 'df'])})", "p": tab.loc["Between (quartiles)", "p"],
                       "Welch F": wf, "Welch df2": d2, "Welch p": pw,
                       "eta^2": tab.loc["Between (quartiles)", "SS"] / tab.loc["Total", "SS"]})
    means[p] = [g.mean() for g in groups]

for p in P:
    print(f"ANOVA table, {p}")
    display(tables[p])
anova = pd.DataFrame(anova_rows).set_index("Period")
anova_means = pd.DataFrame(means, index=QUARTILES).T
display(anova_means.rename_axis("Mean ln(Z)"))
save_table(anova, "table_8_anova",
           caption=r"One-way ANOVA of $\ln(Z)$ by diversification quartile", label="tab:anova",
           notes="Classical ANOVA is the main test; Welch's ANOVA is a check that does not assume equal variances.")

# Appendix C1: the three full ANOVA tables in one file
anova_full = pd.concat(tables, names=["Period", "Source"])
save_table(anova_full, "table_C1_anova_full",
           caption=r"Full one-way ANOVA tables of $\ln(Z)$ by diversification quartile",
           label="app:C1", appendix="C1")
```

    ANOVA table, 2004-06 Pre-crisis



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>df</th>
      <th>SS</th>
      <th>MS</th>
      <th>F</th>
      <th>p</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Between (quartiles)</th>
      <td>3</td>
      <td>3.753034</td>
      <td>1.251011</td>
      <td>1.930178</td>
      <td>0.122359</td>
    </tr>
    <tr>
      <th>Within (error)</th>
      <td>7263</td>
      <td>4707.386572</td>
      <td>0.648133</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>7266</td>
      <td>4711.139606</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
</div>


    ANOVA table, 2007-09 Crisis



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>df</th>
      <th>SS</th>
      <th>MS</th>
      <th>F</th>
      <th>p</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Between (quartiles)</th>
      <td>3</td>
      <td>436.370497</td>
      <td>145.456832</td>
      <td>107.736435</td>
      <td>3.775745e-68</td>
    </tr>
    <tr>
      <th>Within (error)</th>
      <td>6817</td>
      <td>9203.750139</td>
      <td>1.350117</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>6820</td>
      <td>9640.120636</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
</div>


    ANOVA table, 2023-25 Recent



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>df</th>
      <th>SS</th>
      <th>MS</th>
      <th>F</th>
      <th>p</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Between (quartiles)</th>
      <td>3</td>
      <td>8.821325</td>
      <td>2.940442</td>
      <td>4.689787</td>
      <td>0.002841</td>
    </tr>
    <tr>
      <th>Within (error)</th>
      <td>4255</td>
      <td>2667.835167</td>
      <td>0.626988</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>4258</td>
      <td>2676.656492</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
</div>



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Q1 (least)</th>
      <th>Q2</th>
      <th>Q3</th>
      <th>Q4 (most)</th>
    </tr>
    <tr>
      <th>Mean ln(Z)</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>4.855319</td>
      <td>4.876955</td>
      <td>4.918559</td>
      <td>4.883985</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>3.740385</td>
      <td>4.031839</td>
      <td>4.228345</td>
      <td>4.424928</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>4.930162</td>
      <td>4.921117</td>
      <td>4.902882</td>
      <td>4.815442</td>
    </tr>
  </tbody>
</table>
</div>



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>n</th>
      <th>F</th>
      <th>df</th>
      <th>p</th>
      <th>Welch F</th>
      <th>Welch df2</th>
      <th>Welch p</th>
      <th>eta^2</th>
    </tr>
    <tr>
      <th>Period</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>7267</td>
      <td>1.930</td>
      <td>(3, 7263)</td>
      <td>0.122</td>
      <td>1.926</td>
      <td>4032.246</td>
      <td>0.123</td>
      <td>0.001</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>6821</td>
      <td>107.736</td>
      <td>(3, 6817)</td>
      <td>0.000</td>
      <td>104.021</td>
      <td>3753.410</td>
      <td>0.000</td>
      <td>0.045</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>4259</td>
      <td>4.690</td>
      <td>(3, 4255)</td>
      <td>0.003</td>
      <td>4.729</td>
      <td>2359.640</td>
      <td>0.003</td>
      <td>0.003</td>
    </tr>
  </tbody>
</table>
</div>



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th></th>
      <th>df</th>
      <th>SS</th>
      <th>MS</th>
      <th>F</th>
      <th>p</th>
    </tr>
    <tr>
      <th>Period</th>
      <th>Source</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th rowspan="3" valign="top">2004-06 Pre-crisis</th>
      <th>Between (quartiles)</th>
      <td>3</td>
      <td>3.753</td>
      <td>1.251</td>
      <td>1.930</td>
      <td>0.122</td>
    </tr>
    <tr>
      <th>Within (error)</th>
      <td>7263</td>
      <td>4707.387</td>
      <td>0.648</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>7266</td>
      <td>4711.140</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th rowspan="3" valign="top">2007-09 Crisis</th>
      <th>Between (quartiles)</th>
      <td>3</td>
      <td>436.370</td>
      <td>145.457</td>
      <td>107.736</td>
      <td>0.000</td>
    </tr>
    <tr>
      <th>Within (error)</th>
      <td>6817</td>
      <td>9203.750</td>
      <td>1.350</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>6820</td>
      <td>9640.121</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th rowspan="3" valign="top">2023-25 Recent</th>
      <th>Between (quartiles)</th>
      <td>3</td>
      <td>8.821</td>
      <td>2.940</td>
      <td>4.690</td>
      <td>0.003</td>
    </tr>
    <tr>
      <th>Within (error)</th>
      <td>4255</td>
      <td>2667.835</td>
      <td>0.627</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
    <tr>
      <th>Total</th>
      <td>4258</td>
      <td>2676.656</td>
      <td>NaN</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_C1_anova_full.tex')



#### 5.1.3 Which quartiles differ? Bonferroni pairwise comparisons
**Pooled SE uses the ANOVA's MSE, matching classical ANOVA as the main test.**


```python

m = 6                                    # number of pairs among 4 quartiles
t_crit = {p: stats.t.ppf(1 - 0.05 / (2 * m), tables[p].loc["Within (error)", "df"]) for p in P}

rows = []
for p in P:
    mse, df_e = tables[p].loc["Within (error)", ["MS", "df"]]
    groups = {q: df.loc[(df["period"] == p) & (df["div_q"] == q), "ln_z"] for q in QUARTILES}
    for i, qa in enumerate(QUARTILES):
        for qb in QUARTILES[i + 1:]:
            a, b = groups[qa], groups[qb]
            diff = b.mean() - a.mean()
            se = np.sqrt(mse * (1 / len(a) + 1 / len(b)))
            p_bonf = min(1, m * 2 * stats.t.sf(abs(diff) / se, df_e))
            rows.append({"Period": p, "Pair": f"{qb.split()[0]} − {qa.split()[0]}", "Mean diff": diff,
                         "CI low": diff - t_crit[p] * se, "CI high": diff + t_crit[p] * se,
                         "p (Bonferroni)": p_bonf, "Significant": p_bonf < 0.05})
bonf = pd.DataFrame(rows).set_index(["Period", "Pair"])

print(" Table 9: Bonferroni pairwise comparisons of mean ln(Z) ".center(64, "="))
save_table(bonf, "table_9_bonferroni",
           caption=r"Bonferroni pairwise comparisons of mean $\ln(Z)$ (pooled SE, $\alpha/6$)",
           label="tab:bonferroni")
```

    ==== Table 9: Bonferroni pairwise comparisons of mean ln(Z) ====



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th></th>
      <th>Mean diff</th>
      <th>CI low</th>
      <th>CI high</th>
      <th>p (Bonferroni)</th>
      <th>Significant</th>
    </tr>
    <tr>
      <th>Period</th>
      <th>Pair</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th rowspan="6" valign="top">2004-06 Pre-crisis</th>
      <th>Q2 − Q1</th>
      <td>0.022</td>
      <td>-0.049</td>
      <td>0.092</td>
      <td>1.000</td>
      <td>False</td>
    </tr>
    <tr>
      <th>Q3 − Q1</th>
      <td>0.063</td>
      <td>-0.007</td>
      <td>0.134</td>
      <td>0.108</td>
      <td>False</td>
    </tr>
    <tr>
      <th>Q4 − Q1</th>
      <td>0.029</td>
      <td>-0.042</td>
      <td>0.099</td>
      <td>1.000</td>
      <td>False</td>
    </tr>
    <tr>
      <th>Q3 − Q2</th>
      <td>0.042</td>
      <td>-0.029</td>
      <td>0.112</td>
      <td>0.717</td>
      <td>False</td>
    </tr>
    <tr>
      <th>Q4 − Q2</th>
      <td>0.007</td>
      <td>-0.063</td>
      <td>0.078</td>
      <td>1.000</td>
      <td>False</td>
    </tr>
    <tr>
      <th>Q4 − Q3</th>
      <td>-0.035</td>
      <td>-0.105</td>
      <td>0.036</td>
      <td>1.000</td>
      <td>False</td>
    </tr>
    <tr>
      <th rowspan="6" valign="top">2007-09 Crisis</th>
      <th>Q2 − Q1</th>
      <td>0.291</td>
      <td>0.186</td>
      <td>0.396</td>
      <td>0.000</td>
      <td>True</td>
    </tr>
    <tr>
      <th>Q3 − Q1</th>
      <td>0.488</td>
      <td>0.383</td>
      <td>0.593</td>
      <td>0.000</td>
      <td>True</td>
    </tr>
    <tr>
      <th>Q4 − Q1</th>
      <td>0.685</td>
      <td>0.580</td>
      <td>0.790</td>
      <td>0.000</td>
      <td>True</td>
    </tr>
    <tr>
      <th>Q3 − Q2</th>
      <td>0.197</td>
      <td>0.091</td>
      <td>0.302</td>
      <td>0.000</td>
      <td>True</td>
    </tr>
    <tr>
      <th>Q4 − Q2</th>
      <td>0.393</td>
      <td>0.288</td>
      <td>0.498</td>
      <td>0.000</td>
      <td>True</td>
    </tr>
    <tr>
      <th>Q4 − Q3</th>
      <td>0.197</td>
      <td>0.092</td>
      <td>0.302</td>
      <td>0.000</td>
      <td>True</td>
    </tr>
    <tr>
      <th rowspan="6" valign="top">2023-25 Recent</th>
      <th>Q2 − Q1</th>
      <td>-0.009</td>
      <td>-0.100</td>
      <td>0.082</td>
      <td>1.000</td>
      <td>False</td>
    </tr>
    <tr>
      <th>Q3 − Q1</th>
      <td>-0.027</td>
      <td>-0.118</td>
      <td>0.063</td>
      <td>1.000</td>
      <td>False</td>
    </tr>
    <tr>
      <th>Q4 − Q1</th>
      <td>-0.115</td>
      <td>-0.205</td>
      <td>-0.024</td>
      <td>0.005</td>
      <td>True</td>
    </tr>
    <tr>
      <th>Q3 − Q2</th>
      <td>-0.018</td>
      <td>-0.109</td>
      <td>0.072</td>
      <td>1.000</td>
      <td>False</td>
    </tr>
    <tr>
      <th>Q4 − Q2</th>
      <td>-0.106</td>
      <td>-0.196</td>
      <td>-0.015</td>
      <td>0.013</td>
      <td>True</td>
    </tr>
    <tr>
      <th>Q4 − Q3</th>
      <td>-0.087</td>
      <td>-0.178</td>
      <td>0.003</td>
      <td>0.065</td>
      <td>False</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_9_bonferroni.tex')



#### 5.1.4 Mean Plot


```python
fig, ax = plt.subplots(figsize=(6.5, 4))
for k, p in enumerate(P):
    s = df[df["period"] == p]
    m, lo, hi = [], [], []
    for q in QUARTILES:
        v = s.loc[s["div_q"] == q, "ln_z"]
        h = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
        m.append(v.mean()); lo.append(h); hi.append(h)
    xs = np.arange(4) + (k - 1) * 0.08
    ax.errorbar(xs, m, yerr=[lo, hi], marker="o", capsize=3, color=COLORS[p],
                label=f"{p} (eta^2 = {anova.loc[p, 'eta^2']:.3f})")
ax.set_xticks(range(4), QUARTILES); ax.set_xlabel("Diversification quartile (measured before the period)")
ax.set_ylabel("Mean ln(Z) with 95% CI"); ax.legend(fontsize=8)
ax.set_title("RQ1: stability by diversification quartile")
save_fig(fig, "figure_6_anova_means")
```


    
![png](README_files/README_67_0.png)
    





    PosixPath('output/figures/figure_6_anova_means.png')



### 5.2 Multiple Regression of ln(Z) on diversification and other attribution

For each period, we will make two models:
* **Model 1**: ln(Z) = $\beta_0 + \beta_1 \cdot \text{diversification} + \epsilon$
* **Model 2**: ln(Z) = $\beta_0 + \beta_1 \cdot \text{diversification} + \beta_2\cdot\text{ln(assets)} + \beta_3\cdot\text{liquidity} + \beta_4 \cdot\text{deposits} + \text{region dummmies} + \epsilon$


#### 5.2.1 Tests Regarding Multiple Regression ln(Z) 
* **Overall F-test:** H₀: all slopes = 0.
  * *Does the model explain anything at all?*
* **t-test with CI for $\beta_1$:** H₀: β₁ = 0, with a 95% CI b₁ ± t*·SE.
* Partial F-test for the controls added in Model 2 ("test several added terms together"):
  $F = \frac{[(SSE_R − SSE_F)/(p_F − p_R)]}{[SSE_F/(n − p_F − 1)]}$
* Fit: R² and adjusted R²



```python
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
from statsmodels.stats.outliers_influence import variance_inflation_factor

F1 = "ln_z ~ div"                                                         # Model 1: Div only
F2 = "ln_z ~ div + log_assets + liquidity + deposit_share + C(region)"    # Model 2: Div + controls

fits, ols_rows, partial_rows = {}, [], []
for p in P:
    s = df[df["period"] == p].assign(region=lambda d: d["region"].cat.remove_unused_categories())
    m1, m2 = smf.ols(F1, s).fit(), smf.ols(F2, s).fit()
    fits[p] = (m1, m2)
    iqr = s["div"].quantile(0.75) - s["div"].quantile(0.25)               # typical gap between two banks
    for name, m in [("Model 1", m1), ("Model 2", m2)]:
        lo, hi = m.conf_int().loc["div"]
        ols_rows.append({"Period": p, "Model": name,
                         "b (div)": m.params["div"], "SE": m.bse["div"], "t": m.tvalues["div"], "p": m.pvalues["div"],
                         "CI low": lo, "CI high": hi, "IQR effect (ln Z)": m.params["div"] * iqr,
                         "R^2": m.rsquared, "Adj. R^2": m.rsquared_adj,
                         "Overall F": m.fvalue, "F p": m.f_pvalue, "n": int(m.nobs)})
    # Partial F-test: do the controls jointly add to Model 1?
    pf = anova_lm(m1, m2)
    partial_rows.append({"Period": p, "Partial F": pf.loc[1, "F"],
                         "df": f"({int(pf.loc[1, 'df_diff'])}, {int(m2.df_resid)})", "p": pf.loc[1, "Pr(>F)"]})

ols_div = pd.DataFrame(ols_rows).set_index(["Period", "Model"])
partial = pd.DataFrame(partial_rows).set_index("Period")

print(" Diversification coefficient, Model 1 vs Model 2 ".center(64, "="))
save_table(ols_div, "table_11_ols",
           caption="Diversification coefficient, Model 1 (Div only) and Model 2 (Div + controls)", label="tab:ols")
print(" Partial F-test: do the controls add to Model 1? ".center(64, "="))
save_table(partial, "table_D2_partial_f",
           caption="Partial F-test: do the controls add to Model 1?", label="app:D2", appendix="D2")
```

    ======= Diversification coefficient, Model 1 vs Model 2 ========



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th></th>
      <th>b (div)</th>
      <th>SE</th>
      <th>t</th>
      <th>p</th>
      <th>CI low</th>
      <th>CI high</th>
      <th>IQR effect (ln Z)</th>
      <th>R^2</th>
      <th>Adj. R^2</th>
      <th>Overall F</th>
      <th>F p</th>
      <th>n</th>
    </tr>
    <tr>
      <th>Period</th>
      <th>Model</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th rowspan="2" valign="top">2004-06 Pre-crisis</th>
      <th>Model 1</th>
      <td>0.154</td>
      <td>0.065</td>
      <td>2.366</td>
      <td>0.018</td>
      <td>0.026</td>
      <td>0.281</td>
      <td>0.023</td>
      <td>0.001</td>
      <td>0.001</td>
      <td>5.598</td>
      <td>0.018</td>
      <td>7267</td>
    </tr>
    <tr>
      <th>Model 2</th>
      <td>0.180</td>
      <td>0.068</td>
      <td>2.657</td>
      <td>0.008</td>
      <td>0.047</td>
      <td>0.313</td>
      <td>0.028</td>
      <td>0.099</td>
      <td>0.098</td>
      <td>113.497</td>
      <td>0.000</td>
      <td>7267</td>
    </tr>
    <tr>
      <th rowspan="2" valign="top">2007-09 Crisis</th>
      <th>Model 1</th>
      <td>1.466</td>
      <td>0.095</td>
      <td>15.501</td>
      <td>0.000</td>
      <td>1.281</td>
      <td>1.652</td>
      <td>0.252</td>
      <td>0.034</td>
      <td>0.034</td>
      <td>240.285</td>
      <td>0.000</td>
      <td>6821</td>
    </tr>
    <tr>
      <th>Model 2</th>
      <td>1.053</td>
      <td>0.101</td>
      <td>10.402</td>
      <td>0.000</td>
      <td>0.855</td>
      <td>1.252</td>
      <td>0.181</td>
      <td>0.115</td>
      <td>0.114</td>
      <td>126.485</td>
      <td>0.000</td>
      <td>6821</td>
    </tr>
    <tr>
      <th rowspan="2" valign="top">2023-25 Recent</th>
      <th>Model 1</th>
      <td>-0.110</td>
      <td>0.080</td>
      <td>-1.372</td>
      <td>0.170</td>
      <td>-0.266</td>
      <td>0.047</td>
      <td>-0.018</td>
      <td>0.000</td>
      <td>0.000</td>
      <td>1.882</td>
      <td>0.170</td>
      <td>4259</td>
    </tr>
    <tr>
      <th>Model 2</th>
      <td>-0.226</td>
      <td>0.087</td>
      <td>-2.611</td>
      <td>0.009</td>
      <td>-0.396</td>
      <td>-0.056</td>
      <td>-0.038</td>
      <td>0.026</td>
      <td>0.024</td>
      <td>16.093</td>
      <td>0.000</td>
      <td>4259</td>
    </tr>
  </tbody>
</table>
</div>


    ======= Partial F-test: do the controls add to Model 1? ========



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Partial F</th>
      <th>df</th>
      <th>p</th>
    </tr>
    <tr>
      <th>Period</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>131.379</td>
      <td>(6, 7259)</td>
      <td>0.0</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>103.893</td>
      <td>(6, 6813)</td>
      <td>0.0</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>18.454</td>
      <td>(6, 4251)</td>
      <td>0.0</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_D2_partial_f.tex')



**Model 2 side by side (coefficient, with SE)**


```python
def stars(p):
    return "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
side = {}
for p in P:
    m = fits[p][1]
    side[p] = {k: f"{m.params[k]:.3f}{stars(m.pvalues[k])} ({m.bse[k]:.3f})" for k in m.params.index}
    side[p].update({"n": f"{int(m.nobs):,}", "R^2": f"{m.rsquared:.3f}", "Adj. R^2": f"{m.rsquared_adj:.3f}",
                    "Overall F": f"{m.fvalue:.1f}{stars(m.f_pvalue)}"})
ols_side = pd.DataFrame(side)
print("Coefficient (SE); * p < 0.05, ** p < 0.01, *** p < 0.001")
save_table(ols_side, "table_D1_ols_full", size="footnotesize", appendix="D1",
           caption=r"OLS regressions of $\ln(Z)$, full coefficients by period", label="app:D1",
           notes="Coefficient (SE); * p $<$ 0.05, ** p $<$ 0.01, *** p $<$ 0.001.")
```

    Coefficient (SE); * p < 0.05, ** p < 0.01, *** p < 0.001



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>2004-06 Pre-crisis</th>
      <th>2007-09 Crisis</th>
      <th>2023-25 Recent</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Intercept</th>
      <td>1.869*** (0.138)</td>
      <td>2.882*** (0.185)</td>
      <td>3.721*** (0.181)</td>
    </tr>
    <tr>
      <th>C(region)[T.Northeast]</th>
      <td>0.106** (0.035)</td>
      <td>0.308*** (0.053)</td>
      <td>-0.051 (0.044)</td>
    </tr>
    <tr>
      <th>C(region)[T.South]</th>
      <td>-0.097*** (0.020)</td>
      <td>-0.220*** (0.031)</td>
      <td>-0.095*** (0.027)</td>
    </tr>
    <tr>
      <th>C(region)[T.West]</th>
      <td>-0.198*** (0.032)</td>
      <td>-0.504*** (0.048)</td>
      <td>-0.200*** (0.045)</td>
    </tr>
    <tr>
      <th>div</th>
      <td>0.180** (0.068)</td>
      <td>1.053*** (0.101)</td>
      <td>-0.226** (0.087)</td>
    </tr>
    <tr>
      <th>log_assets</th>
      <td>0.189*** (0.008)</td>
      <td>-0.016 (0.011)</td>
      <td>0.075*** (0.009)</td>
    </tr>
    <tr>
      <th>liquidity</th>
      <td>0.005*** (0.001)</td>
      <td>0.017*** (0.001)</td>
      <td>-0.002* (0.001)</td>
    </tr>
    <tr>
      <th>deposit_share</th>
      <td>0.007*** (0.001)</td>
      <td>0.005*** (0.001)</td>
      <td>0.005** (0.002)</td>
    </tr>
    <tr>
      <th>n</th>
      <td>7,267</td>
      <td>6,821</td>
      <td>4,259</td>
    </tr>
    <tr>
      <th>R^2</th>
      <td>0.099</td>
      <td>0.115</td>
      <td>0.026</td>
    </tr>
    <tr>
      <th>Adj. R^2</th>
      <td>0.098</td>
      <td>0.114</td>
      <td>0.024</td>
    </tr>
    <tr>
      <th>Overall F</th>
      <td>113.5***</td>
      <td>126.5***</td>
      <td>16.1***</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_D1_ols_full.tex')




```python
# Appendix E3: predicted ln(Z) from Model 2 for a typical bank (median controls)
print(" Appendix E3: Predicted ln(Z) for a typical bank ".center(64, "="))
pred = []
for p in P:
    s, m2 = df[df["period"] == p], fits[p][1]                       # fits[p] = (Model 1, Model 2)
    typical = {c: s[c].median() for c in CONTROLS}
    for q in QUARTILES:
        div_q = s.loc[s["div_q"] == q, "div"].median()
        for r in ["Midwest", "Northeast", "South", "West"]:
            new_bank = pd.DataFrame([{**typical, "div": div_q, "region": r}])
            pred.append({"Period": p, "Quartile": q, "Region": r, "pred_ln_z": float(m2.predict(new_bank).iloc[0])})
pred = pd.DataFrame(pred).pivot_table(index=["Period", "Quartile"], columns="Region", values="pred_ln_z")
pred = pred.reindex(pd.MultiIndex.from_product([P, QUARTILES], names=["Period", "Quartile"]))
save_table(pred, "table_E3_predictions",
           caption=r"Predicted $\ln(Z)$ for a typical bank by quartile median Div and region (Model 2)",
           label="app:E5", appendix="E3",
           notes="Controls held at their period medians.")
```

    ======= Appendix E3: Predicted ln(Z) for a typical bank ========



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Region</th>
      <th>Midwest</th>
      <th>Northeast</th>
      <th>South</th>
      <th>West</th>
    </tr>
    <tr>
      <th>Period</th>
      <th>Quartile</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th rowspan="4" valign="top">2004-06 Pre-crisis</th>
      <th>Q1 (least)</th>
      <td>4.883</td>
      <td>4.988</td>
      <td>4.786</td>
      <td>4.685</td>
    </tr>
    <tr>
      <th>Q2</th>
      <td>4.911</td>
      <td>5.017</td>
      <td>4.815</td>
      <td>4.713</td>
    </tr>
    <tr>
      <th>Q3</th>
      <td>4.924</td>
      <td>5.029</td>
      <td>4.827</td>
      <td>4.726</td>
    </tr>
    <tr>
      <th>Q4 (most)</th>
      <td>4.934</td>
      <td>5.039</td>
      <td>4.837</td>
      <td>4.736</td>
    </tr>
    <tr>
      <th rowspan="4" valign="top">2007-09 Crisis</th>
      <th>Q1 (least)</th>
      <td>4.011</td>
      <td>4.319</td>
      <td>3.791</td>
      <td>3.507</td>
    </tr>
    <tr>
      <th>Q2</th>
      <td>4.179</td>
      <td>4.487</td>
      <td>3.959</td>
      <td>3.675</td>
    </tr>
    <tr>
      <th>Q3</th>
      <td>4.263</td>
      <td>4.571</td>
      <td>4.043</td>
      <td>3.759</td>
    </tr>
    <tr>
      <th>Q4 (most)</th>
      <td>4.327</td>
      <td>4.634</td>
      <td>4.107</td>
      <td>3.822</td>
    </tr>
    <tr>
      <th rowspan="4" valign="top">2023-25 Recent</th>
      <th>Q1 (least)</th>
      <td>4.985</td>
      <td>4.934</td>
      <td>4.890</td>
      <td>4.784</td>
    </tr>
    <tr>
      <th>Q2</th>
      <td>4.949</td>
      <td>4.898</td>
      <td>4.854</td>
      <td>4.748</td>
    </tr>
    <tr>
      <th>Q3</th>
      <td>4.931</td>
      <td>4.880</td>
      <td>4.837</td>
      <td>4.731</td>
    </tr>
    <tr>
      <th>Q4 (most)</th>
      <td>4.916</td>
      <td>4.865</td>
      <td>4.821</td>
      <td>4.716</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_E3_predictions.tex')



#### 5.2.2 Diagnostics

1. **Multicolinearity (VIF)**: how much overalap among predictors inflates each coefficient variance?
2. **Residuals vs Fitted**: To check the spread of constant
3. **Normal Q-Q plot of residuals**: Are errors roughly normal?




```python
# 4.2 Diagnostics for Model 2: multicollinearity (VIF), constant variance, normal residuals (Weeks 8–9)

# Multicollinearity: VIF for each predictor in Model 2 
LABELS = {"div": "Diversification", "log_assets": "ln(assets)", "liquidity": "Liquidity (%)",
          "deposit_share": "Deposits (%)", "C(region)[T.Northeast]": "Northeast",
          "C(region)[T.South]": "South", "C(region)[T.West]": "West"}
vif = {}
for p in P:
    X = fits[p][1].model.exog
    names = fits[p][1].model.exog_names
    vif[p] = {LABELS[n]: variance_inflation_factor(X, i) for i, n in enumerate(names) if n != "Intercept"}
vif = pd.DataFrame(vif).reindex(list(LABELS.values()))

print(" Table D3: VIF for Model 2 predictors ".center(64, "="))
save_table(vif, "table_D3_vif", caption="Variance inflation factors for Model 2 predictors",
           label="app:D3", appendix="D3")

# Constant variance and normality: residuals vs fitted (top) and normal Q–Q (bottom) 
print(" Model 2 residual diagnostics ".center(64, "="))
fig, axes = plt.subplots(2, 3, figsize=(11, 6))
for j, p in enumerate(P):
    m2 = fits[p][1]
    axes[0, j].scatter(m2.fittedvalues, m2.resid, s=3, alpha=0.3, color=COLORS[p])
    axes[0, j].axhline(0, color="k", lw=0.8)
    axes[0, j].set(title=p, xlabel="Fitted ln(Z)", ylabel="Residual")
    stats.probplot(m2.resid, plot=axes[1, j])
    axes[1, j].get_lines()[0].set(markersize=2, alpha=0.4, color=COLORS[p])
    axes[1, j].set_title("")
fig.tight_layout()
save_fig(fig, "figure_7_ols_residuals")

# Constant variance in numbers: residual SD in each fifth of fitted values 
spread = {}
for p in P:
    m2 = fits[p][1]
    fifths = pd.qcut(m2.fittedvalues, 5, labels=["Lowest", "2nd", "3rd", "4th", "Highest"])
    spread[p] = m2.resid.groupby(fifths, observed=True).std()
spread = pd.DataFrame(spread).T
spread["Ratio (max/min)"] = spread.max(axis=1) / spread.min(axis=1)

print(" Residual SD by fifth of fitted ln(Z) ".center(64, "="))
save_table(spread, "table_10_residual_sd",
           caption=r"Residual SD by fifth of fitted $\ln(Z)$", label="tab:residual_sd")
```

    ============= Table D3: VIF for Model 2 predictors =============



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>2004-06 Pre-crisis</th>
      <th>2007-09 Crisis</th>
      <th>2023-25 Recent</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Diversification</th>
      <td>1.208</td>
      <td>1.249</td>
      <td>1.204</td>
    </tr>
    <tr>
      <th>ln(assets)</th>
      <td>1.203</td>
      <td>1.143</td>
      <td>1.142</td>
    </tr>
    <tr>
      <th>Liquidity (%)</th>
      <td>1.048</td>
      <td>1.077</td>
      <td>1.115</td>
    </tr>
    <tr>
      <th>Deposits (%)</th>
      <td>1.136</td>
      <td>1.108</td>
      <td>1.186</td>
    </tr>
    <tr>
      <th>Northeast</th>
      <td>1.332</td>
      <td>1.294</td>
      <td>1.243</td>
    </tr>
    <tr>
      <th>South</th>
      <td>1.186</td>
      <td>1.204</td>
      <td>1.185</td>
    </tr>
    <tr>
      <th>West</th>
      <td>1.187</td>
      <td>1.225</td>
      <td>1.186</td>
    </tr>
  </tbody>
</table>
</div>


    ================= Model 2 residual diagnostics =================



    
![png](README_files/README_75_3.png)
    


    ============= Residual SD by fifth of fitted ln(Z) =============



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Lowest</th>
      <th>2nd</th>
      <th>3rd</th>
      <th>4th</th>
      <th>Highest</th>
      <th>Ratio (max/min)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>0.824</td>
      <td>0.753</td>
      <td>0.747</td>
      <td>0.717</td>
      <td>0.767</td>
      <td>1.150</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>1.369</td>
      <td>1.160</td>
      <td>1.035</td>
      <td>0.972</td>
      <td>0.980</td>
      <td>1.408</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>0.946</td>
      <td>0.779</td>
      <td>0.735</td>
      <td>0.689</td>
      <td>0.732</td>
      <td>1.374</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_10_residual_sd.tex')




```python
fig, ax = plt.subplots(figsize=(6.5, 3.2))
for k, (model, mk) in enumerate([("Model 1", "s"), ("Model 2", "o")]):
    for i, p in enumerate(P):
        r = ols_div.loc[(p, model)]
        y = i + (k - 0.5) * 0.25
        ax.errorbar(r["b (div)"], y, xerr=[[r["b (div)"] - r["CI low"]], [r["CI high"] - r["b (div)"]]],
                    fmt=mk, color=COLORS[p], mfc="white" if model == "Model 1" else COLORS[p], capsize=3,
                    label=model if i == 1 else None)
ax.axvline(0, color="k", lw=0.8)
ax.set_yticks(range(3), P); ax.invert_yaxis()
ax.set_xlabel("Coefficient on diversification, 95% CI")
ax.legend(fontsize=8) 
save_fig(fig, "figure_8_ols_coefficients")
```


    
![png](README_files/README_76_0.png)
    





    PosixPath('output/figures/figure_8_ols_coefficients.png')



#### 5.2.3 Linearity Check


```python
print(" Figure D4: Linearity check, mean ln(Z) in 20 bins of Div ".center(64, "="))
fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True)
for ax, p in zip(axes, P):
    s = df[df["period"] == p]
    m1 = fits[p][0]
    bins = s.groupby(pd.qcut(s["div"], 20), observed=True)[["div", "ln_z"]].mean()
    xs = np.linspace(s["div"].min(), s["div"].max(), 50)
    ax.scatter(s["div"], s["ln_z"], s=2, alpha=0.08, color="grey")
    ax.plot(bins["div"], bins["ln_z"], "o", ms=4, color=COLORS[p], label="Mean ln(Z) in 20 bins")
    ax.plot(xs, m1.params["Intercept"] + m1.params["div"] * xs, color="k", lw=1.2, label="Fitted line")
    ax.set(title=p, xlabel="Diversification (1 − HHI)")
    ax.set_ylim(df["ln_z"].quantile(0.005), df["ln_z"].quantile(0.995))
axes[0].set_ylabel("ln(Z)"); axes[0].legend(fontsize=7, loc="lower left")
fig.tight_layout()
save_fig(fig, "figure_D4_linearity")
```

    === Figure D4: Linearity check, mean ln(Z) in 20 bins of Div ===



    
![png](README_files/README_78_1.png)
    





    PosixPath('output/figures/figure_D4_linearity.png')



#### 5.2.4 Unusual observations: outliers, high leverage, influential banks


```python

unusual_rows, flags, influential = [], {}, []
for p in P:
    s, m1 = df[df["period"] == p], fits[p][0]
    div, lnz, n = s["div"].to_numpy(), s["ln_z"].to_numpy(), len(s)

    std_resid = (m1.resid / np.sqrt(m1.scale)).to_numpy()    # outlier: residual more than 3 SDs
    z_div = (div - div.mean()) / div.std(ddof=1)               # high leverage: Div more than 3 SDs from mean
    outlier, lever = np.abs(std_resid) > 3, np.abs(z_div) > 3
    flags[p] = pd.Series(outlier | lever, index=s.index)

    # influence: slope with each bank removed, from b1 = Sxy / Sxx (exact, no refitting)
    dx, dy, k = div - div.mean(), lnz - lnz.mean(), n / (n - 1)
    b1_without = ((dx * dy).sum() - k * dx * dy) / ((dx ** 2).sum() - k * dx ** 2)
    max_change = np.abs(b1_without - m1.params["div"]).max()

    # the three banks whose removal moves the Model 1 slope most, in SEs
    change_se = np.abs(b1_without - m1.params["div"]) / m1.bse["div"]
    top3 = (s.assign(change_in_SE=change_se)
              .nlargest(3, "change_in_SE")[["bank_id", "bank_name", "div", "ln_z", "change_in_SE"]])
    top3.insert(0, "period", p)
    influential.append(top3)

    unusual_rows.append({"Period": p, "n": n, "Outliers (|e/s| > 3)": outlier.sum(),
                         "High leverage (|z| > 3)": lever.sum(), "Both": (outlier & lever).sum(),
                         "Flagged in total": (outlier | lever).sum(),
                         "Largest change in slope / SE": max_change / m1.bse["div"]})
unusual = pd.DataFrame(unusual_rows).set_index("Period")
print(" Table E1: Outliers, high-leverage banks and influence on the slope ".center(64, "="))
save_table(unusual, "table_E1_unusual_obs",
           caption="Outliers, high-leverage banks and influence on the slope", label="app:E1", appendix="E1")

print(" Appendix E1 note: three most influential banks per period ".center(64, "="))
influential = pd.concat(influential).set_index(["period", "bank_id"])
save_table(influential, "table_E1_influential_banks",
           caption="Three most influential banks per period (change in the Model 1 slope, in SEs)",
           label="app:E1_influential")
```

     Table E1: Outliers, high-leverage banks and influence on the slope 



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>n</th>
      <th>Outliers (|e/s| &gt; 3)</th>
      <th>High leverage (|z| &gt; 3)</th>
      <th>Both</th>
      <th>Flagged in total</th>
      <th>Largest change in slope / SE</th>
    </tr>
    <tr>
      <th>Period</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>7267</td>
      <td>57</td>
      <td>164</td>
      <td>3</td>
      <td>218</td>
      <td>0.199</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>6821</td>
      <td>74</td>
      <td>142</td>
      <td>2</td>
      <td>214</td>
      <td>0.148</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>4259</td>
      <td>52</td>
      <td>100</td>
      <td>6</td>
      <td>146</td>
      <td>0.252</td>
    </tr>
  </tbody>
</table>
</div>


    == Appendix E1 note: three most influential banks per period ===



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th></th>
      <th>bank_name</th>
      <th>div</th>
      <th>ln_z</th>
      <th>change_in_SE</th>
    </tr>
    <tr>
      <th>period</th>
      <th>bank_id</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th rowspan="3" valign="top">2004-06 Pre-crisis</th>
      <th>2947556</th>
      <td>FIRST ELECTRONIC BANK</td>
      <td>0.000</td>
      <td>1.643</td>
      <td>0.199</td>
    </tr>
    <tr>
      <th>2467670</th>
      <td>CROSS COUNTRY BANK</td>
      <td>0.000</td>
      <td>2.196</td>
      <td>0.164</td>
    </tr>
    <tr>
      <th>2689191</th>
      <td>INFIBANK, N.A.</td>
      <td>0.025</td>
      <td>2.309</td>
      <td>0.151</td>
    </tr>
    <tr>
      <th rowspan="3" valign="top">2007-09 Crisis</th>
      <th>65205</th>
      <td>TORRINGTON SAVINGS BANK, THE</td>
      <td>0.032</td>
      <td>6.911</td>
      <td>0.148</td>
    </tr>
    <tr>
      <th>147174</th>
      <td>STERLING BANK</td>
      <td>0.297</td>
      <td>-3.043</td>
      <td>0.148</td>
    </tr>
    <tr>
      <th>644776</th>
      <td>UNITED ROOSEVELT SAVINGS BANK</td>
      <td>0.035</td>
      <td>6.829</td>
      <td>0.144</td>
    </tr>
    <tr>
      <th rowspan="3" valign="top">2023-25 Recent</th>
      <th>403254</th>
      <td>TRANSACT BANK, NATIONAL ASSOCIATION</td>
      <td>0.000</td>
      <td>1.611</td>
      <td>0.252</td>
    </tr>
    <tr>
      <th>382274</th>
      <td>KENTLAND FEDERAL SAVINGS AND LOAN ASSOCIATION</td>
      <td>0.045</td>
      <td>1.372</td>
      <td>0.249</td>
    </tr>
    <tr>
      <th>1225761</th>
      <td>WELLS FARGO NATIONAL BANK WEST</td>
      <td>0.000</td>
      <td>2.258</td>
      <td>0.203</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_E1_influential_banks.tex')




```python
# Compare the fitted lines and the diversification coefficient with and without all flagged banks
rows = []
fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True)
for ax, p in zip(axes, P):
    s = df[df["period"] == p].copy(); s["region"] = s["region"].cat.remove_unused_categories()
    keep = ~flags[p]
    m1_wo, m2_wo = smf.ols(F1, s[keep]).fit(), smf.ols(F2, s[keep]).fit()
    rows.append({"Period": p, "Banks removed": int((~keep).sum()),
                 "Model 1 b(div), all": fits[p][0].params["div"], "Model 1 b(div), without": m1_wo.params["div"],
                 "Model 2 b(div), all": fits[p][1].params["div"], "Model 2 b(div), without": m2_wo.params["div"],
                 "Model 2 SE, all": fits[p][1].bse["div"]})
    std_resid = fits[p][0].resid / np.sqrt(fits[p][0].scale)
    z_x = (s["div"] - s["div"].mean()) / s["div"].std(ddof=1)
    ax.scatter(s["div"], s["ln_z"], s=2, alpha=0.1, color="grey")
    ax.scatter(s.loc[z_x.abs() > 3, "div"], s.loc[z_x.abs() > 3, "ln_z"], s=8, color="#8172B3", label="High leverage")
    ax.scatter(s.loc[std_resid.abs() > 3, "div"], s.loc[std_resid.abs() > 3, "ln_z"], s=8, color="#DD8452", label="Outlier")
    xs = np.linspace(s["div"].min(), s["div"].max(), 50)
    ax.plot(xs, fits[p][0].params["Intercept"] + fits[p][0].params["div"] * xs, color="k", lw=1.4, label="All banks")
    ax.plot(xs, m1_wo.params["Intercept"] + m1_wo.params["div"] * xs, color=COLORS[p], lw=1.4, ls="--", label="Without flagged banks")
    ax.set_title(p); ax.set_xlabel("Diversification (1 - HHI)")
axes[0].set_ylabel("ln(Z)"); axes[0].legend(fontsize=7, markerscale=2)
fig.tight_layout()
save_fig(fig, "figure_E2_with_without_flagged")
with_without = pd.DataFrame(rows).set_index("Period")
save_table(with_without, "table_13_robustness",
           caption="Diversification coefficient with and without outliers and high-leverage banks",
           label="tab:robustness")
save_table(with_without, "table_E2_with_without_flagged",
           caption="Fitted slopes with and without flagged banks", label="app:E2", appendix="E2")
```


    
![png](README_files/README_81_0.png)
    



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Banks removed</th>
      <th>Model 1 b(div), all</th>
      <th>Model 1 b(div), without</th>
      <th>Model 2 b(div), all</th>
      <th>Model 2 b(div), without</th>
      <th>Model 2 SE, all</th>
    </tr>
    <tr>
      <th>Period</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>218</td>
      <td>0.154</td>
      <td>0.067</td>
      <td>0.180</td>
      <td>0.116</td>
      <td>0.068</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>214</td>
      <td>1.466</td>
      <td>1.744</td>
      <td>1.053</td>
      <td>1.345</td>
      <td>0.101</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>146</td>
      <td>-0.110</td>
      <td>-0.396</td>
      <td>-0.226</td>
      <td>-0.440</td>
      <td>0.087</td>
    </tr>
  </tbody>
</table>
</div>



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Banks removed</th>
      <th>Model 1 b(div), all</th>
      <th>Model 1 b(div), without</th>
      <th>Model 2 b(div), all</th>
      <th>Model 2 b(div), without</th>
      <th>Model 2 SE, all</th>
    </tr>
    <tr>
      <th>Period</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>2004-06 Pre-crisis</th>
      <td>218</td>
      <td>0.154</td>
      <td>0.067</td>
      <td>0.180</td>
      <td>0.116</td>
      <td>0.068</td>
    </tr>
    <tr>
      <th>2007-09 Crisis</th>
      <td>214</td>
      <td>1.466</td>
      <td>1.744</td>
      <td>1.053</td>
      <td>1.345</td>
      <td>0.101</td>
    </tr>
    <tr>
      <th>2023-25 Recent</th>
      <td>146</td>
      <td>-0.110</td>
      <td>-0.396</td>
      <td>-0.226</td>
      <td>-0.440</td>
      <td>0.087</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_E2_with_without_flagged.tex')



### 5.3 RQ2b: Is Diversification slope different in the crisis? 

From section 5.2 (model 2) we already have seperate regression, one per period. 
| Period | Div Slope | 95% CI|
|---|---|---|
|Pre-crisis| 0.180 | [0.047, 0.313] |
|Crisis | 1.053 | [0.855, 1.252] |
|Recent | -0.226 | [-0.396, -0.056] |

The slope of diversification (Div Slope) looks bigger, but to test the significance we need to a test.

In this section we will add all bank-periods into one dataset and add **period dummies**:
* `Crisis = 1` if the row is from 2007-2009, otherwise 0.
* `Recent = 1` if the row is from 2023-2025, otherwise 0 (so we can differentiate 2004-2006 to 2023-2025)

$\ln Z = \beta_0 + \beta_1 \mathrm{Div} + \gamma_1 \mathrm{Crisis} + \gamma_2 \mathrm{Recent} + \delta_1 (\mathrm{Div} \times \mathrm{Crisis}) + \delta_2 (\mathrm{Div} \times \mathrm{Recent}) + \text{controls} + \varepsilon$


```python
# RQ2b: does the Div slope differ by period? Pooled model with Div × period interactions (Week 9)
# Period has 3 categories -> 2 dummies (Crisis, Recent); pre-crisis is the reference.
# Controls are also interacted with period, so their effects can change between periods.
CTRL = "log_assets + liquidity + deposit_share + C(region)"
full    = smf.ols(f"ln_z ~ div * C(period) + ({CTRL}) * C(period)", df).fit()   # Div slope differs by period
reduced = smf.ols(f"ln_z ~ div + C(period) + ({CTRL}) * C(period)", df).fit()   # one common Div slope
crisis_ref = smf.ols(f"ln_z ~ div * C(period, Treatment('{P[1]}')) + ({CTRL}) * C(period, Treatment('{P[1]}'))", df).fit()


# Slope differences: beta1 = pre-crisis slope, delta1 = crisis − pre, delta2 = recent − pre;
# the crisis-reference model gives recent − crisis directly
terms = ["div", f"div:C(period)[T.{P[1]}]", f"div:C(period)[T.{P[2]}]"]
rec = f"div:C(period, Treatment('{P[1]}'))[T.{P[2]}]"
rows = [(full, t) for t in terms] + [(crisis_ref, rec)]
inter = pd.DataFrame([{"b": m.params[t], "SE": m.bse[t], "t": m.tvalues[t], "p": m.pvalues[t],
                       "CI low": m.conf_int().loc[t, 0], "CI high": m.conf_int().loc[t, 1]} for m, t in rows],
                     index=["Div slope, pre-crisis (β1)", "Crisis − pre-crisis (δ1)",
                            "Recent − pre-crisis (δ2)", "Recent − crisis"])

# Partial F-test (H3): H0 delta1 = delta2 = 0, i.e. the Div slope is the same in all periods
pf = anova_lm(reduced, full)
partial_inter = pd.DataFrame({"Partial F": [pf.loc[1, "F"]],
                              "df": [f"({int(pf.loc[1, 'df_diff'])}, {int(full.df_resid)})"],
                              "p": [pf.loc[1, "Pr(>F)"]]}, index=["H0: same Div slope in all periods"])

print(" Differences in the Div slope between periods ".center(64, "="))
save_table(inter, "table_12_interaction",
           caption="Interaction model: differences in the diversification slope between periods",
           label="tab:interaction")
print("Partial F-test: is the Div slope the same in all periods?")
display(partial_inter)

# Appendix F1: every coefficient of the pooled interaction model, with the partial F in the note
interaction_full = pd.DataFrame({"b": full.params, "SE": full.bse, "t": full.tvalues, "p": full.pvalues,
                                 "CI low": full.conf_int()[0], "CI high": full.conf_int()[1]})
pf_note = partial_inter.iloc[0]
save_table(interaction_full, "table_F1_interaction_full", size="footnotesize",
           caption="Pooled interaction model: all coefficients (pre-crisis is the reference period)",
           label="app:F1", appendix="F1",
           notes=f"Partial F-test of one Div slope in all periods: F = {pf_note['Partial F']:.1f} on {pf_note['df']}, "
                 + ("p $<$ 0.001." if pf_note['p'] < 0.001 else f"p = {pf_note['p']:.3f}."))

# Check: implied slopes (β1, β1 + δ1, β1 + δ2) equal the separate Model 2 slopes
implied = [full.params["div"], full.params["div"] + full.params[terms[1]], full.params["div"] + full.params[terms[2]]]
print("Implied slopes:", np.round(implied, 4), "| separate Model 2:", np.round([fits[p][1].params["div"] for p in P], 4))
```

    ========= Differences in the Div slope between periods =========



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>b</th>
      <th>SE</th>
      <th>t</th>
      <th>p</th>
      <th>CI low</th>
      <th>CI high</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Div slope, pre-crisis (β1)</th>
      <td>0.180</td>
      <td>0.081</td>
      <td>2.218</td>
      <td>0.027</td>
      <td>0.021</td>
      <td>0.339</td>
    </tr>
    <tr>
      <th>Crisis − pre-crisis (δ1)</th>
      <td>0.873</td>
      <td>0.116</td>
      <td>7.521</td>
      <td>0.000</td>
      <td>0.645</td>
      <td>1.100</td>
    </tr>
    <tr>
      <th>Recent − pre-crisis (δ2)</th>
      <td>-0.406</td>
      <td>0.130</td>
      <td>-3.128</td>
      <td>0.002</td>
      <td>-0.661</td>
      <td>-0.152</td>
    </tr>
    <tr>
      <th>Recent − crisis</th>
      <td>-1.279</td>
      <td>0.131</td>
      <td>-9.769</td>
      <td>0.000</td>
      <td>-1.536</td>
      <td>-1.023</td>
    </tr>
  </tbody>
</table>
</div>


    Partial F-test: is the Div slope the same in all periods?



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Partial F</th>
      <th>df</th>
      <th>p</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>H0: same Div slope in all periods</th>
      <td>53.771645</td>
      <td>(2, 18323)</td>
      <td>5.194414e-24</td>
    </tr>
  </tbody>
</table>
</div>



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>b</th>
      <th>SE</th>
      <th>t</th>
      <th>p</th>
      <th>CI low</th>
      <th>CI high</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Intercept</th>
      <td>1.869</td>
      <td>0.166</td>
      <td>11.271</td>
      <td>0.000</td>
      <td>1.544</td>
      <td>2.194</td>
    </tr>
    <tr>
      <th>C(period)[T.2007-09 Crisis]</th>
      <td>1.013</td>
      <td>0.224</td>
      <td>4.515</td>
      <td>0.000</td>
      <td>0.573</td>
      <td>1.453</td>
    </tr>
    <tr>
      <th>C(period)[T.2023-25 Recent]</th>
      <td>1.852</td>
      <td>0.269</td>
      <td>6.889</td>
      <td>0.000</td>
      <td>1.325</td>
      <td>2.379</td>
    </tr>
    <tr>
      <th>C(region)[T.Northeast]</th>
      <td>0.106</td>
      <td>0.042</td>
      <td>2.492</td>
      <td>0.013</td>
      <td>0.023</td>
      <td>0.189</td>
    </tr>
    <tr>
      <th>C(region)[T.South]</th>
      <td>-0.097</td>
      <td>0.024</td>
      <td>-3.954</td>
      <td>0.000</td>
      <td>-0.144</td>
      <td>-0.049</td>
    </tr>
    <tr>
      <th>C(region)[T.West]</th>
      <td>-0.198</td>
      <td>0.038</td>
      <td>-5.176</td>
      <td>0.000</td>
      <td>-0.273</td>
      <td>-0.123</td>
    </tr>
    <tr>
      <th>C(region)[T.Northeast]:C(period)[T.2007-09 Crisis]</th>
      <td>0.202</td>
      <td>0.061</td>
      <td>3.329</td>
      <td>0.001</td>
      <td>0.083</td>
      <td>0.321</td>
    </tr>
    <tr>
      <th>C(region)[T.South]:C(period)[T.2007-09 Crisis]</th>
      <td>-0.123</td>
      <td>0.035</td>
      <td>-3.504</td>
      <td>0.000</td>
      <td>-0.192</td>
      <td>-0.054</td>
    </tr>
    <tr>
      <th>C(region)[T.West]:C(period)[T.2007-09 Crisis]</th>
      <td>-0.307</td>
      <td>0.055</td>
      <td>-5.593</td>
      <td>0.000</td>
      <td>-0.414</td>
      <td>-0.199</td>
    </tr>
    <tr>
      <th>C(region)[T.Northeast]:C(period)[T.2023-25 Recent]</th>
      <td>-0.157</td>
      <td>0.067</td>
      <td>-2.351</td>
      <td>0.019</td>
      <td>-0.287</td>
      <td>-0.026</td>
    </tr>
    <tr>
      <th>C(region)[T.South]:C(period)[T.2023-25 Recent]</th>
      <td>0.002</td>
      <td>0.040</td>
      <td>0.048</td>
      <td>0.962</td>
      <td>-0.077</td>
      <td>0.081</td>
    </tr>
    <tr>
      <th>C(region)[T.West]:C(period)[T.2023-25 Recent]</th>
      <td>-0.003</td>
      <td>0.065</td>
      <td>-0.039</td>
      <td>0.969</td>
      <td>-0.130</td>
      <td>0.125</td>
    </tr>
    <tr>
      <th>div</th>
      <td>0.180</td>
      <td>0.081</td>
      <td>2.218</td>
      <td>0.027</td>
      <td>0.021</td>
      <td>0.339</td>
    </tr>
    <tr>
      <th>div:C(period)[T.2007-09 Crisis]</th>
      <td>0.873</td>
      <td>0.116</td>
      <td>7.521</td>
      <td>0.000</td>
      <td>0.645</td>
      <td>1.100</td>
    </tr>
    <tr>
      <th>div:C(period)[T.2023-25 Recent]</th>
      <td>-0.406</td>
      <td>0.130</td>
      <td>-3.128</td>
      <td>0.002</td>
      <td>-0.661</td>
      <td>-0.152</td>
    </tr>
    <tr>
      <th>log_assets</th>
      <td>0.189</td>
      <td>0.009</td>
      <td>20.481</td>
      <td>0.000</td>
      <td>0.171</td>
      <td>0.207</td>
    </tr>
    <tr>
      <th>log_assets:C(period)[T.2007-09 Crisis]</th>
      <td>-0.205</td>
      <td>0.013</td>
      <td>-15.864</td>
      <td>0.000</td>
      <td>-0.230</td>
      <td>-0.179</td>
    </tr>
    <tr>
      <th>log_assets:C(period)[T.2023-25 Recent]</th>
      <td>-0.114</td>
      <td>0.014</td>
      <td>-8.342</td>
      <td>0.000</td>
      <td>-0.140</td>
      <td>-0.087</td>
    </tr>
    <tr>
      <th>liquidity</th>
      <td>0.005</td>
      <td>0.001</td>
      <td>6.975</td>
      <td>0.000</td>
      <td>0.004</td>
      <td>0.006</td>
    </tr>
    <tr>
      <th>liquidity:C(period)[T.2007-09 Crisis]</th>
      <td>0.012</td>
      <td>0.001</td>
      <td>11.285</td>
      <td>0.000</td>
      <td>0.010</td>
      <td>0.014</td>
    </tr>
    <tr>
      <th>liquidity:C(period)[T.2023-25 Recent]</th>
      <td>-0.007</td>
      <td>0.001</td>
      <td>-5.764</td>
      <td>0.000</td>
      <td>-0.009</td>
      <td>-0.004</td>
    </tr>
    <tr>
      <th>deposit_share</th>
      <td>0.007</td>
      <td>0.001</td>
      <td>6.114</td>
      <td>0.000</td>
      <td>0.005</td>
      <td>0.010</td>
    </tr>
    <tr>
      <th>deposit_share:C(period)[T.2007-09 Crisis]</th>
      <td>-0.002</td>
      <td>0.002</td>
      <td>-1.148</td>
      <td>0.251</td>
      <td>-0.005</td>
      <td>0.001</td>
    </tr>
    <tr>
      <th>deposit_share:C(period)[T.2023-25 Recent]</th>
      <td>-0.002</td>
      <td>0.002</td>
      <td>-0.881</td>
      <td>0.379</td>
      <td>-0.007</td>
      <td>0.002</td>
    </tr>
  </tbody>
</table>
</div>


    Implied slopes: [ 0.1801  1.053  -0.2262] | separate Model 2: [ 0.1801  1.053  -0.2262]


**Independence caveat**


```python
n_banks, n_rows = df["bank_id"].nunique(), len(df)
print(f"Bank-periods: {n_rows:,}; distinct banks: {n_banks:,}; banks in more than one period: "
      f"{(df.groupby('bank_id').size() > 1).sum():,}")
```

    Bank-periods: 18,347; distinct banks: 8,226; banks in more than one period: 6,543


## 6. Summary of All the Tests


```python
def fmt_p(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"

summary = []
for p in P:
    a, c = anova.loc[p], conditions.loc[p]
    r2 = ols_div.loc[(p, "Model 2")]
    summary += [
        {"Period": p, "Test": "F-test, largest vs smallest quartile variance", "Statistic": f"F = {c['F']:.2f}", "p": c["p (two-tailed)"]},
        {"Period": p, "Test": "One-way ANOVA (W8)", "Statistic": f"F{a['df']} = {a['F']:.2f}, eta^2 = {a['eta^2']:.3f}", "p": a["p"]},
        {"Period": p, "Test": "Welch's ANOVA (W8)", "Statistic": f"F = {a['Welch F']:.2f}", "p": a["Welch p"]},
        {"Period": p, "Test": "Model 2: overall F-test (W9)", "Statistic": f"F = {r2['Overall F']:.1f}", "p": r2["F p"]},
        {"Period": p, "Test": "Model 2: t-test on diversification (W9)", "Statistic": f"b = {r2['b (div)']:.3f}, t = {r2['t']:.2f}", "p": r2["p"]},
        {"Period": p, "Test": "Partial F-test: controls (W9)", "Statistic": f"F = {partial.loc[p, 'Partial F']:.1f}", "p": partial.loc[p, "p"]},
    ]
summary += [
    {"Period": "Pooled", "Test": "t-test: div × Crisis (W9)", "Statistic": f"b = {inter.iloc[1]['b']:.3f}", "p": inter.iloc[1]["p"]},
    {"Period": "Pooled", "Test": "t-test: div × Recent (W9)", "Statistic": f"b = {inter.iloc[2]['b']:.3f}", "p": inter.iloc[2]["p"]},
    {"Period": "Pooled", "Test": "Partial F-test: same slope in all periods (W9)",
     "Statistic": f"F = {partial_inter.iloc[0]['Partial F']:.1f}", "p": partial_inter.iloc[0]["p"]},
]
summary = pd.DataFrame(summary)
summary["Reject H0 at 5%"] = summary["p"] < 0.05
summary["p"] = summary["p"].map(fmt_p)
save_table(summary, "table_H1_all_tests", index=False, size="footnotesize",
           caption="Summary of all statistical tests", label="app:H1", appendix="H1")
```


<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>Period</th>
      <th>Test</th>
      <th>Statistic</th>
      <th>p</th>
      <th>Reject H0 at 5%</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>2004-06 Pre-crisis</td>
      <td>F-test, largest vs smallest quartile variance</td>
      <td>F = 1.21</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>1</th>
      <td>2004-06 Pre-crisis</td>
      <td>One-way ANOVA (W8)</td>
      <td>F(3, 7263) = 1.93, eta^2 = 0.001</td>
      <td>0.122</td>
      <td>False</td>
    </tr>
    <tr>
      <th>2</th>
      <td>2004-06 Pre-crisis</td>
      <td>Welch's ANOVA (W8)</td>
      <td>F = 1.93</td>
      <td>0.123</td>
      <td>False</td>
    </tr>
    <tr>
      <th>3</th>
      <td>2004-06 Pre-crisis</td>
      <td>Model 2: overall F-test (W9)</td>
      <td>F = 113.5</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>4</th>
      <td>2004-06 Pre-crisis</td>
      <td>Model 2: t-test on diversification (W9)</td>
      <td>b = 0.180, t = 2.66</td>
      <td>0.008</td>
      <td>True</td>
    </tr>
    <tr>
      <th>5</th>
      <td>2004-06 Pre-crisis</td>
      <td>Partial F-test: controls (W9)</td>
      <td>F = 131.4</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>6</th>
      <td>2007-09 Crisis</td>
      <td>F-test, largest vs smallest quartile variance</td>
      <td>F = 2.26</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>7</th>
      <td>2007-09 Crisis</td>
      <td>One-way ANOVA (W8)</td>
      <td>F(3, 6817) = 107.74, eta^2 = 0.045</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>8</th>
      <td>2007-09 Crisis</td>
      <td>Welch's ANOVA (W8)</td>
      <td>F = 104.02</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>9</th>
      <td>2007-09 Crisis</td>
      <td>Model 2: overall F-test (W9)</td>
      <td>F = 126.5</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>10</th>
      <td>2007-09 Crisis</td>
      <td>Model 2: t-test on diversification (W9)</td>
      <td>b = 1.053, t = 10.40</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>11</th>
      <td>2007-09 Crisis</td>
      <td>Partial F-test: controls (W9)</td>
      <td>F = 103.9</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>12</th>
      <td>2023-25 Recent</td>
      <td>F-test, largest vs smallest quartile variance</td>
      <td>F = 1.44</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>13</th>
      <td>2023-25 Recent</td>
      <td>One-way ANOVA (W8)</td>
      <td>F(3, 4255) = 4.69, eta^2 = 0.003</td>
      <td>0.003</td>
      <td>True</td>
    </tr>
    <tr>
      <th>14</th>
      <td>2023-25 Recent</td>
      <td>Welch's ANOVA (W8)</td>
      <td>F = 4.73</td>
      <td>0.003</td>
      <td>True</td>
    </tr>
    <tr>
      <th>15</th>
      <td>2023-25 Recent</td>
      <td>Model 2: overall F-test (W9)</td>
      <td>F = 16.1</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>16</th>
      <td>2023-25 Recent</td>
      <td>Model 2: t-test on diversification (W9)</td>
      <td>b = -0.226, t = -2.61</td>
      <td>0.009</td>
      <td>True</td>
    </tr>
    <tr>
      <th>17</th>
      <td>2023-25 Recent</td>
      <td>Partial F-test: controls (W9)</td>
      <td>F = 18.5</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>18</th>
      <td>Pooled</td>
      <td>t-test: div × Crisis (W9)</td>
      <td>b = 0.873</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
    <tr>
      <th>19</th>
      <td>Pooled</td>
      <td>t-test: div × Recent (W9)</td>
      <td>b = -0.406</td>
      <td>0.002</td>
      <td>True</td>
    </tr>
    <tr>
      <th>20</th>
      <td>Pooled</td>
      <td>Partial F-test: same slope in all periods (W9)</td>
      <td>F = 53.8</td>
      <td>&lt; 0.001</td>
      <td>True</td>
    </tr>
  </tbody>
</table>
</div>





    PosixPath('output/tex/table_H1_all_tests.tex')




```python
# Numbers quoted in the report that no table shows directly (python_todo.md, section 2)
print(" Numbers quoted in the report ".center(64, "="))
crisis = df[df["period"] == P[1]]
q25, q75 = crisis["div"].quantile([0.25, 0.75])
print(f"Crisis Div interquartile range: {q25:.3f} to {q75:.3f} (IQR {q75 - q25:.3f})")
print("Model 2 residual SD:", {p: round(float(np.sqrt(fits[p][1].scale)), 3) for p in P})
print(f"Crisis banks with Div below 0.1: {(crisis['div'] < 0.1).sum()}")
iqr_eff = ols_div.loc[(P[1], "Model 2"), "IQR effect (ln Z)"]
print(f"Crisis IQR effect: {iqr_eff:.3f} log points, so Z is {100 * (np.exp(iqr_eff) - 1):.1f}% higher")
steps = cleaning_log.index
before_z = cleaning_log.loc[[k for k in steps if k.startswith("Drop missing loan mix")][0]].iloc[1]
with_z = cleaning_log.loc[[k for k in steps if "valid quarters" in k][0]].iloc[1]
final = cleaning_log.iloc[-1, 1]
print(f"Crisis banks without a Z-score: {before_z - with_z} (missing Z); {before_z - final} (missing or Z <= 0)")
c1, c4 = comp.loc[(P[1], QUARTILES[0])], comp.loc[(P[1], QUARTILES[3])]
print(f"Crisis ROA + CAR: Q1 {c1['ROA + CAR']:.2f}, Q4 {c4['ROA + CAR']:.2f}; "
      f"SD of ROA: Q1 {c1['SD of ROA (pp)']:.3f}, Q4 {c4['SD of ROA (pp)']:.3f}")
for p in (P[0], P[2]):
    print(f"{p} capital ratio: Q1 {comp.loc[(p, QUARTILES[0]), 'Capital ratio (%)']:.2f}%, "
          f"Q4 {comp.loc[(p, QUARTILES[3]), 'Capital ratio (%)']:.2f}%")
display(surv.loc[P[1]].round(4))
```

    ================= Numbers quoted in the report =================
    Crisis Div interquartile range: 0.551 to 0.724 (IQR 0.172)
    Model 2 residual SD: {'2004-06 Pre-crisis': 0.765, '2007-09 Crisis': 1.119, '2023-25 Recent': 0.783}
    Crisis banks with Div below 0.1: 97
    Crisis IQR effect: 0.181 log points, so Z is 19.9% higher
    Crisis banks without a Z-score: 878 (missing Z); 951 (missing or Z <= 0)
    Crisis ROA + CAR: Q1 10.71, Q4 10.70; SD of ROA: Q1 0.402, Q4 0.180
    2004-06 Pre-crisis capital ratio: Q1 12.09%, Q4 10.50%
    2023-25 Recent capital ratio: Q1 13.21%, Q4 10.55%



<div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>n with Z</th>
      <th>n without Z</th>
      <th>Div with Z</th>
      <th>Div without Z</th>
      <th>Difference</th>
      <th>Welch t</th>
      <th>df</th>
      <th>p</th>
      <th>CI low</th>
      <th>CI high</th>
    </tr>
    <tr>
      <th>Without Z means</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>No usable Z (missing or Z &lt;= 0)</th>
      <td>6821</td>
      <td>951</td>
      <td>0.616</td>
      <td>0.5596</td>
      <td>0.0563</td>
      <td>9.8709</td>
      <td>1172.9763</td>
      <td>0.0</td>
      <td>0.0451</td>
      <td>0.0675</td>
    </tr>
    <tr>
      <th>Missing Z only</th>
      <td>6821</td>
      <td>878</td>
      <td>0.616</td>
      <td>0.5651</td>
      <td>0.0509</td>
      <td>8.6852</td>
      <td>1070.8678</td>
      <td>0.0</td>
      <td>0.0394</td>
      <td>0.0623</td>
    </tr>
  </tbody>
</table>
</div>



```python
import sys, pandas, numpy, scipy, statsmodels, matplotlib
print("Python", sys.version.split()[0])
for m in (pandas, numpy, scipy, statsmodels, matplotlib):
    print(m.__name__, m.__version__)
```

    Python 3.14.0
    pandas 3.1.1
    numpy 2.5.5
    scipy 1.18.1
    statsmodels 0.15.0
    matplotlib 3.11.2

