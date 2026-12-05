import { config, formatDollar } from "./config.js";
import { clearSvg, drawEmptyState } from "./helpers.js";

export function renderBarGraph({ units, selectedAgency }) {
  const svg = clearSvg("#bar-graph");
  const { width, height } = config.bar;
  const margin = { top: 8, right: 82, bottom: 28, left: 168 };

  if (!selectedAgency) {
    drawEmptyState(svg, "Select an agency in the treemap to compare its units.", width, height);
    return;
  }

  const sortedUnits = units.slice().sort((a, b) => {
    const aOther = a.unitNumber === "OTHER" || a.unitName.toLowerCase() === "other units";
    const bOther = b.unitNumber === "OTHER" || b.unitName.toLowerCase() === "other units";
    if (aOther !== bOther) return aOther ? 1 : -1;
    return d3.descending(a.modified, b.modified) || d3.ascending(a.unitRank, b.unitRank);
  });

  if (!sortedUnits.length) {
    drawEmptyState(svg, "No unit data for this agency and fiscal year.", width, height);
    return;
  }

  const innerWidth = width - margin.left - margin.right;
  const innerHeight = height - margin.top - margin.bottom;
  const x = d3.scaleLinear()
    .domain([0, d3.max(sortedUnits, (d) => d.modified) || 1])
    .nice()
    .range([0, innerWidth]);
  const y = d3.scaleBand()
    .domain(sortedUnits.map((d) => d.unitNumber))
    .range([0, innerHeight])
    .padding(0.18);

  const plot = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
  plot.selectAll("rect")
    .data(sortedUnits)
    .join("rect")
    .attr("class", "unit-bar")
    .attr("x", 0)
    .attr("y", (d) => y(d.unitNumber))
    .attr("width", (d) => x(Math.max(0, d.modified)))
    .attr("height", y.bandwidth())
    .append("title")
    .text((d) => `${d.unitName}: ${formatDollar(d.modified)}`);

  const labels = plot.selectAll("text.unit-label")
    .data(sortedUnits)
    .join("text")
    .attr("class", "unit-label")
    .attr("x", -8)
    .attr("y", (d) => y(d.unitNumber) + 11)
    .attr("text-anchor", "end")
    .each(function(d) {
      const text = d3.select(this);
      const maxChars = 23;
      const words = d.unitName.split(/\s+/);
      const lines = [];
      let line = "";
      for (const word of words) {
        const candidate = line ? `${line} ${word}` : word;
        if (candidate.length > maxChars && line) {
          lines.push(line);
          line = word;
        } else {
          line = candidate;
        }
      }
      if (line) lines.push(line);
      const shown = lines.slice(0, 2);
      if (lines.length > 2) shown[1] = `${shown[1].slice(0, 19)}…`;
      shown.forEach((value, i) => text.append("tspan")
        .attr("x", -8).attr("dy", i === 0 ? 0 : 12).text(value));
    });

  plot.selectAll("text.unit-value")
    .data(sortedUnits)
    .join("text")
    .attr("class", "unit-value")
    .attr("x", (d) => x(Math.max(0, d.modified)) + 6)
    .attr("y", (d) => y(d.unitNumber) + y.bandwidth() / 2)
    .attr("dominant-baseline", "middle")
    .text((d) => formatDollar(d.modified));

  plot.append("g")
    .attr("transform", `translate(0,${innerHeight})`)
    .call(d3.axisBottom(x).ticks(4).tickFormat((value) => {
      const compact = d3.format("~s")(value);
      return compact.replace("G", "B");
    }));
}
