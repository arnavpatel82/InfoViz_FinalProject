export function clearSvg(selector) {
  const svg = d3.select(selector);
  svg.selectAll("*").remove();
  return svg;
}

export function drawEmptyState(svg, message, width, height) {
  svg.append("text")
    .attr("class", "empty-state")
    .attr("x", width / 2)
    .attr("y", height / 2)
    .attr("text-anchor", "middle")
    .text(message);
}
