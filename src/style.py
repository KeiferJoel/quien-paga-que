"""Estilo neo-brutalista: bordes negros, sombras duras y colores fuertes."""

import flet as ft

BLACK = "#111111"
WHITE = "#FFFFFF"
PAPER = "#FFFDF3"
YELLOW = "#FFE814"
GREEN = "#B6F23C"
RED = "#FF8A80"
AVATAR_COLORS = [YELLOW, "#7DB7FF", GREEN, "#FF9ECF", "#FFB266"]

FONTS = {
    "Outfit": "fonts/Outfit-Regular.ttf",
    "OutfitBold": "fonts/Outfit-Bold.ttf",
    "Mono": "fonts/SpaceMono-Bold.ttf",
}


def apply_theme(page):
    page.fonts = FONTS
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(
        font_family="Outfit",
        color_scheme=ft.ColorScheme(
            primary=BLACK,
            on_primary=YELLOW,
            surface=PAPER,
            on_surface=BLACK,
            on_surface_variant=BLACK,
            outline=BLACK,
        ),
    )
    page.bgcolor = PAPER
    page.padding = 0


def border(width=2):
    return ft.Border.all(width, BLACK)


def shadow(size=4):
    return ft.BoxShadow(color=BLACK, blur_radius=0, offset=ft.Offset(size, size))


def heading(text, size, **kwargs):
    return ft.Text(text, size=size, font_family="OutfitBold", color=BLACK, **kwargs)


def title(text):
    return heading(text, 28)


def money_text(text, size):
    return ft.Text(text, size=size, font_family="Mono", color=BLACK)


def box(content, color=WHITE, on_click=None):
    return ft.Container(
        content=content,
        bgcolor=color,
        border=border(),
        border_radius=12,
        shadow=shadow(),
        padding=14,
        margin=ft.Margin(right=4, bottom=4),
        on_click=on_click,
    )


def button(text, icon, on_click, color=YELLOW, expand=False):
    return ft.Container(
        content=ft.FilledButton(
            text,
            icon=icon,
            on_click=on_click,
            height=56,
            style=ft.ButtonStyle(
                bgcolor=color,
                color=BLACK,
                icon_color=BLACK,
                side=ft.BorderSide(2.5, BLACK),
                shape=ft.RoundedRectangleBorder(radius=10),
                text_style=ft.TextStyle(size=17, font_family="OutfitBold"),
            ),
        ),
        border_radius=10,
        shadow=shadow(),
        margin=ft.Margin(right=4, bottom=4),
        expand=expand,
    )


def square_button(icon, tooltip, on_click):
    return ft.IconButton(
        icon,
        tooltip=tooltip,
        on_click=on_click,
        icon_color=BLACK,
        style=ft.ButtonStyle(
            bgcolor=WHITE,
            side=ft.BorderSide(2, BLACK),
            shape=ft.RoundedRectangleBorder(radius=8),
        ),
    )


def avatar(name):
    return ft.Container(
        content=heading(name[:1].upper(), 20),
        width=44,
        height=44,
        alignment=ft.Alignment.CENTER,
        bgcolor=AVATAR_COLORS[sum(map(ord, name)) % len(AVATAR_COLORS)],
        border=border(),
        border_radius=8,
    )


def empty(emoji, text):
    return box(
        ft.Column(
            [
                ft.Text(emoji, size=52),
                ft.Text(text, size=18, text_align=ft.TextAlign.CENTER),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
    )


def field_style():
    def outline(width):
        return ft.OutlineInputBorder(
            side=ft.BorderSide(width, BLACK), border_radius=10
        )

    return {
        "border": {
            ft.ControlState.FOCUSED: outline(3),
            ft.ControlState.DEFAULT: outline(2),
        },
        "filled": True,
        "fill_color": WHITE,
    }


def nav_bar(selected, go):
    items = [
        (ft.Icons.PEOPLE_OUTLINE, "Personas"),
        (ft.Icons.RECEIPT_LONG_OUTLINED, "Salidas"),
        (ft.Icons.BAR_CHART, "Resumen"),
    ]

    def item(index, icon, label):
        active = index == selected
        color = YELLOW if active else BLACK
        return ft.Container(
            content=ft.Column(
                [ft.Icon(icon, color=color), ft.Text(label, color=color, size=13)],
                spacing=0,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=BLACK if active else None,
            border_radius=10,
            expand=True,
            height=60,
            ink=True,
            on_click=lambda e: go(index),
        )

    return ft.Row([item(i, *data) for i, data in enumerate(items)])
