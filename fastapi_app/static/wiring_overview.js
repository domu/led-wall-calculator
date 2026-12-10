import {paintGrid, paintPath} from "./wiring_diagram.js";

const canvas = document.querySelector("#wall-wiring-overview");
const data = JSON.parse(document.querySelector("#wall-diagram-data").textContent);
const ctx = canvas.getContext("2d");
paintGrid(ctx, data.columns, data.rows);
for (const path of data.network) {
  paintPath(ctx, path.points, "#57cfff", path.role === "B");
}
for (const path of data.power) {
  paintPath(ctx, path.points, "#ff9d89", true);
}
