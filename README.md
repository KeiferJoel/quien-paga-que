# ¿Quién paga qué?

Aplicación móvil para **dividir gastos en grupo** de forma simple: salidas con amigos, viajes, casa compartida. Funciona **sin internet y sin crear cuenta**; todos los datos se guardan en el teléfono.

Hecha con **Python y [Flet](https://flet.dev)** (Flutter), con interfaz en español y estilo *neo-brutalism*.

<!--
## Capturas

<p>
  <img src="docs/personas.png" width="220">
  <img src="docs/salidas.png" width="220">
  <img src="docs/resumen.png" width="220">
</p>
-->

## Funciones

- **Grupos**: varios grupos independientes (por ejemplo "Viaje" y "Apartamento").
- **Personas**: agregar y borrar participantes, sin nombres repetidos (ignora mayúsculas y tildes).
- **Salidas**: cada persona anota lo que consumió; si la cuenta trae ITBIS o propina, la diferencia se reparte en proporción. También hay división en partes iguales y la opción "cada uno pagó lo suyo".
- **Saldos**: cuánto debe o le deben a cada persona.
- **Pagos mínimos**: calcula quién le paga a quién con pocas transferencias (máximo personas − 1).
- **Registrar pagos**: marca una deuda como pagada, total o parcial.
- **Compartir o copiar** el resumen, por ejemplo para WhatsApp.
- **Deshacer** al borrar, **fecha** en cada salida y **copia de seguridad** que se puede restaurar.
- **Moneda configurable** (RD$, US$, €, y otras).

## Detalles técnicos

- **Dinero en centavos enteros**: se evitan los errores de redondeo de los decimales. Los centavos sobrantes se reparten por turnos, de modo que la suma siempre cuadra exactamente.
- **Lógica separada de la interfaz** (`src/logic.py`), con pruebas automáticas.
- **Validación de datos** al cargar y al restaurar copias: los datos dañados no hacen fallar la app.
- **Almacenamiento local** con `SharedPreferences`, sin servidores.

```
src/
  main.py     pantallas y navegación
  style.py    estilo neo-brutalist (colores, bordes, botones)
  logic.py    cálculos de dinero y validaciones
  assets/     icono y fuentes
tests/        pruebas de la lógica
```

## Cómo ejecutarla

Necesitas [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/KeiferJoel/quien-paga-que.git
cd quien-paga-que
uv run flet run            # ventana en la computadora
uv run flet run --android  # probar en un celular con la app Flet
```

Pruebas:

```bash
uv run pytest
```

## Privacidad

La app no recopila ni envía datos. Todo permanece en tu dispositivo.

## Hoja de ruta

- Compartir el resumen como imagen
- Modo oscuro
- Pantalla de bienvenida
- Versión para iPhone en App Store

## Créditos y licencia

Código bajo licencia [MIT](LICENSE).
Las fuentes [Outfit](https://fonts.google.com/specimen/Outfit) y [Space Mono](https://fonts.google.com/specimen/Space+Mono) usan la licencia SIL Open Font License (en `src/assets/fonts`).
