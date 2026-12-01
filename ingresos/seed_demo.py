"""Script reproducible (semilla fija) para cargar y restaurar los datos de control y visualización."""

from __future__ import annotations

import argparse
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import random
from typing import Dict, List, Tuple

from sqlalchemy import text

from . import database as db_module
from .database import get_session
from .models import (
    Account,
    Company,
    CompanyUser,
    CompanyUserRole,
    Concept,
    Role,
    Transaction,
    User,
    hash_password,
    init_db,
)
from .services import (
    ZERO,
    calcular_balance_general,
    calcular_serie_cuenta,
    calcular_serie_empresa,
    q2,
)

SEED = 20261130
DEFAULT_PASSWORD = "secreto"

COMPANY_1_NAME = "Horizonte Financiero del Sureste S.A. de C.V."
COMPANY_1_RFC = "HFS260101AB4"
COMPANY_2_NAME = "Comercializadora Maya del Norte S.A. de C.V."
COMPANY_2_RFC = "CMN260202CD8"

# Movimientos exactos de control (Sección 5.1 del PDF: 26 al 30 de octubre de 2026 + saldo inicial 25 oct)
# Tupla: (fecha, cuenta, tipo, concepto, importe, descripcion, is_active)
CONTROL_TRANSACTIONS: List[Tuple[date, str, str, str, str, str, bool]] = [
    (date(2026, 10, 25), "Banco", "INGRESO", "Cobro a clientes", "1000.00", "Ingreso anterior al período de control", True),
    (date(2026, 10, 26), "Banco", "INGRESO", "Cobro a clientes", "3000.00", "Cobro factura de control F-101", True),
    (date(2026, 10, 27), "Banco", "EGRESO", "Proveedores e insumos", "1200.00", "Pago proveedor de control P-201", True),
    (date(2026, 10, 28), "Banco", "EGRESO", "Renta y servicios", "1000.00", "Pago servicios de control S-301", True),
    (date(2026, 10, 26), "Caja", "INGRESO", "Servicios recurrentes", "500.00", "Cobro mostrador de control M-401", True),
    (date(2026, 10, 29), "Caja", "EGRESO", "Renta y servicios", "700.00", "Egreso caja chica de control C-501", True),
    # Movimiento inactivo en octubre para comprobar exclusión en el período de control
    (date(2026, 10, 27), "Banco", "INGRESO", "Cobro a clientes", "9999.99", "[INACTIVO] Registro duplicado anulado (control)", False),
]


def build_visualization_transactions() -> List[Tuple[date, str, str, str, str, str, bool]]:
    """
    Genera de forma 100% determinista (semilla fija SEED=20261130) el conjunto de
    visualización del 1 al 30 de noviembre de 2026 cumpliendo todos los requisitos:
    - 48 movimientos activos en el período (>= 40)
    - 24 días distintos con movimiento (>= 20) y 6 días sin movimiento (>= 3)
    - Varios días con ingresos y egresos simultáneos
    - Ahorro sin movimientos durante el subperíodo del 1 al 15 de noviembre
    - Caja termina con saldo negativo (en rojo)
    - Saldo general final positivo
    - Importes variados con 2 decimales usando Decimal
    - Uso de las 4 cuentas y los 6 conceptos (3 ingreso, 3 egreso)
    - 1 movimiento inactivo dentro de noviembre para comprobar exclusión
    """
    rng = random.Random(SEED)

    def amt(low: int, high: int) -> str:
        # Genera centavos deterministas .00, .25, .50 o .75 para realismo contable
        pesos = rng.randint(low, high)
        cents = rng.choice(["00", "25", "50", "75"])
        return f"{pesos}.{cents}"

    # 6 días sin movimiento: 1, 8, 15, 22, 26, 29 de noviembre (domingos + jueves 26)
    # 24 días con movimiento: 2,3,4,5,6,7,9,10,11,12,13,14,16,17,18,19,20,21,23,24,25,27,28,30
    txs: List[Tuple[date, str, str, str, str, str, bool]] = [
        # Semana 1 (nov 2 - nov 7): Ahorro sin movimientos
        (date(2026, 11, 2), "Banco", "INGRESO", "Cobro a clientes", "8450.00", "Liquidación factura corporativa NOV-001", True),
        (date(2026, 11, 2), "Caja", "EGRESO", "Renta y servicios", "620.50", "Pago mensajería y consumibles de oficina", True),
        (date(2026, 11, 3), "Banco", "INGRESO", "Servicios recurrentes", "4200.00", "Suscripción mensual cartera PyME", True),
        (date(2026, 11, 3), "Banco", "EGRESO", "Proveedores e insumos", "2150.75", "Compra licencias y soporte anual", True),
        (date(2026, 11, 4), "Fondo Operativo", "INGRESO", "Servicios recurrentes", "3600.00", "Abono mensual póliza de mantenimiento", True),
        (date(2026, 11, 4), "Caja", "INGRESO", "Cobro a clientes", "480.00", "Cobro en efectivo servicio express", True),
        (date(2026, 11, 5), "Banco", "EGRESO", "Nómina operativa", "5400.00", "Anticipo nómina primera semana", True),
        (date(2026, 11, 5), "Fondo Operativo", "INGRESO", "Cobro a clientes", "2950.50", "Pago parcial proyecto automatización", True),
        (date(2026, 11, 6), "Caja", "EGRESO", "Proveedores e insumos", "890.00", "Compra suministros de papelería e impresión", True),
        (date(2026, 11, 6), "Fondo Operativo", "EGRESO", "Renta y servicios", "1450.00", "Servicio de internet empresarial y telefonía", True),
        (date(2026, 11, 7), "Banco", "INGRESO", "Cobro a clientes", "3120.25", "Cobro consultoría arquitectura", True),
        (date(2026, 11, 7), "Caja", "INGRESO", "Servicios recurrentes", "350.00", "Cuota soporte local en ventanilla", True),

        # Semana 2 (nov 9 - nov 14): Ahorro sigue sin movimientos (subperíodo vacío 1-15 nov)
        (date(2026, 11, 9), "Banco", "INGRESO", "Cobro a clientes", "6800.00", "Cobro factura empresarial NOV-014", True),
        (date(2026, 11, 9), "Fondo Operativo", "EGRESO", "Proveedores e insumos", "1780.25", "Adquisición refacciones y cableado", True),
        (date(2026, 11, 10), "Banco", "EGRESO", "Renta y servicios", "3200.00", "Renta mensual de oficinas centrales", True),
        (date(2026, 11, 10), "Caja", "INGRESO", "Cobro a clientes", "520.00", "Cobro capacitación presencial", True),
        (date(2026, 11, 11), "Fondo Operativo", "INGRESO", "Servicios recurrentes", "4100.00", "Cobro contratos de soporte nivel 2", True),
        (date(2026, 11, 11), "Caja", "EGRESO", "Renta y servicios", "940.75", "Pago agua, limpieza y mantenimiento menor", True),
        (date(2026, 11, 12), "Banco", "INGRESO", "Rendimientos bancarios", "645.50", "Intereses cuenta productiva primera quincena", True),
        (date(2026, 11, 12), "Fondo Operativo", "EGRESO", "Proveedores e insumos", "1125.00", "Pago servidor cloud y respaldos", True),
        (date(2026, 11, 13), "Banco", "EGRESO", "Nómina operativa", "7850.00", "Dispersión nómina primera quincena", True),
        (date(2026, 11, 13), "Caja", "EGRESO", "Proveedores e insumos", "760.00", "Gastos menores de traslado y viáticos", True),
        (date(2026, 11, 14), "Fondo Operativo", "INGRESO", "Cobro a clientes", "5250.00", "Liquidación entregable sprint 2", True),
        (date(2026, 11, 14), "Banco", "EGRESO", "Proveedores e insumos", "1890.50", "Compra equipo periférico de respaldo", True),

        # Semana 3 (nov 16 - nov 21): Ahorro comienza a recibir movimientos
        (date(2026, 11, 16), "Ahorro", "INGRESO", "Rendimientos bancarios", "2500.00", "Aportación programada reserva financiera", True),
        (date(2026, 11, 16), "Banco", "INGRESO", "Cobro a clientes", "9100.00", "Cobro factura mayorista NOV-025", True),
        (date(2026, 11, 17), "Caja", "EGRESO", "Renta y servicios", "680.25", "Pago paquetería urgente y combustible", True),
        (date(2026, 11, 17), "Fondo Operativo", "INGRESO", "Servicios recurrentes", "3400.00", "Renovación póliza clientes región sur", True),
        (date(2026, 11, 18), "Banco", "INGRESO", "Servicios recurrentes", "4750.00", "Cobro igualas mensuales de noviembre", True),
        (date(2026, 11, 18), "Banco", "EGRESO", "Proveedores e insumos", "2640.00", "Pago proveedor de infraestructura", True),
        (date(2026, 11, 19), "Ahorro", "INGRESO", "Rendimientos bancarios", "1180.50", "Rendimiento quincenal inversión a plazo", True),
        (date(2026, 11, 19), "Caja", "INGRESO", "Cobro a clientes", "410.00", "Venta asesoría rápida en mostrador", True),
        (date(2026, 11, 20), "Banco", "EGRESO", "Nómina operativa", "4300.00", "Pago honorarios consultores externos", True),
        (date(2026, 11, 20), "Fondo Operativo", "INGRESO", "Cobro a clientes", "6150.75", "Cobro integración módulo analítico", True),
        (date(2026, 11, 21), "Ahorro", "EGRESO", "Renta y servicios", "450.00", "Comisión anual administración fondo", True),
        (date(2026, 11, 21), "Caja", "EGRESO", "Proveedores e insumos", "835.50", "Reposición insumos cafetería y sala", True),

        # Semana 4 (nov 23 - nov 30): Variación fuerte de cierre + días vacíos 26 y 29
        (date(2026, 11, 23), "Banco", "INGRESO", "Cobro a clientes", "11200.00", "Cobro contrato anual cliente corporativo", True),
        (date(2026, 11, 23), "Fondo Operativo", "EGRESO", "Proveedores e insumos", "2350.00", "Pago licenciamiento bases de datos", True),
        (date(2026, 11, 24), "Ahorro", "INGRESO", "Rendimientos bancarios", "1850.00", "Depósito excedente operativo", True),
        (date(2026, 11, 24), "Caja", "INGRESO", "Servicios recurrentes", "290.50", "Cobro mantenimiento menor en efectivo", True),
        (date(2026, 11, 25), "Banco", "EGRESO", "Renta y servicios", "2980.00", "Pago energía, seguros y vigilancia", True),
        (date(2026, 11, 25), "Fondo Operativo", "INGRESO", "Servicios recurrentes", "3890.00", "Cobro mensualidad plataformas gestionadas", True),
        (date(2026, 11, 27), "Banco", "EGRESO", "Nómina operativa", "8100.00", "Dispersión nómina segunda quincena", True),
        (date(2026, 11, 27), "Caja", "EGRESO", "Renta y servicios", "745.00", "Pago mantenimiento equipo de oficina", True),
        (date(2026, 11, 28), "Ahorro", "INGRESO", "Rendimientos bancarios", "920.25", "Rendimientos cierre de mes", True),
        (date(2026, 11, 28), "Fondo Operativo", "EGRESO", "Proveedores e insumos", "1620.00", "Cierre compras de insumos noviembre", True),
        (date(2026, 11, 30), "Banco", "INGRESO", "Cobro a clientes", f"{amt(5200, 5800)}", "Liquidación cierre mensual clientes", True),
        (date(2026, 11, 30), "Caja", "EGRESO", "Proveedores e insumos", f"{amt(410, 490)}", "Cierre gastos menores caja chica", True),

        # Movimiento INACTIVO dentro de noviembre para validar que NO altera balances ni series
        (date(2026, 11, 12), "Banco", "EGRESO", "Proveedores e insumos", "15000.00", "[INACTIVO] Egreso capturado por error y anulado", False),
    ]
    return txs


def reset_all_tables() -> None:
    """Limpia todas las tablas operativas y reinicia los datos desde cero."""
    from .models import Base

    Base.metadata.drop_all(bind=db_module.engine)
    init_db(reset_to_initial=True)


def seed_demo_data(reset: bool = True) -> dict:
    """Carga el catálogo, las dos empresas, usuarios, cuentas, conceptos y movimientos."""
    if reset:
        reset_all_tables()
    else:
        init_db(reset_to_initial=False)

    with get_session() as session:
        roles = {r.code: r for r in session.query(Role).all()}

        # 1. Empresas
        c1 = Company(name=COMPANY_1_NAME, rfc=COMPANY_1_RFC, currency="MXN", is_active=True)
        c2 = Company(name=COMPANY_2_NAME, rfc=COMPANY_2_RFC, currency="MXN", is_active=True)
        session.add_all([c1, c2])
        session.flush()

        # 2. Usuarios y membresías
        users_spec = [
            ("Ana Torres", "ana@empresa.test", c1, "ADMINISTRADOR", True),
            ("Luis Mendoza", "luis@empresa.test", c1, "CONTADOR", False),
            ("María López", "maria@empresa.test", c1, "CAPTURISTA", False),
            ("Pedro Ramírez", "pedro@empresa.test", c1, "CONSULTA", False),
            ("Roberto Castillo", "roberto@otraempresa.test", c2, "ADMINISTRADOR", True),
        ]
        memberships: Dict[str, CompanyUser] = {}
        for name, email, comp, role_code, is_admin in users_spec:
            u = User(
                name=name,
                email=email,
                password_hash=hash_password(DEFAULT_PASSWORD),
                is_active=True,
            )
            session.add(u)
            session.flush()

            cu = CompanyUser(
                company_id=comp.id,
                user_id=u.id,
                is_admin=is_admin,
                is_active=True,
            )
            session.add(cu)
            session.flush()

            session.add(
                CompanyUserRole(
                    company_user_id=cu.id,
                    role_id=roles[role_code].id,
                    is_active=True,
                )
            )
            memberships[email] = cu

        # 3. Cuentas (4 activas en Empresa 1 + 1 activa en Empresa 2)
        c1_accounts_spec = [
            ("Banco", "CTA-001-MXN"),
            ("Caja", "CTA-002-MXN"),
            ("Ahorro", "CTA-003-MXN"),
            ("Fondo Operativo", "CTA-004-MXN"),
        ]
        accounts_by_name: Dict[str, Account] = {}
        for acc_name, acc_num in c1_accounts_spec:
            acc = Account(
                company_id=c1.id,
                name=acc_name,
                account_number=acc_num,
                currency="MXN",
                balance=ZERO,
                is_active=True,
            )
            session.add(acc)
            session.flush()
            accounts_by_name[acc_name] = acc

        foreign_acc = Account(
            company_id=c2.id,
            name="Cuenta Confidencial Norte",
            account_number="CTA-901-MXN",
            currency="MXN",
            balance=ZERO,
            is_active=True,
        )
        session.add(foreign_acc)
        session.flush()

        # 4. Conceptos (6 distintos en Empresa 1: 3 ingreso y 3 egreso)
        c1_concepts_spec = [
            ("Cobro a clientes", "INGRESO", "Banco", "Facturación y cobros por servicios profesionales"),
            ("Servicios recurrentes", "INGRESO", "Fondo Operativo", "Igualas y pólizas mensuales de clientes"),
            ("Rendimientos bancarios", "INGRESO", "Ahorro", "Intereses e inversiones financieras"),
            ("Nómina operativa", "EGRESO", "Banco", "Sueldos, anticipos y honorarios del equipo"),
            ("Renta y servicios", "EGRESO", "Caja", "Renta de oficina, energía, internet y gastos fijos"),
            ("Proveedores e insumos", "EGRESO", "Fondo Operativo", "Licencias, nube, proveedores y consumibles"),
        ]
        concepts_by_name: Dict[str, Concept] = {}
        for cname, ctype, acc_name, desc in c1_concepts_spec:
            concept = Concept(
                company_id=c1.id,
                account_id=accounts_by_name[acc_name].id,
                name=cname,
                concept_type=ctype,
                description=desc,
                is_active=True,
            )
            session.add(concept)
            session.flush()
            concepts_by_name[cname] = concept

        foreign_concept = Concept(
            company_id=c2.id,
            account_id=foreign_acc.id,
            name="Ventas Norte",
            concept_type="INGRESO",
            description="Concepto exclusivo de otra empresa",
            is_active=True,
        )
        session.add(foreign_concept)
        session.flush()

        # 5. Movimientos Empresa 1 (Control + Visualización)
        all_c1_txs = CONTROL_TRANSACTIONS + build_visualization_transactions()
        capturista_id = memberships["maria@empresa.test"].id
        running_balances: Dict[str, Decimal] = {k: ZERO for k in accounts_by_name}

        for tx_date, acc_name, tx_type, concept_name, amount_str, desc, active in all_c1_txs:
            amount = q2(Decimal(amount_str))
            acc = accounts_by_name[acc_name]
            concept = concepts_by_name[concept_name]
            session.add(
                Transaction(
                    company_id=c1.id,
                    account_id=acc.id,
                    concept_id=concept.id,
                    created_by_company_user_id=capturista_id,
                    amount=amount,
                    transaction_type=tx_type,
                    transaction_date=tx_date,
                    description=desc,
                    is_active=active,
                )
            )
            if active:
                if tx_type == "EGRESO":
                    running_balances[acc_name] = q2(running_balances[acc_name] - amount)
                else:
                    running_balances[acc_name] = q2(running_balances[acc_name] + amount)

        for acc_name, bal in running_balances.items():
            accounts_by_name[acc_name].balance = bal

        # 6. Movimientos Empresa 2 (para verificar aislamiento en G09)
        foreign_txs = [
            (date(2026, 10, 26), "INGRESO", Decimal("45000.00"), "Cobro privado Empresa 2"),
            (date(2026, 10, 28), "EGRESO", Decimal("12000.00"), "Pago privado Empresa 2"),
        ]
        f_bal = ZERO
        for tx_date, tx_type, amt_val, desc in foreign_txs:
            session.add(
                Transaction(
                    company_id=c2.id,
                    account_id=foreign_acc.id,
                    concept_id=foreign_concept.id,
                    created_by_company_user_id=memberships["roberto@otraempresa.test"].id,
                    amount=amt_val,
                    transaction_type=tx_type,
                    transaction_date=tx_date,
                    description=desc,
                    is_active=True,
                )
            )
            f_bal = q2(f_bal - amt_val if tx_type == "EGRESO" else f_bal + amt_val)
        foreign_acc.balance = f_bal

        session.commit()

        # Calcular resúmenes verificables
        ctrl_general = calcular_balance_general(session, c1, date(2026, 10, 26), date(2026, 10, 30))
        ctrl_series = calcular_serie_empresa(session, c1, date(2026, 10, 26), date(2026, 10, 30))
        nov_general = calcular_balance_general(session, c1, date(2026, 11, 1), date(2026, 11, 30))
        nov_series = calcular_serie_empresa(session, c1, date(2026, 11, 1), date(2026, 11, 30))
        banco_ctrl_series = calcular_serie_cuenta(
            session, c1.id, accounts_by_name["Banco"], date(2026, 10, 26), date(2026, 10, 30)
        )
        caja_ctrl_series = calcular_serie_cuenta(
            session, c1.id, accounts_by_name["Caja"], date(2026, 10, 26), date(2026, 10, 30)
        )

        def serialize(obj):
            if isinstance(obj, Decimal):
                return f"{obj:.2f}"
            if isinstance(obj, date):
                return obj.isoformat()
            if isinstance(obj, list):
                return [serialize(x) for x in obj]
            if isinstance(obj, dict):
                return {k: serialize(v) for k, v in obj.items()}
            return obj

        return {
            "seed": SEED,
            "company_1_id": c1.id,
            "company_2_id": c2.id,
            "accounts": {name: acc.id for name, acc in accounts_by_name.items()},
            "foreign_account_id": foreign_acc.id,
            "concepts": {name: c.id for name, c in concepts_by_name.items()},
            "control_period": {
                "from": "2026-10-26",
                "to": "2026-10-30",
                "general_balance": serialize(ctrl_general),
                "company_series": serialize(ctrl_series),
                "banco_series": serialize(banco_ctrl_series),
                "caja_series": serialize(caja_ctrl_series),
            },
            "visualization_period": {
                "from": "2026-11-01",
                "to": "2026-11-30",
                "general_balance": serialize(nov_general),
                "company_series": serialize(nov_series),
            },
        }


def export_sql_script(output_path: Path) -> None:
    """Genera un script SQL reproducible (MySQL 8.0) con todos los movimientos de control y visualización."""
    all_c1_txs = CONTROL_TRANSACTIONS + build_visualization_transactions()
    lines = [
        "-- Script SQL reproducible de datos demo (Equipo 4 · Unidad III Actividad 4)",
        f"-- Semilla fija Python: {SEED}",
        "-- Requisito previo: ejecutar primero la inicialización del esquema (python3 -m ingresos.seed_demo)",
        "-- o asegurarse de que las tablas y cuentas base (IDs 1..4) existan en sistema_ingresos.",
        "",
        "USE sistema_ingresos;",
        "START TRANSACTION;",
        "",
        "-- Limpia únicamente los movimientos de la empresa principal (company_id = 1)",
        "DELETE FROM transactions WHERE company_id = 1;",
        "",
    ]

    acc_ids = {"Banco": 1, "Caja": 2, "Ahorro": 3, "Fondo Operativo": 4}
    concept_ids = {
        "Cobro a clientes": 1,
        "Servicios recurrentes": 2,
        "Rendimientos bancarios": 3,
        "Nómina operativa": 4,
        "Renta y servicios": 5,
        "Proveedores e insumos": 6,
    }

    lines.append(
        "INSERT INTO transactions (company_id, account_id, concept_id, created_by_company_user_id, amount, transaction_type, transaction_date, description, is_active, created_at) VALUES"
    )
    value_rows = []
    for tx_date, acc_name, tx_type, concept_name, amount_str, desc, active in all_c1_txs:
        safe_desc = desc.replace("'", "''")
        active_int = 1 if active else 0
        value_rows.append(
            f"  (1, {acc_ids[acc_name]}, {concept_ids[concept_name]}, 3, {amount_str}, '{tx_type}', '{tx_date.isoformat()}', '{safe_desc}', {active_int}, UTC_TIMESTAMP())"
        )
    lines.append(",\n".join(value_rows) + ";")
    lines.extend(
        [
            "",
            "-- Recalcula el campo balance de cuentas activas con base en movimientos activos",
            "UPDATE accounts a",
            "SET a.balance = COALESCE((",
            "  SELECT SUM(CASE WHEN t.transaction_type = 'EGRESO' THEN -t.amount ELSE t.amount END)",
            "  FROM transactions t",
            "  WHERE t.account_id = a.id AND t.is_active = 1",
            "), 0.00)",
            "WHERE a.company_id = 1;",
            "",
            "COMMIT;",
            "",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Carga o restaura los datos reproducibles de control y visualización."
    )
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="No borra las tablas existentes antes de sembrar.",
    )
    parser.add_argument(
        "--export-sql",
        type=str,
        default="",
        help="Ruta opcional para exportar el script SQL reproducible.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Imprime el resumen completo en formato JSON.",
    )
    args = parser.parse_args()

    summary = seed_demo_data(reset=not args.no_reset)
    if args.export_sql:
        export_sql_script(Path(args.export_sql))

    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        ctrl = summary["control_period"]["general_balance"]
        nov = summary["visualization_period"]["general_balance"]
        print(f"Datos cargados correctamente (semilla={SEED}).")
        print(
            f"  Control (26-30 oct 2026): opening={ctrl['opening_balance']} MXN, "
            f"closing={ctrl['closing_balance']} MXN, accountsInRed={ctrl['accounts_in_red']}"
        )
        print(
            f"  Visualización (1-30 nov 2026): opening={nov['opening_balance']} MXN, "
            f"ingresos={nov['total_income']} MXN, egresos={nov['total_expense']} MXN, "
            f"closing={nov['closing_balance']} MXN, accountsInRed={nov['accounts_in_red']}"
        )


if __name__ == "__main__":
    main()
