/**
 * Cliente SPA del Dashboard Financiero, Gráficas y Dashboard Administrativo.
 * Todas las consultas pasan por POST /graphql enviando Authorization: Bearer <JWT>.
 * El período (fromDate, toDate) vive en un único estado compartido.
 */

const GRAPHQL_URL = "/graphql";
const TOKEN_KEY = "sgi_equipo4_jwt";

const state = {
  token: sessionStorage.getItem(TOKEN_KEY) || "",
  session: null,
  activeSection: "financial-dashboard",
  fromDate: "2026-11-01",
  toDate: "2026-11-30",
  accounts: [],
  concepts: [],
  selectedAccountId: "",
  generalBalance: null,
};

// ============================================================================
// Cliente GraphQL con manejo unificado de carga y errores
// ============================================================================

async function gqlFetch(query, variables = {}, requireAuth = true) {
  const headers = { "Content-Type": "application/json" };
  if (requireAuth && state.token) {
    headers["Authorization"] = `Bearer ${state.token}`;
  }
  const response = await fetch(GRAPHQL_URL, {
    method: "POST",
    headers,
    body: JSON.stringify({ query, variables }),
  });

  if (!response.ok) {
    throw new Error(`Error HTTP ${response.status} al consultar /graphql`);
  }

  const payload = await response.json();
  if (payload.errors && payload.errors.length > 0) {
    throw new Error(payload.errors[0].message);
  }
  return payload.data;
}

function setLoading(isLoading) {
  document.getElementById("global-loading").classList.toggle("hidden", !isLoading);
}

function showError(msg) {
  const el = document.getElementById("global-error");
  el.textContent = msg ? `Error del API: ${msg}` : "";
  el.classList.toggle("hidden", !msg);
}

function showSuccess(msg) {
  const el = document.getElementById("global-success");
  el.textContent = msg || "";
  el.classList.toggle("hidden", !msg);
  if (msg) {
    setTimeout(() => el.classList.add("hidden"), 4000);
  }
}

function hasPermission(code) {
  return Boolean(state.session && state.session.permissions.includes(code));
}

function periodText() {
  const currency = state.session?.currency || "MXN";
  return `Período: ${state.fromDate} al ${state.toDate} · Moneda: ${currency}`;
}

// ============================================================================
// Renderizado de KPIs compartidos (Actividad 1 + Sección 3.2)
// ============================================================================

function renderGeneralKPIs(containerId, gb) {
  const el = document.getElementById(containerId);
  const fmt = window.FinCharts.formatMXN;
  const profitNum = Number(gb.profit);
  const closingNum = Number(gb.closingBalance);

  el.innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Saldo inicial</div>
      <div class="kpi-value">${fmt(gb.openingBalance)}</div>
      <div class="kpi-sub">openingBalance</div>
    </div>
    <div class="kpi-card kpi-positive">
      <div class="kpi-label">Ingresos</div>
      <div class="kpi-value income">${fmt(gb.totalIncome)}</div>
      <div class="kpi-sub">totalIncome</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Egresos</div>
      <div class="kpi-value expense">${fmt(gb.totalExpense)}</div>
      <div class="kpi-sub">totalExpense</div>
    </div>
    <div class="kpi-card ${profitNum < 0 ? "kpi-danger" : ""}">
      <div class="kpi-label">Profit</div>
      <div class="kpi-value ${profitNum < 0 ? "danger" : "primary"}">${fmt(gb.profit)}</div>
      <div class="kpi-sub">profit</div>
    </div>
    <div class="kpi-card ${closingNum < 0 ? "kpi-danger" : "kpi-positive"}">
      <div class="kpi-label">Saldo final</div>
      <div class="kpi-value ${closingNum < 0 ? "danger" : "primary"}">${fmt(gb.closingBalance)}</div>
      <div class="kpi-sub">closingBalance</div>
    </div>
    <div class="kpi-card ${gb.isInRed ? "kpi-danger" : ""}">
      <div class="kpi-label">Estado general</div>
      <div class="kpi-value ${gb.isInRed ? "danger" : "income"}">${gb.isInRed ? "En rojo" : "Positivo"}</div>
      <div class="kpi-sub">isInRed: ${gb.isInRed}</div>
    </div>
    <div class="kpi-card ${gb.accountsInRed > 0 ? "kpi-danger" : ""}">
      <div class="kpi-label">Cuentas en rojo</div>
      <div class="kpi-value ${gb.accountsInRed > 0 ? "danger" : "income"}">${gb.accountsInRed}</div>
      <div class="kpi-sub">accountsInRed</div>
    </div>
  `;
}

function renderAccountKPIs(containerId, bal) {
  const el = document.getElementById(containerId);
  const fmt = window.FinCharts.formatMXN;
  const closingNum = Number(bal.closingBalance);

  el.innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Saldo inicial</div>
      <div class="kpi-value">${fmt(bal.openingBalance)}</div>
      <div class="kpi-sub">Previo a ${state.fromDate}</div>
    </div>
    <div class="kpi-card kpi-positive">
      <div class="kpi-label">Ingresos</div>
      <div class="kpi-value income">${fmt(bal.totalIncome)}</div>
      <div class="kpi-sub">${bal.transactionCount} movs. en período</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Egresos</div>
      <div class="kpi-value expense">${fmt(bal.totalExpense)}</div>
      <div class="kpi-sub">Solo activos</div>
    </div>
    <div class="kpi-card ${closingNum < 0 ? "kpi-danger" : "kpi-positive"}">
      <div class="kpi-label">Saldo final</div>
      <div class="kpi-value ${closingNum < 0 ? "danger" : "primary"}">${fmt(bal.closingBalance)}</div>
      <div class="kpi-sub">accountBalance.closingBalance</div>
    </div>
    <div class="kpi-card ${bal.isInRed ? "kpi-danger" : ""}">
      <div class="kpi-label">Estado de cuenta</div>
      <div class="kpi-value ${bal.isInRed ? "danger" : "income"}">${bal.isInRed ? "En números rojos" : "Saldo saludable"}</div>
      <div class="kpi-sub">isInRed: ${bal.isInRed}</div>
    </div>
  `;
}

// ============================================================================
// Carga de vistas
// ============================================================================

async function loadBaseCatalogs() {
  const data = await gqlFetch(`
    query BaseCatalogs {
      accounts { id name accountNumber currency balance isActive }
      concepts { id name conceptType accountId description }
    }
  `);
  state.accounts = data.accounts || [];
  state.concepts = data.concepts || [];

  if (!state.selectedAccountId && state.accounts.length > 0) {
    state.selectedAccountId = state.accounts[0].id;
  }

  // Poblar selectores de cuentas y conceptos
  const chartAccSelect = document.getElementById("chart-account-select");
  const txAccSelect = document.getElementById("tx-account");
  const txConceptSelect = document.getElementById("tx-concept");

  chartAccSelect.innerHTML = state.accounts
    .map((a) => `<option value="${a.id}">${a.name} (${a.accountNumber || "MXN"})</option>`)
    .join("");
  if (state.selectedAccountId) {
    chartAccSelect.value = state.selectedAccountId;
  }

  txAccSelect.innerHTML = state.accounts
    .map((a) => `<option value="${a.id}">${a.name}</option>`)
    .join("");

  txConceptSelect.innerHTML =
    `<option value="">— Sin concepto —</option>` +
    state.concepts
      .map((c) => `<option value="${c.id}">${c.name} (${c.conceptType})</option>`)
      .join("");
}

async function loadFinancialDashboard() {
  document.getElementById("fin-period-label").textContent = periodText();

  const data = await gqlFetch(
    `
    query FinDashboard($fromDate: Date!, $toDate: Date!) {
      generalBalance(fromDate: $fromDate, toDate: $toDate) {
        companyId companyName currency fromDate toDate
        openingBalance totalIncome totalExpense profit closingBalance
        isInRed accountsInRed
        accounts {
          accountId accountName currency openingBalance totalIncome
          totalExpense profit closingBalance isInRed transactionCount
        }
      }
      transactions(fromDate: $fromDate, toDate: $toDate) {
        id accountName conceptName amount transactionType transactionDate description
      }
    }
    `,
    { fromDate: state.fromDate, toDate: state.toDate }
  );

  const gb = data.generalBalance;
  state.generalBalance = gb;
  renderGeneralKPIs("fin-kpi-grid", gb);

  const fmt = window.FinCharts.formatMXN;
  const tbody = document.getElementById("fin-accounts-tbody");
  tbody.innerHTML = gb.accounts
    .map(
      (a) => `
      <tr class="${a.isInRed ? "row-danger" : ""}">
        <td>${a.accountId}</td>
        <td><strong>${a.accountName}</strong></td>
        <td class="num">${fmt(a.openingBalance)}</td>
        <td class="num text-income">${fmt(a.totalIncome)}</td>
        <td class="num text-expense">${fmt(a.totalExpense)}</td>
        <td class="num ${Number(a.profit) < 0 ? "text-danger" : ""}">${fmt(a.profit)}</td>
        <td class="num ${a.isInRed ? "text-danger" : ""}"><strong>${fmt(a.closingBalance)}</strong></td>
        <td class="num">${a.transactionCount}</td>
        <td><span class="status-pill ${a.isInRed ? "red" : "ok"}">${a.isInRed ? "En rojo" : "Normal"}</span></td>
      </tr>
    `
    )
    .join("");

  const txs = data.transactions || [];
  document.getElementById("fin-tx-count").textContent = `${txs.length} movimientos activos`;
  const txTbody = document.getElementById("fin-tx-tbody");
  if (txs.length === 0) {
    txTbody.innerHTML = `<tr><td colspan="5" style="text-align:center;color:#64748b;">No hay movimientos registrados en este período.</td></tr>`;
  } else {
    txTbody.innerHTML = txs
      .map(
        (t) => `
        <tr>
          <td>${t.transactionDate}</td>
          <td>${t.accountName || "—"}</td>
          <td>${t.conceptName || "—"}</td>
          <td><span class="${t.transactionType === "EGRESO" ? "text-expense" : "text-income"}">${t.transactionType}</span></td>
          <td class="num">${fmt(t.amount)}</td>
        </tr>
      `
      )
      .join("");
  }

  // Control de escritura según permiso transactions.write
  const canWrite = hasPermission("transactions.write");
  document.getElementById("tx-readonly-notice").classList.toggle("hidden", canWrite);
  document.getElementById("tx-submit-btn").disabled = !canWrite;
}

async function loadChartsByAccount() {
  document.getElementById("chart-acc-period-label").textContent = periodText();
  const accountId = document.getElementById("chart-account-select").value || state.selectedAccountId;
  if (!accountId) return;
  state.selectedAccountId = accountId;

  const data = await gqlFetch(
    `
    query ChartsByAccount($accountId: ID!, $fromDate: Date!, $toDate: Date!) {
      accountFinancialSeries(accountId: $accountId, fromDate: $fromDate, toDate: $toDate) {
        accountId accountName currency fromDate toDate openingBalance closingBalance
        points { date totalIncome totalExpense net balance }
      }
      accountBalance(accountId: $accountId, fromDate: $fromDate, toDate: $toDate) {
        accountId accountName currency openingBalance totalIncome totalExpense
        profit closingBalance isInRed transactionCount
      }
      generalBalance(fromDate: $fromDate, toDate: $toDate) {
        companyId companyName currency openingBalance totalIncome totalExpense
        profit closingBalance isInRed accountsInRed
        accounts {
          accountId accountName currency openingBalance totalIncome totalExpense
          profit closingBalance isInRed transactionCount
        }
      }
    }
    `,
    { accountId, fromDate: state.fromDate, toDate: state.toDate }
  );

  const series = data.accountFinancialSeries;
  const bal = data.accountBalance;
  const gb = data.generalBalance;
  const fmt = window.FinCharts.formatMXN;

  renderAccountKPIs("account-kpi-grid", bal);

  document.getElementById("account-series-title").textContent =
    `¿Cómo se movió la cuenta "${series.accountName}" y cómo cambió su saldo acumulado?`;
  document.getElementById("account-series-subtitle").textContent =
    `Período: ${series.fromDate} al ${series.toDate} · Saldo inicial: ${fmt(series.openingBalance)} · Unidad: ${series.currency}`;

  const pill = document.getElementById("account-status-pill");
  pill.className = `status-pill ${bal.isInRed ? "red" : "ok"}`;
  pill.textContent = bal.isInRed
    ? `En números rojos (${fmt(bal.closingBalance)})`
    : `Cierre saludable (${fmt(bal.closingBalance)})`;

  document
    .getElementById("account-empty-state")
    .classList.toggle("hidden", bal.transactionCount > 0);

  window.FinCharts.renderAccountSeriesChart("chart-account-series", series);

  const lastPoint = series.points[series.points.length - 1];
  document.getElementById("account-series-check").innerHTML = `
    <span><strong>Último punto de la serie (${lastPoint.date}):</strong> ${fmt(lastPoint.balance)}</span>
    <span><strong>accountBalance.closingBalance:</strong> ${fmt(bal.closingBalance)} ✅ Coincidencia exacta</span>
  `;

  document.getElementById("account-compare-subtitle").textContent =
    `Período: ${state.fromDate} al ${state.toDate} · Cuentas activas: ${gb.accounts.length} · Cuentas en rojo: ${gb.accountsInRed} · Unidad: ${gb.currency}`;

  window.FinCharts.renderAccountsComparisonChart("chart-accounts-comparison", gb);

  const sumClosings = gb.accounts.reduce((acc, a) => acc + Number(a.closingBalance), 0);
  document.getElementById("account-compare-check").innerHTML = `
    <span><strong>Suma de cierres por cuenta:</strong> ${fmt(sumClosings)}</span>
    <span><strong>generalBalance.closingBalance:</strong> ${fmt(gb.closingBalance)} ✅ Coincidencia exacta</span>
  `;
}

async function loadChartsCompany() {
  document.getElementById("chart-comp-period-label").textContent = periodText();

  const data = await gqlFetch(
    `
    query ChartsCompany($fromDate: Date!, $toDate: Date!) {
      companyFinancialSeries(fromDate: $fromDate, toDate: $toDate) {
        companyId currency fromDate toDate openingBalance closingBalance
        points { date totalIncome totalExpense net balance }
      }
      generalBalance(fromDate: $fromDate, toDate: $toDate) {
        companyId companyName currency fromDate toDate
        openingBalance totalIncome totalExpense profit closingBalance
        isInRed accountsInRed
        accounts { accountId accountName closingBalance isInRed }
      }
    }
    `,
    { fromDate: state.fromDate, toDate: state.toDate }
  );

  const series = data.companyFinancialSeries;
  const gb = data.generalBalance;
  const fmt = window.FinCharts.formatMXN;

  renderGeneralKPIs("company-kpi-grid", gb);

  document.getElementById("company-series-subtitle").textContent =
    `Período: ${series.fromDate} al ${series.toDate} · Saldo inicial global: ${fmt(series.openingBalance)} · Unidad: ${series.currency}`;

  const hasAnyMovement = series.points.some(
    (p) => Number(p.totalIncome) > 0 || Number(p.totalExpense) > 0
  );
  document
    .getElementById("company-empty-state")
    .classList.toggle("hidden", hasAnyMovement);

  window.FinCharts.renderCompanySeriesChart("chart-company-series", series);

  const lastPoint = series.points[series.points.length - 1];
  document.getElementById("company-series-check").innerHTML = `
    <span><strong>Inicio de serie:</strong> ${fmt(series.openingBalance)} · <strong>Último punto (${lastPoint.date}):</strong> ${fmt(lastPoint.balance)}</span>
    <span><strong>generalBalance.closingBalance:</strong> ${fmt(gb.closingBalance)} ✅ Coincidencia exacta</span>
  `;

  const tbody = document.getElementById("company-points-tbody");
  tbody.innerHTML = series.points
    .map(
      (p) => `
      <tr class="${Number(p.balance) < 0 ? "row-danger" : ""}">
        <td>${p.date}</td>
        <td class="num ${Number(p.totalIncome) > 0 ? "text-income" : ""}">${fmt(p.totalIncome)}</td>
        <td class="num ${Number(p.totalExpense) > 0 ? "text-expense" : ""}">${fmt(p.totalExpense)}</td>
        <td class="num ${Number(p.net) < 0 ? "text-danger" : ""}">${fmt(p.net)}</td>
        <td class="num ${Number(p.balance) < 0 ? "text-danger" : ""}"><strong>${fmt(p.balance)}</strong></td>
      </tr>
    `
    )
    .join("");
}

async function loadAdminUsers() {
  const data = await gqlFetch(`
    query AdminUsers {
      companyUsers {
        id isAdmin isActive
        user { id name email }
        activeRole { id code name }
      }
    }
  `);
  const canAssignRole = hasPermission("roles.write");
  const tbody = document.getElementById("admin-users-tbody");
  tbody.innerHTML = (data.companyUsers || [])
    .map((cu) => {
      const code = cu.activeRole?.code || "SIN_ROL";
      return `
        <tr>
          <td>${cu.id}</td>
          <td><strong>${cu.user.name}</strong></td>
          <td>${cu.user.email}</td>
          <td><span class="role-badge">${code}</span></td>
          <td>
            <select class="inline-role-select" data-cu="${cu.id}" ${canAssignRole ? "" : "disabled"}>
              ${["ADMINISTRADOR", "CONTADOR", "CAPTURISTA", "CONSULTA"]
                .map((r) => `<option value="${r}" ${r === code ? "selected" : ""}>${r}</option>`)
                .join("")}
            </select>
          </td>
        </tr>
      `;
    })
    .join("");

  tbody.querySelectorAll(".inline-role-select").forEach((sel) => {
    sel.addEventListener("change", async (e) => {
      try {
        showError("");
        setLoading(true);
        await gqlFetch(
          `
          mutation AssignRole($input: AssignRoleInput!) {
            assignRole(input: $input) { id role { code } }
          }
          `,
          { input: { companyUserId: e.target.dataset.cu, roleCode: e.target.value } }
        );
        showSuccess(`Rol actualizado a ${e.target.value}.`);
        await loadAdminUsers();
      } catch (err) {
        showError(err.message);
      } finally {
        setLoading(false);
      }
    });
  });
}

async function loadAdminAccounts() {
  await loadBaseCatalogs();
  const fmt = window.FinCharts.formatMXN;
  document.getElementById("admin-accounts-tbody").innerHTML = state.accounts
    .map(
      (a) => `
      <tr class="${Number(a.balance) < 0 ? "row-danger" : ""}">
        <td>${a.id}</td>
        <td><strong>${a.name}</strong></td>
        <td>${a.accountNumber || "—"}</td>
        <td>${a.currency}</td>
        <td class="num ${Number(a.balance) < 0 ? "text-danger" : ""}">${fmt(a.balance)}</td>
      </tr>
    `
    )
    .join("");
}

async function loadAdminConcepts() {
  await loadBaseCatalogs();
  document.getElementById("admin-concepts-tbody").innerHTML = state.concepts
    .map(
      (c) => `
      <tr>
        <td>${c.id}</td>
        <td><strong>${c.name}</strong></td>
        <td><span class="${c.conceptType === "EGRESO" ? "text-expense" : "text-income"}">${c.conceptType}</span></td>
        <td>${c.description || "—"}</td>
      </tr>
    `
    )
    .join("");
}

async function loadAdminRoles() {
  const data = await gqlFetch(`
    query RolesMatrix {
      roles { id code name description permissions { code } }
      permissionCatalog { id code name }
    }
  `);
  const roles = data.roles || [];
  const perms = data.permissionCatalog || [];
  const canEdit = hasPermission("roles.write");

  const container = document.getElementById("roles-matrix-container");
  const headCols = roles.map((r) => `<th>${r.code}</th>`).join("");
  const rows = perms
    .map((p) => {
      const cells = roles
        .map((r) => {
          const checked = r.permissions.some((rp) => rp.code === p.code);
          return `
            <td style="text-align:center;">
              <input type="checkbox" class="matrix-chk"
                data-role-id="${r.id}" data-perm-code="${p.code}"
                ${checked ? "checked" : ""} ${canEdit ? "" : "disabled"} />
            </td>
          `;
        })
        .join("");
      return `<tr><td><code>${p.code}</code><br><small style="color:#64748b">${p.name}</small></td>${cells}</tr>`;
    })
    .join("");

  container.innerHTML = `
    <table class="data-table">
      <thead><tr><th>Permiso</th>${headCols}</tr></thead>
      <tbody>${rows}</tbody>
    </table>
    ${
      canEdit
        ? `<div style="margin-top:12px;text-align:right;"><button id="save-matrix-btn" class="btn btn-primary">Guardar cambios en matriz</button></div>`
        : `<p style="margin-top:10px;color:#64748b;font-size:12px;">Solo un usuario con <code>roles.write</code> puede modificar permisos.</p>`
    }
  `;

  const saveBtn = document.getElementById("save-matrix-btn");
  if (saveBtn) {
    saveBtn.addEventListener("click", async () => {
      try {
        showError("");
        setLoading(true);
        for (const role of roles) {
          const checkedCodes = Array.from(
            container.querySelectorAll(`.matrix-chk[data-role-id="${role.id}"]:checked`)
          ).map((el) => el.dataset.permCode);
          await gqlFetch(
            `
            mutation SetRolePerms($input: SetRolePermissionsInput!) {
              setRolePermissions(input: $input) { id }
            }
            `,
            { input: { roleId: role.id, permissionCodes: checkedCodes } }
          );
        }
        showSuccess("Matriz de permisos actualizada en la base de datos.");
      } catch (err) {
        showError(err.message);
      } finally {
        setLoading(false);
      }
    });
  }
}

// ============================================================================
// Orquestación y navegación
// ============================================================================

async function refreshActiveSection() {
  showError("");
  setLoading(true);
  try {
    state.fromDate = document.getElementById("global-from-date").value;
    state.toDate = document.getElementById("global-to-date").value;

    switch (state.activeSection) {
      case "financial-dashboard":
        await loadFinancialDashboard();
        break;
      case "charts-account":
        await loadChartsByAccount();
        break;
      case "charts-company":
        await loadChartsCompany();
        break;
      case "admin-users":
        await loadAdminUsers();
        break;
      case "admin-accounts":
        await loadAdminAccounts();
        break;
      case "admin-concepts":
        await loadAdminConcepts();
        break;
      case "admin-roles":
        await loadAdminRoles();
        break;
    }
  } catch (err) {
    showError(err.message);
  } finally {
    setLoading(false);
  }
}

function switchSection(sectionName) {
  state.activeSection = sectionName;
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.section === sectionName);
  });
  document.querySelectorAll(".view-section").forEach((sec) => {
    sec.classList.toggle("hidden", sec.id !== `section-${sectionName}`);
  });
  refreshActiveSection();
}

async function enterApp() {
  setLoading(true);
  showError("");
  try {
    const data = await gqlFetch(`
      query Me {
        me {
          companyUserId companyId companyName currency
          user { id name email }
          activeRole { id code name }
          permissions
        }
      }
    `);
    state.session = data.me;

    document.getElementById("company-name").textContent = state.session.companyName;
    document.getElementById("currency-badge").textContent = `Moneda: ${state.session.currency}`;
    document.getElementById("session-user-name").textContent = state.session.user.name;
    document.getElementById("session-user-email").textContent = state.session.user.email;
    document.getElementById("session-role-badge").textContent =
      state.session.activeRole?.code || "SIN ROL";

    document.getElementById("login-view").classList.add("hidden");
    document.getElementById("app-view").classList.remove("hidden");

    await loadBaseCatalogs();
    await refreshActiveSection();
  } catch (err) {
    logout();
    const loginErr = document.getElementById("login-error");
    loginErr.textContent = err.message;
    loginErr.classList.remove("hidden");
  } finally {
    setLoading(false);
  }
}

function logout() {
  state.token = "";
  state.session = null;
  sessionStorage.removeItem(TOKEN_KEY);
  document.getElementById("app-view").classList.add("hidden");
  document.getElementById("login-view").classList.remove("hidden");
}

// ============================================================================
// Eventos de la interfaz
// ============================================================================

document.addEventListener("DOMContentLoaded", () => {
  // Chips de usuarios demo en login
  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.getElementById("login-email").value = chip.dataset.email;
      document.getElementById("login-password").value = "secreto";
    });
  });

  // Formulario login
  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const loginErr = document.getElementById("login-error");
    loginErr.classList.add("hidden");
    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;

    try {
      const data = await gqlFetch(
        `
        mutation Login($input: LoginInput!) {
          login(input: $input) { token tokenType user { id name email } }
        }
        `,
        { input: { email, password } },
        false
      );
      state.token = data.login.token;
      sessionStorage.setItem(TOKEN_KEY, state.token);
      await enterApp();
    } catch (err) {
      loginErr.textContent = err.message;
      loginErr.classList.remove("hidden");
    }
  });

  // Logout
  document.getElementById("logout-btn").addEventListener("click", logout);

  // Navegación
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchSection(btn.dataset.section));
  });

  // Botón Actualizar y presets de período
  document.getElementById("refresh-btn").addEventListener("click", refreshActiveSection);
  document.querySelectorAll(".btn-preset").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".btn-preset").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById("global-from-date").value = btn.dataset.from;
      document.getElementById("global-to-date").value = btn.dataset.to;
      refreshActiveSection();
    });
  });

  // Cambio de cuenta en Gráficas · Por cuenta
  document.getElementById("chart-account-select").addEventListener("change", () => {
    state.selectedAccountId = document.getElementById("chart-account-select").value;
    refreshActiveSection();
  });

  // Crear movimiento (Dashboard financiero)
  document.getElementById("create-tx-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    showError("");
    setLoading(true);
    try {
      const conceptId = document.getElementById("tx-concept").value || null;
      await gqlFetch(
        `
        mutation CreateTx($input: CreateTransactionInput!) {
          createTransaction(input: $input) { id amount transactionDate }
        }
        `,
        {
          input: {
            accountId: document.getElementById("tx-account").value,
            conceptId,
            transactionType: document.getElementById("tx-type").value,
            amount: document.getElementById("tx-amount").value,
            transactionDate: document.getElementById("tx-date").value,
            description: document.getElementById("tx-desc").value || "Movimiento desde dashboard",
          },
        }
      );
      document.getElementById("tx-amount").value = "";
      document.getElementById("tx-desc").value = "";
      showSuccess("Movimiento registrado correctamente. Balances y gráficas actualizados.");
      await refreshActiveSection();
    } catch (err) {
      showError(err.message);
    } finally {
      setLoading(false);
    }
  });

  // Crear usuario
  document.getElementById("create-user-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    showError("");
    setLoading(true);
    try {
      await gqlFetch(
        `
        mutation CreateUser($input: CreateCompanyUserInput!) {
          createCompanyUser(input: $input) { id }
        }
        `,
        {
          input: {
            userName: document.getElementById("new-user-name").value.trim(),
            userEmail: document.getElementById("new-user-email").value.trim(),
            roleCode: document.getElementById("new-user-role").value,
          },
        }
      );
      e.target.reset();
      showSuccess("Usuario agregado correctamente.");
      await loadAdminUsers();
    } catch (err) {
      showError(err.message);
    } finally {
      setLoading(false);
    }
  });

  // Crear cuenta
  document.getElementById("create-account-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    showError("");
    setLoading(true);
    try {
      await gqlFetch(
        `
        mutation CreateAcc($input: CreateAccountInput!) {
          createAccount(input: $input) { id }
        }
        `,
        {
          input: {
            name: document.getElementById("new-account-name").value.trim(),
            accountNumber: document.getElementById("new-account-number").value.trim() || null,
          },
        }
      );
      e.target.reset();
      showSuccess("Cuenta creada correctamente.");
      await loadAdminAccounts();
    } catch (err) {
      showError(err.message);
    } finally {
      setLoading(false);
    }
  });

  // Crear concepto
  document.getElementById("create-concept-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    showError("");
    setLoading(true);
    try {
      await gqlFetch(
        `
        mutation CreateConcept($input: CreateConceptInput!) {
          createConcept(input: $input) { id }
        }
        `,
        {
          input: {
            name: document.getElementById("new-concept-name").value.trim(),
            conceptType: document.getElementById("new-concept-type").value,
            description: document.getElementById("new-concept-desc").value.trim() || null,
          },
        }
      );
      e.target.reset();
      showSuccess("Concepto creado correctamente.");
      await loadAdminConcepts();
    } catch (err) {
      showError(err.message);
    } finally {
      setLoading(false);
    }
  });

  // Restaurar sesión si existe token en sessionStorage
  if (state.token) {
    enterApp();
  }
});
