import { load_data } from './data.js';
import { render_bar_graph } from './bar_graph.js';
import { render_treemap } from './treemap.js';
import { render_trend_line } from './trend_line.js';

let selected_FY = null;
let selected_agency = null;

async function main() {
    function on_select_FY(){
        null
    }
    function on_select_agency(id) {
        if (selected_agency === id) {
            selected_agency = null;
          } else {
            selected_agency = id;
          }
          updateViews();
    }
    function updateViews() {
        null
    }
}