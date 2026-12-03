from pathlib import Path
import pandas as pd

INPUT_CSV = Path("data/agency_unit_year_top9_other.csv")
OUTPUT_CSV = Path("data/agency_year_totals.csv")

AMOUNT_COLUMNS = [
    "Adopted Budget Amount",
    "Current Modified Budget Amount",
    "Financial Plan Amount",
]

GROUP_COLUMNS = [
    "Publication Date",
    "Fiscal Year",
    "Agency Number",
    "Agency Name",
]


def parse_amount(series):
    return pd.to_numeric(
        series.astype("string")
        .str.replace(",", "", regex=False)
        .str.replace("$", "", regex=False)
        .str.strip(),
        errors="raise",
    )


def main():
    df = pd.read_csv(
        INPUT_CSV,
        dtype={
            "Agency Number": "string",
            "Agency Name": "string",
        },
    )

    df["Publication Date"] = pd.to_datetime(
        df["Publication Date"],
        errors="raise",
    )

    for column in AMOUNT_COLUMNS:
        df[column] = parse_amount(df[column])

    # Keep one snapshot per fiscal year: the latest available publication.
    # This prevents combining multiple publications of the same FY.
    latest_dates = (
        df.groupby("Fiscal Year")["Publication Date"]
        .max()
        .rename("Latest Publication Date")
    )

    latest_snapshot = (
        df.merge(
            latest_dates,
            on="Fiscal Year",
            how="inner",
        )
        .loc[lambda x: x["Publication Date"] == x["Latest Publication Date"]]
        .drop(columns="Latest Publication Date")
    )

    # Top nine units plus "Other units" already represent each agency total.
    agency_year_totals = (
        latest_snapshot
        .groupby(GROUP_COLUMNS, as_index=False, dropna=False)[AMOUNT_COLUMNS]
        .sum()
        .sort_values(
            ["Fiscal Year", "Agency Number"],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    agency_year_totals.to_csv(OUTPUT_CSV, index=False)

    print(f"Read {len(df):,} agency-unit rows.")
    print(f"Wrote {len(agency_year_totals):,} agency-year rows.")
    print(f"Saved to: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()