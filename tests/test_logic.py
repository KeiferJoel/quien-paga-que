import random

import pytest

from logic import (
    balances,
    fmt_date,
    money,
    name_key,
    normalize,
    parse_amount,
    settle,
    shares,
    total_spent,
)


@pytest.mark.parametrize(
    "text, cents",
    [
        ("12", 1200),
        ("12,5", 1250),
        ("0.01", 1),
        ("2,000", 200000),
        ("2.000", 200000),
        ("1,234.56", 123456),
        ("1.234,56", 123456),
    ],
)
def test_parse_amount_valido(text, cents):
    assert parse_amount(text) == cents


@pytest.mark.parametrize("text", ["", "0", "-1", "abc", "1.00.0", "1,234,5", "1,5.5"])
def test_parse_amount_invalido(text):
    assert parse_amount(text) is None


def test_money():
    assert money(200000) == "2,000.00"
    assert money(5) == "0.05"


def test_nombres_repetidos():
    assert name_key(" José  ") == name_key("jose")
    assert name_key("Peña") != name_key("Pena")


def random_case():
    ids = list(range(random.randint(2, 8)))
    expenses = []
    for i in range(random.randint(1, 10)):
        among = random.sample(ids, random.randint(1, len(ids)))
        expense = {
            "id": i,
            "cents": random.randint(1, 10**6),
            "payer": random.choice(ids),
            "among": among,
        }
        if random.random() < 0.5:
            expense["base"] = [random.randint(1, 10**5) for _ in among]
            expense["cents"] = sum(expense["base"]) + random.randint(0, 10**4)
        expenses.append(expense)
    return ids, expenses


def test_los_centavos_siempre_cuadran():
    for _ in range(3000):
        ids, expenses = random_case()
        for x in expenses:
            assert sum(shares(x).values()) == x["cents"]
        assert sum(balances(ids, expenses).values()) == 0


def test_pocas_transferencias_y_todo_queda_saldado():
    for _ in range(3000):
        ids, expenses = random_case()
        balance = balances(ids, expenses)
        transfers = settle(balance)
        assert len(transfers) <= len(ids) - 1
        for debtor, creditor, amount in transfers:
            assert amount > 0
            balance[debtor] += amount
            balance[creditor] -= amount
        assert not any(balance.values())


def test_impuestos_se_reparten_en_proporcion():
    x = {"id": 1, "cents": 2560, "payer": 1, "among": [1, 2], "base": [1500, 500]}
    parts = shares(x)
    assert sum(parts.values()) == 2560
    assert parts[1] > 1500 and parts[2] > 500


def test_pago_entre_amigos_salda_la_deuda():
    gasto = {"id": 1, "cents": 90000, "payer": 1, "among": [1, 2]}
    pago = {"id": 2, "kind": "payment", "cents": 45000, "payer": 2, "among": [1]}
    assert balances([1, 2], [gasto, pago]) == {1: 0, 2: 0}
    assert total_spent([gasto, pago]) == 90000


def test_cada_uno_pago_lo_suyo_no_genera_deudas():
    x = {"id": 1, "cents": 100, "payer": None, "among": [1, 2]}
    assert balances([1, 2], [x]) == {1: 0, 2: 0}


def test_normalize_acepta_formato_viejo_y_rechaza_datos_danados():
    viejo = {
        "people": [{"id": 1, "name": "A"}, {"id": 2, "name": "B"}],
        "expenses": [
            {"id": 3, "desc": "x", "cents": 500, "payer": 1, "among": [1, 2]}
        ],
        "next_id": 4,
        "currency": "US$",
    }
    assert normalize(viejo)["groups"][0]["name"] == "Mi grupo"
    malos = [
        None,
        [],
        {},
        {"groups": []},
        {"people": "x"},
        {
            "people": [{"id": 1, "name": "A"}],
            "expenses": [
                {"id": 2, "desc": "x", "cents": -5, "payer": 1, "among": [1]}
            ],
        },
    ]
    for malo in malos:
        assert normalize(malo) is None


def test_fecha():
    assert fmt_date("2026-12-15") == "15 dic 2026"
    assert fmt_date(None) == ""
