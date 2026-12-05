import { config } from "./config.js";
import { clearSvg, drawEmptyState } from "./helpers.js";

// The selection contract is in place now. Add scales, axes, and the adopted /
// modified lines here once the visual encoding is finalized.
export function renderTrendLine({ trend, selectedAgency }) {
  const svg = clearSvg("#trend-line");
  const { width, height } = config.trend;

  if (!selectedAgency) {
    drawEmptyState(svg, "Select an agency in the treemap to view its history.", width, height);
    return;
  }

  drawEmptyState(
    svg,
    `${selectedAgency.agencyName}: ${trend.length} fiscal-year snapshots loaded.`,
    width,
    height
  );
}
