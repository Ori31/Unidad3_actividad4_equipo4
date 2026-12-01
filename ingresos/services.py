"""Reglas financieras y cálculo de balances y series diarias con Decimal."""

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import Account, Company, Transaction

ZERO = Decimal("0.00")
TWO_PLACES = Decimal("0.01")
MAX_PERIOD_DAYS = 366


def q2(value: Decimal | int | str | None) -> Decimal:
    """Cuantiza cualquier monto monetario a dos decimales exactos usando Decimal."""
    if value is None:
        return ZERO
    if isinstance(value, Decimal):
        return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def validar_periodo(from_date: date, to_date: date) -> None:
    """Valida que el rango de fechas sea coherente y no exceda el límite permitido."""
    if from_date > to_date:
        raise ValueError(
            "Período inválido: la fecha inicial (fromDate) no puede ser mayor que la fecha final (toDate)."
        )
    if (to_date - from_date).days > MAX_PERIOD_DAYS:
        raise ValueError(
            f"Período inválido: el rango máximo permitido es de {MAX_PERIOD_DAYS} días."
        )


def obtener_cuenta_empresa(
    session: Session, company_id: int, account_id: int
) -> Account:
    """
    Obtiene una cuenta activa perteneciente estrictamente a la empresa autenticada.
    Si la cuenta pertenece a otra empresa o no existe, rechaza sin revelar nombre ni importes.
    """
    account = (
        session.query(Account)
        .filter(
            Account.id == int(account_id),
            Account.company_id == int(company_id),
            Account.is_active.is_(True),
        )
        .first()
    )
    if not account:
        raise PermissionError("Cuenta no encontrada en la empresa autenticada.")
    return account


def _sum_signed_before(
    session: Session,
    company_id: int,
    from_date: date,
    account_id: Optional[int] = None,
) -> Decimal:
    """Calcula el saldo acumulado anterior a from_date considerando solo movimientos activos."""
    query = (
        session.query(
            Transaction.transaction_type,
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .join(Account, Account.id == Transaction.account_id)
        .filter(
            Transaction.company_id == int(company_id),
            Account.company_id == int(company_id),
            Account.is_active.is_(True),
            Transaction.is_active.is_(True),
            Transaction.transaction_date < from_date,
        )
    )
    if account_id is not None:
        query = query.filter(Transaction.account_id == int(account_id))

    rows = query.group_by(Transaction.transaction_type).all()
    income = ZERO
    expense = ZERO
    for tx_type, total in rows:
        amount = q2(total)
        if (tx_type or "").upper() == "EGRESO":
            expense = q2(expense + amount)
        else:
            income = q2(income + amount)
    return q2(income - expense)


def _daily_totals_in_period(
    session: Session,
    company_id: int,
    from_date: date,
    to_date: date,
    account_id: Optional[int] = None,
) -> Dict[date, Dict[str, Decimal]]:
    """Agrupa en la base de datos los ingresos y egresos activos por transactionDate."""
    query = (
        session.query(
            Transaction.transaction_date,
            Transaction.transaction_type,
            func.coalesce(func.sum(Transaction.amount), 0),
            func.count(Transaction.id),
        )
        .join(Account, Account.id == Transaction.account_id)
        .filter(
            Transaction.company_id == int(company_id),
            Account.company_id == int(company_id),
            Account.is_active.is_(True),
            Transaction.is_active.is_(True),
            Transaction.transaction_date >= from_date,
            Transaction.transaction_date <= to_date,
        )
    )
    if account_id is not None:
        query = query.filter(Transaction.account_id == int(account_id))

    rows = query.group_by(
        Transaction.transaction_date, Transaction.transaction_type
    ).all()

    grouped: Dict[date, Dict[str, Decimal]] = defaultdict(
        lambda: {"income": ZERO, "expense": ZERO, "count": Decimal("0")}
    )
    for tx_date, tx_type, total, count in rows:
        amount = q2(total)
        if (tx_type or "").upper() == "EGRESO":
            grouped[tx_date]["expense"] = q2(grouped[tx_date]["expense"] + amount)
        else:
            grouped[tx_date]["income"] = q2(grouped[tx_date]["income"] + amount)
        grouped[tx_date]["count"] += Decimal(int(count))
    return grouped


def _build_points(
    opening_balance: Decimal,
    from_date: date,
    to_date: date,
    grouped: Dict[date, Dict[str, Decimal]],
) -> tuple[List[dict], Decimal, Decimal, Decimal, int]:
    """Construye la serie diaria ascendente sin huecos y devuelve totales consistentes."""
    points: List[dict] = []
    running = q2(opening_balance)
    total_income = ZERO
    total_expense = ZERO
    tx_count = 0

    current = from_date
    while current <= to_date:
        day_data = grouped.get(current)
        day_income = q2(day_data["income"]) if day_data else ZERO
        day_expense = q2(day_data["expense"]) if day_data else ZERO
        if day_data:
            tx_count += int(day_data["count"])
        net = q2(day_income - day_expense)
        running = q2(running + net)

        total_income = q2(total_income + day_income)
        total_expense = q2(total_expense + day_expense)

        points.append(
            {
                "date": current,
                "total_income": day_income,
                "total_expense": day_expense,
                "net": net,
                "balance": running,
            }
        )
        current += timedelta(days=1)

    return points, total_income, total_expense, running, tx_count


def calcular_balance_cuenta(
    session: Session,
    company_id: int,
    account: Account,
    from_date: date,
    to_date: date,
) -> dict:
    """Calcula el balance de una cuenta para [from_date, to_date] con Decimal."""
    validar_periodo(from_date, to_date)
    opening = _sum_signed_before(session, company_id, from_date, account_id=account.id)
    grouped = _daily_totals_in_period(
        session, company_id, from_date, to_date, account_id=account.id
    )
    _, total_income, total_expense, closing, tx_count = _build_points(
        opening, from_date, to_date, grouped
    )
    profit = q2(total_income - total_expense)
    return {
        "account_id": account.id,
        "account_name": account.name,
        "currency": account.currency or "MXN",
        "from_date": from_date,
        "to_date": to_date,
        "opening_balance": opening,
        "total_income": total_income,
        "total_expense": total_expense,
        "profit": profit,
        "closing_balance": closing,
        "is_in_red": closing < ZERO,
        "transaction_count": tx_count,
    }


def calcular_balance_general(
    session: Session,
    company: Company,
    from_date: date,
    to_date: date,
) -> dict:
    """Calcula el balance consolidado de la empresa y el desglose ordenado por cuenta."""
    validar_periodo(from_date, to_date)
    accounts = (
        session.query(Account)
        .filter(Account.company_id == company.id, Account.is_active.is_(True))
        .order_by(Account.id.asc())
        .all()
    )
    account_balances = [
        calcular_balance_cuenta(session, company.id, acc, from_date, to_date)
        for acc in accounts
    ]
    opening = q2(sum((a["opening_balance"] for a in account_balances), ZERO))
    total_income = q2(sum((a["total_income"] for a in account_balances), ZERO))
    total_expense = q2(sum((a["total_expense"] for a in account_balances), ZERO))
    profit = q2(total_income - total_expense)
    closing = q2(opening + profit)
    accounts_in_red = sum(1 for a in account_balances if a["is_in_red"])

    return {
        "company_id": company.id,
        "company_name": company.name,
        "currency": company.currency or "MXN",
        "from_date": from_date,
        "to_date": to_date,
        "opening_balance": opening,
        "total_income": total_income,
        "total_expense": total_expense,
        "profit": profit,
        "closing_balance": closing,
        "is_in_red": closing < ZERO,
        "accounts_in_red": accounts_in_red,
        "accounts": account_balances,
    }


def calcular_serie_cuenta(
    session: Session,
    company_id: int,
    account: Account,
    from_date: date,
    to_date: date,
) -> dict:
    """Calcula la serie diaria de ingresos, egresos, neto y saldo acumulado de una cuenta."""
    validar_periodo(from_date, to_date)
    opening = _sum_signed_before(session, company_id, from_date, account_id=account.id)
    grouped = _daily_totals_in_period(
        session, company_id, from_date, to_date, account_id=account.id
    )
    points, _, _, closing, _ = _build_points(opening, from_date, to_date, grouped)
    return {
        "account_id": account.id,
        "account_name": account.name,
        "currency": account.currency or "MXN",
        "from_date": from_date,
        "to_date": to_date,
        "opening_balance": opening,
        "closing_balance": closing,
        "points": points,
    }


def calcular_serie_empresa(
    session: Session,
    company: Company,
    from_date: date,
    to_date: date,
) -> dict:
    """Calcula la serie diaria consolidada de todas las cuentas activas de la empresa."""
    validar_periodo(from_date, to_date)
    opening = _sum_signed_before(session, company.id, from_date, account_id=None)
    grouped = _daily_totals_in_period(
        session, company.id, from_date, to_date, account_id=None
    )
    points, _, _, closing, _ = _build_points(opening, from_date, to_date, grouped)
    return {
        "company_id": company.id,
        "currency": company.currency or "MXN",
        "from_date": from_date,
        "to_date": to_date,
        "opening_balance": opening,
        "closing_balance": closing,
        "points": points,
    }
