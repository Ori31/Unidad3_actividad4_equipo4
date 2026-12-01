# Guion de Exposición · Miércoles 2 de diciembre de 2026 (8 min + 2 min preguntas)

**Equipo 4 · Sistema General de Ingresos · Unidad III · Actividad 4**

---

## Distribución del tiempo (8 minutos exactos)

### Bloque 1 · Arquitectura y estado general del proyecto (Minuto 0:00 – 1:00)
**Responsable:** **Angel Abraham Lugo Saenz** (`SW2409052`)
- Mostrar la arquitectura integrada en una sola aplicación:
  `Dashboard (Chart.js 4) → GraphQL / Strawberry (/graphql) → Reglas, permisos JWT/RBAC y balances en Decimal (services.py) → SQLAlchemy → MySQL 8.0`.
- Enfatizar qué **no** se duplicó: existe una sola fuente de verdad en MySQL, no hay tabla de balances diarios ni API REST paralelo; el selector de período en la barra superior controla simultáneamente indicadores, tablas y gráficas.
- Explicar el diseño reproducible de los datos (`seed_demo.py`, semilla `20261130`): conjunto de control (`26–30 oct 2026`) y conjunto de visualización (`1–30 nov 2026`, 48 movimientos activos en 24 días, 6 días vacíos, 2 inactivos excluidos).

---

### Bloque 2 · Demostración en vivo: Login, filtros y Gráficas por cuenta (Minuto 1:00 – 3:30)
**Responsables:** **Juan Jose Zapata Buenfil** (`SW2509044`) y **Josue Enmanuel Poot Mateo** (`SW2509033`)
1. **Juan Jose (1:00 – 2:15) · Sesión, período de control y cuenta positiva/negativa:**
   - Iniciar sesión en `/` con `ana@empresa.test`. Señalar empresa autenticada desde JWT y moneda `MXN`.
   - Elegir preset **Control (26–30 oct)** e ir a **Gráficas → Por cuenta**:
     - Seleccionar **Banco (G01):** mostrar barras de ingresos/egresos diarios y línea de saldo acumulado terminando en **`$1,800.00 MXN`**, coincidiendo con `accountBalance.closingBalance`. Explicar que el 29 y 30 oct tienen `$0.00` y la línea conserva el saldo.
     - Seleccionar **Caja (G02):** mostrar que la línea cruza por debajo de cero (`-$200.00 MXN`) y se marca en rojo con línea punteada en cero.
     - Seleccionar **Ahorro (G03):** mostrar estado vacío claro y saldo `$0.00 MXN`.
2. **Josue (2:15 – 3:30) · Comparación por cuenta y período de 30 días:**
   - Mostrar la gráfica **Comparación de balances por cuenta (G06)**: barras agrupadas (no pastel, porque existen saldos negativos), señalando `Caja (EN ROJO)` y el pie de verificación donde la suma de cierres coincide con `generalBalance.closingBalance`.
   - Cambiar el período al preset **Visualización (1–30 nov) (G05)**: observar cómo cambian las etiquetas a 30 días, los indicadores y las barras, destacando que **Ahorro** no tuvo movimientos del 1 al 15 de noviembre y que **Caja** cierra en `-$4,074.00 MXN`.

---

### Bloque 3 · Demostración en vivo: Gráfica global y actualización dinámica (Minuto 3:30 – 6:00)
**Responsable:** **Sergio Orion Huerta Martinez** (`SW2509012`)
1. Ir a **Gráficas → Empresa (3.2)**:
   - Mostrar los **7 indicadores** (`openingBalance`, `totalIncome`, `totalExpense`, `profit`, `closingBalance`, `isInRed`, `accountsInRed`) sincronizados con la gráfica global.
   - En período **Control (26–30 oct) (G04):** confirmar inicio en `$1,000.00` y cierre exacto en **`$1,600.00 MXN`**.
   - En período **Visualización (1–30 nov):** mostrar cómo la tendencia global crece de `$1,600.00` a **`$39,839.25 MXN`** pese a las caídas por dispersión de nómina (13 y 27 nov) y a que Caja está en números rojos; señalar los 6 días sin movimiento donde la línea se mantiene horizontal.
2. **Demostración en vivo de G10 (nuevo movimiento válido):**
   - Ir al **Dashboard financiero**, registrar en **Banco** un ingreso de `$400.00 MXN` el `2026-10-30`, volver a **Gráficas → Por cuenta (Banco, 26–30 oct)** y mostrar que aparece la barra verde del 30 oct y el cierre sube de `$1,800.00` a **`$2,200.00 MXN`**.

---

### Bloque 4 · Seguridad, roles, pruebas automatizadas y cierre (Minuto 6:00 – 8:00)
**Responsable:** **Diego Ramirez Magaña** (`SW2509051`)
1. **Rol Consulta (G07):** cerrar sesión, entrar como `pedro@empresa.test` (`CONSULTA`), demostrar que **sí** ve las gráficas pero en Dashboard financiero el registro de movimientos está restringido y el backend rechaza `createTransaction`.
2. **Aislamiento y JWT (G08 y G09):** explicar cómo `leer_actor` valida HS256 y `obtener_cuenta_empresa` filtra estrictamente por `actor.company_id`, rechazando `accountId: "5"` (Empresa 2) sin revelar nombre ni importes.
3. **Pruebas automatizadas y hallazgos:** mostrar `pytest -v tests` (**10/10 aprobadas**, incluyendo G01, G04, G06 y G09 automatizados), mencionar problemas corregidos (precisión `Decimal` en SQLAlchemy y exclusión de inactivos) y posibles mejoras futuras (exportación CSV/PDF desde el dashboard y caché por rango largo).

---

## Preparación para los 2 minutos de preguntas (todos los integrantes)

1. **¿De dónde sale un punto de la gráfica?**  
   De `accountFinancialSeries` o `companyFinancialSeries` en GraphQL. El backend ejecuta un `GROUP BY transaction_date, transaction_type` en SQLAlchemy solo sobre movimientos activos (`is_active = True`) de la empresa del JWT, y calcula `net = totalIncome - totalExpense` y `balance = saldo_anterior + net` con `Decimal`.
2. **¿Por qué el último saldo coincide con el balance?**  
   Porque ambos (`calcular_serie_*` y `calcular_balance_*` en `ingresos/services.py`) comparten exactamente el mismo cálculo de `openingBalance` (`transaction_date < from_date`) y la misma función `_build_points` sobre `[from_date, to_date]` en `Decimal`.
3. **¿Qué ocurre con un día sin movimientos?**  
   `_build_points` recorre todos los días calendario desde `fromDate` hasta `toDate` sin omitir ninguno; asigna `totalIncome = 0.00`, `totalExpense = 0.00`, `net = 0.00` y conserva intacto el `balance` acumulado del día anterior.
4. **¿Cómo se impide leer otra empresa?**  
   El JWT firmado con `HS256` contiene `companyUserId` y `companyId`. Ninguna consulta financiera acepta `companyId` del cliente; además, `obtener_cuenta_empresa(session, actor.company_id, account_id)` exige que la cuenta pertenezca a `actor.company_id`, devolviendo un mensaje genérico sin revelar datos si pertenece a otra empresa.
5. **¿Qué parte desarrolló cada integrante?**  
   Ver tabla de aportaciones verificables en la sección 8.6 de `reporte_actividad_15_equipo4.pdf`.
