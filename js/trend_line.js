import { config, formatDollar } from "./config.js";
import { clearSvg, drawEmptyState } from "./helpers.js";

export function renderTrendLine({ trend, selectedAgency }) {
  const svg = clearSvg("#trend-line");
  const { width, height } = config.trend;
  const margin = { top: 14, right: 20, bottom: 42, left: 76 };

  if (!selectedAgency) {
    drawEmptyState(svg, "Select an agency in the treemap to view its history.", width, height);
    return;
  }

  if (!trend.length) {
    drawEmptyState(svg, "No budget history available for this agency.", width, height);
    return;
  }

  const innerWidth = width - margin.left - margin.right;
  const innerHeight = height - margin.top - margin.bottom;
  const x = d3.scaleLinear()
    .domain(d3.extent(trend, (d) => d.fiscalYear))
    .range([0, innerWidth]);
  const maxAmount = d3.max(trend, (d) => Math.max(d.adopted, d.modified)) || 1;
  const y = d3.scaleLinear()
    .domain([0, maxAmount])
    .nice()
    .range([innerHeight, 0]);

  const plot = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
  const series = [
    { key: "adopted", label: "Planned spending" },
    { key: "modified", label: "Current modified spending" }
  ];
  const line = d3.line()
    .defined((d) => Number.isFinite(d.value))
    .x((d) => x(d.fiscalYear))
    .y((d) => y(d.value));

  plot.append("g")
    .attr("class", "grid-lines")
    .call(d3.axisLeft(y).ticks(4).tickSize(-innerWidth).tickFormat((value) => {
      const compact = d3.format("~s")(value);
      return compact.replace("G", "B");
    }));

  plot.append("g")
    .attr("transform", `translate(0,${innerHeight})`)
    .call(d3.axisBottom(x).ticks(trend.length).tickFormat((year) => `FY${year}`));

  for (const item of series) {
    const values = trend.map((d) => ({ fiscalYear: d.fiscalYear, value: d[item.key] }));
    plot.append("path")
      .datum(values)
      .attr("class", `trend-line trend-line--${item.key}`)
      .attr("fill", "none")
      .attr("stroke-width", 2.5)
      .attr("d", line);

    plot.selectAll(`circle.point-${item.key}`)
      .data(values)
      .join("circle")
      .attr("class", `trend-point point-${item.key}`)
      .attr("cx", (d) => x(d.fiscalYear))
      .attr("cy", (d) => y(d.value))
      .attr("r", 3)
      .append("title")
      .text((d) => `FY ${d.fiscalYear} ${item.label}: ${formatDollar(d.value)}`);
  }

  const legend = svg.append("g").attr("class", "trend-legend")
    .attr("transform", `translate(${margin.left},${height - 8})`);
  series.forEach((item, index) => {
    const entry = legend.append("g").attr("transform", `translate(${index * 150},0)`);
    entry.append("line").attr("x1", 0).attr("x2", 20).attr("y1", 0).attr("y2", 0)
      .attr("class", `trend-legend__swatch trend-legend__swatch--${item.key}`)
      .attr("stroke-width", 3);
    entry.append("text").attr("x", 26).attr("y", 4).text(item.label);
  });
}
