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
    .on("mouseenter mousemove", (event, d) => {
      const change = d.data.modified - d.data.adopted;
      const percent = d.data.adopted ? formatPercent(change / d.data.adopted) : "n/a (adopted amount is zero)";
      const tooltipNode = tooltip.node();
      tooltip.style("display", "block")
        .html(`
          <strong>${d.data.agencyName}</strong><br>
          Agency total<br><br>
          Adopted: ${formatDollar(d.data.adopted)}<br>
          Current modified: ${formatDollar(d.data.modified)}<br>
          Change: ${formatDollar(change)}<br>
          Percent change: ${percent}
        `);
      const bounds = tooltipNode.getBoundingClientRect();
      const left = Math.min(event.clientX + 14, window.innerWidth - bounds.width - 12);
      const top = Math.min(event.clientY + 14, window.innerHeight - bounds.height - 12);
      tooltip.style("left", `${Math.max(12, left + window.scrollX)}px`)
        .style("top", `${Math.max(12, top + window.scrollY)}px`);
    })
    .on("mouseleave", () => tooltip.style("display", "none"));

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
    <div class="treemap-legend__encoding">
      <span class="treemap-legend__title">Area: current modified budget</span>
      <span class="treemap-legend__title">Color: percent change from adopted</span>
    </div>
    <div class="treemap-legend__scale" aria-label="Blue indicates lower than adopted, gray indicates little or no change, orange indicates higher than adopted">
      <span class="treemap-legend__endpoint">−100%</span>
      <div class="treemap-legend__gradient" aria-hidden="true"></div>
      <span class="treemap-legend__endpoint">+100%</span>
    </div>
    <div class="treemap-legend__ticks"><span>Decrease</span><span>About the same</span><span>Increase</span></div>
  `);
}
