"""Pruebas automatizadas para la Unidad III · Actividad 4 (G01 a G10 + reglas de serie)."""

from decimal import Decimal
import pytest


def gql(client, query: str, variables: dict | None = None, token: str | None = None) -> dict:
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    resp = client.post(
        "/graphql",
        json={"query": query, "variables": variables or {}},
        headers=headers,
    )
    assert resp.status_code == 200
    return resp.json()


def login_as(client, email: str, password: str = "secreto") -> str:
    mutation = """
    mutation Login($input: LoginInput!) {
      login(input: $input) {
        token
        tokenType
        user { id name email }
      }
    }
    """
    body = gql(client, mutation, {"input": {"email": email, "password": password}})
    assert "errors" not in body, f"Login falló para {email}: {body}"
    return body["data"]["login"]["token"]


ACCOUNT_SERIES_QUERY = """
query AccountSeries($accountId: ID!, $fromDate: Date!, $toDate: Date!) {
  accountFinancialSeries(accountId: $accountId, fromDate: $fromDate, toDate: $toDate) {
    accountId
    accountName
    currency
    fromDate
    toDate
    openingBalance
    closingBalance
    points {
      date
      totalIncome
      totalExpense
      net
      balance
    }
  }
  accountBalance(accountId: $accountId, fromDate: $fromDate, toDate: $toDate) {
    accountId
    accountName
    openingBalance
    totalIncome
    totalExpense
    profit
    closingBalance
    isInRed
    transactionCount
  }
}
"""

COMPANY_SERIES_QUERY = """
query CompanySeries($fromDate: Date!, $toDate: Date!) {
  companyFinancialSeries(fromDate: $fromDate, toDate: $toDate) {
    companyId
    currency
    fromDate
    toDate
    openingBalance
    closingBalance
    points {
      date
      totalIncome
      totalExpense
      net
      balance
    }
  }
  generalBalance(fromDate: $fromDate, toDate: $toDate) {
    companyId
    companyName
    currency
    openingBalance
    totalIncome
    totalExpense
    profit
    closingBalance
    isInRed
    accountsInRed
    accounts {
      accountId
      accountName
      openingBalance
      totalIncome
      totalExpense
      profit
      closingBalance
      isInRed
      transactionCount
    }
  }
}
"""


def test_g01_banco_del_26_al_30(test_env):
    """G01: Banco del 26 al 30 de octubre termina en 1,800.00 y excluye el movimiento inactivo."""
    client, summary = test_env
    token = login_as(client, "ana@empresa.test")
    banco_id = str(summary["accounts"]["Banco"])

    body = gql(
        client,
        ACCOUNT_SERIES_QUERY,
        {"accountId": banco_id, "fromDate": "2026-10-26", "toDate": "2026-10-30"},
        token=token,
    )
    assert "errors" not in body
    series = body["data"]["accountFinancialSeries"]
    bal = body["data"]["accountBalance"]

    assert series["currency"] == "MXN"
    assert Decimal(series["openingBalance"]) == Decimal("1000.00")
    assert Decimal(series["closingBalance"]) == Decimal("1800.00")
    assert Decimal(bal["closingBalance"]) == Decimal("1800.00")
    assert bal["isInRed"] is False
    assert len(series["points"]) == 5
    assert Decimal(series["points"][-1]["balance"]) == Decimal("1800.00")

    # Verificar coherencia día a día: net = income - expense y balance acumulado
    running = Decimal(series["openingBalance"])
    for pt in series["points"]:
        inc = Decimal(pt["totalIncome"])
        exp = Decimal(pt["totalExpense"])
        net = Decimal(pt["net"])
        assert net == inc - exp
        running += net
        assert Decimal(pt["balance"]) == running


def test_g02_caja_del_26_al_30_en_rojo(test_env):
    """G02: Caja del 26 al 30 de octubre termina en -200.00 y se marca en rojo."""
    client, summary = test_env
    token = login_as(client, "ana@empresa.test")
    caja_id = str(summary["accounts"]["Caja"])

    body = gql(
        client,
        ACCOUNT_SERIES_QUERY,
        {"accountId": caja_id, "fromDate": "2026-10-26", "toDate": "2026-10-30"},
        token=token,
    )
    assert "errors" not in body
    series = body["data"]["accountFinancialSeries"]
    bal = body["data"]["accountBalance"]

    assert Decimal(series["openingBalance"]) == Decimal("0.00")
    assert Decimal(series["closingBalance"]) == Decimal("-200.00")
    assert Decimal(series["points"][-1]["balance"]) == Decimal("-200.00")
    assert Decimal(bal["closingBalance"]) == Decimal("-200.00")
    assert bal["isInRed"] is True


def test_g03_ahorro_sin_movimientos(test_env):
    """G03: Ahorro sin movimientos devuelve todos los días en 0.00 y saldo final 0.00."""
    client, summary = test_env
    token = login_as(client, "ana@empresa.test")
    ahorro_id = str(summary["accounts"]["Ahorro"])

    body = gql(
        client,
        ACCOUNT_SERIES_QUERY,
        {"accountId": ahorro_id, "fromDate": "2026-10-26", "toDate": "2026-10-30"},
        token=token,
    )
    assert "errors" not in body
    series = body["data"]["accountFinancialSeries"]
    bal = body["data"]["accountBalance"]

    assert len(series["points"]) == 5
    assert all(
        Decimal(p["totalIncome"]) == Decimal("0.00")
        and Decimal(p["totalExpense"]) == Decimal("0.00")
        and Decimal(p["balance"]) == Decimal("0.00")
        for p in series["points"]
    )
    assert Decimal(series["closingBalance"]) == Decimal("0.00")
    assert bal["transactionCount"] == 0


def test_g04_y_g06_empresa_completa_y_comparacion_cuentas(test_env):
    """G04 y G06: La línea global termina en 1,600.00 y coincide exactamente con la suma de cierres por cuenta."""
    client, _ = test_env
    token = login_as(client, "ana@empresa.test")

    body = gql(
        client,
        COMPANY_SERIES_QUERY,
        {"fromDate": "2026-10-26", "toDate": "2026-10-30"},
        token=token,
    )
    assert "errors" not in body
    series = body["data"]["companyFinancialSeries"]
    gb = body["data"]["generalBalance"]

    # G04: Valores esperados exactos de la tabla 5.1 del PDF
    assert Decimal(series["openingBalance"]) == Decimal("1000.00")
    assert Decimal(series["closingBalance"]) == Decimal("1600.00")
    assert Decimal(gb["closingBalance"]) == Decimal("1600.00")
    assert gb["accountsInRed"] == 1
    assert gb["isInRed"] is False

    expected_points = [
        ("2026-10-26", "3500.00", "0.00", "3500.00", "4500.00"),
        ("2026-10-27", "0.00", "1200.00", "-1200.00", "3300.00"),
        ("2026-10-28", "0.00", "1000.00", "-1000.00", "2300.00"),
        ("2026-10-29", "0.00", "700.00", "-700.00", "1600.00"),
        ("2026-10-30", "0.00", "0.00", "0.00", "1600.00"),
    ]
    assert len(series["points"]) == 5
    for pt, (d, inc, exp, net, bal) in zip(series["points"], expected_points):
        assert pt["date"] == d
        assert Decimal(pt["totalIncome"]) == Decimal(inc)
        assert Decimal(pt["totalExpense"]) == Decimal(exp)
        assert Decimal(pt["net"]) == Decimal(net)
        assert Decimal(pt["balance"]) == Decimal(bal)

    # G06: La suma de los cierres de cuentas coincide exactamente con generalBalance.closingBalance
    sum_closings = sum(
        (Decimal(a["closingBalance"]) for a in gb["accounts"]), Decimal("0.00")
    )
    assert sum_closings == Decimal(gb["closingBalance"])
    assert sum_closings == Decimal(series["points"][-1]["balance"])


def test_g05_cambiar_periodo_visualizacion_30_dias(test_env):
    """G05: Cambiar el período al conjunto de visualización (1-30 nov 2026) cumple todas las métricas."""
    client, _ = test_env
    token = login_as(client, "ana@empresa.test")

    body = gql(
        client,
        COMPANY_SERIES_QUERY,
        {"fromDate": "2026-11-01", "toDate": "2026-11-30"},
        token=token,
    )
    assert "errors" not in body
    series = body["data"]["companyFinancialSeries"]
    gb = body["data"]["generalBalance"]

    assert len(series["points"]) == 30
    assert Decimal(series["openingBalance"]) == Decimal("1600.00")
    assert Decimal(series["closingBalance"]) == Decimal(gb["closingBalance"])
    assert Decimal(series["closingBalance"]) > Decimal("0.00")
    assert gb["accountsInRed"] == 1  # Caja termina negativa

    # Verificar al menos 20 días con movimiento, >= 3 días sin movimiento, >= 1 día con ingresos y egresos
    active_days = sum(
        1
        for p in series["points"]
        if Decimal(p["totalIncome"]) > 0 or Decimal(p["totalExpense"]) > 0
    )
    empty_days = sum(
        1
        for p in series["points"]
        if Decimal(p["totalIncome"]) == 0 and Decimal(p["totalExpense"]) == 0
    )
    mixed_days = sum(
        1
        for p in series["points"]
        if Decimal(p["totalIncome"]) > 0 and Decimal(p["totalExpense"]) > 0
    )
    total_txs = sum(a["transactionCount"] for a in gb["accounts"])

    assert total_txs >= 40
    assert active_days >= 20
    assert empty_days >= 3
    assert mixed_days >= 1

    # Suma de cierres por cuenta == cierre general en noviembre también
    sum_closings = sum(
        (Decimal(a["closingBalance"]) for a in gb["accounts"]), Decimal("0.00")
    )
    assert sum_closings == Decimal(gb["closingBalance"])


def test_g07_rol_consulta_lee_graficas_pero_no_escribe(test_env):
    """G07: Pedro (CONSULTA) puede consultar gráficas y balances, pero se rechaza createTransaction."""
    client, summary = test_env
    token_pedro = login_as(client, "pedro@empresa.test")
    banco_id = str(summary["accounts"]["Banco"])

    # Puede ver las gráficas
    read_resp = gql(
        client,
        COMPANY_SERIES_QUERY,
        {"fromDate": "2026-10-26", "toDate": "2026-10-30"},
        token=token_pedro,
    )
    assert "errors" not in read_resp
    assert Decimal(read_resp["data"]["companyFinancialSeries"]["closingBalance"]) == Decimal("1600.00")

    # No puede escribir movimientos
    create_tx = """
    mutation CreateTx($input: CreateTransactionInput!) {
      createTransaction(input: $input) { id amount }
    }
    """
    write_resp = gql(
        client,
        create_tx,
        {
            "input": {
                "accountId": banco_id,
                "amount": "250.00",
                "transactionType": "INGRESO",
                "transactionDate": "2026-10-30",
                "description": "Intento desde rol CONSULTA",
            }
        },
        token=token_pedro,
    )
    assert "errors" in write_resp
    assert "Permiso denegado" in write_resp["errors"][0]["message"]


def test_g08_sin_token_o_token_invalido(test_env):
    """G08: Sin token o con token alterado no se devuelven datos financieros."""
    client, _ = test_env

    no_token = gql(
        client,
        COMPANY_SERIES_QUERY,
        {"fromDate": "2026-10-26", "toDate": "2026-10-30"},
        token=None,
    )
    assert "errors" in no_token
    assert "Falta el token" in no_token["errors"][0]["message"]

    bad_token = gql(
        client,
        COMPANY_SERIES_QUERY,
        {"fromDate": "2026-10-26", "toDate": "2026-10-30"},
        token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJjb21wYW55VXNlcklkIjoxfQ.firma_alterada",
    )
    assert "errors" in bad_token
    assert "El token no es válido" in bad_token["errors"][0]["message"]


def test_g09_cuenta_de_otra_empresa_rechazada_sin_revelar_datos(test_env):
    """G09: Solicitar la cuenta de otra empresa se rechaza sin revelar su nombre ni sus importes."""
    client, summary = test_env
    token_ana = login_as(client, "ana@empresa.test")
    foreign_account_id = str(summary["foreign_account_id"])

    resp = gql(
        client,
        ACCOUNT_SERIES_QUERY,
        {
            "accountId": foreign_account_id,
            "fromDate": "2026-10-26",
            "toDate": "2026-10-30",
        },
        token=token_ana,
    )
    assert "errors" in resp
    err_text = str(resp["errors"])
    assert "Cuenta no encontrada en la empresa autenticada" in err_text
    # No debe revelar el nombre real de la cuenta ni ninguno de sus importes
    assert "Confidencial" not in err_text
    assert "Norte" not in err_text
    assert "45000" not in err_text
    assert "12000" not in err_text


def test_g10_nuevo_movimiento_actualiza_serie_y_balance(test_env):
    """G10: Al registrar un movimiento válido el 30 oct, la barra de ese día y el cierre cambian inmediatamente."""
    client, summary = test_env
    token_maria = login_as(client, "maria@empresa.test")
    banco_id = str(summary["accounts"]["Banco"])
    concept_id = str(summary["concepts"]["Cobro a clientes"])

    create_tx = """
    mutation CreateTx($input: CreateTransactionInput!) {
      createTransaction(input: $input) {
        id
        amount
        transactionType
        transactionDate
      }
    }
    """
    mut = gql(
        client,
        create_tx,
        {
            "input": {
                "accountId": banco_id,
                "conceptId": concept_id,
                "amount": "400.00",
                "transactionType": "INGRESO",
                "transactionDate": "2026-10-30",
                "description": "Prueba G10 nuevo movimiento válido",
            }
        },
        token=token_maria,
    )
    assert "errors" not in mut

    after_account = gql(
        client,
        ACCOUNT_SERIES_QUERY,
        {"accountId": banco_id, "fromDate": "2026-10-26", "toDate": "2026-10-30"},
        token=token_maria,
    )
    assert "errors" not in after_account
    pts = after_account["data"]["accountFinancialSeries"]["points"]
    assert Decimal(pts[-1]["totalIncome"]) == Decimal("400.00")
    assert Decimal(pts[-1]["balance"]) == Decimal("2200.00")
    assert Decimal(after_account["data"]["accountBalance"]["closingBalance"]) == Decimal("2200.00")

    after_company = gql(
        client,
        COMPANY_SERIES_QUERY,
        {"fromDate": "2026-10-26", "toDate": "2026-10-30"},
        token=token_maria,
    )
    assert Decimal(after_company["data"]["companyFinancialSeries"]["closingBalance"]) == Decimal("2000.00")
    assert Decimal(after_company["data"]["generalBalance"]["closingBalance"]) == Decimal("2000.00")


def test_periodo_invalido_rechazado(test_env):
    """Si fromDate > toDate, la consulta rechaza con error claro de validación."""
    client, _ = test_env
    token = login_as(client, "ana@empresa.test")
    resp = gql(
        client,
        COMPANY_SERIES_QUERY,
        {"fromDate": "2026-11-30", "toDate": "2026-11-01"},
        token=token,
    )
    assert "errors" in resp
    assert "Período inválido" in resp["errors"][0]["message"]
