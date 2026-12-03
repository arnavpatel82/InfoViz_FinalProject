"""Turn the raw NYC Expense Budget export (NYC Open Data, mwzb-yiwb) into the three small files the site loads.

Usage:
  python scripts/prepare_data.py raw/expense_budget.csv --inspect     # print columns, years, sample rows
  python scripts/prepare_data.py raw/expense_budget.csv               # write data/*.csv and data/meta.json

Column names are matched case-insensitively against the aliases below. If your export names a column
differently, add it to ALIASES. Nothing is guessed silently: missing columns stop the script.
Publication rule (edit after --inspect): for each fiscal year keep the LATEST publication date whose
adopted and modified totals are both positive. Check the printed table before trusting the output.
"""
import sys, json, os, argparse
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from topn import aggregate_top

ALIASES = {
    "pub":      ["publication date", "publication_date"],
    "fy":       ["fiscal year", "fiscal_year", "fy"],
    "agency_id":["agency number", "agency_number", "agency code", "agency_id"],
    "agency":   ["agency name", "agency_name", "agency"],
    "unit_id":  ["unit_appropriation_number", "unit of appropriation number", "unit_of_appropriation_number", "unit number", "unit_id"],
    "unit":     ["unit_appropriation_name", "unit of appropriation name", "unit_of_appropriation_name", "unit name", "unit"],
    "adopted":  ["adopted_budget_amount", "adopted", "adopted budget", "adopted_budget"],
    "modified": ["current_modified_budget_amount", "current modified", "current_modified", "modified", "modified budget", "modified_budget"],
    "plan":     ["financial_plan_amount", "financial plan", "financial_plan", "financial plan budget"],
    "cat":      ["personal_service_other_than_personal_service_indicator", "object class", "object_class", "expense category", "expense_category", "budget code name"],
}
PERSONNEL_WORDS = ("personal service", "personnel", "fringe", "salary", "salaries", "pension")

OPTIONAL = ("cat", "plan")

SECTORS = [  # OUR grouping by keyword, not a column in the dataset. Edit freely; first match wins.
    ("Education and libraries", ("education", "university", "library", "libraries", "school", "cuny")),
    ("Public safety", ("police", "fire", "correction", "probation", "emergency", "investigation", "prosecut", "attorney", "district attorney", "sheriff")),
    ("Health and social services", ("health", "social", "homeless", "children", "aging", "human resources", "youth", "veteran", "immigrant", "hospital")),
    ("Infrastructure and environment", ("transportation", "environmental", "sanitation", "parks", "housing", "buildings", "design", "construction", "water", "energy", "resiliency")),
]
def sector_of(name):
    n = str(name).lower()
    for label, words in SECTORS:
        if any(w in n for w in words): return label
    return "Government and other"

KEEP_UPPER = {"OTPS", "PS", "CUNY", "NYC", "HRA", "DOE", "SE", "IT", "ACS", "DOT", "DEP", "NYPD", "FDNY", "DOC", "DOHMH", "HPD", "DSNY", "OTPS)", "II", "III", "IV", "O.T.P.S."}
SMALL = {"of", "and", "for", "the", "in", "to", "on"}
def tidy(name):
    if name == "Other units" or str(name).startswith("Other agencies"): return name
    """DEPARTMENT OF ENVIRONMENTAL PROTECT. -> Department of Environmental Protect. (display only; IDs are the key)"""
    out = []
    for i, w in enumerate(str(name).split()):
        if w.upper() in KEEP_UPPER or w.startswith("#"): out.append(w.upper())
        elif w.lower() in SMALL and i > 0: out.append(w.lower())
        else: out.append(w[:1].upper() + w[1:].lower())
    return " ".join(out)

def pick(df, key, required=True):
    low = {c.lower().strip(): c for c in df.columns}
    for a in ALIASES[key]:
        if a in low: return low[a]
    if required:
        sys.exit(f"Missing column for '{key}'. Tried {ALIASES[key]}. Columns found: {list(df.columns)}")
    return None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("raw"); ap.add_argument("--inspect", action="store_true"); ap.add_argument("--extract", metavar="OUT.csv", help="write only the 9 needed columns (publication date, FY, agency number and name, unit name and number, adopted, current modified, financial plan) to one CSV and stop"); ap.add_argument("--excerpt", action="store_true", help="mark meta.json as built from a partial extract, so the page says so"); ap.add_argument("--keep-ps", action="store_true", help="with --extract, also keep the personnel/non-personnel indicator"); ap.add_argument("--top", type=int, default=9, help="keep this many agencies; the rest become Other agencies (0 = keep all)")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "data"))
    a = ap.parse_args()
    df = pd.read_csv(a.raw, dtype=str, low_memory=False)   # read everything as text so IDs keep leading zeros
    print(f"{len(df):,} rows, {df.shape[1]} columns"); print(list(df.columns))
    if a.inspect:
        print(df.head(5).to_string()); print(df.isna().mean().round(3).to_string()); return
    c = {k: pick(df, k, required=(k not in OPTIONAL)) for k in ALIASES}
    if a.extract:
        cols = [c[k] for k in ("pub", "fy", "agency_id", "agency", "unit", "unit_id", "adopted", "modified", "plan") + (("cat",) if a.keep_ps else ()) if c.get(k)]
        df[cols].to_csv(a.extract, index=False); print(f"wrote {a.extract}: {len(cols)} columns {cols}, {len(df):,} rows"); return
    df[c["fy"]] = pd.to_numeric(df[c["fy"]], errors="coerce").astype("Int64")
    nums = [c[k] for k in ("adopted", "modified", "plan") if c.get(k)]
    for col in nums: df[col] = pd.to_numeric(df[col], errors="coerce")
    if not c.get("plan"): df["_plan"] = df[c["modified"]]; c["plan"] = "_plan"   # no plan column: reuse modified so outputs keep the same shape
    df[c["agency_id"]] = df[c["agency_id"]].astype(str).str.strip()
    df[c["unit_id"]] = df[c["unit_id"]].astype(str).str.strip()
    # publication rule per fiscal year
    pubtot = df.groupby([c["fy"], c["pub"]])[[c["adopted"], c["modified"]]].sum().reset_index()
    ok = pubtot[(pubtot[c["adopted"]] > 0) & (pubtot[c["modified"]] > 0)]
    chosen = ok.sort_values(c["pub"]).groupby(c["fy"]).tail(1)[[c["fy"], c["pub"]]]
    print("Publication used per fiscal year:\n", chosen.to_string(index=False))
    df = df.merge(chosen, on=[c["fy"], c["pub"]])
    if c["cat"]:
        txt = df[c["cat"]].astype(str).str.lower()
        df["category"] = txt.apply(lambda t: "Personnel" if (t == "p" or any(w in t for w in PERSONNEL_WORDS)) else "Non-personnel")
    else:
        df["category"] = "Non-personnel"
    name_map = df.sort_values(c["fy"]).groupby(c["agency_id"])[c["agency"]].last()   # latest name per agency number
    unit_map = df.sort_values(c["fy"]).groupby([c["agency_id"], c["unit_id"]])[c["unit"]].last()
    ay = df.groupby([c["agency_id"], c["fy"]])[[c["adopted"], c["modified"], c["plan"]]].sum().reset_index()
    ay.columns = ["agency_id", "fy", "adopted", "modified", "plan"]; ay["agency"] = ay["agency_id"].map(name_map)
    ay["sector"] = ay.agency.map(sector_of)
    ay = ay[["agency_id", "agency", "sector", "fy", "adopted", "modified", "plan"]]
    # category per unit = category holding the larger modified amount
    uc = df.groupby([c["agency_id"], c["unit_id"], "category"])[c["modified"]].sum().reset_index().sort_values(c["modified"]).groupby([c["agency_id"], c["unit_id"]]).tail(1)
    cat_map = uc.set_index([c["agency_id"], c["unit_id"]])["category"]
    uy = df.groupby([c["agency_id"], c["unit_id"], c["fy"]])[[c["adopted"], c["modified"], c["plan"]]].sum().reset_index()
    uy.columns = ["agency_id", "unit_id", "fy", "adopted", "modified", "plan"]
    uy["unit"] = [unit_map[(i, u)] for i, u in zip(uy.agency_id, uy.unit_id)]
    uy["category"] = [cat_map[(i, u)] for i, u in zip(uy.agency_id, uy.unit_id)]
    uy = uy[["agency_id", "unit_id", "unit", "fy", "adopted", "modified", "plan", "category"]]
    names = uy[["agency_id", "unit_id", "unit"]].drop_duplicates().merge(ay[["agency_id", "agency"]].drop_duplicates("agency_id"), on="agency_id")
    names["sector"] = names.agency.map(sector_of)
    members = {}
    if a.top > 0:
        ay, uy, kept, members = aggregate_top(ay, uy, a.top)
        names["group"] = names.agency_id.map(lambda i: "Top agency in sector" if i in kept else "Merged into Other (sector)")
        print(f"kept {len(kept)} agencies (top {a.top} per sector); merged {sum(len(v) for v in members.values())} others into {len(members)} Other rows")
    os.makedirs(a.out, exist_ok=True)
    if "group" not in names: names["group"] = "Top agency"
    names[["agency_id", "agency", "sector", "group", "unit_id", "unit"]].sort_values(["sector", "agency", "unit_id"]).to_csv(os.path.join(a.out, "names_lookup.csv"), index=False)
    for t_, col_ in ((ay, "agency"), (uy, "unit")): t_[col_] = t_[col_].map(tidy)
    ay["sector"] = ay.sector.map(lambda s_: s_)
    members = {k_: [tidy(m_) for m_ in v_] for k_, v_ in members.items()}
    ay.round(0).to_csv(os.path.join(a.out, "agency_year.csv"), index=False)
    uy.round(0).to_csv(os.path.join(a.out, "agency_unit_year.csv"), index=False)
    pubmap = chosen.set_index(c["fy"])[c["pub"]].to_dict()
    allin = uy.merge(ay[["agency_id", "agency", "sector"]].drop_duplicates("agency_id"), on="agency_id")
    allin["publication_date"] = allin.fy.map(pubmap)
    allin["change"] = allin.modified - allin.adopted
    allin["pct_change"] = (allin.change / allin.adopted.where(allin.adopted > 0)).round(4)
    allin = allin.rename(columns={"fy": "fiscal_year", "agency_id": "agency_number", "agency": "agency_name", "unit_id": "unit_number", "unit": "unit_name",
        "modified": "current_modified", "plan": "financial_plan", "change": "change_modified_vs_adopted"})
    allin[["publication_date", "fiscal_year", "agency_number", "agency_name", "sector", "unit_number", "unit_name", "category",
           "adopted", "current_modified", "financial_plan", "change_modified_vs_adopted", "pct_change"]].sort_values(
        ["fiscal_year", "agency_name", "unit_number"]).to_csv(os.path.join(a.out, "budget_all_in_one.csv"), index=False)
    json.dump({"sample": False, "source": "NYC Open Data, Expense Budget (mwzb-yiwb), Office of Management and Budget",
               "years": [int(ay.fy.min()), int(ay.fy.max())], "top": a.top, "other_members": members, "excerpt": a.excerpt, "rows_read": int(len(df))}, open(os.path.join(a.out, "meta.json"), "w"), indent=2)
    print(f"wrote {len(ay)} agency-year rows and {len(uy)} unit-year rows. Now run scripts/validate.py")

if __name__ == "__main__": main()
