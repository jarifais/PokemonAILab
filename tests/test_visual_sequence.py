import json

import pytest

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Scene
from pokemonailab.visual_corpus import VisualSample
from pokemonailab.visual_sequence import ordered_events, read_context


def sample(number, session, sequence, value=0):
    return VisualSample(Scene.TRANSITION, "prueba", session, "ruta",
                        ScreenFrame(number, 160, 144, bytes([value]) * 69120), sequence, True)


def test_context_precedes_scores_and_resets_at_independent_branches(tmp_path):
    first = sample(48, "a", "a-1", 1)
    second = sample(52, "a", "a-1", 2)
    separate = sample(48, "a", "a-2", 3)
    context = tmp_path / "context"
    context.mkdir()
    before = sample(44, "a", "a-1").frame
    (context / "before.rgb").write_bytes(before.rgb)
    (context / "match.rgb").write_bytes(first.frame.rgb)
    data = [
        {"sesion": "a", "secuencia": "a-1", "fotograma": frame.frame_number,
         "archivo": filename, "sha256": frame.sha256}
        for filename, frame in (("match.rgb", first.frame), ("before.rgb", before))
    ]
    (context / "manifest.jsonl").write_text("\n".join(map(json.dumps, data)), encoding="utf-8")
    test = [second, first, separate]
    stream = list(ordered_events(test, read_context(tmp_path, test)))
    assert [(f.frame_number, r is not None, reset) for f, r, reset in stream] == [
        (44, False, True), (48, True, False), (52, True, False), (48, True, True),
    ]
    data[0]["fotograma"] = 53
    (context / "manifest.jsonl").write_text("\n".join(map(json.dumps, data)), encoding="utf-8")
    with pytest.raises(ValueError, match="posterior"):
        read_context(tmp_path, test)
