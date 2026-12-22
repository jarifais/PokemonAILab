"""Reproduce referencias visuales revisadas en lotes privados de laboratorio."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from pokemonailab.emulators import ScreenFrame
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import unique_json_keys
from pokemonailab.visual_entities import Entity
from lab_visibility import REFERENCE_VERSION, SHADES, has_cell_contrast, npc_groups, tile_mask
from phase2_replay import capture_schedule
from record_vision import npc_interaction_group


def sprite_occupancy(sprites, oam):
    if not isinstance(sprites, list) or not isinstance(oam, list):
        return None
    references = {tile["slot"]: tile for tile in oam}
    if len(references) != len(oam) or len({tile["slot"] for tile in sprites}) != len(sprites):
        return None
    occupied = np.zeros((144, 160), dtype=bool)
    for tile in sprites:
        reference = references.get(tile["slot"])
        if reference is None or reference["box"] != tile["box"]:
            return None
        if len(tile["box"]) != 4 or any(type(n) is not int for n in tile["box"]):
            return None
        left, top, w, h = tile["box"]
        if not (0 < w <= 8 and 0 < h <= 16 and 0 <= left <= 160 - w and 0 <= top <= 144 - h):
            return None
        mask = tile_mask(tile.get("mascara_visible"), w * h)
        opaque = tile_mask(reference.get("opaque_mask"), w * h)
        # La oclusión puede ocultar un píxel opaco, pero nunca revelar uno transparente.
        if not mask or not opaque or not any(mask) or any(v > o for v, o in zip(mask, opaque, strict=True)):
            return None
        # La reconstrucción asigna cada píxel a una sola pieza, incluso en los bordes.
        region = occupied[top:top+h, left:left+w]
        pixels = np.frombuffer(mask, dtype=np.bool_).reshape(h, w)
        if (region & pixels).any():
            return None
        region |= pixels
    return occupied


def check_visible_cells(frame, cells, occupied):
    """Coteja las huellas DMG de las celdas con la captura RGB archivada."""
    rgb = np.frombuffer(frame.rgb, dtype=np.uint8).reshape(frame.height, frame.width, 3)
    seen = set()
    for x, y, digest in cells:
        if (type(x) is not int or type(y) is not int or x % 8 or y % 8
                or not (0 <= x <= frame.width - 8 and 0 <= y <= frame.height - 8)):
            raise ValueError(f"Celda fuera de la cuadrícula en el fotograma {frame.frame_number}.")
        if (x, y) in seen:
            raise ValueError(f"Celda duplicada en ({x}, {y}) del fotograma {frame.frame_number}.")
        if occupied[y:y + 8, x:x + 8].any():
            raise ValueError(f"Celda con sprite visible en ({x}, {y}) del fotograma {frame.frame_number}.")
        seen.add((x, y))
        tile = rgb[y:y + 8, x:x + 8]
        shades = tile[:, :, 0]
        if not np.all(tile == tile[:, :, :1]) or hashlib.sha256(shades.tobytes()).hexdigest() != digest:
            raise ValueError(f"Celda incompatible con el RGB en ({x}, {y}) del fotograma {frame.frame_number}.")
        if not has_cell_contrast(shades) or not np.isin(shades, SHADES).all():
            raise ValueError(f"Celda uniforme o fuera de la paleta DMG en ({x}, {y}) del fotograma {frame.frame_number}.")


def read_capture(directory, row):
    path = directory / row["archivo"]
    if path.resolve().parent != directory or path.is_symlink() or path.suffix != ".rgb":
        raise ValueError("Captura fuera de la sesión privada.")
    frame = ScreenFrame(row["fotograma"], 160, 144, path.read_bytes())
    if frame.sha256 != row["sha256"]:
        raise ValueError("La huella de la captura no coincide.")
    return frame


def check_npc_step(captures, index, before, row, line):
    # El checkpoint puede empezar en cualquier fotograma. Comparar tiempos relativos.
    if not 0 < index < len(captures):
        raise ValueError(f"Falta la captura de NPC en el plan en la línea {line}.")
    previous_step, previous_time = captures[index - 1]
    step, current_time = captures[index]
    if (step.get("boton") != "a"
            or step.get("npc_antes_sha256") != before["sha256"]
            or previous_step.get("sha256") not in (None, before["sha256"])
            or step.get("sha256") != row["sha256"]
            or current_time - previous_time != row["fotograma"] - before["fotograma"]):
        raise ValueError(f"Interacción de NPC incompatible con el plan en la línea {line}.")


def load_session(directory):
    directory = LocalStorage(directory).root
    metadata = json.loads((directory / "session.json").read_text(encoding="utf-8"),
                          object_pairs_hook=unique_json_keys)
    if metadata["mode"] != "laboratorio" or not metadata["checkpoint_sha256"]:
        raise ValueError("La sesión de referencia debe proceder del laboratorio.")
    rows = {}
    seen = set()
    previous = None
    capture_index = -1
    captures = None
    has_schedule = "context_step" in metadata
    with (directory / "captures.jsonl").open(encoding="utf-8") as file:
        for number, line in enumerate(file, 1):
            row = json.loads(line, object_pairs_hook=unique_json_keys)
            frame_number = row["fotograma"]
            if frame_number in seen:
                raise ValueError(f"Fotograma duplicado en la línea {number}.")
            seen.add(frame_number)
            if has_schedule and row.get("sesion") != directory.name:
                raise ValueError(f"Sesión de captura incorrecta en la línea {number}.")
            if ((has_schedule or "checkpoint_sha256" in row)
                    and row.get("checkpoint_sha256") != metadata["checkpoint_sha256"]):
                raise ValueError(f"Checkpoint de captura incorrecto en la línea {number}.")
            if type(row.get("context_only")) is not bool:
                raise ValueError(f"Se requiere context_only booleano en la línea {number}.")
            if row["context_only"]:
                continue
            capture_index += 1
            # El grabador conserva la captura anterior aunque falle la reconstrucción de capas.
            before, previous = previous, row
            if "visibilidad_laboratorio" not in row:
                continue
            evidence = row["visibilidad_laboratorio"]
            if not isinstance(evidence, dict) or type(evidence.get("reconstruccion_rgb")) is not bool:
                raise ValueError(f"Se requiere reconstruccion_rgb booleano en la línea {number}.")
            if not evidence["reconstruccion_rgb"]:
                continue
            if type(evidence.get("version")) is not int or evidence["version"] != REFERENCE_VERSION:
                raise ValueError(f"Formato de visibilidad incompatible en la línea {number}.")
            frame = read_capture(directory, row)
            if "propuesta_npc" in row:
                interaction = row["propuesta_npc"]
                if (not isinstance(interaction, dict) or before is None
                        or before["fotograma"] >= frame_number
                        or interaction.get("antes_sha256") != before["sha256"]):
                    raise ValueError(f"Referencia previa de NPC incorrecta en la línea {number}.")
                group = npc_interaction_group(read_capture(directory, before), before.get("referencia_oam", []),
                                              frame, row.get("referencia_oam", []))
                if group is None or list(group[1]) != interaction.get("box"):
                    raise ValueError(f"Interacción de NPC incompatible en la línea {number}.")
                # Derivar el grupo de ambas capturas, sin confiar en un índice del manifiesto.
                interaction["grupo_oam"] = group[0]
                if "steps" in metadata:
                    if captures is None:
                        steps = metadata["steps"]
                        captures = [(steps[i], t) for i, t in capture_schedule(steps).items()]
                    check_npc_step(captures, capture_index, before, row, number)
            if cells := evidence.get("celdas", []):
                occupied = sprite_occupancy(evidence.get("sprites"), row.get("referencia_oam", []))
                if occupied is None:
                    raise ValueError(f"Máscaras de sprites incompatibles en el fotograma {frame_number}.")
                check_visible_cells(frame, cells, occupied)
            row.setdefault("checkpoint_sha256", metadata["checkpoint_sha256"])
            rows[frame_number] = row
    return rows


def pattern_from(row, box, anchors=None):
    x, y, width, height = box
    if min(width, height) < 8 or any(value % 8 for value in box):
        raise ValueError("La referencia debe contener celdas completas de 8 × 8.")
    if anchors is None:
        anchors = [(dx, dy) for dy in range(0, height, 8) for dx in range(0, width, 8)]
    elif len(anchors) < 2 or any(
        dx % 8 or dy % 8 or not (0 <= dx < width and 0 <= dy < height) for dx, dy in anchors
    ) or len({tuple(anchor) for anchor in anchors}) != len(anchors):
        raise ValueError("Las anclas deben ser celdas distintas dentro de la referencia.")
    cells = {(cx, cy): digest for cx, cy, digest in row["visibilidad_laboratorio"]["celdas"]}
    try:
        return {(dx, dy): cells[x + dx, y + dy] for dx, dy in anchors}
    except KeyError as error:
        raise ValueError("La referencia contiene celdas sin visibilidad comprobada.") from error


def visible_npc(box, sprites, oam, group=None):
    """Cada pieza del NPC debe mostrar al menos un píxel opaco de su referencia OAM."""
    x, y, width, height = box
    if (width, height) != (16, 16) or not (0 <= x <= 144 and 0 <= y <= 80):
        return False
    if sprite_occupancy(sprites, oam) is None:
        return False
    if group is None:
        candidates = [start for start, left, top in npc_groups(oam) if (left, top) == (x, y)]
        if len(candidates) != 1:
            return False
        group = candidates[0]
    return (group, x, y) in npc_groups(sprites)


def proposals(row, patterns):
    evidence = row["visibilidad_laboratorio"]
    cells = {(x, y): digest for x, y, digest in evidence["celdas"]}
    result = {}
    for entity, width, height, pattern, source in patterns:
        dx0, dy0 = next(iter(pattern))
        for cx, cy in cells:
            x, y = cx - dx0, cy - dy0
            if not (0 <= x <= 160 - width and 0 <= y <= 144 - height):
                continue
            if all(cells.get((x + dx, y + dy)) == digest for (dx, dy), digest in pattern.items()):
                result.setdefault((entity, x, y, width, height), set()).add(source)
    if interaction := row.get("propuesta_npc"):
        x, y, width, height = interaction["box"]
        if visible_npc(interaction["box"], evidence["sprites"], row.get("referencia_oam", []),
                       interaction.get("grupo_oam")):
            result.setdefault((Entity.NPC, x, y, width, height), set()).add(interaction["antes_sha256"])
    return [{"entity": entity, "box": [x, y, width, height], "referencias": sorted(sources)}
            for (entity, x, y, width, height), sources in sorted(result.items())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path, help="Referencias privadas ya revisadas en desarrollo.")
    parser.add_argument("output", type=Path)
    parser.add_argument("sessions", type=Path, nargs="+")
    args = parser.parse_args()
    LocalStorage(args.references.resolve().parent)
    LocalStorage(args.output.resolve().parent)
    development = json.loads(args.references.read_text(encoding="utf-8-sig"))
    patterns = []
    sources = {}
    for spec in development:
        if spec.get("revisado") is not True:
            raise ValueError("La referencia semántica requiere revisión.")
        directory = Path(spec["directorio"]).resolve()
        if directory not in sources:
            sources[directory] = load_session(directory)
        row = sources[directory][spec["fotograma"]]
        if row["sha256"] != spec["sha256"]:
            raise ValueError("La huella de la referencia visual ha cambiado.")
        _, _, width, height = spec["box"]
        pattern = pattern_from(row, spec["box"], spec.get("anclas"))
        patterns.append((Entity(spec["entity"]), width, height, pattern, row["sha256"]))
    with args.output.open("x", encoding="utf-8") as output:
        for directory in args.sessions:
            for row in load_session(directory).values():
                candidates = proposals(row, patterns)
                if candidates:
                    output.write(json.dumps({
                        "sesion": row["sesion"], "fotograma": row["fotograma"], "sha256": row["sha256"],
                        "mapa": row["visibilidad_laboratorio"]["mapa"],
                        "checkpoint_sha256": row["checkpoint_sha256"],
                        "propuestas": candidates, "requiere_revision": True,
                    }) + "\n")


if __name__ == "__main__":
    main()
