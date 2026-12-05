import { config } from "./config.js";
import { clearSvg, drawEmptyState } from "./helpers.js";

// The linked-data contract is ready. Add the horizontal scale, unit labels,
// and bar marks here once the final unit comparison design is decided.
export function renderBarGraph({ units, selectedAgency }) {
  const svg = clearSvg("#bar-graph");
  const { width, height } = config.bar;

  if (!selectedAgency) {
    drawEmptyState(svg, "Select an agency in the treemap to compare its units.", width, height);
    return;
  }

  drawEmptyState(
    svg,
    `${selectedAgency.agencyName}: ${units.length} unit groups loaded.`,
    width,
    height
  );
}
