const frame = {left: 55, top: 32, width: 530, height: 296};

export function diagramPosition(canvas, clientX, clientY) {
  const bounds = canvas.getBoundingClientRect();
  return {
    x: ((clientX - bounds.left) * canvas.width / bounds.width - frame.left) / frame.width,
    y: ((clientY - bounds.top) * canvas.height / bounds.height - frame.top) / frame.height,
  };
}

export function paintGrid(ctx, columns, rows) {
  const {left, top, width, height} = frame;
  ctx.fillStyle = "#132b2c";
  ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.strokeStyle = "#517174";
  ctx.lineWidth = 1;
  ctx.setLineDash([]);
  ctx.beginPath();
  for (let column = 0; column <= columns; column++) {
    const x = left + column * width / columns;
    ctx.moveTo(x, top);
    ctx.lineTo(x, top + height);
  }
  for (let row = 0; row <= rows; row++) {
    const y = top + row * height / rows;
    ctx.moveTo(left, y);
    ctx.lineTo(left + width, y);
  }
  ctx.stroke();
}

function screenPoints(points) {
  return points.map((point) => [
    frame.left + point.x * frame.width, frame.top + point.y * frame.height,
  ]);
}

export function paintPath(ctx, points, color, dashed = false, offset = 0) {
  const screen = screenPoints(points);
  const shifted = screen.map(([x, y], index) => {
    const [beforeX, beforeY] = screen[Math.max(0, index - 1)];
    const [afterX, afterY] = screen[Math.min(screen.length - 1, index + 1)];
    const dx = afterX - beforeX;
    const dy = afterY - beforeY;
    const length = Math.hypot(dx, dy) || 1;
    return [x - offset * dy / length, y + offset * dx / length];
  });
  paintScreenPath(ctx, shifted, color, dashed);
}

function paintScreenPath(ctx, points, color, dashed) {
  if (!points.length) return;
  ctx.beginPath();
  ctx.setLineDash(dashed ? [8, 4] : []);
  ctx.strokeStyle = ctx.fillStyle = color;
  ctx.lineWidth = 3;
  points.forEach(([x, y], index) => {
    if (index) ctx.lineTo(x, y);
    else ctx.moveTo(x, y);
  });
  ctx.stroke();
  const [x, y] = points[0];
  ctx.beginPath();
  ctx.arc(x, y, 4, 0, Math.PI * 2);
  ctx.fill();
}

export function paintPoint(ctx, point, color, label) {
  const x = frame.left + point.x * frame.width;
  const y = frame.top + point.y * frame.height;
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, 4, 0, Math.PI * 2);
  ctx.fill();
  if (label) {
    ctx.font = "12px system-ui, sans-serif";
    ctx.fillText(label, x + 7, y - 6);
  }
}

export function paintNetworkPath(ctx, path) {
  const backup = path.role === "B";
  paintPath(ctx, path.points, path.color, backup, backup ? 5 : 0);
}

export function diagramPaths(diagram, kind, segmentId) {
  const otherCircuits = (paths, type) => paths.filter(
    (path) => !segmentId || kind !== type || path.segment_id !== segmentId,
  );
  return [
    ...otherCircuits(diagram.network, "network").map((path) => ({...path, dashed: path.role === "B"})),
    ...otherCircuits(diagram.power, "power").map((path) => ({...path, color: "#ff9d89", dashed: true})),
    ...diagram.free.map((path) => ({
      ...path, color: path.kind === "network" ? "#57cfff" : "#ff9d89", dashed: path.kind === "power",
    })),
  ];
}

// Group collinear spans by direction and distance from the origin. Offsetting
// each span separately also handles paths that share only part of a run.
export function paintWiringPaths(ctx, paths) {
  const groups = new Map();
  const drawings = paths.map((path) => {
    const points = screenPoints(path.points);
    const spans = [];
    for (let index = 1; index < points.length; index++) {
      const start = points[index - 1];
      const end = points[index];
      const dx = end[0] - start[0];
      const dy = end[1] - start[1];
      const length = Math.hypot(dx, dy);
      if (length < 0.00001) continue;
      const direction = (Math.abs(dx) > 0.00001 ? dx : dy) > 0 ? 1 : -1;
      const ux = direction * dx / length;
      const uy = direction * dy / length;
      const normal = [-uy, ux];
      const distance = start[0] * normal[0] + start[1] * normal[1];
      const extent = [start, end].map(([x, y]) => x * ux + y * uy);
      const span = {start, end, normal, low: Math.min(...extent), high: Math.max(...extent), offset: 0};
      const key = [ux, uy, distance].map((value) => Math.round(value * 100000)).join(",");
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(span);
      spans.push(span);
    }
    return {path, points, spans};
  });

  for (const group of groups.values()) {
    const laneEnds = [];
    group.sort((a, b) => a.low - b.low);
    for (const span of group) {
      let lane = laneEnds.findIndex((end) => end <= span.low + 0.00001);
      if (lane === -1) lane = laneEnds.length;
      laneEnds[lane] = span.high;
      const side = lane % 2 ? 1 : -1;
      span.offset = side * Math.ceil(lane / 2) * 6;
    }
  }

  for (const {path, points, spans} of drawings) {
    const shifted = spans.length
      ? spans.flatMap(({start, end, normal, offset}) => [start, end].map(([x, y]) => [
        x + normal[0] * offset, y + normal[1] * offset,
      ]))
      : points.slice(0, 1);
    paintScreenPath(ctx, shifted, path.color, path.dashed);
  }
}
