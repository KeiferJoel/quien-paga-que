"""Cálculos de "¿Quién paga qué?". Todo el dinero se maneja en centavos (enteros)."""

import datetime
import re
import unicodedata


def parse_amount(text):
    """'2000', '2,000.50' o '12,5' -> centavos. Devuelve None si no es válido."""
    text = (text or "").strip()
    match = re.fullmatch(
        r"([0-9]{1,3}(?:([.,])[0-9]{3})(?:\2[0-9]{3})*|[0-9]{1,9})(?:([.,])([0-9]{1,2}))?",
        text,
    )
    # El separador de miles y el decimal no pueden ser el mismo.
    if not match or (match[2] and match[2] == match[3]):
        return None
    whole = int(match[1].replace(",", "").replace(".", ""))
    cents = whole * 100 + int((match[4] or "").ljust(2, "0"))
    return cents if 0 < cents <= 99_999_999_999 else None


def money(cents):
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100:,}.{abs(cents) % 100:02d}"


def clean_name(name):
    return " ".join((name or "").split())


def name_key(name):
    """Para comparar nombres sin importar mayúsculas, tildes ni espacios."""
    text = unicodedata.normalize("NFD", clean_name(name).casefold())
    # Se quitan las tildes, pero la ñ se respeta.
    text = text.replace("ñ", "ñ")
    return "".join(c for c in text if not unicodedata.combining(c))


def shares(expense):
    """Reparte un gasto; los centavos sobrantes se turnan entre las personas."""
    among = expense["among"]
    if expense.get("base"):
        return proportional(expense["cents"], among, expense["base"])
    base, extra = divmod(expense["cents"], len(among))
    start = expense["id"] % len(among)
    return {p: base + ((i - start) % len(among) < extra) for i, p in enumerate(among)}


def proportional(total, people, amounts):
    """Cada uno paga lo suyo; impuestos y propina se reparten en proporción."""
    whole = sum(amounts)
    parts = [total * a // whole for a in amounts]
    rest = [total * a % whole for a in amounts]
    for i in sorted(range(len(parts)), key=lambda i: -rest[i])[: total - sum(parts)]:
        parts[i] += 1
    return dict(zip(people, parts))


def balances(people_ids, expenses):
    """Positivo: le deben. Negativo: debe."""
    result = dict.fromkeys(people_ids, 0)
    for expense in expenses:
        if expense["payer"] is None:  # cada uno pagó lo suyo: no hay deudas
            continue
        result[expense["payer"]] += expense["cents"]
        for person, part in shares(expense).items():
            result[person] -= part
    return result


def settle(balance):
    """Lista de (deudor, acreedor, centavos). Máximo personas-1 transferencias."""
    debtors = {p: -v for p, v in balance.items() if v < 0}
    creditors = {p: v for p, v in balance.items() if v > 0}
    transfers = []
    while debtors and creditors:
        d = max(debtors, key=debtors.get)
        c = max(creditors, key=creditors.get)
        amount = min(debtors[d], creditors[c])
        transfers.append((d, c, amount))
        for group, person in ((debtors, d), (creditors, c)):
            group[person] -= amount
            if not group[person]:
                del group[person]
    return transfers


# ---------- Grupos, fechas y copias de seguridad ----------
MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def fmt_date(iso):
    """'2026-12-15' -> '15 dic 2026'. Texto vacío si no hay fecha."""
    try:
        d = datetime.date.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def new_group(group_id, name):
    return {"id": group_id, "name": name, "people": [], "expenses": [], "next_id": 1}


def total_spent(expenses):
    """Total gastado: los pagos entre amigos no cuentan como gasto."""
    return sum(x["cents"] for x in expenses if x.get("kind") != "payment")


def _int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _valid_group(group):
    if not (_int(group["id"]) and isinstance(group["name"], str) and group["name"].strip()):
        return False
    people = {}
    for p in group["people"]:
        if not (_int(p["id"]) and isinstance(p["name"], str) and p["id"] not in people):
            return False
        people[p["id"]] = p["name"]
    seen = set()
    for x in group["expenses"]:
        if not (_int(x["id"]) and x["id"] not in seen and isinstance(x["desc"], str)):
            return False
        seen.add(x["id"])
        if not (_int(x["cents"]) and 0 < x["cents"] <= 99_999_999_999):
            return False
        if x["payer"] is not None and x["payer"] not in people:
            return False
        among = x["among"]
        if not (isinstance(among, list) and among and len(set(among)) == len(among)):
            return False
        if any(not _int(a) or a not in people for a in among):
            return False
        base = x.get("base")
        if base is not None and not (
            isinstance(base, list)
            and len(base) == len(among)
            and all(_int(b) and b > 0 for b in base)
            and sum(base) <= x["cents"]
        ):
            return False
        if x.get("kind") == "payment" and (x["payer"] is None or len(among) != 1):
            return False
        if x.get("date") is not None:
            datetime.date.fromisoformat(x["date"])
    top = max([0, *people, *seen])
    if not _int(group.get("next_id")) or group["next_id"] <= top:
        group["next_id"] = top + 1
    return True


def normalize(raw):
    """Acepta datos viejos (un solo grupo) o nuevos. Devuelve None si no sirven."""
    if not isinstance(raw, dict):
        return None
    if "groups" not in raw:
        if not isinstance(raw.get("people"), list):
            return None
        raw = {
            "groups": [
                {
                    "id": 1,
                    "name": "Mi grupo",
                    "people": raw["people"],
                    "expenses": raw.get("expenses", []),
                    "next_id": raw.get("next_id", 1),
                }
            ],
            "current": 1,
            "currency": raw.get("currency", "RD$"),
        }
    try:
        groups = raw["groups"]
        ids = [g["id"] for g in groups]
        currency = raw.get("currency", "RD$")
        if not (
            isinstance(groups, list)
            and groups
            and len(set(ids)) == len(ids)
            and isinstance(currency, str)
            and 0 < len(currency) <= 6
            and all(_valid_group(g) for g in groups)
        ):
            return None
    except (TypeError, KeyError, ValueError, AttributeError):
        return None
    for g in groups:
        g["name"] = clean_name(g["name"])[:20] or "Grupo"
    raw["currency"] = currency
    if raw.get("current") not in ids:
        raw["current"] = ids[0]
    top = max(ids)
    if not _int(raw.get("next_group")) or raw["next_group"] <= top:
        raw["next_group"] = top + 1
    return raw
