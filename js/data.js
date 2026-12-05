// This module is the only place that loads CSV data. The remaining views use
// the returned model, which keeps all linked views on one shared snapshot.
const DATA_FILE = new URL("../data/agency_unit_year_top9_other_latest.csv", import.meta.url);

function parseAmount(value) {
  return Number(String(value ?? "").replaceAll(",", "").replaceAll("$", "").trim()) || 0;
}

function parseDate(value) {
  return new Date(`${String(value).trim()}T00:00:00`);
}

function toAgencyId(row) {
  return `${row.agencyNumber}|${row.agencyName}`;
}

function sumAgency(rows) {
  return {
    agencyId: rows[0].agencyId,
    agencyNumber: rows[0].agencyNumber,
    agencyName: rows[0].agencyName,
    adopted: d3.sum(rows, (row) => row.adopted),
    modified: d3.sum(rows, (row) => row.modified),
    financialPlan: d3.sum(rows, (row) => row.financialPlan)
  };
}

export async function loadData() {
  const rows = await d3.csv(DATA_FILE, (d) => {
    const row = {
      publicationDate: parseDate(d["Publication Date"]),
      fiscalYear: Number(d["Fiscal Year"]),
      agencyNumber: d["Agency Number"],
      agencyName: d["Agency Name"],
      unitNumber: d["Unit Appropriation Number"],
      unitName: d["Unit Appropriation Name"],
      adopted: parseAmount(d["Adopted Budget Amount"]),
      modified: parseAmount(d["Current Modified Budget Amount"]),
      financialPlan: parseAmount(d["Financial Plan Amount"]),
      unitRank: Number(d["Unit Rank"])
    };
    row.agencyId = toAgencyId(row);
    return row;
  });

  const fiscalYears = Array.from(new Set(rows.map((row) => row.fiscalYear))).sort(d3.ascending);
  const latestDateByYear = d3.rollup(rows, (yearRows) => (
    d3.max(yearRows, (row) => row.publicationDate)
  ), (row) => row.fiscalYear);

  // Each fiscal year may have several publications. Every view uses only the
  // newest publication for that year, so selection never mixes snapshots.
  const latestRows = rows.filter((row) => (
    +row.publicationDate === +latestDateByYear.get(row.fiscalYear)
  ));

  const agencyTotalsByYear = d3.rollup(
    latestRows,
    (yearRows) => d3.rollups(yearRows, sumAgency, (row) => row.agencyId)
      .map(([, agency]) => agency)
      .sort((a, b) => d3.descending(a.modified, b.modified)),
    (row) => row.fiscalYear
  );

  const unitsByYearAndAgency = d3.rollup(
    latestRows,
    (agencyRows) => agencyRows.slice().sort((a, b) => d3.ascending(a.unitRank, b.unitRank)),
    (row) => row.fiscalYear,
    (row) => row.agencyId
  );

  return { fiscalYears, latestDateByYear, agencyTotalsByYear, unitsByYearAndAgency };
}

export function agenciesForYear(model, fiscalYear) {
  return model.agencyTotalsByYear.get(fiscalYear) ?? [];
}

export function unitsForAgency(model, fiscalYear, agencyId) {
  return model.unitsByYearAndAgency.get(fiscalYear)?.get(agencyId) ?? [];
}

export function trendForAgency(model, agencyId) {
  return model.fiscalYears
    .map((fiscalYear) => ({
      fiscalYear,
      ...agenciesForYear(model, fiscalYear).find((agency) => agency.agencyId === agencyId)
    }))
    .filter((agency) => agency.agencyId);
}
