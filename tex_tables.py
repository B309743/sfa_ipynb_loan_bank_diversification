"""
Convert the notebook's tables (DataFrame or CSV) into LaTeX tables in the
report's house style (the style used by Tables 1-9 in main.tex: threeparttable,
full-width tabularx, navy bold headers, booktabs rules, light grey row rules).

Two ways to use it
------------------
1. From the notebook, straight from a DataFrame:

       from tex_tables import df_to_tex, save_table
       save_table(anova_summary, "anova")                      # -> tables/anova.csv
       df_to_tex(anova_summary, caption="One-way ANOVA of $\\ln(Z)$ ...",
                 label="tab:anova", notes="Q1 is the least ...",
                 out="tex/anova.tex")                           # -> tex/anova.tex

2. From the command line, from a CSV the notebook saved:

       python tex_tables.py tables/anova.csv --caption "One-way ANOVA ..." \
           --label tab:anova --notes "Q1 is the least ..." -o tex/anova.tex

   For a CSV with two header rows (e.g. period x statistic) and one index column:

       python tex_tables.py tables/descriptives.csv --header-rows 2 --index-cols 1 \
           --caption "Descriptive statistics by period" --label tab:descriptives \
           --decimals 3 --size footnotesize -o tex/descriptives.tex

Then in main.tex:   \\input{tex/anova}
(push or upload the tex/ folder to Overleaf together with main.tex).

Formatting rules
----------------
* numbers: `decimals` (one int for all columns, or {column: int}); integers get
  thousands separators; negatives are set as $-0.226$ so the minus sign prints.
* p-value columns (`pcols`, or any column whose name starts with "p"): values
  below 0.001 print as $<0.001$, otherwise 3 decimals.
* text cells are escaped (%, &, _, #); cells that already contain $...$ or a
  backslash are passed through untouched, so you can put LaTeX in the DataFrame.
* MultiIndex columns -> a grouped header row with \\cmidrule under each group.
* MultiIndex rows -> the first level is printed once per group (like the
  Bonferroni table), or as a navy panel header if panels=True (like Table 2).
"""
from __future__ import annotations

import argparse
import math
import re
from pathlib import Path

import pandas as pd

NAVY = r"\textcolor{liquiditynavy}{\bfseries %s}"

SETTINGS = r"""        % -- Table settings (local to this table)
        \%(size)s
        \setlength{\tabcolsep}{%(colsep)s}
        \renewcommand{\arraystretch}{1.25}
        \setlength{\aboverulesep}{0pt}
        \setlength{\belowrulesep}{0.6pt}
        \setlength{\heavyrulewidth}{0.8pt}
        \setlength{\lightrulewidth}{0.3pt}
        \color{black!65}
"""


# ----------------------------------------------------------------- cells
def _escape(text: str) -> str:
    """Escape LaTeX specials in plain text; leave cells that already hold LaTeX."""
    if "\\" in text or "$" in text:
        return text
    text = text.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#")
    text = text.replace("−", "$-$").replace("×", r"$\times$").replace("–", "--").replace("—", "---")
    text = text.replace("≤", r"$\le$").replace("≥", r"$\ge$")
    text = re.sub(r"η²|eta\^2", r"$\\eta^2$", text)
    text = text.replace("²", r"\textsuperscript{2}")
    return text


def _fmt_number(value, decimals: int) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if float(value).is_integer() and (decimals == 0 or abs(value) >= 1000 or isinstance(value, int)):
        return f"{int(value):,}"
    text = f"{value:,.{decimals}f}"
    return f"${text}$" if text.startswith("-") else text


def _fmt_p(value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if isinstance(value, str):
        return _escape(value)
    return "$<0.001$" if value < 0.001 else f"{value:.3f}"


def _fmt_cell(value, decimals: int, is_p: bool) -> str:
    if isinstance(value, str):
        return _escape(value)
    if isinstance(value, (bool,)) or str(type(value)).endswith("bool_'>"):
        return "Yes" if value else "No"
    if is_p:
        return _fmt_p(value)
    try:
        return _fmt_number(float(value) if not isinstance(value, int) else value, decimals)
    except (TypeError, ValueError):
        return _escape(str(value))


# ----------------------------------------------------------------- table
def df_to_tex(
    df: pd.DataFrame,
    caption: str,
    label: str,
    notes: str | None = None,
    decimals: int | dict = 3,
    pcols: list[str] | None = None,
    index: bool = True,
    index_header: str | None = None,
    panels: bool = False,
    size: str = "small",
    colsep: str = "5pt",
    first_col_width: str | None = None,
    appendix: str | None = None,
    out: str | Path | None = None,
) -> str:
    """Return (and optionally write) the LaTeX for one table in the house style.

    decimals      : int for every column, or {column name: int}
    pcols         : columns formatted as p-values (default: names starting with 'p')
    index         : print the DataFrame index as the first column(s)
    index_header  : header text for the index column (default: the index name)
    panels        : for a 2-level row index, print level 0 as navy panel headers
    first_col_width: e.g. "0.3\\linewidth" to fix the first column; otherwise
                    it stretches to fill the line (tabularx X column)
    appendix      : e.g. "C1" to number the table "Table C1" (uses \\appnum)
    out           : path of the .tex file to write
    """
    df = df.copy()
    # p-value columns: "p", "Welch p", "p (Bonferroni)", "p-value", "F p" ...
    pcols = set(pcols or [c for c in _flat_cols(df)
                          if re.search(r"(^|\s)p($|\s|\(|-|_)", str(c).lower())])
    ncols_body = df.shape[1]

    # ---- rows: turn the index into leading text columns
    if index:
        if isinstance(df.index, pd.MultiIndex) and panels:
            n_index = df.index.nlevels - 1
        else:
            n_index = df.index.nlevels
    else:
        n_index = 0
    total_cols = n_index + ncols_body

    # ---- column spec: first column stretches, numbers right-aligned
    if first_col_width:
        first = r">{\raggedright\arraybackslash}p{%s}" % first_col_width
        env, env_open, env_close = "tabular*", r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}" + first, r"\end{tabular*}"
    else:
        first = r">{\raggedright\arraybackslash}X"
        env_open, env_close = r"\begin{tabularx}{\linewidth}{@{}" + first, r"\end{tabularx}"
    rest = "l" * max(n_index - 1, 0) + "r" * ncols_body
    env_open += rest + "@{}}"

    lines: list[str] = []

    # ---- header
    if isinstance(df.columns, pd.MultiIndex) and df.columns.nlevels == 2:
        groups: list[tuple[str, int]] = []
        for top in df.columns.get_level_values(0):
            if groups and groups[-1][0] == top:
                groups[-1] = (top, groups[-1][1] + 1)
            else:
                groups.append((top, 1))
        cells = [""] * n_index
        rules, start = [], n_index + 1
        for top, span in groups:
            cells.append(r"\multicolumn{%d}{c}{%s}" % (span, NAVY % _escape(str(top))))
            end = start + span - 1
            rules.append(r"\cmidrule(lr){%d-%d}" % (start, end))
            start = end + 1
        lines.append("            " + " & ".join(cells) + r" \\")
        lines.append("            " + "".join(rules))
        sub = [NAVY % _escape(str(c)) for c in df.columns.get_level_values(1)]
    else:
        sub = [NAVY % _escape(str(c)) for c in _flat_cols(df)]
    idx_names = []
    if n_index:
        names = list(df.index.names) if isinstance(df.index, pd.MultiIndex) else [df.index.name]
        if panels and isinstance(df.index, pd.MultiIndex):
            names = names[1:]
        names = [index_header if (i == 0 and index_header) else (n or "") for i, n in enumerate(names)]
        idx_names = [NAVY % _escape(str(n)) if n else "" for n in names]
    lines.append("            " + " & ".join(idx_names + sub) + r" \\")
    lines.append(r"            \arrayrulecolor{black}\toprule")
    lines.append(r"            \arrayrulecolor{black!20}")

    # ---- body
    flat = _flat_cols(df)

    def fmt_row(idx_cells: list[str], values) -> str:
        cells = list(idx_cells)
        for col, val in zip(flat, values):
            d = decimals.get(col, 3) if isinstance(decimals, dict) else decimals
            cells.append(_fmt_cell(val, d, col in pcols))
        return "            " + " & ".join(cells) + r" \\"

    if n_index and isinstance(df.index, pd.MultiIndex):
        last_top = object()
        first_row = True
        for key, values in zip(df.index, df.itertuples(index=False)):
            top, rest_keys = key[0], list(key[1:])
            if panels:
                if top != last_top:
                    if not first_row:
                        lines.append(r"            \arrayrulecolor{black}\midrule")
                    lines.append(r"            \multicolumn{%d}{@{}l}{%s} \\" % (total_cols, NAVY % _escape(str(top))))
                    lines.append(r"            \midrule")
                    lines.append(r"            \arrayrulecolor{black!20}")
                elif not first_row:
                    lines.append(r"            \midrule")
                idx_cells = [_escape(str(k)) for k in rest_keys]
            else:
                if top != last_top and not first_row:
                    lines.append(r"            \arrayrulecolor{black!35}\midrule\arrayrulecolor{black!20}")
                elif not first_row:
                    lines.append(r"            \midrule")
                idx_cells = [_escape(str(top)) if top != last_top else ""] + [_escape(str(k)) for k in rest_keys]
            lines.append(fmt_row(idx_cells, values))
            last_top, first_row = top, False
    else:
        for i, (key, values) in enumerate(zip(df.index, df.itertuples(index=False))):
            if i:
                lines.append(r"            \midrule")
            idx_cells = [_escape(str(key))] if n_index else []
            lines.append(fmt_row(idx_cells, values))
    lines.append(r"            \arrayrulecolor{black}\bottomrule")

    # ---- assemble
    out_lines = ["%TC:ignore"]
    if appendix:
        out_lines.append(r"\appnum{%s}" % appendix)
    out_lines += [
        r"\begin{table}[H]",
        r"    \centering",
        r"    \singlespacing",
        r"    \caption{%s}" % caption,
        r"    \label{%s}" % label,
        r"    \begin{threeparttable}",
        SETTINGS.replace("%(size)s", size).replace("%(colsep)s", colsep) + "        " + env_open,
        *lines,
        "        " + env_close,
    ]
    if notes:
        out_lines += [
            r"        \begin{tablenotes}[flushleft]",
            r"            \footnotesize",
            r"            \item \textit{Notes.} %s" % notes,
            r"        \end{tablenotes}",
        ]
    out_lines += [r"    \end{threeparttable}", r"\end{table}", "%TC:endignore", ""]
    tex = "\n".join(out_lines)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(tex, encoding="utf-8")
    return tex


def _flat_cols(df: pd.DataFrame) -> list:
    if isinstance(df.columns, pd.MultiIndex):
        return [c[-1] for c in df.columns]
    return list(df.columns)


# ----------------------------------------------------------------- notebook helper
def save_table(df: pd.DataFrame, name: str, folder: str | Path = "tables") -> Path:
    """Save a notebook table as CSV, keeping the index and multi-row headers."""
    path = Path(folder) / f"{name}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path)
    return path


def read_table(path: str | Path, header_rows: int = 1, index_cols: int = 1) -> pd.DataFrame:
    """Read a CSV written by save_table back into the same DataFrame shape."""
    header = list(range(header_rows)) if header_rows > 1 else 0
    index_col = list(range(index_cols)) if index_cols > 1 else (0 if index_cols == 1 else None)
    return pd.read_csv(path, header=header, index_col=index_col)


# ----------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description="CSV from the notebook -> house-style LaTeX table")
    ap.add_argument("csv")
    ap.add_argument("--caption", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--notes")
    ap.add_argument("--header-rows", type=int, default=1)
    ap.add_argument("--index-cols", type=int, default=1)
    ap.add_argument("--decimals", default="3", help="3  or  col=2,other=1 (default 3)")
    ap.add_argument("--pcols", default="", help="comma-separated p-value columns")
    ap.add_argument("--no-index", action="store_true")
    ap.add_argument("--index-header")
    ap.add_argument("--panels", action="store_true")
    ap.add_argument("--size", default="small", help="small (default), footnotesize, normalsize")
    ap.add_argument("--colsep", default="5pt")
    ap.add_argument("--first-col-width")
    ap.add_argument("--appendix", help='e.g. C1 -> "Table C1"')
    ap.add_argument("-o", "--out")
    a = ap.parse_args(argv)

    if "=" in a.decimals:
        decimals = {k: int(v) for k, v in (p.split("=") for p in a.decimals.split(","))}
    else:
        decimals = int(a.decimals)
    df = read_table(a.csv, a.header_rows, a.index_cols)
    tex = df_to_tex(
        df, caption=a.caption, label=a.label, notes=a.notes, decimals=decimals,
        pcols=[c for c in a.pcols.split(",") if c], index=not a.no_index,
        index_header=a.index_header, panels=a.panels, size=a.size, colsep=a.colsep,
        first_col_width=a.first_col_width, appendix=a.appendix, out=a.out,
    )
    if not a.out:
        print(tex)


if __name__ == "__main__":
    main()
