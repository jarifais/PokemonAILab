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


def battle_health_bars(frame: ScreenFrame) -> list[Box]:
    """Busca la geometría del HUD de combate de Pokémon Rojo en sus dos posiciones."""
    if (frame.width, frame.height) != (160, 144):
        return []
    dark = luma(frame) < 128
    result = []
    for x, y in ((31, 18), (95, 74)):
        if (
            dark[y, x+1:x+49].all() and dark[y+3, x+1:x+49].all()
            and dark[y+1:y+3, (x, x+49)].all()
            and (~dark[y-1, x+1:x+49]).mean() >= 0.8
            and (~dark[y+4, x+1:x+49]).mean() >= 0.8
        ):
            result.append(Box(x, y, 50, 4))
    return result


class StructuralSceneRecognizer:
    """Clasifica estructuras visibles y se abstiene cuando no son concluyentes."""

    def __init__(self, windows: WindowGeometry):
        self.windows = windows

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
        if any(box != dialogue for box in boxes):
            return Scene.MENU, 0.9
        if dialogue in boxes:
            return Scene.DIALOGUE, 0.85
        if pixels.max() - pixels.min() < 90:
            return Scene.TRANSITION, 0.7
        if pixels.std() >= 26 and min((pixels < 224).mean(), (pixels > 24).mean()) >= 0.1:
            return Scene.MAP, 0.6
        return Scene.UNKNOWN, 0.0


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
        if result.scene not in (Scene.MAP, Scene.UNKNOWN):
            return result
        # Los barridos revelan o cubren la pantalla por bloques durante varios fotogramas.
        if self._mask_steps >= 2 and max((after == 0).mean(), (before == 0).mean()) >= 0.55:
            return Observation(Scene.TRANSITION, 0.75, frame.frame_number, result.frame_sha256)
        # Un fundido conserva las posiciones y cambia el brillo en la misma dirección.
        changed = np.abs(delta) >= 30
        if changed.mean() >= 0.35 and max((delta >= 30).mean(), (delta <= -30).mean()) >= 0.92 * changed.mean():
            return Observation(Scene.TRANSITION, 0.8, frame.frame_number, result.frame_sha256)
        return result
