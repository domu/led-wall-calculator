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

export function paintPath(ctx, points, color, dashed = false, offset = 0) {
  if (!points.length) return;
  const screen = points.map((point) => [
    frame.left + point.x * frame.width, frame.top + point.y * frame.height,
  ]);
  const shifted = screen.map(([x, y], index) => {
    const [beforeX, beforeY] = screen[Math.max(0, index - 1)];
    const [afterX, afterY] = screen[Math.min(screen.length - 1, index + 1)];
    const dx = afterX - beforeX;
    const dy = afterY - beforeY;
    const length = Math.hypot(dx, dy) || 1;
    return [x - offset * dy / length, y + offset * dx / length];
  });
  ctx.beginPath();
  ctx.setLineDash(dashed ? [8, 4] : []);
  ctx.strokeStyle = ctx.fillStyle = color;
  ctx.lineWidth = 3;
  shifted.forEach(([x, y], index) => {
    if (index) ctx.lineTo(x, y);
    else ctx.moveTo(x, y);
  });
  ctx.stroke();
  const [x, y] = shifted[0];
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
