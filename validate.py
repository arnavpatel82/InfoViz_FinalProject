"""Checks the three data files before deployment. Exit code 1 if any check fails."""
import pandas as pd, json, os, sys
D = os.path.join(os.path.dirname(__file__), "..", "data"); bad = 0
def check(ok, msg):
    global bad; print(("PASS  " if ok else "FAIL  ") + msg); bad += (not ok)
ay = pd.read_csv(os.path.join(D, "agency_year.csv")); uy = pd.read_csv(os.path.join(D, "agency_unit_year.csv"))
meta = json.load(open(os.path.join(D, "meta.json")))
check(list(ay.columns) == ["agency_id","agency","sector","fy","adopted","modified","plan"], "agency_year columns")
check(list(uy.columns) == ["agency_id","unit_id","unit","fy","adopted","modified","plan","category"], "agency_unit_year columns")
check(not ay.duplicated(["agency_id","fy"]).any(), "one row per agency and year")
check(not uy.duplicated(["agency_id","unit_id","fy"]).any(), "one row per unit and year")
check(ay[["adopted","modified"]].notna().all().all(), "no missing amounts (agency)")
s = uy.groupby(["agency_id","fy"])[["adopted","modified"]].sum().reset_index().merge(ay, on=["agency_id","fy"], suffixes=("_u","_a"))   # OTHER agency has no unit rows
check(((s.adopted_u - s.adopted_a).abs() <= 1).all() and ((s.modified_u - s.modified_a).abs() <= 1).all(), "unit totals equal agency totals")
yrs = sorted(ay.fy.unique()); check(yrs == list(range(yrs[0], yrs[-1] + 1)), f"no gaps in years {yrs[0]}-{yrs[-1]}")
n = ay.groupby("fy").agency_id.nunique(); per = ay.drop_duplicates("agency_id").groupby("sector").size(); check((per <= 10).all(), f"at most 10 rows per sector incl. Other: {per.to_dict()}")
print("agencies per year:", n.to_dict())
tot = ay.groupby("fy")[["adopted","modified"]].sum()/1e9; print("citywide totals, $B:\n", tot.round(2).to_string())
print("meta sample flag:", meta.get("sample"))
sys.exit(1 if bad else 0)
