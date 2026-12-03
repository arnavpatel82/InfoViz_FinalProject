"""Top N per sector. Inside each sector keep the N agencies with the largest (modified + financial plan) over all years;
the rest of that sector merge into one 'Other <sector>' row (id OTHER-<n>). Inside every row keep the top N units and merge the rest
into 'Other units'. Totals are preserved exactly."""
import pandas as pd
OTHER = "OTHER"

def aggregate_top(ay, uy, n=9):
    """ay needs columns agency_id, agency, sector, fy, adopted, modified, plan. Returns ay2, uy2, kept_ids, other_members (dict id -> names)."""
    ay = ay.copy(); uy = uy.copy()
    rank = (ay.modified + ay.plan).groupby(ay.agency_id).sum()
    sector_of_id = ay.drop_duplicates("agency_id").set_index("agency_id").sector
    name_of_id = ay.drop_duplicates("agency_id").set_index("agency_id").agency
    keep, groups, other_members, sector_other = [], {}, {}, {}
    for si, (sec, ids) in enumerate(sorted(sector_of_id.groupby(sector_of_id).groups.items())):
        ordered = rank[list(ids)].sort_values(ascending=False).index
        keep += list(ordered[:n]); rest = list(ordered[n:])
        if rest:
            oid = f"{OTHER}-{si + 1}"; sector_other[oid] = sec
            other_members[oid] = sorted(name_of_id[rest])
            for r in rest: groups[r] = oid
    for k in keep: groups[k] = k
    ay["gid"] = ay.agency_id.map(groups); uy["gid"] = uy.agency_id.map(groups)
    a_keep = ay[ay.agency_id.isin(keep)].drop(columns="gid")
    a_oth = ay[~ay.agency_id.isin(keep)].groupby(["gid", "fy"])[["adopted", "modified", "plan"]].sum().reset_index().rename(columns={"gid": "agency_id"})
    a_oth["sector"] = a_oth.agency_id.map(sector_other); a_oth["agency"] = "Other agencies (" + a_oth.sector + ")"
    ay2 = pd.concat([a_keep, a_oth[["agency_id", "agency", "sector", "fy", "adopted", "modified", "plan"]]], ignore_index=True)
    # units: pooled across the merged agencies for Other rows, labelled with their agency
    pooled = uy[~uy.agency_id.isin(keep)].copy()
    pooled["unit"] = pooled.unit + " (" + pooled.agency_id.map(name_of_id) + ")"
    pooled["unit_id"] = pooled.agency_id + "-" + pooled.unit_id.astype(str)
    pooled["agency_id"] = pooled.gid
    base = pd.concat([uy[uy.agency_id.isin(keep)], pooled], ignore_index=True).drop(columns="gid")
    parts = []
    for aid, g in base.groupby("agency_id"):
        urank = (g.modified + g.plan).groupby(g.unit_id).sum().sort_values(ascending=False)
        ukeep = set(urank.index[:n]); parts.append(g[g.unit_id.isin(ukeep)])
        r = g[~g.unit_id.isin(ukeep)]
        if len(r):
            cat = r.groupby("category").modified.sum().idxmax()
            o = r.groupby("fy")[["adopted", "modified", "plan"]].sum().reset_index()
            o["agency_id"], o["unit_id"], o["unit"], o["category"] = aid, "OTHER", "Other units", cat
            parts.append(o[["agency_id", "unit_id", "unit", "fy", "adopted", "modified", "plan", "category"]])
    uy2 = pd.concat(parts, ignore_index=True)
    return (ay2.sort_values(["sector", "agency_id", "fy"]).reset_index(drop=True),
            uy2.sort_values(["agency_id", "unit_id", "fy"]).reset_index(drop=True), keep, other_members)
