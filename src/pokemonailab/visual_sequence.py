"""Contexto cronológico sin puntuación para la evaluación visual."""

import json
from collections import defaultdict
from io import StringIO
from pathlib import Path

from .emulators import ScreenFrame
from .visual_corpus import unique_json_keys


def sequence_key(sample):
    return sample.session, sample.sequence


def read_context(root: Path, test):
    return read_context_snapshot(root, test)[0]


def read_context_snapshot(root: Path, test):
    """Devuelve los fotogramas de contexto y el manifiesto leído para cargarlos."""
    directory = root / "context"
    manifest = directory / "manifest.jsonl"
    try:
        manifest.stat()
    except FileNotFoundError:
        return {}, None
    if directory.resolve() != directory or manifest.is_symlink():
        raise ValueError("El contexto debe quedar dentro del corpus privado.")
    scored = defaultdict(dict)
    for row in test:
        if row.sequence is not None:
            scored[sequence_key(row)][row.frame.frame_number] = row.frame.sha256
    result = defaultdict(dict)
    seen = set()
    data = manifest.read_bytes()
    with StringIO(data.decode("utf-8"), newline=None) as file:
        for line_number, line in enumerate(file, 1):
            try:
                row = json.loads(line, object_pairs_hook=unique_json_keys)
            except ValueError as error:
                raise ValueError(f"Manifiesto de contexto, línea {line_number}: {error}") from error
            key = row["sesion"], row["secuencia"]
            number = row["fotograma"]
            if key not in scored or type(number) is not int or not 0 <= number <= max(scored[key]):
                raise ValueError("Contexto fuera de una secuencia de prueba o posterior a ella.")
            entry = (key, number)
            if entry in seen:
                raise ValueError(f"Fotograma de contexto duplicado dentro de la secuencia (línea {line_number}).")
            seen.add(entry)
            path = directory / row["archivo"]
            if path.resolve().parent != directory or path.suffix != ".rgb" or path.is_symlink():
                raise ValueError("Archivo de contexto fuera del directorio privado.")
            frame = ScreenFrame(number, 160, 144, path.read_bytes())
            if frame.sha256 != row["sha256"]:
                raise ValueError("Huella del fotograma de contexto incorrecta.")
            if number in scored[key]:
                if frame.sha256 != scored[key][number]:
                    raise ValueError("El contexto no reproduce el fotograma anotado.")
                continue  # La observación anotada se procesa exactamente una vez.
            result[key][number] = frame
    return result, data


def ordered_events(test, context):
    """Emite (fotograma, anotación o None, inicio de sesión) en orden causal."""
    groups = defaultdict(list)
    for row in test:
        key = sequence_key(row) if row.sequence is not None else (row.session, row.frame.frame_number)
        groups[key].append(row)
    for key, rows in groups.items():
        events = {number: (frame, None) for number, frame in context.get(key, {}).items()}
        for row in rows:
            number = row.frame.frame_number
            if number in events:
                raise ValueError("Número de fotograma anotado duplicado en la secuencia.")
            events[number] = row.frame, row
        for index, (_, (frame, row)) in enumerate(sorted(events.items())):
            yield frame, row, index == 0
