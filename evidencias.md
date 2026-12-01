# Evidencias de Comprobaciones Obligatorias (G01 a G10)

**Proyecto:** Sistema General de Ingresos · Unidad III · Actividad 4  
**Equipo:** Equipo 4  
**Pruebas automatizadas:** `pytest -v tests/test_visualizacion_financiera.py` (**10/10 pruebas aprobadas**, automatizando G01 a G10 completo y validación de período).

---

## Resumen de resultados (G01 a G10)

| Caso | Comprobación | Resultado esperado | Resultado obtenido | Automatizado | Captura |
| :-: | :--- | :--- | :--- | :---: | :--- |
| **G01** | Banco del 26 al 30 oct | La línea termina en `1,800.00` | `openingBalance: 1000.00`, `closingBalance: 1800.00`, último punto `1800.00` (excluye mov. inactivo `$9,999.99`) | Sí (`test_g01`) | `evidencias/01_g01_banco_control_26_30_oct.png` |
| **G02** | Caja del 26 al 30 oct | La línea termina en `-200.00` y se marca en rojo | `closingBalance: -200.00`, `isInRed: true`, marcador rojo y etiqueta `EN ROJO` en ambas gráficas | Sí (`test_g02`) | `evidencias/02_g02_caja_control_en_rojo.png` |
| **G03** | Ahorro sin movimientos | Fechas con cero o estado vacío claro; saldo final `0.00` | Banner de estado vacío + 5 días en `$0.00 MXN` y `closingBalance: 0.00` | Sí (`test_g03`) | `evidencias/03_g03_ahorro_sin_movimientos.png` |
| **G04** | Empresa completa (26–30 oct) | La línea global termina en `1,600.00` | `openingBalance: 1000.00`, `closingBalance: 1600.00`, puntos exactos `4500→3300→2300→1600→1600` | Sí (`test_g04_y_g06`) | `evidencias/04_g04_empresa_control_26_30_oct.png` |
| **G05** | Cambiar el período (1–30 nov) | Cambian consulta, etiquetas, indicadores y gráficas | 30 días, 48 movs activos, `openingBalance: 1600.00`, `closingBalance: 39839.25` | Sí (`test_g05`) | `evidencias/05_g05_empresa_visualizacion_30_dias.png` |
| **G06** | Comparar cuentas | La suma de cierres coincide con el cierre general | Control: `1800 - 200 + 0 + 0 = 1600.00`; Nov: `16896.50 - 4074.00 + 6000.75 + 21016.00 = 39839.25` | Sí (`test_g04_y_g06`) | `evidencias/06_g06_comparacion_cuentas_noviembre.png` |
| **G07** | Rol Consulta (`pedro@empresa.test`) | Puede ver las gráficas y no puede escribir movimientos | Consulta `companyFinancialSeries` exitosa; `createTransaction` rechazado con `Permiso denegado` (`transactions.write`) | Sí (`test_g07`) | `evidencias/07a_g07_pedro_consulta_ve_graficas.png` y `evidencias/07_g07_rol_consulta_pedro_solo_lectura.png` |
| **G08** | Sin token o token inválido | No se muestran datos financieros | Sin token: `"Falta el token"`; token alterado: `"El token no es válido"`; `data: null` | Sí (`test_g08`) | `evidencias/08_g08_sin_token_y_token_invalido.png` |
| **G09** | Cuenta de otra empresa (`accountId: "5"`) | Se rechaza sin revelar información | Error genérico `"Cuenta no encontrada en la empresa autenticada."`, sin exponer nombre ni importes | Sí (`test_g09`) | `evidencias/09_g09_cuenta_otra_empresa_rechazo.png` |
| **G10** | Nuevo movimiento válido (`+$400.00` Banco 30 oct) | Al actualizar, la barra y el saldo cambian | Barra del `2026-10-30` pasa de `$0.00` a `$400.00` y el cierre de Banco sube de `$1,800.00` a `$2,200.00 MXN` | Sí (`test_g10`) | `evidencias/10_g10_nuevo_movimiento_actualizado.png` |

---

## Detalle de evidencias visuales

### G01 · Banco del 26 al 30 de octubre de 2026
- **Operación:** `AccountVisualization` con `variables/g01_banco_control.json` (`accountId: "1"`).
- **Verificación:** Saldo inicial `$1,000.00`, ingresos `$3,000.00`, egresos `$2,200.00`, cierre exacto `$1,800.00 MXN`. El movimiento inactivo de `$9,999.99` del 27 de octubre queda excluido.
- ![G01 Banco Control](evidencias/01_g01_banco_control_26_30_oct.png)

### G02 · Caja del 26 al 30 de octubre de 2026 (números rojos)
- **Operación:** `AccountVisualization` con `variables/g02_caja_control.json` (`accountId: "2"`).
- **Verificación:** Cierre `-$200.00 MXN`, `isInRed: true`. El punto del 29 y 30 de octubre y la barra de comparación aparecen en rojo intenso `#dc2626` con línea de referencia en `0.00`.
- ![G02 Caja en Rojo](evidencias/02_g02_caja_control_en_rojo.png)

### G03 · Ahorro sin movimientos
- **Operación:** `AccountVisualization` con `variables/g03_ahorro_control.json` (`accountId: "3"`).
- **Verificación:** Se muestra el aviso claro de estado vacío junto con los 5 días del período en `$0.00 MXN` y cierre `$0.00 MXN`.
- ![G03 Ahorro Sin Movimientos](evidencias/03_g03_ahorro_sin_movimientos.png)

### G04 · Empresa completa del 26 al 30 de octubre de 2026
- **Operación:** `CompanyVisualization` con `variables/g04_g06_empresa_control.json`.
- **Verificación:** Saldo inicial global `$1,000.00 MXN` y saldo final global `$1,600.00 MXN`, acompañado de los 7 indicadores obligatorios y la tabla diaria verificable.
- ![G04 Empresa Control](evidencias/04_g04_empresa_control_26_30_oct.png)

### G05 · Cambio de período al conjunto de visualización (1 al 30 de noviembre de 2026)
- **Operación:** `CompanyVisualization` con `variables/g05_visualizacion_noviembre.json`.
- **Verificación:** El selector único actualiza la consulta, las etiquetas de 30 días, los 7 indicadores (`$39,839.25 MXN` de cierre) y las barras/línea en toda la aplicación.
- ![G05 Visualización 30 Días](evidencias/05_g05_empresa_visualizacion_30_dias.png)

### G06 · Comparación de balances por cuenta
- **Operación:** `generalBalance.accounts` en `ChartsByAccount`.
- **Verificación:** Las barras agrupadas comparan saldo inicial vs. saldo final de las 4 cuentas ordenadas por `accountId`, marcando `Caja (EN ROJO)` con `-$4,074.00 MXN`. La suma de cierres coincide exactamente con `$39,839.25 MXN` (y con `$1,600.00 MXN` en control).
- ![G06 Comparación Cuentas](evidencias/06_g06_comparacion_cuentas_noviembre.png)

### G07 · Rol Consulta (`pedro@empresa.test`)
- **Operación:** Login como Pedro (`variables/login_pedro_consulta.json`), lectura de gráficas e intento de `createTransaction`.
- **Verificación:** Pedro visualiza correctamente la gráfica global y por cuenta, pero en el Dashboard financiero se indica su rol de solo lectura y el servidor rechaza cualquier intento directo de escritura con `Permiso denegado para Pedro Ramírez (rol CONSULTA): no cuenta con el permiso 'transactions.write'.`.
- ![G07 Pedro ve gráficas](evidencias/07a_g07_pedro_consulta_ve_graficas.png)
- ![G07 Pedro solo lectura](evidencias/07_g07_rol_consulta_pedro_solo_lectura.png)

### G08 · Sin token o token inválido
- **Operación:** `CompanyVisualization` sin encabezado `Authorization` y con firma alterada.
- **Verificación:** El backend responde con errores de autenticación (`"Falta el token"` / `"El token no es válido"`) sin entregar ningún dato financiero.
- ![G08 Sin token e inválido](evidencias/08_g08_sin_token_y_token_invalido.png)

### G09 · Cuenta de otra empresa rechazada sin revelar información
- **Operación:** `AccountVisualization` con `variables/g09_cuenta_ajena.json` (`accountId: "5"`) usando el JWT de Ana (Empresa 1).
- **Verificación:** El servidor responde `"Cuenta no encontrada en la empresa autenticada."`, sin exponer el nombre `"Cuenta Confidencial Norte"` ni sus importes (`45,000.00` / `12,000.00`).
- ![G09 Cuenta otra empresa](evidencias/09_g09_cuenta_otra_empresa_rechazo.png)

### G10 · Nuevo movimiento válido actualiza la barra y el saldo
- **Operación:** `CreateTransaction` con `variables/g10_nuevo_movimiento.json` (`+$400.00 MXN` en Banco el `2026-10-30`) seguido de actualización en la gráfica de Banco.
- **Verificación:** Aparece la barra verde de `$400.00 MXN` el 30 de octubre y la línea de saldo acumulado sube de `$1,800.00 MXN` a `$2,200.00 MXN`, coincidiendo con `accountBalance.closingBalance`.
- ![G10 Nuevo movimiento actualizado](evidencias/10_g10_nuevo_movimiento_actualizado.png)

### Integración administrativa · Matriz de roles y permisos
- **Verificación:** El dashboard administrativo (Usuarios, Cuentas, Conceptos, Roles y permisos) continúa operando dentro de la misma aplicación sin alterar la matriz inicial.
- ![Matriz de roles y permisos](evidencias/11_admin_roles_y_permisos.png)
