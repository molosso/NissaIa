function uiEscape(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function uiFormatNumber(value, digits = 0) {
  if (value == null || Number.isNaN(Number(value))) return "0";
  return Number(value).toFixed(digits);
}

function uiMountKpis(containerId, items) {
  const container = document.getElementById(containerId);
  if (!container) return;
  container.innerHTML = items
    .map(
      (item) => `
        <article class="analytics-kpi-card">
          <div class="analytics-kpi-head">
            <span class="analytics-kpi-icon">${uiEscape(item.icon || "•")}</span>
            <span class="analytics-kpi-trend ${item.trendClass || ""}">${uiEscape(item.trend || "")}</span>
          </div>
          <div class="analytics-kpi-value">${uiEscape(item.value)}</div>
          <div class="analytics-kpi-label">${uiEscape(item.label)}</div>
          ${item.meta ? `<div class="analytics-kpi-meta">${uiEscape(item.meta)}</div>` : ""}
        </article>
      `,
    )
    .join("");
}

function uiMountMiniList(containerId, items, emptyMessage = "Aucune donnee.") {
  const container = document.getElementById(containerId);
  if (!container) return;
  if (!items.length) {
    container.innerHTML = `<div class="mini-list-empty">${uiEscape(emptyMessage)}</div>`;
    return;
  }
  container.innerHTML = items
    .map(
      (item) => `
        <div class="mini-list-item">
          <div>
            <div class="mini-list-title">${uiEscape(item.title)}</div>
            <div class="mini-list-subtitle">${uiEscape(item.subtitle || "")}</div>
          </div>
          <div class="mini-list-value">${uiEscape(item.value || "")}</div>
        </div>
      `,
    )
    .join("");
}

function uiMountHistoryCards(containerId, items, options = {}) {
  const container = document.getElementById(containerId);
  if (!container) return;
  if (!items.length) {
    container.innerHTML = `<div class="history-card history-card--empty">${uiEscape(options.emptyMessage || "Aucune analyse disponible.")}</div>`;
    return;
  }

  container.innerHTML = items
    .map((item) => {
      const riskClass = item.riskClass || "risk-pending";
      const action = item.onClick ? `onclick="${item.onClick}"` : "";
      return `
        <article class="history-card" ${action}>
          <div class="history-card-main">
            <div class="history-card-title">${uiEscape(item.title)}</div>
            <div class="history-card-subtitle">${uiEscape(item.subtitle || "")}</div>
          </div>
          <div class="history-card-side">
            <div class="history-card-date">${uiEscape(item.date || "")}</div>
            <div class="history-card-score">${uiEscape(item.score || "—")}</div>
            <span class="risk-badge ${riskClass}">${uiEscape(item.badge || "En attente")}</span>
          </div>
        </article>
      `;
    })
    .join("");
}

function uiCanvasBase(canvasId) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return null;
  const parent = canvas.parentElement;
  const width = Math.max(parent?.clientWidth || 280, 280);
  const height = Math.max(parent?.clientHeight || 220, 220);
  canvas.width = width * window.devicePixelRatio;
  canvas.height = height * window.devicePixelRatio;
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  const ctx = canvas.getContext("2d");
  ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
  ctx.clearRect(0, 0, width, height);
  return { canvas, ctx, width, height };
}

function uiDrawBarChart(canvasId, series, color = "#3D7A78") {
  const base = uiCanvasBase(canvasId);
  if (!base) return;
  const { ctx, width, height } = base;
  const padding = 24;
  const bottom = height - 34;
  const max = Math.max(...series.map((item) => Number(item.value) || 0), 1);
  const chartWidth = width - padding * 2;
  const barGap = 10;
  const barWidth = Math.max((chartWidth - barGap * (series.length - 1)) / Math.max(series.length, 1), 18);

  ctx.font = "12px DM Sans";
  ctx.fillStyle = "#8A7A72";
  ctx.strokeStyle = "rgba(44,26,26,0.08)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(padding, bottom);
  ctx.lineTo(width - padding, bottom);
  ctx.stroke();

  series.forEach((item, index) => {
    const x = padding + index * (barWidth + barGap);
    const value = Number(item.value) || 0;
    const barHeight = (value / max) * (height - 90);
    const y = bottom - barHeight;
    ctx.fillStyle = color;
    ctx.globalAlpha = 0.9;
    ctx.fillRect(x, y, barWidth, barHeight);
    ctx.globalAlpha = 1;
    ctx.fillStyle = "#2C1A1A";
    ctx.fillText(String(value), x, y - 8);
    ctx.fillStyle = "#8A7A72";
    ctx.fillText(String(item.label).slice(0, 10), x, bottom + 16);
  });
}

function uiDrawLineChart(canvasId, series, color = "#C97B6A") {
  const base = uiCanvasBase(canvasId);
  if (!base) return;
  const { ctx, width, height } = base;
  const padding = 24;
  const bottom = height - 30;
  const max = Math.max(...series.map((item) => Number(item.value) || 0), 1);
  const points = series.map((item, index) => ({
    x: padding + (index * (width - padding * 2)) / Math.max(series.length - 1, 1),
    y: bottom - ((Number(item.value) || 0) / max) * (height - 90),
    value: Number(item.value) || 0,
    label: item.label,
  }));

  ctx.strokeStyle = "rgba(44,26,26,0.08)";
  ctx.beginPath();
  ctx.moveTo(padding, bottom);
  ctx.lineTo(width - padding, bottom);
  ctx.stroke();

  ctx.strokeStyle = color;
  ctx.lineWidth = 3;
  ctx.beginPath();
  points.forEach((point, index) => {
    if (index === 0) ctx.moveTo(point.x, point.y);
    else ctx.lineTo(point.x, point.y);
  });
  ctx.stroke();

  ctx.fillStyle = color;
  ctx.font = "12px DM Sans";
  points.forEach((point) => {
    ctx.beginPath();
    ctx.arc(point.x, point.y, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillText(String(point.value), point.x - 8, point.y - 10);
    ctx.fillStyle = "#8A7A72";
    ctx.fillText(String(point.label).slice(0, 10), point.x - 12, bottom + 16);
    ctx.fillStyle = color;
  });
}

function uiDrawDonutChart(canvasId, series, colors = ["#C97B6A", "#3D7A78", "#C8A96E", "#8B3A3A"]) {
  const base = uiCanvasBase(canvasId);
  if (!base) return;
  const { ctx, width, height } = base;
  const total = series.reduce((sum, item) => sum + (Number(item.value) || 0), 0) || 1;
  const cx = width / 2;
  const cy = height / 2 - 6;
  const radius = Math.min(width, height) / 3.2;
  let start = -Math.PI / 2;

  series.forEach((item, index) => {
    const slice = ((Number(item.value) || 0) / total) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.fillStyle = colors[index % colors.length];
    ctx.arc(cx, cy, radius, start, start + slice);
    ctx.closePath();
    ctx.fill();
    start += slice;
  });

  ctx.beginPath();
  ctx.fillStyle = "#ffffff";
  ctx.arc(cx, cy, radius * 0.58, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#2C1A1A";
  ctx.font = "600 16px DM Sans";
  ctx.fillText(`${series.length} seg.`, cx - 24, cy + 4);
}

window.AppUI = {
  mountKpis: uiMountKpis,
  mountMiniList: uiMountMiniList,
  mountHistoryCards: uiMountHistoryCards,
  drawBarChart: uiDrawBarChart,
  drawLineChart: uiDrawLineChart,
  drawDonutChart: uiDrawDonutChart,
};
