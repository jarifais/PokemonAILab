"""Estado tipado construido exclusivamente a partir de la pantalla."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from .emulators import Button, ScreenFrame
from .perception import Observation, Scene
from .visual_entities import Box, Detection, Entity, EntityRecognizer, SpanishGlyphReader
from .visual_windows import WindowGeometry, battle_health_bars


class Overlay(StrEnum):
    DIALOGUE = "cuadro_dialogo"
    BATTLE_COMMANDS = "comandos_combate"
    MOVE_SELECTION = "seleccion_movimientos"
    WINDOW = "recuadro"


@dataclass(frozen=True, slots=True)
class Window:
    kind: Overlay
    box: Box


@dataclass(frozen=True, slots=True)
class NumericRegion:
    name: str
    box: Box
    minimum: int
    maximum: int


@dataclass(frozen=True, slots=True)
class NumericObservation:
    name: str
    box: Box
    value: int | None


@dataclass(frozen=True, slots=True)
class VisualState:
    scene: Observation
    entities: tuple[Detection, ...]
    overlays: tuple[Window, ...]
    text: tuple[str, ...]
    numeric: tuple[NumericObservation, ...]
    actions: tuple[Button, ...]
    temporal: bool


class SceneModel(Protocol):
    def observe(self, frame: ScreenFrame) -> Observation: ...


class VisualStateReader:
    def __init__(
        self, model: SceneModel, windows: WindowGeometry, *,
        entities: EntityRecognizer | None = None, ocr: SpanishGlyphReader | None = None,
        temporal: bool = False,
    ):
        self.model = model
        self.windows = windows
        self.entities = entities
        self.ocr = ocr
        self.temporal = temporal

    def observe(self, frame: ScreenFrame, *, numeric: tuple[NumericRegion, ...] = ()) -> VisualState:
        scene = self.model.observe(frame)
        battle = scene.scene is Scene.BATTLE
        dialogue = Box(0, 96, 160, 48)
        boxes = self.windows.locate(frame)
        overlays = []
        actions = ()
        move_panel = Box(0, 64, 88, 40)
        # La lista de ataques puede compartir bordes con el recuadro de PP y tipo.
        has_move_panel = battle and move_panel in boxes
        command_boxes = {
            box for box in boxes if battle and box.y == 96 and box.x >= 56 and box.x + box.width == 160
        }
        if has_move_panel or command_boxes:
            actions = (Button.UP, Button.DOWN, Button.A, Button.B)
        for box in boxes:
            kind = Overlay.WINDOW
            if box == dialogue and not actions:
                kind = Overlay.DIALOGUE
            if has_move_panel and box == move_panel:
                kind = Overlay.MOVE_SELECTION
            elif box in command_boxes:
                kind = Overlay.MOVE_SELECTION if has_move_panel else Overlay.BATTLE_COMMANDS
            overlays.append(Window(kind, box))
        detections = self.entities.observe(frame) if self.entities else []
        if battle:
            detections.extend(Detection(Entity.HEALTH_BAR, box, 0.95) for box in battle_health_bars(frame))
        detections.extend(
            Detection(Entity.DIALOGUE_BOX, window.box, 0.95)
            for window in overlays if window.kind is Overlay.DIALOGUE
        )
        text = ()
        if self.ocr and dialogue in boxes and not actions:
            text = tuple(self.ocr.read(frame, Box(8, y, 144, 8)) for y in (112, 128))
        values = tuple(
            NumericObservation(field.name, field.box, self.ocr.read_integer(
                frame, field.box, minimum=field.minimum, maximum=field.maximum,
            ) if self.ocr else None)
            for field in numeric
        )
        return VisualState(scene, tuple(detections), tuple(overlays), text, values, actions, self.temporal)
