import datetime
import json

import flet as ft

from logic import (
    balances,
    clean_name,
    fmt_date,
    money,
    name_key,
    new_group,
    normalize,
    parse_amount,
    settle,
    shares,
    total_spent,
)
from style import (
    BLACK,
    GREEN,
    PAPER,
    RED,
    WHITE,
    YELLOW,
    apply_theme,
    avatar,
    border,
    box,
    button,
    empty,
    field_style,
    heading,
    money_text,
    nav_bar,
    square_button,
    title,
)

CURRENCIES = {
    "RD$": "Peso dominicano",
    "US$": "Dólar",
    "€": "Euro",
    "MX$": "Peso mexicano",
    "COL$": "Peso colombiano",
    "Bs": "Boliviano",
    "S/": "Sol peruano",
    "$": "Otra",
}
STORAGE_KEY = "quien_paga_que.datos"


async def main(page: ft.Page):
    page.title = "¿Quién paga qué?"
    apply_theme(page)
    prefs = ft.SharedPreferences()
    root = {
        "groups": [new_group(1, "Mi grupo")],
        "current": 1,
        "next_group": 2,
        "currency": "RD$",
    }
    saved = await prefs.get(STORAGE_KEY)
    if saved:
        try:
            loaded = normalize(json.loads(saved))
        except ValueError:
            loaded = None
        if loaded:
            root = loaded
        else:  # datos dañados: se guardan aparte y se empieza de cero
            await prefs.set(STORAGE_KEY + ".respaldo", saved)

    def current_group():
        return next(g for g in root["groups"] if g["id"] == root["current"])

    data = current_group()

    def select_group(group_id):
        nonlocal data
        root["current"] = group_id
        data = current_group()

    body = ft.ListView(expand=True, spacing=10, padding=16)

    async def save():
        await prefs.set(STORAGE_KEY, json.dumps(root))

    def new_id():
        data["next_id"] += 1
        return data["next_id"] - 1

    def names():
        return {p["id"]: p["name"] for p in data["people"]}

    def cash(cents):
        return f"{root['currency']} {money(cents)}"

    def undo_bar(message, restore):
        async def undo(e):
            restore()
            await save()
            render()

        page.show_dialog(
            ft.SnackBar(
                ft.Text(message, color=WHITE, size=16),
                bgcolor=BLACK,
                action="Deshacer",
                on_action=undo,
                duration=7000,
            )
        )

    def handler(fn, *args):
        """Convierte una función async en un on_click."""

        async def click(e):
            await fn(*args)

        return click

    def confirm(question, action):
        async def yes(e):
            page.pop_dialog()
            await action()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(question),
                bgcolor=WHITE,
                shape=ft.RoundedRectangleBorder(radius=14, side=ft.BorderSide(3, BLACK)),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton("Borrar", on_click=yes, bgcolor=RED, color=BLACK),
                ],
            )
        )

    # ---------- Personas ----------
    name_field = ft.TextField(
        label="Nombre", max_length=20, text_size=18, **field_style()
    )

    async def create_person(field):
        """Valida y guarda el nombre escrito. Devuelve la persona o None."""
        name = clean_name(field.value)
        if not name:
            field.error = "Escribe un nombre"
        elif name_key(name) in {name_key(p["name"]) for p in data["people"]}:
            field.error = "Ese nombre ya existe"
        else:
            person = {"id": new_id(), "name": name}
            data["people"].append(person)
            field.value, field.error = "", None
            await save()
            return person

    async def add_person(e):
        if await create_person(name_field):
            render()

    name_field.on_submit = add_person

    async def delete_person(person):
        used = any(
            person["id"] == x["payer"] or person["id"] in x["among"]
            for x in data["expenses"]
        )
        if used:
            page.show_dialog(
                ft.SnackBar(ft.Text("No se puede borrar: participa en alguna salida"))
            )
            return
        group = data
        index = group["people"].index(person)
        group["people"].remove(person)
        await save()
        render()
        undo_bar(
            f"{person['name']} borrado/a",
            lambda: group["people"].insert(index, person),
        )

    def people_view():
        rows = [
            box(
                ft.Row(
                    [
                        avatar(p["name"]),
                        ft.Text(p["name"], size=19, expand=True),
                        square_button(
                            ft.Icons.DELETE_OUTLINE,
                            "Borrar",
                            handler(delete_person, p),
                        ),
                    ]
                )
            )
            for p in data["people"]
        ]
        return [
            title("¿Quiénes son?"),
            name_field,
            button("Agregar persona", ft.Icons.PERSON_ADD_ALT, add_person),
            *(rows or [empty("👋", "Agrega a tus amigos para empezar")]),
        ]

    # ---------- Salidas ----------
    def close_form():
        page.bottom_appbar.visible = True
        render()

    def expense_form(expense=None):
        desc = ft.TextField(
            label="¿Qué salida fue?",
            hint_text="Ej.: Cena del viernes",
            max_length=40,
            value=expense["desc"] if expense else "",
            **field_style(),
        )
        mode = {"own": not expense or bool(expense.get("base"))}
        mode_row = ft.Row(spacing=12)

        def mode_button(text, own):
            async def choose(e):
                mode["own"] = own
                refresh()

            return button(
                text,
                None,
                choose,
                color=YELLOW if mode["own"] == own else WHITE,
                expand=True,
            )

        picked = {
            "date": (expense or {}).get("date") or datetime.date.today().isoformat()
        }
        date_text = heading(fmt_date(picked["date"]), 18, expand=True)

        async def pick_date(e):
            def chosen_date(ev):
                picked["date"] = ev.control.value.date().isoformat()
                date_text.value = fmt_date(picked["date"])
                page.update()

            page.show_dialog(
                ft.DatePicker(
                    value=datetime.date.fromisoformat(picked["date"]),
                    first_date=datetime.datetime(2020, 1, 1),
                    last_date=datetime.datetime(2100, 12, 31),
                    on_change=chosen_date,
                )
            )

        total = ft.TextField(keyboard_type=ft.KeyboardType.NUMBER, **field_style())
        if expense:
            own_sum = sum(expense.get("base", []))
            if expense["cents"] != own_sum:
                total.value = money(expense["cents"])
        payer = ft.Dropdown(
            label="¿Quién pagó la cuenta?",
            expand=True,
            value=str(expense["payer"] or "each") if expense else None,
            **field_style(),
        )
        rows = []  # (casilla, monto) por persona
        people_column = ft.Column(spacing=8)
        running = money_text("", 16)
        error = ft.Text(color=ft.Colors.ERROR, size=16, font_family="OutfitBold")

        def refresh(e=None):
            own = mode["own"]
            mode_row.controls = [
                mode_button("Lo de cada uno", True),
                mode_button("Partes iguales", False),
            ]
            total.label = (
                "Total con ITBIS y propina (opcional)" if own else "Total de la cuenta"
            )
            for check, amount in rows:
                amount.visible = own
                amount.disabled = not check.value
            values = [parse_amount(a.value) or 0 for c, a in rows if c.value]
            running.value = f"Suma de consumos: {cash(sum(values))}" if own else ""

        def add_row(person, checked, value=""):
            check = ft.Checkbox(
                label=person["name"],
                data=person["id"],
                value=checked,
                expand=True,
                on_change=refresh,
            )
            amount = ft.TextField(
                label="Consumió",
                value=value,
                width=140,
                keyboard_type=ft.KeyboardType.NUMBER,
                on_change=refresh,
                **field_style(),
            )
            rows.append((check, amount))
            people_column.controls.append(ft.Row([check, amount]))
            payer.options = payer.options + [
                ft.DropdownOption(key=str(person["id"]), text=person["name"])
            ]

        payer.options = [
            ft.DropdownOption(key="each", text="Cada uno pagó lo suyo")
        ]
        before = {}
        if expense:
            amounts = expense.get("base") or [0] * len(expense["among"])
            before = dict(zip(expense["among"], amounts))
        for p in data["people"]:
            cents = before.get(p["id"])
            add_row(p, p["id"] in before, money(cents) if cents else "")

        new_name = ft.TextField(
            label="Otra persona", max_length=20, expand=True, **field_style()
        )

        async def add_here(e):
            person = await create_person(new_name)
            if person:
                add_row(person, True)
                refresh()

        new_name.on_submit = add_here
        async def store(e):
            text = clean_name(desc.value)
            chosen = [(c, a) for c, a in rows if c.value]
            own = mode["own"]
            amounts = [parse_amount(a.value) for c, a in chosen] if own else []
            cents = parse_amount(total.value)
            typed_total = bool((total.value or "").strip())
            if own and not typed_total and all(amounts):
                cents = sum(amounts)

            if not text:
                error.value = "Ponle un nombre a la salida"
            elif not chosen:
                error.value = "Marca quiénes participaron"
            elif own and not all(amounts):
                error.value = "Escribe lo que consumió cada persona marcada"
            elif cents is None:
                error.value = "Revisa el total de la cuenta"
            elif own and cents < sum(amounts):
                error.value = "El total no puede ser menor que la suma de consumos"
            elif not payer.value:
                error.value = "Elige quién pagó la cuenta"
            else:
                item = {
                    "id": expense["id"] if expense else new_id(),
                    "desc": text,
                    "cents": cents,
                    "payer": None if payer.value == "each" else int(payer.value),
                    "among": [c.data for c, a in chosen],
                    "date": picked["date"],
                }
                if own:
                    item["base"] = amounts
                if expense:
                    data["expenses"][data["expenses"].index(expense)] = item
                else:
                    data["expenses"].append(item)
                await save()
                close_form()

        refresh()
        page.bottom_appbar.visible = False
        body.controls = [
            title("Editar salida" if expense else "Nueva salida 🎉"),
            desc,
            ft.Row(
                [
                    date_text,
                    square_button(ft.Icons.CALENDAR_MONTH, "Cambiar fecha", pick_date),
                ]
            ),
            mode_row,
            title("¿Quiénes fueron?"),
            people_column,
            ft.Row(
                [
                    new_name,
                    square_button(ft.Icons.PERSON_ADD_ALT, "Añadir", add_here),
                ]
            ),
            running,
            total,
            ft.Row([payer]),
            error,
            button("Guardar salida", ft.Icons.CHECK, store),
            button("Cancelar", None, lambda e: close_form(), color=WHITE),
        ]
        page.update()

    async def delete_expense(expense):
        group = data
        index = group["expenses"].index(expense)
        group["expenses"].remove(expense)
        await save()
        render()
        undo_bar(
            f"«{expense['desc']}» borrada",
            lambda: group["expenses"].insert(index, expense),
        )

    def debts(expense):
        """Lo que cada persona le debe a quien pagó esa salida."""
        who = names()
        if expense.get("kind") == "payment":
            return []
        if expense["payer"] is None:
            return [f"{who[p]} pagó {cash(v)}" for p, v in shares(expense).items()]
        return [
            f"{who[p]} le debe {cash(v)}"
            for p, v in shares(expense).items()
            if p != expense["payer"] and v
        ]

    def paid_by(expense):
        who = names()
        if expense.get("kind") == "payment":
            return f"{who[expense['payer']]} le pagó a {who[expense['among'][0]]}"
        if expense["payer"] is None:
            return "Cada uno pagó lo suyo"
        return f"Pagó {who[expense['payer']]}"

    def pay_dialog(from_id=None, to_id=None, cents=None):
        def options():
            return [
                ft.DropdownOption(key=str(p["id"]), text=p["name"])
                for p in data["people"]
            ]

        payer = ft.Dropdown(
            label="¿Quién pagó?",
            expand=True,
            options=options(),
            value=str(from_id) if from_id else None,
            **field_style(),
        )
        receiver = ft.Dropdown(
            label="¿A quién?",
            expand=True,
            options=options(),
            value=str(to_id) if to_id else None,
            **field_style(),
        )
        amount = ft.TextField(
            label=f"Monto ({root['currency']})",
            value=money(cents) if cents else "",
            keyboard_type=ft.KeyboardType.NUMBER,
            **field_style(),
        )
        error = ft.Text(color=ft.Colors.ERROR, size=16, font_family="OutfitBold")

        async def store(e):
            value = parse_amount(amount.value)
            if not payer.value or not receiver.value:
                error.value = "Elige quién pagó y a quién"
            elif payer.value == receiver.value:
                error.value = "Deben ser dos personas distintas"
            elif value is None:
                error.value = "Revisa el monto"
            else:
                data["expenses"].append(
                    {
                        "id": new_id(),
                        "kind": "payment",
                        "desc": "Pago",
                        "cents": value,
                        "payer": int(payer.value),
                        "among": [int(receiver.value)],
                        "date": datetime.date.today().isoformat(),
                    }
                )
                page.pop_dialog()
                await save()
                render()
                return
            page.update()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=heading("Registrar un pago", 22),
                bgcolor=WHITE,
                shape=ft.RoundedRectangleBorder(radius=14, side=ft.BorderSide(3, BLACK)),
                content=ft.Column(
                    [ft.Row([payer]), ft.Row([receiver]), amount, error],
                    tight=True,
                    width=320,
                ),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton(
                        "Guardar", on_click=store, bgcolor=YELLOW, color=BLACK
                    ),
                ],
            )
        )

    def expenses_view():
        newest_first = sorted(
            data["expenses"], key=lambda x: (x.get("date", ""), x["id"]), reverse=True
        )

        def card_for(x):
            payment = x.get("kind") == "payment"
            return box(
                ft.Column(
                    [
                        ft.Row(
                            [
                                heading("💸 Pago" if payment else x["desc"], 20, expand=True),
                                square_button(
                                    ft.Icons.DELETE_OUTLINE,
                                    "Borrar",
                                    handler(delete_expense, x),
                                ),
                            ]
                        ),
                        money_text(cash(x["cents"]), 24),
                        heading(paid_by(x), 16),
                        *[ft.Text(line, size=16) for line in debts(x)],
                        ft.Text(fmt_date(x.get("date")), size=14, opacity=0.7),
                    ],
                    spacing=4,
                ),
                color=GREEN if payment else WHITE,
                on_click=None if payment else (lambda e, x=x: expense_form(x)),
            )

        rows = [card_for(x) for x in newest_first]
        return [
            title("Tus salidas"),
            button("Nueva salida", ft.Icons.ADD, lambda e: expense_form()),
            ft.Text("Toca una salida para editarla." if rows else ""),
            *(rows or [empty("🍕", "Aún no hay salidas")]),
        ]

    # ---------- Resumen ----------
    def summary():
        who = names()
        balance = balances(list(who), data["expenses"])
        lines = []
        for person, value in balance.items():
            if value > 0:
                state = f"le deben {cash(value)}"
            elif value < 0:
                state = f"debe {cash(-value)}"
            else:
                state = "está al día"
            lines.append(f"{who[person]}: {state}")
        transfers = [
            f"{who[d]} paga {cash(v)} a {who[c]}"
            for d, c, v in settle(balance)
        ]
        total = total_spent(data["expenses"])
        return total, lines, transfers or ["No hay pagos pendientes."]

    def summary_text():
        total, lines, transfers = summary()
        detail = []
        for x in data["expenses"]:
            if x.get("kind") == "payment":
                detail.append(f"• Pago: {paid_by(x)} {cash(x['cents'])}")
                continue
            detail.append(f"• {x['desc']}: {cash(x['cents'])} ({paid_by(x)})")
            detail += [f"   {line}" for line in debts(x)]
        return "\n".join(
            ["¿Quién paga qué? · " + data["name"], f"Total: {cash(total)}", "", *detail, "", "Saldos:"]
            + lines
            + ["", "Pagos:"]
            + transfers
        )

    async def copy(e):
        await ft.Clipboard().set(summary_text())
        page.show_dialog(ft.SnackBar(ft.Text("Resumen copiado")))

    async def share(e):
        await ft.Share().share_text(summary_text())

    async def clear_all():
        group = data
        old = (list(group["people"]), list(group["expenses"]))
        group["people"].clear()
        group["expenses"].clear()
        await save()
        render()

        def restore():
            group["people"][:], group["expenses"][:] = old

        undo_bar("Grupo vaciado", restore)

    def summary_view():
        if not data["expenses"]:
            return [title("Resumen"), empty("🧾", "Registra una salida para ver las cuentas")]
        total, lines, transfers = summary()
        who = names()
        balance = balances(list(who), data["expenses"])

        def balance_row(person, value):
            sign = "+" if value > 0 else "-" if value < 0 else ""
            amount = sign + cash(abs(value))
            color = GREEN if value > 0 else RED if value < 0 else WHITE
            return ft.Row(
                [
                    avatar(who[person]),
                    ft.Text(who[person], size=18, expand=True),
                    ft.Container(
                        money_text(amount, 15),
                        bgcolor=color,
                        border=border(),
                        border_radius=8,
                        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                    ),
                ]
            )

        def pending_rows(balance):
            todo = settle(balance)
            if not todo:
                return [ft.Text("No hay pagos pendientes.", size=17)]
            return [
                ft.Row(
                    [
                        ft.Text(
                            f"{who[d]} paga {cash(v)} a {who[c]}", size=17, expand=True
                        ),
                        square_button(
                            ft.Icons.CHECK,
                            "Marcar como pagado",
                            lambda e, d=d, c=c, v=v: pay_dialog(d, c, v),
                        ),
                    ]
                )
                for d, c, v in todo
            ]

        return [
            title("Resumen"),
            box(
                ft.Column(
                    [heading("TOTAL GASTADO", 14), money_text(cash(total), 30)],
                    spacing=2,
                ),
                color=YELLOW,
            ),
            box(
                ft.Column(
                    [
                        heading("Saldos", 20),
                        *[balance_row(p, v) for p, v in balance.items()],
                    ],
                    spacing=12,
                )
            ),
            box(
                ft.Column(
                    [
                        heading("Quién paga a quién", 20),
                        *pending_rows(balance),
                    ],
                    spacing=10,
                )
            ),
            button("Compartir", ft.Icons.IOS_SHARE, share),
            button("Copiar", ft.Icons.COPY, copy, color=WHITE),
            button(
                "Registrar un pago",
                ft.Icons.PAYMENTS_OUTLINED,
                lambda e: pay_dialog(),
                color=WHITE,
            ),
            ft.TextButton(
                "Vaciar este grupo",
                on_click=lambda e: confirm("¿Vaciar personas y salidas?", clear_all),
            ),
        ]

    # ---------- Ajustes y copia de seguridad ----------
    def backup_text():
        return json.dumps(root, ensure_ascii=False)

    async def copy_backup(e):
        await ft.Clipboard().set(backup_text())
        page.show_dialog(ft.SnackBar(ft.Text("Copia copiada. Pégala en un lugar seguro")))

    async def share_backup(e):
        await ft.Share().share_text(backup_text())

    def restore_dialog(e=None):
        box_text = ft.TextField(
            label="Pega aquí tu copia",
            multiline=True,
            min_lines=4,
            max_lines=6,
            **field_style(),
        )
        error = ft.Text(color=ft.Colors.ERROR, size=16, font_family="OutfitBold")

        async def restore(e):
            try:
                loaded = normalize(json.loads(box_text.value or ""))
            except ValueError:
                loaded = None
            if not loaded:
                error.value = "Esa copia no es válida"
                page.update()
                return
            nonlocal root, data
            old = root
            root = loaded
            data = current_group()
            page.pop_dialog()
            await save()
            render()

            def undo():
                nonlocal root, data
                root = old
                data = current_group()

            undo_bar("Copia restaurada", undo)

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=heading("Restaurar copia", 22),
                bgcolor=WHITE,
                shape=ft.RoundedRectangleBorder(radius=14, side=ft.BorderSide(3, BLACK)),
                content=ft.Column(
                    [
                        ft.Text("Esto reemplaza todos los datos actuales."),
                        box_text,
                        error,
                    ],
                    tight=True,
                    width=320,
                ),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton(
                        "Restaurar", on_click=restore, bgcolor=YELLOW, color=BLACK
                    ),
                ],
            )
        )

    def settings(e):
        async def choose(e):
            root["currency"] = e.control.value
            await save()
            page.pop_dialog()
            if page.bottom_appbar.visible:
                render()

        def open_restore(e):
            page.pop_dialog()
            restore_dialog()

        page.show_dialog(
            ft.AlertDialog(
                title=heading("Ajustes", 24),
                scrollable=True,
                bgcolor=WHITE,
                shape=ft.RoundedRectangleBorder(radius=14, side=ft.BorderSide(3, BLACK)),
                content=ft.Column(
                    [
                        heading("Moneda", 18),
                        ft.RadioGroup(
                            value=root["currency"],
                            on_change=choose,
                            content=ft.Column(
                                [
                                    ft.Radio(value=code, label=f"{code}  {label}")
                                    for code, label in CURRENCIES.items()
                                ],
                                spacing=0,
                            ),
                        ),
                        heading("Copia de seguridad", 18),
                        ft.Text("Si borras la app, tus datos se pierden. Guarda una copia."),
                        button("Compartir copia", ft.Icons.IOS_SHARE, share_backup),
                        button("Copiar copia", ft.Icons.COPY, copy_backup, color=WHITE),
                        button(
                            "Restaurar copia",
                            ft.Icons.RESTORE,
                            open_restore,
                            color=WHITE,
                        ),
                    ],
                    tight=True,
                    width=320,
                ),
                actions=[
                    ft.TextButton("Cerrar", on_click=lambda e: page.pop_dialog())
                ],
            )
        )

    def groups_dialog(e=None):
        new = ft.TextField(
            label="Nuevo grupo", max_length=20, expand=True, **field_style()
        )

        def switcher(group_id):
            async def switch(e):
                page.pop_dialog()
                select_group(group_id)
                await save()
                render()

            return switch

        async def add_group(e):
            name = clean_name(new.value)
            if not name:
                new.error = "Escribe un nombre"
            elif name_key(name) in {name_key(g["name"]) for g in root["groups"]}:
                new.error = "Ese grupo ya existe"
            else:
                group = new_group(root["next_group"], name)
                root["next_group"] += 1
                root["groups"].append(group)
                page.pop_dialog()
                select_group(group["id"])
                await save()
                render()
                return
            page.update()

        new.on_submit = add_group

        async def delete_group():
            page.pop_dialog()
            group = data
            index = root["groups"].index(group)
            root["groups"].remove(group)
            select_group(root["groups"][max(0, index - 1)]["id"])
            await save()
            render()

            def restore():
                root["groups"].insert(index, group)
                select_group(group["id"])

            undo_bar(f"Grupo «{group['name']}» borrado", restore)

        rows = [
            button(
                g["name"],
                ft.Icons.CHECK if g["id"] == root["current"] else None,
                switcher(g["id"]),
                color=YELLOW if g["id"] == root["current"] else WHITE,
            )
            for g in root["groups"]
        ]
        extra = []
        if len(root["groups"]) > 1:
            extra = [
                ft.TextButton(
                    "Borrar este grupo",
                    on_click=lambda e: confirm(
                        f"¿Borrar «{data['name']}» y todas sus salidas?", delete_group
                    ),
                )
            ]
        page.show_dialog(
            ft.AlertDialog(
                title=heading("Tus grupos", 24),
                scrollable=True,
                bgcolor=WHITE,
                shape=ft.RoundedRectangleBorder(radius=14, side=ft.BorderSide(3, BLACK)),
                content=ft.Column(
                    [
                        *rows,
                        ft.Row(
                            [
                                new,
                                square_button(ft.Icons.ADD, "Crear grupo", add_group),
                            ]
                        ),
                        *extra,
                    ],
                    tight=True,
                    width=320,
                ),
                actions=[
                    ft.TextButton("Cerrar", on_click=lambda e: page.pop_dialog())
                ],
            )
        )

    def appbar_title():
        return ft.Container(
            content=ft.Row(
                [
                    heading(
                        data["name"], 22, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS
                    ),
                    ft.Icon(ft.Icons.ARROW_DROP_DOWN, color=BLACK),
                ],
                spacing=2,
                tight=True,
            ),
            on_click=groups_dialog,
            width=240,
            padding=ft.Padding.symmetric(vertical=8),
        )

    page.appbar = ft.AppBar(
        title=appbar_title(),
        bgcolor=YELLOW,
        color=BLACK,
        shape=ft.RoundedRectangleBorder(radius=0, side=ft.BorderSide(3, BLACK)),
        actions=[
            square_button(ft.Icons.SETTINGS_OUTLINED, "Ajustes", settings),
            ft.Container(width=14),
        ],
    )

    # ---------- Navegación ----------
    views = [people_view, expenses_view, summary_view]
    current = {"tab": 0}

    def go(tab):
        current["tab"] = tab
        render()

    def render():
        body.controls = views[current["tab"]]()
        page.appbar.title = appbar_title()
        page.bottom_appbar.content = nav_bar(current["tab"], go)
        page.update()

    page.bottom_appbar = ft.BottomAppBar(bgcolor=PAPER, height=92, padding=8)
    page.add(ft.SafeArea(expand=True, content=body))
    render()


ft.run(main)
