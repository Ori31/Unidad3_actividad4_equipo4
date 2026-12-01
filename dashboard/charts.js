/**
 * Módulo de visualización financiera con Chart.js 4.
 * Regla clave: Chart.js únicamente dibuja los puntos calculados en Decimal por el backend;
 * no recalcula reglas de negocio ni inventa series locales.
 */

const mxnFormatter = new Intl.NumberFormat("es-MX", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function formatMXN(value) {
  const num = Number(value);
  if (Number.isNaN(num)) return "$0.00 MXN";
  const sign = num < 0 ? "-" : "";
  return `${sign}$${mxnFormatter.format(Math.abs(num))} MXN`;
}

function formatShortDate(isoDate) {
  const [y, m, d] = isoDate.split("-");
  const months = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  return `${Number(d)} ${months[Number(m) - 1]}`;
}

/**
 * Plugin ligero para trazar una línea de referencia horizontal en y = 0 MXN
 * que facilita detectar visualmente los números rojos.
 */
const zeroLinePlugin = {
  id: "zeroLinePlugin",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    if (!scales.y) return;
    const yZero = scales.y.getPixelForValue(0);
    if (yZero < chartArea.top || yZero > chartArea.bottom) return;
    ctx.save();
    ctx.beginPath();
    ctx.setLineDash([6, 4]);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = "#dc2626";
    ctx.moveTo(chartArea.left, yZero);
    ctx.lineTo(chartArea.right, yZero);
    ctx.stroke();
    ctx.restore();
  },
};

const chartInstances = {
  accountSeries: null,
  accountsComparison: null,
  companySeries: null,
};

function destroyChart(key) {
  if (chartInstances[key]) {
    chartInstances[key].destroy();
    chartInstances[key] = null;
  }
}

/**
 * 2.1 Gráfica combinada por cuenta:
 * - Barras de ingresos diarios
 * - Barras de egresos diarios
 * - Línea de saldo acumulado (con puntos rojos cuando balance < 0)
 */
function renderAccountSeriesChart(canvasId, series) {
  destroyChart("accountSeries");
  const ctx = document.getElementById(canvasId).getContext("2d");

  const labels = series.points.map((p) => formatShortDate(p.date));
  const incomes = series.points.map((p) => Number(p.totalIncome));
  const expenses = series.points.map((p) => Number(p.totalExpense));
  const balances = series.points.map((p) => Number(p.balance));
  const pointColors = balances.map((v) => (v < 0 ? "#dc2626" : "#1d4ed8"));

  chartInstances.accountSeries = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          type: "bar",
          label: "Ingresos diarios (MXN)",
          data: incomes,
          backgroundColor: "rgba(15, 118, 110, 0.85)",
          borderColor: "#115e59",
          borderWidth: 1,
          borderRadius: 4,
          order: 2,
        },
        {
          type: "bar",
          label: "Egresos diarios (MXN)",
          data: expenses,
          backgroundColor: "rgba(194, 65, 12, 0.82)",
          borderColor: "#9a3412",
          borderWidth: 1,
          borderRadius: 4,
          order: 3,
        },
        {
          type: "line",
          label: "Saldo acumulado (MXN)",
          data: balances,
          borderColor: "#1d4ed8",
          backgroundColor: "#1d4ed8",
          pointBackgroundColor: pointColors,
          pointBorderColor: "#ffffff",
          pointBorderWidth: 1.5,
          pointRadius: series.points.length > 15 ? 4 : 6,
          borderWidth: 3,
          tension: 0.15,
          fill: false,
          order: 1,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          position: "top",
          labels: { font: { size: 13, weight: "600" }, padding: 16 },
        },
        tooltip: {
          callbacks: {
            title(items) {
              const idx = items[0].dataIndex;
              return `Fecha: ${series.points[idx].date}`;
            },
            label(context) {
              return `${context.dataset.label}: ${formatMXN(context.parsed.y)}`;
            },
            afterBody(items) {
              const idx = items[0].dataIndex;
              return `Neto del día: ${formatMXN(series.points[idx].net)}`;
            },
          },
        },
      },
      scales: {
        x: {
          title: {
            display: true,
            text: "Fecha del período (transactionDate)",
            font: { size: 13, weight: "700" },
          },
          grid: { display: false },
        },
        y: {
          title: {
            display: true,
            text: `Importe (${series.currency || "MXN"})`,
            font: { size: 13, weight: "700" },
          },
          ticks: {
            callback(value) {
              return `$${mxnFormatter.format(value)}`;
            },
          },
        },
      },
    },
    plugins: [zeroLinePlugin],
  });
}

/**
 * 2.2 Comparación de balances por cuenta (barras agrupadas, nunca pastel):
 * - Saldo inicial por cuenta
 * - Saldo final por cuenta (rojo intenso si isInRed es true)
 */
function renderAccountsComparisonChart(canvasId, generalBalance) {
  destroyChart("accountsComparison");
  const ctx = document.getElementById(canvasId).getContext("2d");

  const ordered = [...generalBalance.accounts].sort(
    (a, b) => Number(a.accountId) - Number(b.accountId)
  );
  const labels = ordered.map((a) =>
    a.isInRed ? `${a.accountName} (EN ROJO)` : a.accountName
  );
  const openings = ordered.map((a) => Number(a.openingBalance));
  const closings = ordered.map((a) => Number(a.closingBalance));
  const closingBg = ordered.map((a) =>
    a.isInRed ? "rgba(220, 38, 38, 0.90)" : "rgba(15, 118, 110, 0.88)"
  );
  const closingBorder = ordered.map((a) => (a.isInRed ? "#991b1b" : "#115e59"));

  chartInstances.accountsComparison = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Saldo inicial (MXN)",
          data: openings,
          backgroundColor: "rgba(100, 116, 139, 0.72)",
          borderColor: "#475569",
          borderWidth: 1.5,
          borderRadius: 5,
        },
        {
          label: "Saldo final (MXN · rojo = negativo)",
          data: closings,
          backgroundColor: closingBg,
          borderColor: closingBorder,
          borderWidth: 1.5,
          borderRadius: 5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          position: "top",
          labels: { font: { size: 13, weight: "600" }, padding: 16 },
        },
        tooltip: {
          callbacks: {
            label(context) {
              return `${context.dataset.label}: ${formatMXN(context.parsed.y)}`;
            },
            afterBody(items) {
              const acc = ordered[items[0].dataIndex];
              return [
                `Ingresos: ${formatMXN(acc.totalIncome)}`,
                `Egresos: ${formatMXN(acc.totalExpense)}`,
                `Estado: ${acc.isInRed ? "EN NÚMEROS ROJOS" : "Saldo saludable"}`,
              ];
            },
          },
        },
      },
      scales: {
        x: {
          title: {
            display: true,
            text: "Cuentas activas de la empresa (ordenadas por accountId)",
            font: { size: 13, weight: "700" },
          },
          grid: { display: false },
        },
        y: {
          title: {
            display: true,
            text: `Saldo (${generalBalance.currency || "MXN"})`,
            font: { size: 13, weight: "700" },
          },
          ticks: {
            callback(value) {
              return `$${mxnFormatter.format(value)}`;
            },
          },
        },
      },
    },
    plugins: [zeroLinePlugin],
  });
}

/**
 * 3.1 Gráfica global de la empresa:
 * - Ingresos diarios de todas las cuentas
 * - Egresos diarios de todas las cuentas
 * - Saldo general acumulado (desde generalBalance.openingBalance hasta closingBalance)
 */
function renderCompanySeriesChart(canvasId, companySeries) {
  destroyChart("companySeries");
  const ctx = document.getElementById(canvasId).getContext("2d");

  const labels = companySeries.points.map((p) => formatShortDate(p.date));
  const incomes = companySeries.points.map((p) => Number(p.totalIncome));
  const expenses = companySeries.points.map((p) => Number(p.totalExpense));
  const balances = companySeries.points.map((p) => Number(p.balance));
  const pointColors = balances.map((v) => (v < 0 ? "#dc2626" : "#1d4ed8"));

  chartInstances.companySeries = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          type: "bar",
          label: "Ingresos globales diarios (MXN)",
          data: incomes,
          backgroundColor: "rgba(15, 118, 110, 0.85)",
          borderColor: "#115e59",
          borderWidth: 1,
          borderRadius: 4,
          order: 2,
        },
        {
          type: "bar",
          label: "Egresos globales diarios (MXN)",
          data: expenses,
          backgroundColor: "rgba(194, 65, 12, 0.82)",
          borderColor: "#9a3412",
          borderWidth: 1,
          borderRadius: 4,
          order: 3,
        },
        {
          type: "line",
          label: "Saldo general acumulado (MXN)",
          data: balances,
          borderColor: "#1d4ed8",
          backgroundColor: "#1d4ed8",
          pointBackgroundColor: pointColors,
          pointBorderColor: "#ffffff",
          pointBorderWidth: 1.5,
          pointRadius: companySeries.points.length > 15 ? 4 : 6,
          borderWidth: 3,
          tension: 0.15,
          fill: false,
          order: 1,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          position: "top",
          labels: { font: { size: 13, weight: "600" }, padding: 16 },
        },
        tooltip: {
          callbacks: {
            title(items) {
              const idx = items[0].dataIndex;
              return `Fecha: ${companySeries.points[idx].date}`;
            },
            label(context) {
              return `${context.dataset.label}: ${formatMXN(context.parsed.y)}`;
            },
            afterBody(items) {
              const idx = items[0].dataIndex;
              return `Neto global del día: ${formatMXN(companySeries.points[idx].net)}`;
            },
          },
        },
      },
      scales: {
        x: {
          title: {
            display: true,
            text: "Fecha del período (transactionDate)",
            font: { size: 13, weight: "700" },
          },
          grid: { display: false },
        },
        y: {
          title: {
            display: true,
            text: `Importe (${companySeries.currency || "MXN"})`,
            font: { size: 13, weight: "700" },
          },
          ticks: {
            callback(value) {
              return `$${mxnFormatter.format(value)}`;
            },
          },
        },
      },
    },
    plugins: [zeroLinePlugin],
  });
}

window.FinCharts = {
  formatMXN,
  renderAccountSeriesChart,
  renderAccountsComparisonChart,
  renderCompanySeriesChart,
};
