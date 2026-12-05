import { config, formatDollar, formatPercent } from "./config.js";
import { clearSvg, drawEmptyState } from "./helpers.js";

const color = d3.scaleDiverging(d3.interpolateRgbBasis([
  config.colors.lower,
  config.colors.unchanged,
  config.colors.higher
])).domain([-1, 0, 1]).clamp(true);

function fillForAgency(agency) {
  if (!agency.adopted) return "#cbd5e1";
  return color((agency.modified - agency.adopted) / agency.adopted);
}

export function renderTreemap({ agencies, selectedAgencyId, onAgencySelect }) {
  const svg = clearSvg("#treemap");
  const tooltip = d3.select("#treemap-tooltip");
  const { width, height, padding } = config.treemap;

  if (!agencies.length) {
    drawEmptyState(svg, "No agencies available for this fiscal year.", width, height);
    return;
  }

  const root = d3.hierarchy({ children: agencies })
    .sum((agency) => Math.max(0, agency.modified))
    .sort((a, b) => d3.descending(a.value, b.value));

  d3.treemap().size([width, height]).paddingOuter(padding).paddingInner(2).round(true)(root);

  const cells = svg.append("g")
    .selectAll("g")
    .data(root.leaves())
    .join("g")
    .attr("transform", (d) => `translate(${d.x0},${d.y0})`);

  cells.append("rect")
    .attr("class", (d) => `agency-cell${d.data.agencyId === selectedAgencyId ? " agency-cell--selected" : ""}`)
    .attr("width", (d) => d.x1 - d.x0)
    .attr("height", (d) => d.y1 - d.y0)
    .attr("fill", (d) => fillForAgency(d.data))
    .attr("stroke", "#fff")
    .attr("tabindex", 0)
    .attr("role", "button")
    .attr("aria-label", (d) => `Select ${d.data.agencyName}`)
    .on("click", (_, d) => onAgencySelect(d.data.agencyId))
    .on("keydown", (event, d) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        onAgencySelect(d.data.agencyId);
      }
    })
    .on("pointerenter pointermove", (event, d) => {
      const change = d.data.modified - d.data.adopted;
      const percent = d.data.adopted ? formatPercent(change / d.data.adopted) : "n/a";
      tooltip.style("display", "block")
        .style("left", `${event.pageX + 14}px`)
        .style("top", `${event.pageY + 14}px`)
        .html(`<strong>${d.data.agencyName}</strong><br>Modified: ${formatDollar(d.data.modified)}<br>Change: ${formatDollar(change)} (${percent})`);
    })
    .on("pointerleave", () => tooltip.style("display", "none"));

  // Names are deliberately clipped to their cells. Small agencies stay
  // interactive even when their labels are too small to read.
  const labelGroups = cells.append("g");
  labelGroups.append("clipPath")
    .attr("id", (_, i) => `dashboard-label-clip-${i}`)
    .append("rect")
    .attr("x", 4).attr("y", 4)
    .attr("width", (d) => Math.max(0, d.x1 - d.x0 - 8))
    .attr("height", (d) => Math.max(0, d.y1 - d.y0 - 8));

  labelGroups.append("text")
    .attr("class", "agency-label")
    .attr("clip-path", (_, i) => `url(#dashboard-label-clip-${i})`)
    .attr("x", 5).attr("y", 16)
    .text((d) => d.data.agencyName);

  d3.select("#treemap-legend").html(`
    <span class="treemap-legend__swatch" style="background:${config.colors.lower}"></span> Lower than adopted
    <span class="treemap-legend__swatch ms-2" style="background:${config.colors.higher}"></span> Higher than adopted
  `);
}
