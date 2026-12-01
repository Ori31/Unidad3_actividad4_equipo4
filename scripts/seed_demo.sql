-- Script SQL reproducible de datos demo (Equipo 4 · Unidad III Actividad 4)
-- Semilla fija Python: 20261130
-- Requisito previo: ejecutar primero la inicialización del esquema (python3 -m ingresos.seed_demo)
-- o asegurarse de que las tablas y cuentas base (IDs 1..4) existan en sistema_ingresos.

USE sistema_ingresos;
START TRANSACTION;

-- Limpia únicamente los movimientos de la empresa principal (company_id = 1)
DELETE FROM transactions WHERE company_id = 1;

INSERT INTO transactions (company_id, account_id, concept_id, created_by_company_user_id, amount, transaction_type, transaction_date, description, is_active, created_at) VALUES
  (1, 1, 1, 3, 1000.00, 'INGRESO', '2026-10-25', 'Ingreso anterior al período de control', 1, UTC_TIMESTAMP()),
  (1, 1, 1, 3, 3000.00, 'INGRESO', '2026-10-26', 'Cobro factura de control F-101', 1, UTC_TIMESTAMP()),
  (1, 1, 6, 3, 1200.00, 'EGRESO', '2026-10-27', 'Pago proveedor de control P-201', 1, UTC_TIMESTAMP()),
  (1, 1, 5, 3, 1000.00, 'EGRESO', '2026-10-28', 'Pago servicios de control S-301', 1, UTC_TIMESTAMP()),
  (1, 2, 2, 3, 500.00, 'INGRESO', '2026-10-26', 'Cobro mostrador de control M-401', 1, UTC_TIMESTAMP()),
  (1, 2, 5, 3, 700.00, 'EGRESO', '2026-10-29', 'Egreso caja chica de control C-501', 1, UTC_TIMESTAMP()),
  (1, 1, 1, 3, 9999.99, 'INGRESO', '2026-10-27', '[INACTIVO] Registro duplicado anulado (control)', 0, UTC_TIMESTAMP()),
  (1, 1, 1, 3, 8450.00, 'INGRESO', '2026-11-02', 'Liquidación factura corporativa NOV-001', 1, UTC_TIMESTAMP()),
  (1, 2, 5, 3, 620.50, 'EGRESO', '2026-11-02', 'Pago mensajería y consumibles de oficina', 1, UTC_TIMESTAMP()),
  (1, 1, 2, 3, 4200.00, 'INGRESO', '2026-11-03', 'Suscripción mensual cartera PyME', 1, UTC_TIMESTAMP()),
  (1, 1, 6, 3, 2150.75, 'EGRESO', '2026-11-03', 'Compra licencias y soporte anual', 1, UTC_TIMESTAMP()),
  (1, 4, 2, 3, 3600.00, 'INGRESO', '2026-11-04', 'Abono mensual póliza de mantenimiento', 1, UTC_TIMESTAMP()),
  (1, 2, 1, 3, 480.00, 'INGRESO', '2026-11-04', 'Cobro en efectivo servicio express', 1, UTC_TIMESTAMP()),
  (1, 1, 4, 3, 5400.00, 'EGRESO', '2026-11-05', 'Anticipo nómina primera semana', 1, UTC_TIMESTAMP()),
  (1, 4, 1, 3, 2950.50, 'INGRESO', '2026-11-05', 'Pago parcial proyecto automatización', 1, UTC_TIMESTAMP()),
  (1, 2, 6, 3, 890.00, 'EGRESO', '2026-11-06', 'Compra suministros de papelería e impresión', 1, UTC_TIMESTAMP()),
  (1, 4, 5, 3, 1450.00, 'EGRESO', '2026-11-06', 'Servicio de internet empresarial y telefonía', 1, UTC_TIMESTAMP()),
  (1, 1, 1, 3, 3120.25, 'INGRESO', '2026-11-07', 'Cobro consultoría arquitectura', 1, UTC_TIMESTAMP()),
  (1, 2, 2, 3, 350.00, 'INGRESO', '2026-11-07', 'Cuota soporte local en ventanilla', 1, UTC_TIMESTAMP()),
  (1, 1, 1, 3, 6800.00, 'INGRESO', '2026-11-09', 'Cobro factura empresarial NOV-014', 1, UTC_TIMESTAMP()),
  (1, 4, 6, 3, 1780.25, 'EGRESO', '2026-11-09', 'Adquisición refacciones y cableado', 1, UTC_TIMESTAMP()),
  (1, 1, 5, 3, 3200.00, 'EGRESO', '2026-11-10', 'Renta mensual de oficinas centrales', 1, UTC_TIMESTAMP()),
  (1, 2, 1, 3, 520.00, 'INGRESO', '2026-11-10', 'Cobro capacitación presencial', 1, UTC_TIMESTAMP()),
  (1, 4, 2, 3, 4100.00, 'INGRESO', '2026-11-11', 'Cobro contratos de soporte nivel 2', 1, UTC_TIMESTAMP()),
  (1, 2, 5, 3, 940.75, 'EGRESO', '2026-11-11', 'Pago agua, limpieza y mantenimiento menor', 1, UTC_TIMESTAMP()),
  (1, 1, 3, 3, 645.50, 'INGRESO', '2026-11-12', 'Intereses cuenta productiva primera quincena', 1, UTC_TIMESTAMP()),
  (1, 4, 6, 3, 1125.00, 'EGRESO', '2026-11-12', 'Pago servidor cloud y respaldos', 1, UTC_TIMESTAMP()),
  (1, 1, 4, 3, 7850.00, 'EGRESO', '2026-11-13', 'Dispersión nómina primera quincena', 1, UTC_TIMESTAMP()),
  (1, 2, 6, 3, 760.00, 'EGRESO', '2026-11-13', 'Gastos menores de traslado y viáticos', 1, UTC_TIMESTAMP()),
  (1, 4, 1, 3, 5250.00, 'INGRESO', '2026-11-14', 'Liquidación entregable sprint 2', 1, UTC_TIMESTAMP()),
  (1, 1, 6, 3, 1890.50, 'EGRESO', '2026-11-14', 'Compra equipo periférico de respaldo', 1, UTC_TIMESTAMP()),
  (1, 3, 3, 3, 2500.00, 'INGRESO', '2026-11-16', 'Aportación programada reserva financiera', 1, UTC_TIMESTAMP()),
  (1, 1, 1, 3, 9100.00, 'INGRESO', '2026-11-16', 'Cobro factura mayorista NOV-025', 1, UTC_TIMESTAMP()),
  (1, 2, 5, 3, 680.25, 'EGRESO', '2026-11-17', 'Pago paquetería urgente y combustible', 1, UTC_TIMESTAMP()),
  (1, 4, 2, 3, 3400.00, 'INGRESO', '2026-11-17', 'Renovación póliza clientes región sur', 1, UTC_TIMESTAMP()),
  (1, 1, 2, 3, 4750.00, 'INGRESO', '2026-11-18', 'Cobro igualas mensuales de noviembre', 1, UTC_TIMESTAMP()),
  (1, 1, 6, 3, 2640.00, 'EGRESO', '2026-11-18', 'Pago proveedor de infraestructura', 1, UTC_TIMESTAMP()),
  (1, 3, 3, 3, 1180.50, 'INGRESO', '2026-11-19', 'Rendimiento quincenal inversión a plazo', 1, UTC_TIMESTAMP()),
  (1, 2, 1, 3, 410.00, 'INGRESO', '2026-11-19', 'Venta asesoría rápida en mostrador', 1, UTC_TIMESTAMP()),
  (1, 1, 4, 3, 4300.00, 'EGRESO', '2026-11-20', 'Pago honorarios consultores externos', 1, UTC_TIMESTAMP()),
  (1, 4, 1, 3, 6150.75, 'INGRESO', '2026-11-20', 'Cobro integración módulo analítico', 1, UTC_TIMESTAMP()),
  (1, 3, 5, 3, 450.00, 'EGRESO', '2026-11-21', 'Comisión anual administración fondo', 1, UTC_TIMESTAMP()),
  (1, 2, 6, 3, 835.50, 'EGRESO', '2026-11-21', 'Reposición insumos cafetería y sala', 1, UTC_TIMESTAMP()),
  (1, 1, 1, 3, 11200.00, 'INGRESO', '2026-11-23', 'Cobro contrato anual cliente corporativo', 1, UTC_TIMESTAMP()),
  (1, 4, 6, 3, 2350.00, 'EGRESO', '2026-11-23', 'Pago licenciamiento bases de datos', 1, UTC_TIMESTAMP()),
  (1, 3, 3, 3, 1850.00, 'INGRESO', '2026-11-24', 'Depósito excedente operativo', 1, UTC_TIMESTAMP()),
  (1, 2, 2, 3, 290.50, 'INGRESO', '2026-11-24', 'Cobro mantenimiento menor en efectivo', 1, UTC_TIMESTAMP()),
  (1, 1, 5, 3, 2980.00, 'EGRESO', '2026-11-25', 'Pago energía, seguros y vigilancia', 1, UTC_TIMESTAMP()),
  (1, 4, 2, 3, 3890.00, 'INGRESO', '2026-11-25', 'Cobro mensualidad plataformas gestionadas', 1, UTC_TIMESTAMP()),
  (1, 1, 4, 3, 8100.00, 'EGRESO', '2026-11-27', 'Dispersión nómina segunda quincena', 1, UTC_TIMESTAMP()),
  (1, 2, 5, 3, 745.00, 'EGRESO', '2026-11-27', 'Pago mantenimiento equipo de oficina', 1, UTC_TIMESTAMP()),
  (1, 3, 3, 3, 920.25, 'INGRESO', '2026-11-28', 'Rendimientos cierre de mes', 1, UTC_TIMESTAMP()),
  (1, 4, 6, 3, 1620.00, 'EGRESO', '2026-11-28', 'Cierre compras de insumos noviembre', 1, UTC_TIMESTAMP()),
  (1, 1, 1, 3, 5342.00, 'INGRESO', '2026-11-30', 'Liquidación cierre mensual clientes', 1, UTC_TIMESTAMP()),
  (1, 2, 6, 3, 452.50, 'EGRESO', '2026-11-30', 'Cierre gastos menores caja chica', 1, UTC_TIMESTAMP()),
  (1, 1, 6, 3, 15000.00, 'EGRESO', '2026-11-12', '[INACTIVO] Egreso capturado por error y anulado', 0, UTC_TIMESTAMP());

-- Recalcula el campo balance de cuentas activas con base en movimientos activos
UPDATE accounts a
SET a.balance = COALESCE((
  SELECT SUM(CASE WHEN t.transaction_type = 'EGRESO' THEN -t.amount ELSE t.amount END)
  FROM transactions t
  WHERE t.account_id = a.id AND t.is_active = 1
), 0.00)
WHERE a.company_id = 1;

COMMIT;
