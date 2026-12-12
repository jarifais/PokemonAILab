"""Reconoce recuadros y barras visibles en la pantalla de Game Boy."""

import numpy as np

from .emulators import ScreenFrame
from .perception import Observation, Scene
from .visual_entities import Box, luma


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

    def locate(self, frame: ScreenFrame) -> list[Box]:
        if frame.width % 8 or frame.height % 8:
            return []
        width, height = frame.width // 8, frame.height // 8
        tiles = (luma(frame) < 128).reshape(height, 8, width, 8).transpose(0, 2, 1, 3)
        matches = np.all(tiles[None, :, :, 1:7, 1:7] == self._corners[:, None, None], axis=(3, 4))
        boxes = []
        for top, left in np.argwhere(matches[0]):
            for right in np.flatnonzero(matches[1, top, left+1:]) + left + 1:
                bottoms = np.flatnonzero(matches[2, top+1:, left] & matches[3, top+1:, right])
                for bottom in bottoms + top + 1:
                    boxes.append(Box(int(left*8), int(top*8), int((right-left+1)*8),
                                     int((bottom-top+1)*8)))
        return boxes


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


def battle_opponent(frame: ScreenFrame, health: list[Box]) -> Box | None:
    """Localiza la silueta rival cuando el HUD está en su posición normal."""
    if health != [Box(31, 18, 50, 4), Box(95, 74, 50, 4)]:
        return None
    region = Box(96, 0, 64, 56)
    ys, xs = np.nonzero(region.crop(luma(frame) < 128))
    if len(xs) < 50:
        return None
    x, y = int(xs.min()), int(ys.min())
    width, height = int(xs.max()) - x + 1, int(ys.max()) - y + 1
    if width < 16 or height < 16:
        return None
    return Box(region.x + x, region.y + y, width, height)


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
        if white_hud and dialogue in boxes and self.battle_intro and self.battle_intro.matches(pixels):
            return Scene.BATTLE, 0.91
        if any(box != dialogue for box in boxes):
            return Scene.MENU, 0.9
        if dialogue in boxes:
            return Scene.DIALOGUE, 0.85
        if pixels.max() - pixels.min() < 90:
            return Scene.TRANSITION, 0.7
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
        self._mask_direction = 0
        self._mask_steps = 0
        self._last_battle: int | None = None
        self._last_wipe: int | None = None
        self._last_flash: int | None = None

    def observe(self, frame: ScreenFrame) -> Observation:
        previous = self._previous
        self._previous = frame
        result = self.recognizer.observe(frame)
        if (
            previous is None or not 1 <= frame.frame_number - previous.frame_number <= self.max_gap
            or (frame.width, frame.height) != (previous.width, previous.height)
        ):
            self._mask_direction = 0
            self._mask_steps = 0
            self._last_battle = frame.frame_number if result.scene is Scene.BATTLE else None
            self._last_wipe = None
            self._last_flash = None
            return result
        before = luma(previous).astype(np.int16)
        after = luma(frame).astype(np.int16)
        delta = after - before
        black_change = (after == 0).mean() - (before == 0).mean()
        direction = 1 if black_change >= 0.008 else -1 if black_change <= -0.008 else 0
        if direction == self._mask_direction and direction:
            self._mask_steps += 1
        elif direction:
            self._mask_direction, self._mask_steps = direction, 1
        elif (delta != 0).any():
            self._mask_direction, self._mask_steps = 0, 0
        # Los barridos revelan o cubren la pantalla por bloques durante varios fotogramas.
        if self._mask_steps >= 2 and max((after == 0).mean(), (before == 0).mean()) >= 0.55:
            self._last_wipe = frame.frame_number
            if result.scene in (Scene.MAP, Scene.UNKNOWN):
                return Observation(Scene.TRANSITION, 0.75, frame.frame_number, result.frame_sha256)
        if result.scene is Scene.BATTLE:
            self._last_battle = frame.frame_number
            self._last_flash = None
            return result
        white_field = (after[:88] > 224).mean()
        if result.scene in (Scene.DIALOGUE, Scene.UNKNOWN) and 0.75 < white_field < 0.995:
            recent_hud = self._last_battle is not None and frame.frame_number - self._last_battle <= 180
            after_wipe = (
                self._last_wipe is not None and frame.frame_number - self._last_wipe <= 120
                and result.scene is Scene.DIALOGUE
            )
            if recent_hud or after_wipe:
                return Observation(Scene.BATTLE, 0.77, frame.frame_number, result.frame_sha256)
        if result.scene not in (Scene.MAP, Scene.UNKNOWN):
            return result
        # Un fundido conserva las posiciones y cambia el brillo en la misma dirección.
        changed = np.abs(delta) >= 30
        if changed.mean() >= 0.35 and max((delta >= 30).mean(), (delta <= -30).mean()) >= 0.92 * changed.mean():
            self._last_flash = frame.frame_number
            return Observation(Scene.TRANSITION, 0.8, frame.frame_number, result.frame_sha256)
        if self._last_flash is not None and frame.frame_number - self._last_flash <= 12:
            return Observation(Scene.TRANSITION, 0.7, frame.frame_number, result.frame_sha256)
        return result
