"""Reconoce recuadros y barras visibles en la pantalla de Game Boy."""

import numpy as np

from .emulators import ScreenFrame
from .perception import Observation, Scene
from .visual_entities import Box, luma


MOVE_INFO = Box(0, 64, 88, 40)
MOVE_LIST = Box(32, 96, 128, 48)
COMMAND_PANEL = Box(64, 96, 96, 48)
ITEM_LIST = Box(32, 16, 128, 88)
PC_QUANTITY = Box(120, 72, 40, 24)
SHOP_QUANTITY = Box(56, 72, 104, 24)


class WindowGeometry:
    """Usa cuatro esquinas calibradas en una captura privada."""

    def __init__(self, example: ScreenFrame, box: Box):
        pixels = box.crop(luma(example)) < 128
        if min(pixels.shape) < 16:
            raise ValueError("El recuadro de calibración debe medir al menos 16 × 16.")
        self._corners = np.array([
            pixels[1:7, 1:7], pixels[1:7, -7:-1],
            pixels[-7:-1, 1:7], pixels[-7:-1, -7:-1],
        ])
        self._top_edge = pixels[1:7, 9:15].copy() if box.width >= 24 else None
        self._left_edge = pixels[8:16, :8].copy() if box.height >= 24 else None
        self._right_edge = pixels[8:16, -8:].copy() if box.height >= 24 else None
        # Comparar sólo el interior de las celdas que usa locate.
        self.repeated_texture = False
        if box.width % 8 == box.height % 8 == 0:
            tiles = pixels.reshape(box.height // 8, 8, box.width // 8, 8).transpose(0, 2, 1, 3)
            self.repeated_texture = bool(np.all(tiles[:, :, 1:7, 1:7] == self._corners[0]))

    @property
    def has_corner_contrast(self) -> bool:
        """Al menos una esquina debe contener tanto tinta como fondo."""
        return bool(np.any(self._corners != self._corners[:, :1, :1]))

    def partial_commands(self, frame: ScreenFrame) -> bool:
        """Comprueba el divisor del panel de órdenes cuando falta una esquina interior."""
        edge = self._left_edge
        if (frame.width, frame.height) != (160, 144) or edge is None or not self.usable:
            return False
        if not edge.any(axis=1).all() or edge.all(axis=1).any():
            return False
        panel = luma(frame, region=COMMAND_PANEL) < 128
        if not np.all(panel[8:-8, :8].reshape(4, 8, 8) == edge):
            return False
        # El marco exterior puede seguir pareciendo un diálogo. Exigir tres
        # esquinas intactas y una celda en blanco en el extremo restante.
        upper = panel[:8, :8]
        lower = panel[-8:, :8]
        return (
            np.array_equal(panel[1:7, -7:-1], self._corners[1])
            and np.array_equal(panel[-7:-1, -7:-1], self._corners[3])
            and ((not upper.any() and np.array_equal(lower[1:7, 1:7], self._corners[2]))
                 or (not lower.any() and np.array_equal(upper[1:7, 1:7], self._corners[0])))
        )

    def shifted_dialogue(self, frame: ScreenFrame, dx: int, dy: int) -> Box | None:
        """Comprueba el marco visible en la posición indicada por las dos barras."""
        if (frame.width, frame.height) != (160, 144) or self._top_edge is None or not self.usable:
            return None
        if not 1 <= abs(dx) + abs(dy) <= 8 or (dx and dy):
            return None
        pixels = luma(frame) < 128
        # La división de un panel de órdenes rompe el borde horizontal continuo.
        edge = pixels[97+dy:103+dy, 8+dx:152+dx].reshape(6, 18, 8)
        if not np.all(edge[:, :, 1:7] == self._top_edge[:, None, :]):
            return None
        # Al desplazarse en un solo eje quedan al menos dos esquinas completas.
        for corner, (x, y) in zip(self._corners, ((1, 97), (153, 97), (1, 137), (153, 137))):
            x += dx
            y += dy
            left, top = max(x, 0), max(y, 0)
            right, bottom = min(x + 6, 160), min(y + 6, 144)
            if left < right and top < bottom:
                visible = corner[top-y:bottom-y, left-x:right-x]
                if not np.array_equal(pixels[top:bottom, left:right], visible):
                    return None
        return Box(max(dx, 0), 96 + dy, 160 - abs(dx), 48 - max(dy, 0))

    @property
    def usable(self) -> bool:
        return self.has_corner_contrast and not self.repeated_texture

    def locate(self, frame: ScreenFrame) -> list[Box]:
        if not self.usable or frame.width % 8 or frame.height % 8:
            return []
        width, height = frame.width // 8, frame.height // 8
        tiles = (luma(frame) < 128).reshape(height, 8, width, 8).transpose(0, 2, 1, 3)
        matches = np.all(tiles[None, :, :, 1:7, 1:7] == self._corners[:, None, None], axis=(3, 4))
        if matches.all():
            return []
        boxes = []
        for top, left in np.argwhere(matches[0]):
            for right in np.flatnonzero(matches[1, top, left+1:]) + left + 1:
                bottoms = np.flatnonzero(matches[2, top+1:, left] & matches[3, top+1:, right])
                for bottom in bottoms + top + 1:
                    boxes.append(Box(int(left*8), int(top*8), int((right-left+1)*8),
                                     int((bottom-top+1)*8)))
        # Las dos ventanas de la tienda y el diálogo aportan entre los tres
        # las cuatro esquinas de un supuesto marco de pantalla completa.
        full = Box(0, 0, 160, 144)
        shop = Box(0, 0, 88, 56)
        money = Box(88, 0, 72, 24)
        dialogue = Box(0, 96, 160, 48)
        if set(boxes) == {full, shop, money, dialogue}:
            gap = tiles[shop.height // 8:dialogue.y // 8]
            edges = ((0, self._left_edge), (-1, self._right_edge))
            if all(edge is not None and edge.any() and not edge.all()
                   and not np.any(np.all(gap[:, side] == edge, axis=(1, 2))) for side, edge in edges):
                boxes.remove(full)
        # La lista del PC cubre parte del borde superior del diálogo, incluida
        # su esquina derecha. Comprobar el resto del marco antes de recuperarlo.
        if ((width, height) == (20, 18) and ITEM_LIST in boxes
                and all(box not in boxes for box in (full, dialogue, SHOP_QUANTITY, PC_QUANTITY))
                and all(edge is not None and edge.any() and not edge.all()
                        for edge in (self._top_edge, self._left_edge, self._right_edge))):
            top = dialogue.y // 8
            exposed = ITEM_LIST.x // 8
            if (matches[0, top, 0] and matches[2, -1, 0] and matches[3, -1, -1]
                    and np.all(tiles[top, 1:exposed, 1:7, 1:7] == self._top_edge)
                    and np.all(tiles[-1, 1:-1, 1:7, 1:7] == self._top_edge)
                    and np.all(tiles[top+1:-1, 0] == self._left_edge)
                    and np.all(tiles[top+1:-1, -1] == self._right_edge)):
                boxes.append(dialogue)
        # El panel de tipo y PP tapa la esquina superior izquierda de la lista.
        # Exigimos las otras tres y todo el tramo superior que queda a la vista.
        if ((width, height) == (20, 18) and MOVE_INFO in boxes and MOVE_LIST not in boxes
                and self._top_edge is not None and self._top_edge.any()):
            top, left = MOVE_LIST.y // 8, MOVE_LIST.x // 8
            exposed = (MOVE_INFO.x + MOVE_INFO.width) // 8
            if (matches[1, top, -1] and matches[2, -1, left] and matches[3, -1, -1]
                    and np.all(tiles[top, exposed:-1, 1:7, 1:7] == self._top_edge)):
                boxes.append(MOVE_LIST)
        return boxes


def battle_team_option(frame: ScreenFrame) -> Box | None:
    """Localiza el símbolo de dos celdas dentro del menú de órdenes confirmado."""
    box = Box(128, 112, 16, 8)
    ink = luma(frame, region=box) < 128
    left, right = np.hsplit(ink, 2)
    if np.array_equal(left, right):
        return None
    for cell in (left, right):
        if cell.mean() > 0.5 or cell.any(axis=0).sum() < 4 or cell.any(axis=1).sum() < 4:
            return None
    return box


def stats_health_bar(frame: ScreenFrame) -> Box | None:
    """Localiza la barra de PS de la ficha sin depender del OCR ni del HUD de combate."""
    if (frame.width, frame.height) != (160, 144):
        return None
    box = Box(103, 26, 50, 4)
    patch = luma(frame, region=Box(box.x, box.y - 1, box.width, box.height + 2))
    # Márgenes y esquinas claros, dos bordes largos y dos extremos cerrados.
    if (patch[[0, -1]].min() < 204 or patch[[1, -2]][:, [0, -1]].min() < 204
            or patch[[1, -2], 1:-1].max() >= 42 or patch[2:4, [0, -1]].max() >= 42):
        return None
    # Las dos filas de relleno deben coincidir y avanzar desde la izquierda.
    upper, lower = patch[2:4, 1:-1]
    if not np.array_equal(upper, lower) or upper.min() < 42:
        return None
    filled = upper < 204
    if np.any(filled[1:] & ~filled[:-1]):
        return None
    return box


def battle_health_bars(frame: ScreenFrame, *, scan_shift: bool = False) -> list[Box]:
    """Busca la geometría del HUD de combate de Pokémon Rojo en sus dos posiciones."""
    if (frame.width, frame.height) != (160, 144):
        return []
    dark = luma(frame) < 128
    anchors = ((31, 18), (95, 74))

    def visible(x, y, rail, sides):
        return (
            dark[y, x+1:x+49].mean() >= rail and dark[y+3, x+1:x+49].mean() >= rail
            and dark[y+1:y+3, (x, x+49)].sum() >= sides
            and (~dark[y-1, x+1:x+49]).mean() >= 0.8
            and (~dark[y+4, x+1:x+49]).mean() >= 0.8
        )

    result = [Box(x, y, 50, 4) for x, y in anchors if visible(x, y, 1, 4)]
    if len(result) == 2:
        return result
    if scan_shift:
        # Los golpes desplazan ambos HUD sobre un eje, incluidos pasos no múltiplos de un tile.
        shifts = [(offset, 0) for offset in range(-8, 9) if offset]
        shifts.extend((0, offset) for offset in range(-8, 9) if offset)
        pairs = [[Box(x + dx, y + dy, 50, 4) for x, y in anchors] for dx, dy in shifts
                 if all(visible(x + dx, y + dy, 1, 4) for x, y in anchors)]
        return pairs[0] if len(pairs) == 1 else result
    # Un golpe puede trasladar todo el HUD. Se acepta una posición alternativa
    # sólo si las dos barras comparten el desplazamiento.
    for dx, dy in ((0, 0), (0, 8), (0, -8), (8, 0), (-8, 0), (0, 4), (0, -4)):
        shifted = [(x+dx, y+dy) for x, y in anchors]
        if all(visible(x, y, 0.90, 3) for x, y in shifted):
            return [Box(x, y, 50, 4) for x, y in shifted]
    return result


def _battle_offset(health: list[Box], anchor: Box) -> tuple[int, int] | None:
    if health == [anchor]:
        return 0, 0
    if len(health) != 2:
        return None
    dx, dy = health[0].x - 31, health[0].y - 18
    if (dx and dy) or abs(dx) + abs(dy) > 8:
        return None
    if health != [Box(31 + dx, 18 + dy, 50, 4), Box(95 + dx, 74 + dy, 50, 4)]:
        return None
    return dx, dy


def _silhouette(mask: np.ndarray, x: int, y: int, scale: int = 1) -> Box | None:
    ys, xs = np.nonzero(mask)
    if len(xs) * scale**2 < 50:
        return None
    width, height = (int(np.ptp(xs)) + 1) * scale, (int(np.ptp(ys)) + 1) * scale
    if width < 16 or height < 16:
        return None
    return Box(x + int(xs.min()) * scale, y + int(ys.min()) * scale, width, height)


def battle_opponent(frame: ScreenFrame, health: list[Box]) -> Box | None:
    """Localiza al rival mientras siga visible su indicador de salud."""
    offset = _battle_offset(health, Box(31, 18, 50, 4))
    if offset is None or (frame.width, frame.height) != (160, 144):
        return None
    dx, dy = offset
    # Durante el envío o la retirada del Pokémon propio puede quedar sólo el rival.
    if len(health) == 1:
        header = luma(frame, region=Box(8, 0, 80, 16)) < 128
        if not (header[:8].any() and header[8:, 24:56].any()):
            return None
    left, top = 96 + dx, max(0, dy)
    region = luma(frame, region=Box(left, top, min(64, frame.width - left), 56 + dy - top))
    # Un efecto gris puede rebasar el contorno negro de la figura.
    return _silhouette(region < 64, left, top) or _silhouette(region < 128, left, top)


def battle_back_sprite(frame: ScreenFrame, health: list[Box]) -> Box | None:
    """Busca la vista trasera ampliada en bloques de 2 × 2 bajo el HUD rival."""
    offset = _battle_offset(health, Box(95, 74, 50, 4))
    if offset is None or (frame.width, frame.height) != (160, 144):
        return None
    dx, dy = offset
    # Si hay recorte a la izquierda, empezar en el primer bloque completo.
    left = dx if dx >= 0 else dx % 2
    top = 40 + dy
    pixels = luma(frame, region=Box(left, top, 64 + dx - left, 56))
    blocks = pixels.reshape(28, 2, -1, 2)
    solid = (blocks[:, 0, :, 0] < 128) & (np.ptp(blocks, axis=(1, 3)) == 0)
    # Descartar destellos aislados y trazos finos de las animaciones.
    if solid.all() or not solid[-4:].any() or 4 * solid.sum() < 0.75 * (pixels < 128).sum():
        return None
    return _silhouette(solid, left, top, scale=2)


def diagonal_wipe_regions(pixels: np.ndarray) -> tuple[Box, ...]:
    """Delimita sólo las franjas negras contiguas a los dos frentes del barrido."""
    if pixels.shape != (144, 160):
        return ()
    dark = (pixels.reshape(18, 8, 20, 8) == 0).all(axis=(1, 3))

    def stepped(lengths):
        # Cada fila empieza en el borde cubierto. Una figura puede interrumpir
        # algún escalón, pero deben quedar varios pasos de una celda.
        steps = np.diff(lengths)
        return (lengths[0] < dark.shape[1] and lengths[-1] > 0
                and np.count_nonzero(steps == -1) >= 5
                and np.all((steps >= -2) & (steps <= 0)))

    left = np.logical_and.accumulate(dark, axis=1).sum(axis=1)
    right = np.logical_and.accumulate(dark[:, ::-1], axis=1).sum(axis=1)
    for top, bottom in ((right, left), (left, right)):
        if stepped(top[:9]) and stepped(bottom[9:][::-1]):
            strips = []
            for row in range(18):
                edge = top if row < 9 else bottom
                width = int(edge[row]) * 8
                strips.append(Box(0 if edge is left else 160 - width, row * 8, width, 8))
            return tuple(strips)
    return ()


def has_diagonal_wipe(pixels: np.ndarray) -> bool:
    return bool(diagonal_wipe_regions(pixels))


class StructuralSceneRecognizer:
    """Clasifica estructuras visibles y se abstiene cuando no son concluyentes."""

    def __init__(self, windows: WindowGeometry, battle_intro: "BattleIntroPattern | None" = None):
        self.windows = windows
        self.battle_intro = battle_intro

    def observe(self, frame: ScreenFrame) -> Observation:
        scene, confidence = self._classify(frame)
        return Observation(scene, confidence, frame.frame_number, frame.sha256)

    def _classify(self, frame: ScreenFrame) -> tuple[Scene, float]:
        if (frame.width, frame.height) != (160, 144):
            return Scene.UNKNOWN, 0.0
        pixels = luma(frame)
        boxes = self.windows.locate(frame)
        bars = battle_health_bars(frame)
        dialogue = Box(0, 96, 160, 48)
        white_hud = (pixels[:88] > 224).mean() > 0.72
        if len(bars) == 2 or (bars and white_hud and dialogue in boxes):
            return Scene.BATTLE, 0.95
        if len(battle_health_bars(frame, scan_shift=True)) == 2:
            return Scene.BATTLE, 0.95
        if white_hud and dialogue in boxes and self.battle_intro and self.battle_intro.matches(pixels):
            return Scene.BATTLE, 0.91
        if any(box != dialogue for box in boxes):
            return Scene.MENU, 0.9
        if dialogue in boxes:
            return Scene.DIALOGUE, 0.85
        if pixels.max() - pixels.min() < 90:
            return Scene.TRANSITION, 0.7
        if has_diagonal_wipe(pixels):
            return Scene.TRANSITION, 0.85
        if pixels.std() >= 26 and min((pixels < 224).mean(), (pixels > 24).mean()) >= 0.1:
            return Scene.MAP, 0.6
        return Scene.UNKNOWN, 0.0


class BattleIntroPattern:
    """Compara una silueta privada del entrenador en su banda vertical de entrada."""

    def __init__(self, frame: ScreenFrame, region: Box):
        self._y = region.y
        self._pattern = region.crop(luma(frame)) < 128
        if not self._pattern.any() or self._pattern.all():
            raise ValueError("La silueta de calibración debe incluir figura y fondo.")

    def matches(self, pixels: np.ndarray) -> bool:
        height, width = self._pattern.shape
        band = pixels[self._y:self._y+height] < 128
        if band.shape[0] != height or band.shape[1] < width:
            return False
        windows = np.lib.stride_tricks.sliding_window_view(band, (height, width))[0]
        misses = np.count_nonzero(self._pattern & ~windows, axis=(1, 2)) / self._pattern.sum()
        extras = np.count_nonzero(~self._pattern & windows, axis=(1, 2)) / (~self._pattern).sum()
        return bool(np.any((misses <= 0.12) & (extras <= 0.12)))


def _is_fade(delta: np.ndarray) -> bool:
    """Exige un cambio amplio de brillo y una dirección dominante."""
    brighter = np.count_nonzero(delta >= 30)
    darker = np.count_nonzero(delta <= -30)
    changed = brighter + darker
    return 100 * changed >= 35 * delta.size and 100 * max(brighter, darker) >= 92 * changed


class TemporalSceneRecognizer:
    """Compara el fotograma actual con el anterior de la misma secuencia."""

    def __init__(self, recognizer: StructuralSceneRecognizer, max_gap: int = 12):
        if type(max_gap) is not int or max_gap < 1:
            raise ValueError("El intervalo máximo debe ser un entero positivo.")
        self.recognizer = recognizer
        self.max_gap = max_gap
        self.reset()

    def reset(self):
        self._previous: ScreenFrame | None = None
        self._previous_panel = False
        self._mask_direction = 0
        self._mask_steps = 0
        self._last_mask_motion: int | None = None
        self._last_battle: int | None = None
        self._last_wipe: int | None = None
        self._last_flash: int | None = None

    def observe(self, frame: ScreenFrame) -> Observation:
        previous = self._previous
        self._previous = frame
        result = self.recognizer.observe(frame)
        had_panel = self._previous_panel
        self._previous_panel = result.scene in (Scene.MENU, Scene.DIALOGUE)
        if (
            previous is None or not 1 <= frame.frame_number - previous.frame_number <= self.max_gap
            or (frame.width, frame.height) != (previous.width, previous.height)
        ):
            self._mask_direction = 0
            self._mask_steps = 0
            self._last_mask_motion = None
            self._last_battle = frame.frame_number if result.scene is Scene.BATTLE else None
            self._last_wipe = None
            self._last_flash = None
            return result
        before = luma(previous).astype(np.int16)
        after = luma(frame).astype(np.int16)
        delta = after - before
        black_change = (after == 0).mean() - (before == 0).mean()
        direction = 1 if black_change >= 0.008 else -1 if black_change <= -0.008 else 0
        # Las repeticiones mantienen la continuidad de las capturas, pero no la del movimiento.
        motion_expired = (self._last_mask_motion is not None
                          and frame.frame_number - self._last_mask_motion > self.max_gap)
        if direction:
            continuing = direction == self._mask_direction and not motion_expired
            self._mask_steps = self._mask_steps + 1 if continuing else 1
            self._mask_direction = direction
            self._last_mask_motion = frame.frame_number
        elif motion_expired or (delta != 0).any():
            self._mask_direction, self._mask_steps = 0, 0
            self._last_mask_motion = None
        # Los barridos revelan o cubren la pantalla por bloques durante varios fotogramas.
        if self._mask_steps >= 2 and max((after == 0).mean(), (before == 0).mean()) >= 0.55:
            # Una imagen repetida conserva el barrido, pero no prolonga la entrada en combate.
            if direction:
                self._last_wipe = frame.frame_number
            if result.scene in (Scene.MAP, Scene.UNKNOWN):
                return Observation(Scene.TRANSITION, 0.75, frame.frame_number, result.frame_sha256)
        # Un panel reconocido interrumpe el fundido aunque se cierre antes de 12 fotogramas.
        if result.scene in (Scene.MENU, Scene.DIALOGUE, Scene.BATTLE):
            self._last_flash = None
        if result.scene is Scene.BATTLE:
            self._last_battle = frame.frame_number
            return result
        white_field = (after[:88] > 224).mean()
        if result.scene in (Scene.DIALOGUE, Scene.UNKNOWN) and 0.75 < white_field < 0.995:
            recent_hud = self._last_battle is not None and frame.frame_number - self._last_battle <= 180
            after_wipe = (
                self._last_wipe is not None and frame.frame_number - self._last_wipe <= 120
                and result.scene is Scene.DIALOGUE
            )
            if recent_hud or after_wipe:
                self._last_flash = None
                return Observation(Scene.BATTLE, 0.77, frame.frame_number, result.frame_sha256)
        if result.scene not in (Scene.MAP, Scene.UNKNOWN):
            return result
        # Un fundido conserva las posiciones y cambia el brillo en la misma dirección.
        if _is_fade(delta):
            # El cambio debe ser coherente también en el terreno que el panel dejaba visible.
            if had_panel and result.scene is Scene.MAP:
                exposed = np.ones_like(delta, dtype=bool)
                for panel in self.recognizer.windows.locate(previous):
                    panel.crop(exposed).fill(False)
                if exposed.any() and not _is_fade(delta[exposed]):
                    return result
            self._last_flash = frame.frame_number
            return Observation(Scene.TRANSITION, 0.8, frame.frame_number, result.frame_sha256)
        if self._last_flash is not None and frame.frame_number - self._last_flash <= 12:
            return Observation(Scene.TRANSITION, 0.7, frame.frame_number, result.frame_sha256)
        return result
