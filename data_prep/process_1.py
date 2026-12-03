from pathlib import Path
import pandas as pd

INPUT_CSV = Path("raw/big_file.csv")
OUTPUT_CSV = Path("data/agency_unit_year_top9_other.csv")

KEEP_COLUMNS = [
    "Publication Date",
    "Fiscal Year",
    "Agency Number",
    "Agency Name",
    "Unit Appropriation Number",
    "Unit Appropriation Name",
    "Adopted Budget Amount",
    "Current Modified Budget Amount",
    "Financial Plan Amount",
]

AMOUNT_COLUMNS = [
    "Adopted Budget Amount",
    "Current Modified Budget Amount",
    "Financial Plan Amount",
]

UNIT_KEYS = [
    "Publication Date",
    "Fiscal Year",
    "Agency Number",
    "Agency Name",
    "Unit Appropriation Number",
    "Unit Appropriation Name",
]

AGENCY_KEYS = [
    "Publication Date",
    "Fiscal Year",
    "Agency Number",
    "Agency Name",
]


def main():
    df = pd.read_csv(
        INPUT_CSV,
        usecols=KEEP_COLUMNS,
        dtype={
            "Agency Number": "string",
            "Agency Name": "string",
            "Unit Appropriation Number": "string",
            "Unit Appropriation Name": "string",
        },
    )

    # Supports the sample's YYYYMMDD dates and conventional date strings.
    raw_dates = df["Publication Date"].astype("string").str.strip()

    publication_dates = pd.to_datetime(
        raw_dates,
        format="%Y%m%d",
        errors="coerce",
    )

    unparsed = publication_dates.isna()
    publication_dates.loc[unparsed] = pd.to_datetime(
        raw_dates.loc[unparsed],
        errors="coerce",
    )

    if publication_dates.isna().any():
        bad_values = raw_dates.loc[publication_dates.isna()].unique().tolist()
        raise ValueError(f"Unparseable Publication Date value(s): {bad_values}")

    df["Publication Date"] = publication_dates

    # Preserve legitimate zero and negative budget values.
    for column in AMOUNT_COLUMNS:
        df[column] = pd.to_numeric(
            df[column]
            .astype("string")
            .str.replace(",", "", regex=False)
            .str.replace("$", "", regex=False)
            .str.strip(),
            errors="raise",
        )
    
    # Remove detail rows that carry no budget amount in any of the three measures.
    all_amounts_zero = df[AMOUNT_COLUMNS].eq(0).all(axis=1)

    print(f"Dropping {all_amounts_zero.sum():,} rows where all three amounts are zero.")
    df = df.loc[~all_amounts_zero].copy()

    # Sum detailed budget-code/object-code rows into unit totals.
    unit_level = (
        df.groupby(UNIT_KEYS, dropna=False, as_index=False)[AMOUNT_COLUMNS]
        .sum()
    )

    # Rank units within every publication × fiscal year × agency.
    # The largest Current Modified Budget Amount is rank 1.
    # Unit number makes ties deterministic.
    unit_level = unit_level.sort_values(
        AGENCY_KEYS + [
            "Current Modified Budget Amount",
            "Unit Appropriation Number",
        ],
        ascending=[True, True, True, True, False, True],
        kind="stable",
    )

    unit_level["Unit Rank"] = (
        unit_level.groupby(AGENCY_KEYS, dropna=False)
        .cumcount()
        .add(1)
    )

    # Keep the nine largest units.
    top_nine = unit_level.loc[unit_level["Unit Rank"] <= 9].copy()

    # Combine all smaller units into one "Other units" record.
    other_units = (
        unit_level.loc[unit_level["Unit Rank"] > 9]
        .groupby(AGENCY_KEYS, dropna=False, as_index=False)[AMOUNT_COLUMNS]
        .sum()
    )

    other_units["Unit Appropriation Number"] = "OTHER"
    other_units["Unit Appropriation Name"] = "Other units"
    other_units["Unit Rank"] = 10

    # An agency with nine or fewer units has no synthetic Other row.
    final_units = (
        pd.concat([top_nine, other_units], ignore_index=True)
        .sort_values(
            AGENCY_KEYS + ["Unit Rank"],
            ascending=[True, True, True, True, True],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    final_units.to_csv(OUTPUT_CSV, index=False)

    print(f"Read {len(df):,} detailed source rows.")
    print(f"Wrote {len(final_units):,} unit rows to {OUTPUT_CSV}.")


if __name__ == "__main__":
    main()