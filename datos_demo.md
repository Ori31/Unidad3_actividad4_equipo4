# Datos de Demostración y Control (`datos_demo.md`)

**Proyecto:** Sistema General de Ingresos · Unidad III · Actividad 4  
**Equipo:** Equipo 4 (Tecnológico de Software)  
**Semilla fija de generación reproducible:** `SEED = 20261130`  
**Precisión monetaria:** Todos los importes se almacenan y calculan en `Decimal` (`NUMERIC(14, 2)`) en moneda `MXN` con dos decimales exactos. No se utiliza información financiera real.

---

## 1. Empresas ficticias utilizadas

| ID | Empresa | RFC ficticio | Moneda | Propósito |
| :-: | :--- | :---: | :---: | :--- |
| `1` | **Horizonte Financiero del Sureste S.A. de C.V.** | `HFS260101AB4` | `MXN` | Empresa principal para datos de control y visualización |
| `2` | **Comercializadora Maya del Norte S.A. de C.V.** | `CMN260202CD8` | `MXN` | Empresa secundaria para comprobar aislamiento multitenant (**G09**) |

### Usuarios de prueba (contraseña: `secreto`)

| Usuario | Correo | Empresa | Rol inicial |
| :--- | :--- | :---: | :--- |
| Ana Torres | `ana@empresa.test` | `1` | `ADMINISTRADOR` |
| Luis Mendoza | `luis@empresa.test` | `1` | `CONTADOR` |
| María López | `maria@empresa.test` | `1` | `CAPTURISTA` |
| Pedro Ramírez | `pedro@empresa.test` | `1` | `CONSULTA` (lee gráficas, no escribe) |
| Roberto Castillo | `roberto@otraempresa.test` | `2` | `ADMINISTRADOR` (otra empresa) |

---

## 2. Cuentas activas y conceptos (Empresa 1)

### Cuentas activas (4 cuentas)

| `accountId` | Nombre | Número de cuenta | Moneda | Comportamiento diseñado |
| :-: | :--- | :---: | :---: | :--- |
| `1` | **Banco** | `CTA-001-MXN` | `MXN` | Cuenta principal con mayor volumen de cobros y nómina |
| `2` | **Caja** | `CTA-002-MXN` | `MXN` | **Cuenta que termina en números rojos** en ambos períodos |
| `3` | **Ahorro** | `CTA-003-MXN` | `MXN` | Sin movimientos en control (G03) y sin movimientos del 1 al 15 nov (subperíodo vacío) |
| `4` | **Fondo Operativo** | `CTA-004-MXN` | `MXN` | Flujo de pólizas recurrentes e infraestructura en noviembre |

*(Además existe `accountId = 5`, **Cuenta Confidencial Norte**, perteneciente a la Empresa 2 con 2 movimientos privados de `$45,000.00` y `$12,000.00` MXN para probar **G09**).*

### Conceptos distintos (6 conceptos: 3 de ingreso y 3 de egreso)

| ID | Concepto | Tipo | Cuenta asociada | Descripción |
| :-: | :--- | :---: | :--- | :--- |
| `1` | **Cobro a clientes** | `INGRESO` | Banco | Facturación y cobros por servicios profesionales |
| `2` | **Servicios recurrentes** | `INGRESO` | Fondo Operativo | Igualas y pólizas mensuales de clientes |
| `3` | **Rendimientos bancarios** | `INGRESO` | Ahorro | Intereses e inversiones financieras |
| `4` | **Nómina operativa** | `EGRESO` | Banco | Sueldos, anticipos y honorarios del equipo |
| `5` | **Renta y servicios** | `EGRESO` | Caja | Renta de oficina, energía, internet y gastos fijos |
| `6` | **Proveedores e insumos** | `EGRESO` | Fondo Operativo | Licencias, nube, proveedores y consumibles |

---

## 3. Conjunto 1 · Datos de control (`2026-10-26` al `2026-10-30`)

Reproduce exactamente los importes de control de la sección 5.1 del documento guía, más **1 movimiento inactivo** (`2026-10-27`, Banco, `+$9,999.99`, `is_active = false`) para demostrar que los movimientos inactivos no alteran los balances ni las gráficas.

- **Movimientos previos al período (`< 2026-10-26`):** 1 activo (`2026-10-25`, Banco, Ingreso `$1,000.00 MXN`).
- **Movimientos activos en el período (`2026-10-26` a `2026-10-30`):** 5 activos (3 en Banco, 2 en Caja, 0 en Ahorro, 0 en Fondo Operativo).
- **Movimientos inactivos en el período:** 1 inactivo (`$9,999.99 MXN`, excluido).

### Resumen esperado por cuenta (Control: 26–30 oct 2026)

| Cuenta | Saldo inicial | Ingresos | Egresos | Profit | Saldo final | Estado |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: |
| **Banco** | `$1,000.00` | `$3,000.00` | `$2,200.00` | `$800.00` | **`$1,800.00`** | Normal (G01) |
| **Caja** | `$0.00` | `$500.00` | `$700.00` | `-$200.00` | **`-$200.00`** | **En rojo (G02)** |
| **Ahorro** | `$0.00` | `$0.00` | `$0.00` | `$0.00` | **`$0.00`** | Sin movimientos (G03) |
| **Fondo Operativo** | `$0.00` | `$0.00` | `$0.00` | `$0.00` | **`$0.00`** | Sin movimientos |
| **TOTAL GLOBAL** | **`$1,000.00`** | **`$3,500.00`** | **`$2,900.00`** | **`$600.00`** | **`$1,600.00`** | **Positivo · 1 cuenta en rojo (G04/G06)** |

### Serie diaria global esperada (26–30 oct 2026)

| Fecha | Ingresos (MXN) | Egresos (MXN) | Neto (MXN) | Saldo acumulado (MXN) |
| :--- | ---: | ---: | ---: | ---: |
| `2026-10-26` | `$3,500.00` | `$0.00` | `$3,500.00` | `$4,500.00` |
| `2026-10-27` | `$0.00` | `$1,200.00` | `-$1,200.00` | `$3,300.00` |
| `2026-10-28` | `$0.00` | `$1,000.00` | `-$1,000.00` | `$2,300.00` |
| `2026-10-29` | `$0.00` | `$700.00` | `-$700.00` | `$1,600.00` |
| `2026-10-30` | `$0.00` | `$0.00` | `$0.00` | **`$1,600.00`** |

---

## 4. Conjunto 2 · Datos de visualización (`2026-11-01` al `2026-11-30`)

- **Período principal:** 30 días consecutivos (`2026-11-01` al `2026-11-30`).
- **Movimientos anteriores al período (`< 2026-11-01`):** 6 movimientos activos (del 25 al 29 de octubre), que establecen un saldo inicial global exacto de **`$1,600.00 MXN`**.
- **Movimientos activos dentro del período:** **48 movimientos** (mínimo requerido: 40), con importes variados desde `$290.50` hasta `$11,200.00` MXN (generados de forma determinista con semilla `20261130`).
- **Días distintos con movimiento:** **24 días** (mínimo requerido: 20).
- **Días sin movimientos:** **6 días** (`2026-11-01`, `2026-11-08`, `2026-11-15`, `2026-11-22`, `2026-11-26`, `2026-11-29`; mínimo requerido: 3).
- **Días con ingresos y egresos simultáneos:** 14 días (ej. 2, 3, 5, 9, 10, 11, 12, 14, 17, 18, 20, 23, 25, 28 y 30 de noviembre).
- **Cuenta sin movimientos durante un subperíodo:** **Ahorro** permanece sin movimientos del `2026-11-01` al `2026-11-15` y registra actividad del `2026-11-16` al `2026-11-30`.
- **Movimientos inactivos:** **1 movimiento inactivo en noviembre** (`2026-11-12`, Banco, Egreso `$15,000.00 MXN`, `is_active = false`), sumando **2 movimientos inactivos** en toda la Empresa 1 para comprobar exclusión.

### Resumen esperado por cuenta (Visualización: 1–30 nov 2026)

| Cuenta | Movs. activos | Saldo inicial | Ingresos | Egresos | Profit | Saldo final | Estado |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **Banco** | 18 | `$1,800.00` | `$53,607.75` | `$38,511.25` | `$15,096.50` | **`$16,896.50`** | Normal |
| **Caja** | 13 | `-$200.00` | `$2,050.50` | `$5,924.50` | `-$3,874.00` | **`-$4,074.00`** | **En rojo** |
| **Ahorro** | 5 | `$0.00` | `$6,450.75` | `$450.00` | `$6,000.75` | **`$6,000.75`** | Normal |
| **Fondo Operativo** | 12 | `$0.00` | `$29,341.25` | `$8,325.25` | `$21,016.00` | **`$21,016.00`** | Normal |
| **TOTAL GLOBAL** | **48** | **`$1,600.00`** | **`$91,450.25`** | **`$53,211.00`** | **`$38,239.25`** | **`$39,839.25`** | **Positivo · 1 cuenta en rojo** |

- **Cuenta que termina en rojo:** `Caja` con **`-$4,074.00 MXN`** (`isInRed: true`).
- **Resultado general esperado:** **`$39,839.25 MXN`** (`isInRed: false`, `accountsInRed: 1`).
- **Verificación de suma de cierres:** `$16,896.50 + (-$4,074.00) + $6,000.75 + $21,016.00 = $39,839.25 MXN`.

---

## 5. Comandos para cargar y restaurar el conjunto

### Opción A · Script Python reproducible (crea esquema, catálogos, usuarios y ambos conjuntos)

```bash
# Desde la carpeta raíz del proyecto (con .env o DATABASE_URL configurado)
python3 -m ingresos.seed_demo
```

Para restaurar desde cero (limpiando cambios realizados durante pruebas como G10) y regenerar el script SQL:

```bash
python3 -m ingresos.seed_demo --export-sql scripts/seed_demo.sql
```

Para imprimir el resumen completo de verificación en JSON:

```bash
python3 -m ingresos.seed_demo --json
```

### Opción B · Script SQL reproducible en MySQL 8.0

Una vez creadas las tablas base y cuentas (por ejemplo mediante `python3 -m ingresos.seed_demo` o `docker compose up -d`):

```bash
mysql -h 127.0.0.1 -u ingresos_user -pingresos_password sistema_ingresos < scripts/seed_demo.sql
```
