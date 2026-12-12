"""Localización de campos por rótulos y geometría visible de la edición española."""

from .perception import Scene
from .visual_entities import Box


def locate_fields(frame, scene, ocr, *, dialogue, moves, windows):
    numeric = []
    text = []
    if (frame.width, frame.height) != (160, 144):
        return numeric, text

    def read(x, y, width):
        return ocr.read(frame, Box(x, y, width, 8))

    def number(name, x, y, width, maximum=999):
        numeric.append((name, Box(x, y, width, 8), maximum))

    def word(name, x, y, width):
        box = Box(x, y, width, 8)
        value = ocr.read(frame, box).strip()
        if value and value != "-":
            text.append((name, box, value))

    if dialogue:
        for y in (112, 128):
            word("dialogo", 8, y, 144)

    if scene is Scene.BATTLE:
        for name_x, name_y, level_x, level_y in ((8, 0, 40, 8), (80, 56, 120, 64)):
            name = read(name_x, name_y, 80).strip()
            if name and name[0].isalpha() and read(level_x - 8, level_y, 8) in ("�", ":"):
                word("nombre", name_x, name_y, 80)
                number("nivel", level_x, level_y, 16, 100)
        if read(112, 80, 8) == "/":
            number("ps_actual", 96, 80, 16)
            number("ps_maximo", 128, 80, 16)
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
            if read(120, 32, 8) == "/":
                number("ps_actual", 104, 32, 16)
                number("ps_maximo", 136, 32, 16)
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
        # El símbolo monetario queda fuera de las celdas que se pasan al OCR exacto.
        digits = read(64, 32, 56)
        length = len(digits) - len(digits.lstrip(" "))
        while length < len(digits) and digits[length].isascii() and digits[length].isdigit():
            length += 1
        if length and len(digits[length:]) == 1:
            number("dinero", 64, 32, length * 8, 999999)
    if Box(32, 16, 128, 88) in windows and read(8, 128, 64).lower() == "retirar?":
        for y in range(40, 81, 16):
            if read(112, y, 8).lower() == "x":
                number("cantidad", 120, y, 16, 99)
                word("nombre", 48, y - 8, 64)
    if Box(120, 72, 40, 24) in windows:
        if read(128, 80, 8).lower() == "x":
            number("cantidad", 136, 80, 16, 99)
    if read(104, 0, 32) == "DIN." and read(16, 8, 56) == "COMPRAR":
        number("dinero", 96, 8, 48, 999999)
        if Box(56, 72, 104, 24) in windows and read(64, 80, 8).lower() == "x":
            number("cantidad", 72, 80, 16, 99)
    return numeric, text
