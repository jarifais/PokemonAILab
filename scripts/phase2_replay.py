"""Reproduce referencias privadas de contexto y controles de interacción y movimiento."""

import argparse
import hashlib
import json
from bisect import bisect_right
from pathlib import Path
from stat import S_ISLNK

import numpy as np

from pokemonailab.emulators import Button, Checkpoint, EmulatorMode, PyBoyEmulator, ScreenFrame
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import unique_json_keys
from pokemonailab.visual_entities import Box
from record_vision import capture_step_fields, control_mismatches, control_regions, idle_control


def _step_timing(step):
    wait, hold = step.get("espera", 1), step.get("pulsacion", 8)
    if type(wait) is not int or type(hold) is not int or not 1 <= wait <= 3600 or not 1 <= hold <= 120:
        raise ValueError("Duración inválida en el plan de reproducción.")
    button = Button(step["boton"]) if "boton" in step else None
    return button, hold, wait


def capture_schedule(steps, *, start_frame=0):
    """Relaciona cada paso con captura con su fotograma final en la rama principal."""
    schedule, _, _ = _capture_timeline(steps, start_frame)
    return schedule


def _capture_timeline(steps, start_frame, capture_numbers=(), *, context_step=None):
    if type(start_frame) is not int or start_frame < 0:
        raise ValueError("Fotograma inicial inválido.")
    schedule = {}
    context_schedule = []
    number = start_frame
    for index, step in enumerate(steps):
        capture, _ = capture_step_fields(step, index)
        button, hold, wait = _step_timing(step)
        release = number + (hold + 1 if button else 0)
        if bisect_right(capture_numbers, number) != bisect_right(capture_numbers, release):
            raise ValueError(f"Captura fuera de la espera causal del plan en el paso {index}.")
        number = release + wait
        if capture:
            schedule[index] = number
            if context_step is not None:
                context_schedule.extend(range(release + context_step, number, context_step))
    return schedule, number, context_schedule


def _session_context_step(metadata):
    interval = metadata.get("context_step")
    if interval is not None and (type(interval) is not int or not 1 <= interval <= 32):
        raise ValueError("Intervalo de contexto de la sesión inválido.")
    return interval


def match_plan_captures(steps, frames, *, start_frame=0):
    """Coteja un subconjunto ordenado de capturas con los tiempos y huellas del plan.

    Devuelve los índices de paso. El cotejo documental no reproduce los botones.
    """
    schedule = capture_schedule(steps, start_frame=start_frame)
    by_number = {number: index for index, number in schedule.items()}
    indices = []
    previous = start_frame
    for frame in frames:
        number = frame.frame_number
        if type(number) is not int or number <= previous or number not in by_number:
            raise ValueError("Captura fuera de orden o sin paso coincidente.")
        index = by_number[number]
        if (frame.width, frame.height) != (160, 144) or steps[index].get("sha256") != frame.sha256:
            raise ValueError(f"La captura no coincide con la referencia del paso {index}.")
        indices.append(index)
        previous = number
    if not indices:
        raise ValueError("Se requiere al menos una captura.")
    return indices


def _read_rgb(path, digest, description):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"El archivo de {description} debe ser local.")
    rgb_size = 160 * 144 * 3
    with path.open("rb") as stream:
        rgb = stream.read(rgb_size + 1)
    if len(rgb) != rgb_size or hashlib.sha256(rgb).hexdigest() != digest:
        raise ValueError(f"La imagen de {description} no coincide con el manifiesto.")
    return rgb


def _read_capture_rgb(source, number, name, digest, description):
    path = source / f"{number}.rgb"
    if name != path.name:
        raise ValueError(f"El archivo de {description} debe corresponder a su fotograma.")
    return _read_rgb(path, digest, description)


def check_boot_captures(directory, reference_steps, *, rom_sha256):
    """Coteja todas las capturas finales de una sesión iniciada sin checkpoint."""
    source = LocalStorage(directory).root
    plan = source / "session.json"
    manifest = source / "captures.jsonl"
    if plan.is_symlink() or manifest.is_symlink():
        raise ValueError("El plan y el manifiesto deben ser locales a la sesión.")
    session = json.loads(plan.read_bytes(), object_pairs_hook=unique_json_keys)
    if not isinstance(session, dict):
        raise ValueError("El plan de arranque debe ser un objeto JSON.")
    if session.get("checkpoint_sha256") is not None or session.get("rom_sha256") != rom_sha256:
        raise ValueError("El origen de la sesión no coincide con la referencia de arranque.")
    if ("context_step" in session or "mode" in session) and session.get("mode") != EmulatorMode.HUMAN.value:
        raise ValueError("La sesión de arranque debe acreditar el modo humano.")
    steps = session.get("steps")
    if not isinstance(steps, list) or not isinstance(reference_steps, (list, tuple)):
        raise ValueError("El plan de arranque y su referencia deben contener una lista de pasos.")
    for plan_steps in (steps, reference_steps):
        for index, step in enumerate(plan_steps):
            capture_step_fields(step, index)
    if len(steps) != len(reference_steps) or any(
        recorded != {key: value for key, value in reference.items()
                     if key != "sha256" or "sha256" in recorded}
        for recorded, reference in zip(steps, reference_steps)
    ):
        raise ValueError("El plan original no coincide con el plan de referencia.")

    context_step = _session_context_step(session)
    schedule, scheduled_end, expected_context = _capture_timeline(steps, 0, context_step=context_step)
    declared_duration = session.get("planned_frames")
    if type(declared_duration) is not int or declared_duration != scheduled_end:
        raise ValueError("La duración declarada no coincide con el plan de arranque.")

    frames = []
    capture_numbers = []
    context_records = []
    previous = 0
    with manifest.open(encoding="utf-8") as entries:
        for line_number, line in enumerate(entries, 1):
            event = json.loads(line, object_pairs_hook=unique_json_keys)
            if not isinstance(event, dict):
                raise ValueError(f"Manifiesto de capturas, línea {line_number}: se esperaba un objeto JSON.")
            number = event.get("fotograma")
            is_context = event.get("context_only", False)
            if (type(number) is not int or number <= previous or type(is_context) is not bool
                    or event.get("sesion") != source.name):
                raise ValueError("El manifiesto contiene una captura fuera de orden o de otra sesión.")
            if number > scheduled_end:
                raise ValueError("El manifiesto contiene una captura fuera de la duración del plan.")
            previous = number
            capture_numbers.append(number)
            if event.get("checkpoint_sha256") is not None:
                raise ValueError("Una captura de arranque no puede proceder de un checkpoint.")
            if is_context:
                context_records.append(event)
            else:
                rgb = _read_capture_rgb(source, number, event.get("archivo"), event.get("sha256"), "la captura final")
                frames.append(ScreenFrame(number, 160, 144, rgb))
    _capture_timeline(steps, 0, capture_numbers)
    indices = match_plan_captures(reference_steps, frames)
    if indices != list(schedule):
        raise ValueError("El manifiesto no contiene todas las capturas finales previstas.")
    if "context_step" in session and [event["fotograma"] for event in context_records] != expected_context:
        raise ValueError("Las capturas de contexto no coinciden con el intervalo de arranque.")
    for event in context_records:
        _read_capture_rgb(source, event["fotograma"], event.get("archivo"), event.get("sha256"),
                          "la captura de contexto")
    return indices


def changed_regions(frame, other_rgb):
    """Separa las 48 filas inferiores sin presuponer que haya un diálogo."""
    split = (frame.height - 48) * frame.width * 3
    return frame.rgb[:split] != other_rgb[:split], frame.rgb[split:] != other_rgb[split:]


def region_changes(frame, other_rgb, regions):
    """Cuenta píxeles RGB distintos una vez por región, incluso si cambian varios canales."""
    shape = (frame.height, frame.width, 3)
    first = np.frombuffer(frame.rgb, dtype=np.uint8).reshape(shape)
    second = np.frombuffer(other_rgb, dtype=np.uint8).reshape(shape)
    return [int(np.any(box.crop(first) != box.crop(second), axis=2).sum()) for box in regions]


def compare_direction_control(movement, idle, checkpoint, steps, *, initial_sha256, windows, max_frames, regions=()):
    """Compara una secuencia direccional completa con una espera desde el mismo estado.

    Usa dos instancias desechables de laboratorio. Muestrea el último fotograma
    pulsado, la liberación y cada fotograma de espera, sin reiniciar entre pasos.
    """
    if movement is idle or any(emu.mode is not EmulatorMode.LABORATORY for emu in (movement, idle)):
        raise ValueError("Se requieren dos instancias independientes de laboratorio.")
    actions = []
    for step in steps:
        button = Button(step["boton"])
        if button not in (Button.LEFT, Button.RIGHT, Button.UP, Button.DOWN) or step.get("control_a"):
            raise ValueError("El control sólo admite direcciones sin A.")
        hold, wait = step.get("pulsacion", 8), step.get("espera", 1)
        if type(hold) is not int or type(wait) is not int or not 1 <= hold <= 120 or not 1 <= wait <= 3600:
            raise ValueError("Duración inválida en el control de movimiento.")
        actions.append((button, hold, wait, step.get("sha256")))
    duration = sum(hold + 1 + wait for _, hold, wait, _ in actions)
    if not actions or type(max_frames) is not int or 2 * duration > max_frames:
        raise ValueError(f"Se necesita un plan no vacío con presupuesto para ambas ramas ({2 * duration} fotogramas).")

    movement.restore_checkpoint(checkpoint)
    idle.restore_checkpoint(checkpoint)
    start = movement.capture_screen()
    if (start.frame_number != checkpoint.frame_number or start.sha256 != initial_sha256
            or idle.capture_screen() != start):
        raise ValueError("No se reproduce la pantalla inicial del control de movimiento.")
    dialogue = Box(0, 96, 160, 48)
    if dialogue in windows.locate(start):
        raise ValueError("El diálogo ya está abierto al iniciar el control.")
    regions = tuple(regions)
    region_changes(start, start.rgb, regions)  # Validar todas las cajas antes de pulsar.
    samples = []

    def compare(active, passive, elapsed):
        if active.frame_number != passive.frame_number or active.frame_number != start.frame_number + elapsed:
            raise ValueError("Las muestras del control de movimiento no están sincronizadas.")
        samples.append({
            "transcurridos": elapsed,
            "movimiento_sha256": active.sha256, "espera_sha256": passive.sha256,
            "dialogo_movimiento": dialogue in windows.locate(active),
            "dialogo_espera": dialogue in windows.locate(passive),
            "entre_ramas": region_changes(active, passive.rgb, regions),
            "movimiento_desde_inicio": region_changes(active, start.rgb, regions),
            "espera_desde_inicio": region_changes(passive, start.rgb, regions),
        })

    elapsed = 0
    for button, hold, wait, expected in actions:
        elapsed += hold
        compare(movement.press(button, hold), idle.step(hold), elapsed)
        elapsed += 1
        compare(movement.capture_screen(), idle.step(), elapsed)
        for _ in range(wait):
            elapsed += 1
            compare(movement.step(), idle.step(), elapsed)
        if expected is not None and samples[-1]["movimiento_sha256"] != expected:
            raise ValueError("El movimiento no reproduce la huella del plan.")
    return {
        "fotograma_inicial": start.frame_number, "inicio_sha256": start.sha256,
        "fotogramas_por_rama": duration, "muestras": samples,
        "regiones": [[b.x, b.y, b.width, b.height] for b in regions],
        "requiere_revision": True,
    }


def replay_idle(emulator, hold, wait, interval, source, context, regions=(), *, expected_regions=()):
    """Compara la espera sin entrada con las capturas intermedias de la rama con A."""
    release = emulator.frame_number + hold + 1
    result = {"fotograma_final": release + wait, "muestras": 0,
              "cambios_superiores": [], "cambios_inferiores": []}
    if regions:
        result["pixeles_distintos"] = {"contexto": []}

    def compare(frame):
        number = frame.frame_number
        path = source / f"{number}.rgb"
        if number not in context:
            raise ValueError("Falta una imagen de contexto del control A.")
        rgb = _read_rgb(path, context[number], "la muestra de contexto del control A")
        upper, lower = changed_regions(frame, rgb)
        if regions:
            result["pixeles_distintos"]["contexto"].append({
                "tras_liberacion": number - release, "recuentos": region_changes(frame, rgb, regions)
            })
        if upper:
            result["cambios_superiores"].append(number - release)
        if lower:
            result["cambios_inferiores"].append(number - release)
        result["muestras"] += 1

    idle = idle_control(emulator, hold, wait, interval, on_context=compare, expected_regions=expected_regions)
    return idle, result


def check_control_evidence(source, event, final, hold, wait, expected_regions, *, initial_sha256=None):
    """Comprueba tiempos, archivos e indicadores de las ramas antes de reproducirlas."""
    control = event["control_a"]
    if (not isinstance(control, dict) or control.get("requiere_revision") is not True
            or type(control.get("difiere_durante")) is not bool
            or type(control.get("difiere_despues")) is not bool):
        raise ValueError("Indicadores inválidos en el control A.")
    directory = LocalStorage(source).directory("controles_a", create=False)
    for label, number in (("antes", final - hold - 1 - wait), ("durante", final - 1 - wait),
                          ("sin_boton_durante", final - 1 - wait), ("sin_boton_despues", final)):
        record = control.get(label)
        if (not isinstance(record, dict) or type(record.get("fotograma")) is not int
                or record["fotograma"] != number):
            raise ValueError(f"Fotograma inválido de {label} en el control A.")
        path = directory / f"{final}-{label}.rgb"
        if record.get("archivo") != path.relative_to(source).as_posix():
            raise ValueError(f"Archivo inválido de {label} en el control A.")
        rgb = _read_rgb(path, record.get("sha256"), f"la muestra {label} del control A")
        if label == "antes":
            if initial_sha256 is not None and record["sha256"] != initial_sha256:
                raise ValueError("La captura previa al control A no coincide con la secuencia principal.")
            if expected_regions:
                mismatches = control_mismatches(ScreenFrame(number, 160, 144, rgb), expected_regions)
                if mismatches:
                    raise ValueError(f"La región {mismatches[0]} previa al control A no coincide con la captura archivada.")
    differs_during = control["durante"]["sha256"] != control["sin_boton_durante"]["sha256"]
    differs_after = event["sha256"] != control["sin_boton_despues"]["sha256"]
    if control["difiere_durante"] != differs_during or control["difiere_despues"] != differs_after:
        raise ValueError("Los indicadores del control A no coinciden con las capturas archivadas.")


def verify_control(source, event, idle, held, after):
    """Contrasta las dos ramas con sus imágenes y metadatos originales."""
    before, idle_held, idle_after = idle
    control = event["control_a"]
    if (not isinstance(control, dict) or control.get("requiere_revision") is not True
            or control.get("difiere_durante") is not (held.sha256 != idle_held.sha256)
            or control.get("difiere_despues") is not (after.sha256 != idle_after.sha256)):
        raise ValueError("Los indicadores del control A no coinciden con la reproducción.")
    directory = LocalStorage(source).directory("controles_a", create=False)
    for label, frame in (("antes", before), ("durante", held), ("sin_boton_durante", idle_held),
                         ("sin_boton_despues", idle_after), ("despues", after)):
        if label == "despues":
            record = event
            path = source / f"{after.frame_number}.rgb"
        else:
            record = control.get(label)
            path = directory / f"{after.frame_number}-{label}.rgb"
        if (not isinstance(record, dict) or record.get("archivo") != path.relative_to(source).as_posix()
                or type(record.get("fotograma")) is not int or record["fotograma"] != frame.frame_number
                or record.get("sha256") != frame.sha256 or path.is_symlink() or path.read_bytes() != frame.rgb):
            raise ValueError(f"No se reproduce la imagen {label} del control A.")


class ReplayEvidence:
    def __init__(self, root, rows):
        self.root = root
        self.rows = rows
        manifest = root / "replays.json"
        self.entries = {}
        self.verified = {}
        self.fingerprints = {}
        self.manifest_sha256 = None
        try:
            metadata = manifest.lstat()
        except FileNotFoundError:
            return
        if S_ISLNK(metadata.st_mode):
            raise ValueError("El manifiesto de reproducción debe ser local al corpus.")
        data = manifest.read_bytes()
        entries = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_json_keys)
        if not isinstance(entries, list):
            raise ValueError("El manifiesto de reproducción debe ser una lista.")
        sequences = {(row.session, row.sequence) for row in rows if row.sequence is not None}
        for index, entry in enumerate(entries, 1):
            if not isinstance(entry, dict):
                raise ValueError(f"Manifiesto de reproducción, entrada {index}: se esperaba un objeto.")
            key = (entry.get("sesion"), entry.get("secuencia"))
            if not all(isinstance(part, str) and part.strip() for part in key):
                raise ValueError(f"Manifiesto de reproducción, entrada {index}: sesión y secuencia no válidas.")
            if key not in sequences:
                raise ValueError(f"Manifiesto de reproducción, entrada {index}: secuencia sin muestras del corpus.")
            if key in self.entries:
                raise ValueError("Reproducción duplicada para una secuencia.")
            self.entries[key] = entry
        self.manifest_sha256 = hashlib.sha256(data).hexdigest()

    def covers(self, key, frame):
        if key not in self.entries:
            return False
        if key not in self.verified:
            self.verified[key] = self.replay(key)
        return self.verified[key].get(frame.frame_number) == frame.sha256

    def initial_state(self, key):
        return self.fingerprints[json.dumps(key, ensure_ascii=False)]["estado"]

    def replay(self, key):
        spec = self.entries[key]
        anchors = [row for row in self.rows if (row.session, row.sequence) == key]
        if not anchors:
            raise ValueError("La reproducción requiere muestras puntuadas de la secuencia.")
        wanted, fingerprint, _ = self.replay_session(spec["directorio"], spec["checkpoint"], anchors)
        self.fingerprints[json.dumps(key, ensure_ascii=False)] = fingerprint
        return wanted

    @staticmethod
    def replay_session(directory, checkpoint_path, anchors=(), *, regions=()):
        """Sin muestras puntuadas, audita exclusivamente sesiones con controles A."""
        source = LocalStorage(directory).root
        checkpoint_file = Path(checkpoint_path).resolve(strict=True)
        LocalStorage(checkpoint_file.parent)
        data = checkpoint_file.read_bytes()
        checkpoint_hash = hashlib.sha256(data).hexdigest()
        plan_file = source / "session.json"
        if plan_file.is_symlink():
            raise ValueError("El plan de reproducción debe ser local a la sesión.")
        plan_data = plan_file.read_bytes()
        metadata = json.loads(plan_data, object_pairs_hook=unique_json_keys)
        if not isinstance(metadata, dict):
            raise ValueError("El plan de reproducción debe ser un objeto JSON.")
        if (metadata["checkpoint_sha256"] != checkpoint_hash
                or any(row.checkpoint_sha256 != checkpoint_hash for row in anchors)):
            raise ValueError("La reproducción no acredita el checkpoint de toda la secuencia.")
        checkpoint = Checkpoint.from_bytes(data)
        if metadata["rom_sha256"] != checkpoint.rom_sha256:
            raise ValueError("La reproducción corresponde a otra ROM.")
        has_context_schedule = "context_step" in metadata
        if (has_context_schedule or "mode" in metadata) and metadata.get("mode") != EmulatorMode.LABORATORY.value:
            raise ValueError("La reproducción desde checkpoint requiere una sesión de laboratorio.")
        expected_backend = {"emulator": checkpoint.backend, "version": checkpoint.backend_version}
        if any((has_context_schedule or field in metadata) and metadata.get(field) != expected
               for field, expected in expected_backend.items()):
            raise ValueError("El emulador o la versión de la sesión no coincide con el checkpoint.")
        wanted = {}
        controls = {}
        context_records = {}
        final_files = {}
        unclassified_frames = set()
        captures = source / "captures.jsonl"
        if captures.is_symlink():
            raise ValueError("El índice de capturas debe ser local a la sesión.")
        capture_data = captures.read_bytes()
        for line_number, line in enumerate(capture_data.splitlines(), 1):
            event = json.loads(line, object_pairs_hook=unique_json_keys)
            if not isinstance(event, dict):
                raise ValueError(f"Manifiesto de capturas, línea {line_number}: se esperaba un objeto JSON.")
            number = event.get("fotograma")
            if type(number) is not int or number <= checkpoint.frame_number or number in wanted:
                raise ValueError("Fotograma de reproducción inválido o duplicado.")
            if has_context_schedule and event.get("sesion") != source.name:
                raise ValueError(f"La captura del fotograma {number} no identifica la sesión de origen.")
            if ((has_context_schedule or "checkpoint_sha256" in event)
                    and event.get("checkpoint_sha256") != checkpoint_hash):
                raise ValueError("La captura no corresponde al checkpoint de la sesión.")
            if has_context_schedule and "context_only" not in event:
                raise ValueError("Falta la marca de contexto de la captura.")
            wanted[number] = event["sha256"]
            is_context = event.get("context_only", False)
            if type(is_context) is not bool:
                raise ValueError("La marca de contexto de la captura debe ser booleana.")
            if "context_only" not in event:
                # Los manifiestos antiguos no distinguían las capturas intermedias.
                unclassified_frames.add(number)
            elif not is_context:
                final_files[number] = event.get("archivo")
            if is_context:
                context_records[number] = event
            if "control_a" in event:
                if event.get("context_only") is not False or event.get("checkpoint_sha256") != checkpoint_hash:
                    raise ValueError("El control A debe corresponder a la captura final del mismo checkpoint.")
                controls[number] = event
        if not anchors and not controls:
            raise ValueError("La sesión no contiene controles A.")
        if any(wanted.get(row.frame.frame_number) != row.frame.sha256 for row in anchors):
            raise ValueError("La reproducción no incluye todas las muestras puntuadas de la secuencia.")
        anchor_locations = {row.frame.frame_number: row.location for row in anchors}
        capture_numbers = sorted(wanted)
        ordered = iter(capture_numbers)
        next_frame = next(ordered, None)
        steps = metadata.get("steps")
        if not isinstance(steps, list):
            raise ValueError("El plan de reproducción debe contener una lista de pasos.")
        extra = metadata.get("control_frames", 0)
        if (not 1 <= len(steps) <= 5000 or type(metadata["planned_frames"]) is not int
                or type(extra) is not int or not 0 <= extra <= metadata["planned_frames"]
                or not 1 <= metadata["planned_frames"] + extra <= 120000):
            raise ValueError("El plan de reproducción excede el presupuesto.")
        context_step = _session_context_step(metadata)
        schedule, scheduled_end, expected_context = _capture_timeline(
            steps, checkpoint.frame_number, capture_numbers, context_step=context_step,
        )
        if scheduled_end - checkpoint.frame_number != metadata["planned_frames"]:
            raise ValueError("La duración declarada no coincide con los pasos del plan de reproducción.")
        if wanted and max(wanted) > scheduled_end:
            raise ValueError("El manifiesto contiene una captura fuera de la duración del plan.")
        expected_final = set(schedule.values())
        final_frames = final_files.keys()
        if not final_frames <= expected_final <= final_frames | unclassified_frames:
            raise ValueError("Las capturas finales del manifiesto no coinciden con los pasos del plan.")
        if not anchor_locations.keys() <= final_frames | unclassified_frames:
            raise ValueError("Una muestra puntuada debe ser una captura final y no de contexto.")
        for index, number in schedule.items():
            expected_digest = steps[index].get("sha256")
            if expected_digest is not None and wanted[number] != expected_digest:
                raise ValueError(f"La captura final del paso {index} no coincide con la huella del plan.")
        expected_controls = {}
        control_frames = 0
        for index, step in enumerate(steps):
            button, hold, wait = _step_timing(step)
            requested = step.get("control_a", False)
            if type(requested) is not bool:
                raise ValueError("La marca de control A del plan debe ser booleana.")
            if requested:
                if button is not Button.A or index not in schedule:
                    raise ValueError("El control A exige una pulsación A con captura.")
                expected_controls[schedule[index]] = (index, hold, wait)
                control_frames += hold + 1 + wait
        step_regions = [control_regions(step) for step in steps]
        if expected_controls.keys() != controls.keys():
            raise ValueError("Cada control A debe corresponder al fotograma final de su paso.")
        if control_frames != extra:
            raise ValueError("La duración declarada de los controles A no coincide con los pasos del plan.")
        for final, (index, hold, wait) in expected_controls.items():
            check_control_evidence(source, controls[final], final, hold, wait, step_regions[index],
                                   initial_sha256=wanted.get(final - hold - 1 - wait))
        for number, name in final_files.items():
            _read_capture_rgb(source, number, name, wanted[number], "la captura final")
        if controls and metadata.get("mode") != EmulatorMode.LABORATORY.value:
            raise ValueError("Los controles A requieren una sesión de laboratorio.")
        spacing = metadata.get("control_context_step")
        if spacing is not None and (type(spacing) is not int or not 1 <= spacing <= 32):
            raise ValueError("Intervalo de contexto del control A inválido.")
        control_intervals = {}
        for final, (_, hold, wait) in expected_controls.items():
            release = final - wait
            start_index = bisect_right(capture_numbers, release - hold - 1)
            end_index = bisect_right(capture_numbers, final)
            samples = capture_numbers[start_index:end_index]
            interval = spacing
            if "control_context_step" not in metadata:
                # Las sesiones antiguas solo permiten inferir el intervalo.
                interval = samples[0] - release
                if not 1 <= interval <= wait:
                    raise ValueError("Intervalo de contexto del control A inválido.")
            stride = interval or wait
            if samples != [*range(release + stride, final, stride), final]:
                raise ValueError("El contexto del control A no respeta el intervalo.")
            if not all(number in context_records for number in samples[:-1]):
                raise ValueError("Falta una imagen de contexto del control A.")
            control_intervals[final] = interval
        if has_context_schedule and context_records.keys() != set(expected_context):
            raise ValueError("Las capturas de contexto no coinciden con el intervalo de la sesión.")
        context = {}
        for number, record in context_records.items():
            if record.get("checkpoint_sha256") != checkpoint_hash:
                raise ValueError("La captura de contexto debe corresponder al checkpoint de la sesión.")
            context[number] = wanted[number]
            _read_capture_rgb(source, number, record.get("archivo"), context[number], "la captura de contexto")
        summary = {"controles": len(controls), "difieren_durante": 0, "difieren_despues": 0,
                   "contexto": []}
        if regions:
            summary["regiones"] = [[b.x, b.y, b.width, b.height] for b in regions]
        rom = locate_red(LocalStorage(), checkpoint.rom_sha256)
        with PyBoyEmulator(rom.path, mode=EmulatorMode.LABORATORY,
                           expected_rom_sha256=rom.sha256) as emulator:
            emulator.restore_checkpoint(checkpoint)
            end = scheduled_end
            for step, expected_regions in zip(steps, step_regions, strict=True):
                button, hold, wait = _step_timing(step)
                stop = emulator.frame_number + wait + (hold + 1 if button else 0)
                if stop > end:
                    raise ValueError("La reproducción excede su duración declarada.")
                requested = step.get("control_a", False)
                event = controls.pop(stop, None)
                if requested != (event is not None):
                    raise ValueError("El control A no corresponde al paso declarado.")
                if requested:
                    interval = control_intervals[stop]
                    idle, comparison = replay_idle(emulator, hold, wait, interval, source, context, regions,
                                                   expected_regions=expected_regions)
                    summary["contexto"].append(comparison)
                held = emulator.press(button, hold) if button else None
                while next_frame is not None and next_frame <= stop:
                    if next_frame <= emulator.frame_number:
                        raise ValueError("Captura fuera de la espera causal del plan.")
                    frame = emulator.step(next_frame - emulator.frame_number)
                    if frame.sha256 != wanted[next_frame]:
                        raise ValueError("La reproducción diverge de la captura declarada.")
                    if (next_frame in anchor_locations
                            and str(emulator.read_memory(0xD363, 1)[0]) != anchor_locations[next_frame]):
                        raise ValueError("La ubicación declarada no coincide con el mapa reproducido.")
                    next_frame = next(ordered, None)
                if emulator.frame_number < stop:
                    frame = emulator.step(stop - emulator.frame_number)
                if step.get("sha256") is not None and frame.sha256 != step["sha256"]:
                    raise ValueError("La reproducción diverge de la huella del plan.")
                if requested:
                    verify_control(source, event, idle, held, frame)
                    if regions:
                        counts = comparison["pixeles_distintos"]
                        counts["durante"] = region_changes(held, idle[1].rgb, regions)
                        counts["despues"] = region_changes(frame, idle[2].rgb, regions)
                    summary["difieren_durante"] += event["control_a"]["difiere_durante"]
                    summary["difieren_despues"] += event["control_a"]["difiere_despues"]
            if controls:
                raise ValueError("Hay controles A sin justificar.")
            if next_frame is not None or emulator.frame_number != end:
                raise ValueError("La reproducción no cubre todas las capturas.")
        fingerprint = {
            "checkpoint": checkpoint_hash, "estado": hashlib.sha256(checkpoint.state).hexdigest(),
            "plan": hashlib.sha256(plan_data).hexdigest(),
            "capturas": hashlib.sha256(capture_data).hexdigest(),
        }
        return wanted, fingerprint, summary


def uniform_rgb(frame):
    color = frame.rgb[:3]
    return frame.rgb == color * (frame.width * frame.height)


def main():
    parser = argparse.ArgumentParser(description="Coteja capturas o reproduce controles A de una sesión privada.")
    parser.add_argument("session", type=Path, help="Directorio privado de la sesión.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--checkpoint", type=Path, help="Estado inicial de la reproducción de laboratorio.")
    mode.add_argument("--check-boot-captures", type=Path, metavar="PLAN",
                      help="Plan con huellas RGB para cotejar una sesión desde el arranque.")
    parser.add_argument("--rom-sha256", help="Huella de la ROM documentada en la sesión de arranque.")
    parser.add_argument("--region", type=int, nargs=4, action="append", default=[],
                        metavar=("X", "Y", "ANCHO", "ALTO"),
                        help="Compara píxeles con y sin A dentro de esta caja. Se puede repetir.")
    args = parser.parse_args()
    if args.check_boot_captures is not None:
        if not args.rom_sha256 or args.region:
            parser.error("El cotejo desde el arranque requiere --rom-sha256 y no acepta --region.")
        steps = json.loads(args.check_boot_captures.read_bytes(), object_pairs_hook=unique_json_keys)
        indices = check_boot_captures(args.session, steps, rom_sha256=args.rom_sha256)
        print(json.dumps({"capturas_cotejadas": len(indices), "indices_de_paso": indices}))
        return
    if args.rom_sha256:
        parser.error("--rom-sha256 se usa con --check-boot-captures.")
    regions = [Box(*coords) for coords in args.region]
    _, _, report = ReplayEvidence.replay_session(args.session, args.checkpoint, regions=regions)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
