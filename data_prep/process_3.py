"""Keep the newest agency-level publication for each fiscal year.

process_1.py preserves the top-nine units plus Other for every publication
snapshot. That is useful during preparation, but it means one agency can have
up to 10 rows *per revision* within a fiscal year. This script chooses the
newest revision independently for each agency/fiscal-year pair, leaving at
most 10 rows for that pair.
"""

from pathlib import Path

import pandas as pd


INPUT_CSV = Path("data/agency_unit_year_top9_other.csv")
OUTPUT_CSV = Path("data/agency_unit_year_top9_other_latest.csv")

AGENCY_YEAR_KEYS = [
    "Fiscal Year",
    "Agency Number",
    "Agency Name",
]

SORT_COLUMNS = AGENCY_YEAR_KEYS + ["Publication Date", "Unit Rank"]


def main() -> None:
    df = pd.read_csv(
        INPUT_CSV,
        dtype={
            "Agency Number": "string",
            "Agency Name": "string",
            "Unit Appropriation Number": "string",
            "Unit Appropriation Name": "string",
        },
    )

    df["Publication Date"] = pd.to_datetime(
        df["Publication Date"],
        errors="raise",
    )

    # Source files inconsistently use leading zeros (for example, DOE appears
    # as both 40 and 040). Normalize the identifier before grouping so these
    # revisions are treated as one agency.
    df["Agency Number"] = (
        df["Agency Number"]
        .str.strip()
        .str.lstrip("0")
        .replace("", "0")
    )

    # The newest revision can vary by agency, so do not use one global date
    # for the entire fiscal year.
    latest_date = df.groupby(AGENCY_YEAR_KEYS, dropna=False)[
        "Publication Date"
    ].transform("max")
    latest = df.loc[df["Publication Date"].eq(latest_date)].copy()

    # process_1 produces ranks 1–9 plus an optional rank-10 Other row.
    # Reject unexpected duplication rather than silently discarding records.
    row_counts = latest.groupby(AGENCY_YEAR_KEYS, dropna=False).size()
    oversized = row_counts.loc[row_counts > 10]
    if not oversized.empty:
        raise ValueError(
            "Expected at most 10 unit rows per agency/fiscal-year after "
            f"filtering; found: {oversized.to_dict()}"
        )

    latest = latest.sort_values(SORT_COLUMNS, kind="stable").reset_index(drop=True)
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    latest.to_csv(OUTPUT_CSV, index=False, date_format="%Y-%m-%d")

    agencies = latest.groupby(AGENCY_YEAR_KEYS, dropna=False).ngroups
    print(f"Read {len(df):,} agency-unit snapshot rows.")
    print(f"Kept {len(latest):,} rows across {agencies:,} agency/fiscal-year pairs.")
    print(f"Maximum rows per agency/fiscal-year: {row_counts.max()}")
    print(f"Saved to: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
