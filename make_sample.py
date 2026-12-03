"""Writes SYNTHETIC sample data in the same schema as prepare_data.py output,
so the site runs before the real NYC file is processed. Replace with real data."""
import csv, json, random, os
random.seed(7)
OUT = os.path.join(os.path.dirname(__file__), "..", "data")
YEARS = list(range(2019, 2027))
# id, name, base budget in $M for FY2019
AG = [("040","Department of Education",26000),("069","Department of Social Services",9500),("056","Police Department",5600),
("057","Fire Department",2100),("826","Department of Environmental Protection",1300),("125","Department of Citywide Administrative Services",1200),
("071","Department of Health and Mental Hygiene",1500),("072","Department of Correction",1400),("069H","Department of Homeless Services",1900),
("068","Administration for Children's Services",2800),("846","Department of Parks and Recreation",500),("841","Department of Transportation",1000),
("806","Department of Housing Preservation and Development",900),("827","Department of Sanitation",1700),("002","Mayoralty",150),
("820","Department of Small Business Services",230),("858","Department of Information Technology",600),("860","Department of Probation",110),
("072A","Department for the Aging",380),("073","Human Resources Administration",900),("101","Public Libraries",400),("102","City University of New York",1100),
("103","Law Department",190),("104","Department of Cultural Affairs",190),("105","Taxi and Limousine Commission",50)]
NAMES = ["Personal Services","Other Than Personal Services","Administration","Operations","Programs","Contracts","Capital Support","Field Services","Fringe and Pension","Special Initiatives"]
# agency-level revision tendencies (mean revision, sd)
TEND = {"069H":(0.14,0.06),"069":(0.07,0.04),"040":(0.03,0.02),"056":(0.02,0.03),"072":(-0.02,0.04),"101":(-0.04,0.03),"827":(0.01,0.03),"125":(0.06,0.06),"105":(-0.08,0.05)}
ag_rows, un_rows = [], []
for aid, name, base in AG:
    k = random.randint(6, 10)
    shares = [random.random()**2 + .05 for _ in range(k)]; s = sum(shares); shares = [x/s for x in shares]
    cats = ["Personnel" if i % 2 == 0 else "Non-personnel" for i in range(k)]
    short = "".join(w[0] for w in name.replace("Department of","").replace("and","").split() if w[0].isupper()) or name[:3].upper()
    for fy in YEARS:
        g = (1.035 ** (fy - 2019)) * (1 + random.uniform(-.02,.02)); tot_a = tot_m = tot_p = 0
        mu, sd = TEND.get(aid, (0.03, 0.04))
        for i in range(k):
            a = base * 1e6 * shares[i] * g * (1 + random.uniform(-.03,.03))
            m = a * (1 + random.gauss(mu, sd) + (0.05 if i == 1 else 0) * random.random() + (random.uniform(-.25,.35) if random.random() < .12 else 0))
            a, m = int(a), int(max(m, 0)); tot_a += a; tot_m += m; pl = int(m * (1 + random.gauss(0, .01))); tot_p += pl
            un_rows.append([aid, f"{aid}-{i+1:02d}", NAMES[i], fy, a, m, pl, cats[i]])
        ag_rows.append([aid, name, fy, tot_a, tot_m, tot_p])
import sys; sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd; from topn import aggregate_top
from prepare_data import sector_of
_ay = pd.DataFrame(ag_rows, columns=["agency_id","agency","fy","adopted","modified","plan"]); _ay["sector"] = _ay.agency.map(sector_of); _ay = _ay[["agency_id","agency","sector","fy","adopted","modified","plan"]]
_uy = pd.DataFrame(un_rows, columns=["agency_id","unit_id","unit","fy","adopted","modified","plan","category"])
_ay, _uy, _kept, MEMBERS = aggregate_top(_ay, _uy, 9)
ag_rows, un_rows = _ay.values.tolist(), _uy.values.tolist()
with open(os.path.join(OUT, "agency_year.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["agency_id","agency","sector","fy","adopted","modified","plan"]); w.writerows(ag_rows)
with open(os.path.join(OUT, "agency_unit_year.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["agency_id","unit_id","unit","fy","adopted","modified","plan","category"]); w.writerows(un_rows)
json.dump({"sample": True, "source": "SYNTHETIC SAMPLE - not NYC data", "years": [YEARS[0], YEARS[-1]],
           "top": 9, "other_members": MEMBERS, "note": "Replace by running scripts/prepare_data.py on the NYC Expense Budget CSV."},
          open(os.path.join(OUT, "meta.json"), "w"), indent=2)
print(len(ag_rows), "agency-year rows;", len(un_rows), "unit-year rows")
