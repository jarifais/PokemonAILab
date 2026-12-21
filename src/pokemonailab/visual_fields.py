"""Localización de campos por rótulos y geometría visible de la edición española."""

import re
from dataclasses import dataclass

import numpy as np

from .emulators import ScreenFrame
from .perception import Scene
from .visual_entities import Box, SpanishGlyphReader, luma
from .visual_windows import ITEM_LIST, PC_QUANTITY, SHOP_QUANTITY


@dataclass(frozen=True, slots=True)
class DialogueReading:
    lines: tuple[tuple[Box, str], ...] = ()
    continuation: Box | None = None


def _dialogue_layout(frame, offset) -> tuple[tuple[Box, Box], Box | None]:
    dx, dy = offset
    last = Box(144 + dx, 128 + dy, 8, 8)
    dark = luma(frame, region=last) < 128
    # Dos filas anchas seguidas de tres que se estrechan simétricamente.
    arrow = dark.sum() == 23 and dark[1:3, :7].all() and all(
        dark[2 + inset, inset:7-inset].all() for inset in range(1, 4)
    )
    regions = (Box(8 + dx, 112 + dy, 144, 8), Box(8 + dx, 128 + dy, 136 if arrow else 144, 8))
    return regions, last if arrow else None


def dialogue_regions(frame, offset=(0, 0)) -> tuple[Box, Box]:
    """Devuelve las dos líneas de texto sin la flecha de avance."""
    return _dialogue_layout(frame, offset)[0]


def read_dialogue(frame, ocr, offset=(0, 0)) -> DialogueReading:
    """Localiza la flecha por píxeles y lee cada línea una sola vez si hay OCR."""
    if (frame.width, frame.height) != (160, 144):
        return DialogueReading()
    regions, continuation = _dialogue_layout(frame, offset)
    lines = tuple((box, ocr.read(frame, box)) for box in regions) if ocr is not None else ()
    return DialogueReading(lines, continuation)


def _dialogue_case(frame, ocr, box, line):
    """Interpreta la eñe compartida sólo dentro de una palabra en minúsculas."""
    if "Ñ" not in line or not isinstance(ocr, SpanishGlyphReader):
        return line
    result = list(line)
    for match in re.finditer(r"[\w�]+", line):
        word = match.group()
        if not word.isalpha() or word.count("Ñ") != 1:
            continue
        left, _, right = word.partition("Ñ")
        if not (left.islower() and right.islower()):
            continue
        index = match.start() + len(left)
        if ocr.is_shared_enye(frame, Box(box.x + 8 * index, box.y, 8, 8)):
            result[index] = "ñ"
    return "".join(result)


def _shifted_battle_name(frame, ocr, x, y):
    """Busca una única alineación exacta a menos de una celda del nombre."""
    left = max(0, x - 7)
    right = min(frame.width - 80, x + 7)
    ink = luma(frame, region=Box(left, y, right - left + 80, 8)) < 128
    match = None
    for start in range(left, right + 1):
        # Un recorte parcial podría reconocer sólo el principio o el final.
        if start == x or ink[:, :start - left].any() or ink[:, start - left + 80:].any():
            continue
        box = Box(start, y, 80, 8)
        name = ocr.read(frame, box, max_errors=0)
        if name and name[0].isalpha() and "�" not in name:
            if match is not None:
                return None
            match = (box, name)
    return match


def split_opponent_level(frame, ocr, dx: int) -> int | None:
    """Busca un único valor exacto si el desplazamiento empieza dentro del nivel."""
    if not 0 < abs(dx) < 8 or (frame.width, frame.height) != (160, 144):
        return None
    # La fila del nombre aún debe estar en su posición original y la barra
    # ya se ha desplazado. No se buscan otros desplazamientos ni se toleran
    # errores de glifo al probar el punto de cambio entre ambas posiciones.
    name = ocr.read(frame, Box(8, 0, 80, 8), max_errors=0)
    if not name or not name[0].isalpha() or "�" in name:
        return None
    if ocr.read_integer(frame, Box(40, 8, 16, 8), minimum=1, maximum=100) is not None:
        return None
    pixels = np.frombuffer(frame.rgb, dtype=np.uint8).reshape(144, 160, 3)
    band = pixels[8:16, 40 + min(dx, 0):56 + max(dx, 0)]
    top, bottom = max(-dx, 0), max(dx, 0)
    values = set()
    for cut in range(1, 8):
        # Conservar toda la tinta del campo, incluidas las decenas.
        upper, lower = band[:cut], band[cut:]
        if any((part[:, :x] < 128).any() or (part[:, x+16:] < 128).any()
               for part, x in ((upper, top), (lower, bottom))):
            continue
        rgb = upper[:, top:top+16].tobytes() + lower[:, bottom:bottom+16].tobytes()
        sample = ScreenFrame(frame.frame_number, 16, 8, rgb)
        value = ocr.read_integer(sample, Box(0, 0, 16, 8), minimum=1, maximum=100)
        if value is not None:
            values.add(value)
    return next(iter(values)) if len(values) == 1 else None


def locate_fields(frame, scene, ocr, *, dialogue: bool | DialogueReading, moves, windows,
                  hud_offset=(0, 0), dialogue_offset=(0, 0), player_status: bool = False,
                  health_bars=()):
    numeric = []
    text = []
    if (frame.width, frame.height) != (160, 144):
        return numeric, text

    def read(x, y, width):
        return ocr.read(frame, Box(x, y, width, 8))

    def number(name, x, y, width, maximum=999):
        numeric.append((name, Box(x, y, width, 8), maximum))

    def quantity_marker(x, y):
        # Los catálogos anteriores leían el signo como una «x» por tolerancia.
        if isinstance(ocr, SpanishGlyphReader) and ocr.has_reference("×"):
            return ocr.read(frame, Box(x, y, 8, 8), max_errors=0) == "×"
        return read(x, y, 8) in ("x", "X", "×")

    def health_points(slash_x, y):
        if read(slash_x, y, 8) != "/":
            return
        # Cada lado reserva tres celdas, alineadas a la derecha. Si hay
        # tinta en las centenas, el OCR exacto debe comprobarlas también.
        for field, start in (("ps_actual", slash_x - 24), ("ps_maximo", slash_x + 8)):
            hundreds = luma(frame, region=Box(start, y, 8, 8)) < 128
            if hundreds.any():
                number(field, start, y, 24)
            else:
                number(field, start + 8, y, 16)

    def word(name, x, y, width):
        box = Box(x, y, width, 8)
        value = ocr.read(frame, box).strip()
        if value and value != "-":
            text.append((name, box, value))

    if dialogue is True:
        dialogue = read_dialogue(frame, ocr, dialogue_offset)
    if isinstance(dialogue, DialogueReading):
        for box, line in dialogue.lines:
            value = _dialogue_case(frame, ocr, box, line).strip()
            if value and value != "-":
                text.append(("dialogo", box, value))

    if scene is Scene.BATTLE:
        dx, dy = hud_offset
        for x, y, level_x, bar_x, status in (
            (8 + dx, dy, 40 + dx, 31 + dx, False),
            (80 + dx, 56 + dy, 120 + dx, 95 + dx, player_status),
        ):
            # Un golpe puede desplazar el nombre sin mover la fila del nivel.
            name = None
            if y >= 0 and x + 80 <= frame.width:
                box = Box(x, y, 80, 8)
                value = ocr.read(frame, box).strip()
                if value and value[0].isalpha():
                    name = (box, value)
                elif Box(bar_x, y + 18, 50, 4) not in health_bars:
                    continue
                elif "�" in value:
                    name = _shifted_battle_name(frame, ocr, x, y)
            # El estado alterado sustituye al nivel, pero el nombre sigue visible.
            if not status and read(level_x - 8, y + 8, 8) not in ("�", ":"):
                continue
            if name is not None:
                text.append(("nombre", *name))
            if not status:
                number("nivel", level_x, y + 8, 16, 100)
        health_points(112 + dx, 80 + dy)
        if moves:
            for y in range(104, 129, 8):
                word("movimiento", 48, y, 104)
            if read(56, 88, 8) == "/":
                number("pp", 40, 88, 16, 99)
                number("pp", 64, 88, 16, 99)
    if scene is Scene.MENU:
        stats = read(72, 48, 48) == "ESTADO" and read(8, 72, 48) == "ATAQUE"
        experience = read(72, 24, 80) == "PUNTOS EXP"
        if stats or experience:
            word("nombre", 72, 8, 80)
        if stats:
            number("nivel", 120, 16, 16, 100)
            health_points(120, 32)
            for label, y in (("ataque", 72), ("defensa", 88), ("velocidad", 104), ("especial", 120)):
                number(label, 48, y + 8, 24)
        if experience:
            number("experiencia", 104, 32, 48, 999999)
            for y in (72, 88, 104, 120):
                if read(128, y + 8, 8) == "/":
                    word("movimiento", 16, y, 80)
                    number("pp", 112, y + 8, 16, 99)
                    number("pp", 136, y + 8, 16, 99)
    if scene in (Scene.MAP, Scene.MENU) and read(16, 32, 40) == "DIN./" and read(56, 72, 64) == "MEDALLAS":
        # Si conocemos el símbolo, una cifra dañada no puede ocupar su lugar.
        if isinstance(ocr, SpanishGlyphReader) and ocr.has_reference("₽"):
            balance = ocr.read(frame, Box(64, 32, 56, 8), max_errors=0)
            valid = re.fullmatch(r" *[0-9]+₽", balance)
        else:
            balance = read(64, 32, 56)
            valid = re.fullmatch(r" *[0-9]+[^0-9]", balance)
        if valid:
            number("dinero", 64, 32, (len(balance) - 1) * 8, 999999)
    if PC_QUANTITY in windows:
        # La lista queda inactiva aunque el signo del selector sea ilegible.
        if quantity_marker(128, 80):
            number("cantidad", 136, 80, 16, 99)
    elif ITEM_LIST in windows and read(8, 128, 64).lower() == "retirar?":
        for y in range(40, 81, 16):
            if quantity_marker(112, y):
                number("cantidad", 120, y, 16, 99)
                word("nombre", 48, y - 8, 64)
    if read(104, 0, 32) == "DIN." and read(16, 8, 56) == "COMPRAR":
        number("dinero", 96, 8, 48, 999999)
        if SHOP_QUANTITY in windows and quantity_marker(64, 80):
            number("cantidad", 72, 80, 16, 99)
    return numeric, text
