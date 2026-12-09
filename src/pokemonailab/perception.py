"""Reconocimiento local de escenas a partir de fotogramas RGB."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Iterable

from .emulators import ScreenFrame


class Scene(StrEnum):
    MAP = "mapa"
    DIALOGUE = "dialogo"
    MENU = "menu"
    BATTLE = "combate"
    TRANSITION = "transicion"
    UNKNOWN = "desconocido"


@dataclass(frozen=True, slots=True)
class Observation:
    scene: Scene
    confidence: float
    frame_number: int
    frame_sha256: str


class SceneTracker:
    """Confirma cambios consecutivos y pierde la escena ante evidencia insuficiente."""

    def __init__(self, confirmation: int = 2):
        if type(confirmation) is not int or confirmation < 1:
            raise ValueError("Se necesita al menos una observación consecutiva.")
        self._confirmation = confirmation
        self.reset()

    def reset(self) -> None:
        self._last_frame = -1
        self._candidate = Scene.UNKNOWN
        self._count = 0

    def update(self, observation: Observation) -> Observation:
        if observation.frame_number <= self._last_frame:
            self.reset()
        self._last_frame = observation.frame_number
        if observation.scene != self._candidate:
            self._candidate = observation.scene
            self._count = 0
        self._count += 1
        if self._count >= self._confirmation and observation.scene is not Scene.UNKNOWN:
            return observation
        return Observation(Scene.UNKNOWN, 0.0, observation.frame_number, observation.frame_sha256)


def _features(frame: ScreenFrame) -> tuple[float, ...]:
    # Luminancia y contraste por celda para conservar la distribución espacial.
    brightness = [0] * 100
    squares = [0] * 100
    counts = [0] * 100
    for y in range(frame.height):
        row = (y * 10 // frame.height) * 10
        for x in range(frame.width):
            cell = row + x * 10 // frame.width
            start = (y * frame.width + x) * 3
            red, green, blue = frame.rgb[start : start + 3]
            value = (3 * red + 6 * green + blue) // 10
            brightness[cell] += value
            squares[cell] += value * value
            counts[cell] += 1
    result = []
    for total, energy, count in zip(brightness, squares, counts, strict=True):
        divisor = max(1, count)
        mean = total / divisor
        contrast = max(0, energy / divisor - mean * mean) ** 0.5
        result.extend((mean / 255, contrast / 128))
    return tuple(result)


class SceneRecognizer:
    def __init__(
        self, references: Iterable[tuple[Scene, ScreenFrame]], *,
        max_distance: float = 0.12, min_margin: float = 0.015,
    ):
        if not 0 < max_distance <= 1 or not 0 < min_margin <= 1:
            raise ValueError("Los umbrales visuales deben estar entre 0 y 1.")
        self._references = {}
        self._max_distance = max_distance
        self._min_margin = min_margin
        for scene, frame in references:
            if scene is Scene.UNKNOWN:
                raise ValueError("Usa una escena conocida como referencia.")
            if not isinstance(scene, Scene):
                raise ValueError("Etiqueta visual no válida.")
            self._references.setdefault(scene, []).append(_features(frame))
        if len(self._references) < 2:
            raise ValueError("Se necesitan referencias de al menos dos escenas.")

    @classmethod
    def from_gb_reference_directory(cls, root: Path) -> "SceneRecognizer":
        """Lee referencias privadas de 160 × 144 RGB888 en carpetas por escena."""
        return cls(
            (scene, ScreenFrame(0, 160, 144, path.read_bytes()))
            for scene in Scene if scene is not Scene.UNKNOWN
            for path in sorted((root / scene.value).glob("*.rgb"))
        )

    def observe(self, frame: ScreenFrame) -> Observation:
        features = _features(frame)
        distances = []
        for scene, references in self._references.items():
            closest = min(
                sum(abs(a - b) for a, b in zip(features, reference, strict=True)) / len(features)
                for reference in references
            )
            distances.append((closest, scene))
        distances.sort()
        distance, scene = distances[0]
        margin = distances[1][0] - distance
        if distance > self._max_distance or margin < self._min_margin:
            return Observation(Scene.UNKNOWN, 0.0, frame.frame_number, frame.sha256)
        confidence = (1 - distance / self._max_distance) * min(1.0, margin / self._max_distance)
        return Observation(scene, round(confidence, 4), frame.frame_number, frame.sha256)
