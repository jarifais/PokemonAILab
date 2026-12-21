import json
from pathlib import Path

import numpy as np
import pytest

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Observation, Scene, SceneTracker
from pokemonailab.visual_corpus import read_corpus
from pokemonailab.visual_entities import Box, Detection, Entity, EntityRecognizer, SpanishGlyphReader, entity_metrics
from pokemonailab.visual_layout import has_dense_terrain


def frame(image):
    height, width = image.shape
    return ScreenFrame(0, width, height, np.repeat(image[:, :, None], 3, axis=2).tobytes())


@pytest.fixture
def background_review(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import BackgroundReview

    return BackgroundReview()


def test_background_review_checks_partial_cells_on_all_edges(background_review):
    tile = np.arange(64, dtype=np.uint8).reshape(8, 8)
    background_review.add(frame(tile))
    sample = np.tile(tile, (3, 3))[5:21, 6:22].copy()
    options = {"offset": (2, 3)}
    assert not background_review.unmatched(frame(sample), **options)
    sample[0, 0] ^= 1
    sample[-1, -1] ^= 1
    assert background_review.unmatched(frame(sample), **options) == [Box(0, 0, 2, 3), Box(10, 11, 6, 5)]
    with pytest.raises(ValueError, match="desplazamiento"):
        background_review.unmatched(frame(sample), offset=(0, 8))


def test_background_review_excludes_self_and_incomplete_references(background_review):
    image = np.zeros((8, 16), dtype=np.uint8)
    image[:, 8:] = 255
    background_review.add(frame(image), occluded=[Box(8, 0, 1, 1)])
    left, right = Box(0, 0, 8, 8), Box(8, 0, 8, 8)
    assert background_review.unmatched(frame(image)) == [left, right]
    assert background_review.unmatched(frame(image[:, 8:])) == [left]
    background_review.add(frame(image[:, :8]))
    assert background_review.unmatched(frame(image)) == [right]
    assert not background_review.unmatched(frame(image), occluded=[right])


def test_background_support_counts_each_other_frame_once_per_visible_cell(background_review):
    sample = frame(np.zeros((8, 16), dtype=np.uint8))
    left, right = Box(0, 0, 8, 8), Box(8, 0, 8, 8)
    background_review.add(sample)
    assert background_review.reference_counts(sample) == {left: 0, right: 0}
    # La misma referencia contiene dos celdas que coinciden en la mitad superior.
    pixels = np.zeros((8, 16), dtype=np.uint8)
    pixels[4:, 8:] = 255
    background_review.add(frame(pixels))
    background_review.add(frame(pixels))
    hidden = [Box(0, 4, 8, 4), right]
    assert background_review.reference_counts(sample, occluded=hidden) == {left: 1}
    pixels[4:, :8] = 85
    background_review.add(frame(pixels))
    assert background_review.reference_counts(sample, occluded=hidden) == {left: 2}
    assert background_review.reference_counts(sample) == {left: 1, right: 1}


def test_background_review_never_mixes_partial_matches(background_review):
    image = np.zeros((8, 16), dtype=np.uint8)
    image[:, 8:] = 255
    background_review.add(frame(image))
    mixed = frame(image[:, 4:12])
    assert background_review.unmatched(mixed, occluded=[Box(0, 0, 8, 7)]) == [Box(0, 0, 8, 8)]
    assert not background_review.unmatched(mixed, occluded=[Box(4, 0, 4, 8)])


def test_terrain_visibility_excludes_overlapping_windows_and_hidden_texture(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import BlockVisibility, terrain_block_visibility

    pixels = np.zeros((32, 33), dtype=np.uint8)
    pixels[:8, 16:] = 255
    pixels[16:, 16:] = 85
    pixels[24, 17] = 153
    windows = [Box(0, 0, 16, 16), Box(8, 0, 24, 8)]
    result = terrain_block_visibility(frame(pixels), occluded=windows)
    assert result == {
        Box(0, 0, 16, 16): BlockVisibility(0, 0),
        Box(16, 0, 16, 16): BlockVisibility(128, 1),
        Box(0, 16, 16, 16): BlockVisibility(256, 1),
        Box(16, 16, 16, 16): BlockVisibility(256, 2),
    }
    assert terrain_block_visibility(frame(pixels), occluded=reversed(windows)) == result
    with pytest.raises(ValueError, match="fuera"):
        terrain_block_visibility(frame(pixels), occluded=[Box(32, 0, 2, 1)])


def test_interaction_review_separates_counter_from_npc_behind_it(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import InteractionOcclusion, interaction_occlusion

    sample = frame(np.zeros((64, 48), dtype=np.uint8))
    position, target = Box(16, 48, 16, 16), Box(16, 32, 16, 16)
    behind = Box(16, 12, 16, 16)
    assert interaction_occlusion(sample, position, target, occluded=[behind]) == InteractionOcclusion(0, 0, 192)
    # La figura de paso cubre cuatro filas del objetivo y doce de la casilla de partida.
    moving = Box(26, 44, 16, 16)
    occluded = [behind, moving, Box(27, 45, 2, 2)]
    assert interaction_occlusion(sample, position, target, occluded=iter(occluded)) == (96, 24, 192)


def test_interaction_review_includes_head_and_flags_unseen_edges(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import interaction_occlusion

    sample = frame(np.zeros((48, 64), dtype=np.uint8))
    position = Box(16, 16, 16, 16)
    right = Box(32, 16, 16, 16)
    assert interaction_occlusion(sample, position, right, occluded=[Box(16, 12, 1, 1)]) == (1, 0, 0)
    assert interaction_occlusion(sample, right, position, occluded=[Box(0, 16, 1, 1)]) == (0, 0, 1)
    assert interaction_occlusion(sample, right, Box(48, 16, 16, 16), occluded=[]) == (0, 0, None)
    assert interaction_occlusion(sample, Box(16, 0, 16, 16), position, occluded=[]) == (None, 0, 0)
    for bad in [position, Box(32, 32, 16, 16), Box(48, 16, 16, 16), Box(32, 16, 8, 16)]:
        with pytest.raises(ValueError, match="contiguas"):
            interaction_occlusion(sample, position, bad, occluded=[])
    with pytest.raises(ValueError, match="fuera"):
        interaction_occlusion(sample, Box(-1, 16, 16, 16), Box(15, 16, 16, 16), occluded=[])


def test_target_context_distinguishes_repeated_motifs_by_the_tile_behind(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import compare_target_context

    before = np.arange(48 * 64, dtype=np.uint8).reshape(48, 64)
    after = np.zeros_like(before)
    after[:44, 10:] = before[4:, :54]
    after[12:16, 42:46] ^= 255
    old, new = Box(16, 16, 16, 16), Box(26, 12, 16, 16)
    first = [Box(32, 16, 4, 1)]
    second = [Box(42, 12, 1, 4)]
    result = compare_target_context(frame(before), frame(after), old, new,
                                    before_occluded=iter(first), after_occluded=iter(second))
    assert result.target == result.left == result.below == (256, 0)
    assert result.above == (192, 0)
    assert result.right == (249, 9)
    assert compare_target_context(frame(after), frame(before), new, old,
                                  before_occluded=second, after_occluded=first) == result


def test_target_context_retains_missing_evidence_and_checks_both_boxes(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import compare_target_context

    pixels = np.zeros((48, 48), dtype=np.uint8)
    corner, centre = Box(0, 0, 16, 16), Box(16, 16, 16, 16)
    changed = pixels.copy()
    changed[16, 16] = 255
    result = compare_target_context(frame(pixels), frame(changed), corner, centre,
                                    after_occluded=[Box(16, 32, 16, 16)])
    assert result.above == result.left == result.below == (0, 0)
    assert result.target == (256, 1)
    assert result.right == (256, 0)
    for bad in [Box(0, 0, 16, 8), Box(33, 0, 16, 16), Box(1.5, 0, 16, 16)]:
        for pair in [(bad, centre), (centre, bad)]:
            with pytest.raises(ValueError):
                compare_target_context(frame(pixels), frame(changed), *pair)


def test_shifted_terrain_grid_matches_clipped_edges_and_respects_masks(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import terrain_block_visibility, terrain_pattern_candidates

    pattern = np.arange(256, dtype=np.uint8).reshape(16, 16)
    catalog = {"a": (frame(pattern), Box(0, 0, 16, 16))}
    image = np.tile(pattern, (3, 3))[4:36, 11:43].copy()
    image[0, 0] ^= 1
    image[-1, -1] ^= 1
    options = dict(offset=(5, 12), occluded=[Box(0, 0, 1, 1)])
    sample = frame(image)
    visibility = terrain_block_visibility(sample, **options)
    hits = terrain_pattern_candidates(sample, catalog, min_visible=1, **options)
    assert len(visibility) == 9 and hits.keys() == visibility.keys()
    assert sum(v.visible_pixels for v in visibility.values()) == image.size - 1
    assert visibility[Box(0, 0, 5, 12)].visible_pixels == 59
    assert [b for b, names in hits.items() if not names] == [Box(21, 28, 11, 4)]
    assert terrain_pattern_candidates(sample, catalog, min_visible=256, **options) == {
        Box(5, 12, 16, 16): ("a",),
    }


def test_shifted_terrain_grid_keeps_default_and_checks_offset(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import terrain_block_visibility, terrain_pattern_candidates

    sample = frame(np.zeros((12, 10), dtype=np.uint8))
    assert not terrain_pattern_candidates(sample, {}, min_visible=1)
    assert terrain_pattern_candidates(sample, {}, min_visible=120, offset=(0, 0)) == {
        Box(0, 0, 10, 12): (),
    }
    for offset in ((-1, 0), (0, 16), (0.5, 1), (False, 1)):
        with pytest.raises(ValueError, match="cuadrícula"):
            terrain_block_visibility(sample, offset=offset)
        with pytest.raises(ValueError, match="cuadrícula"):
            terrain_pattern_candidates(sample, {}, min_visible=1, offset=offset)


def test_terrain_candidates_keep_ambiguity_and_distinguish_unknown_from_hidden(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import terrain_pattern_candidates

    left, right, unknown = (Box(x, 0, 16, 16) for x in (0, 16, 32))
    image = np.tile(np.arange(16, dtype=np.uint8), (16, 4))
    right.crop(image)[:12] += 1
    unknown.crop(image)[15, 15] += 1
    source = frame(image)
    patterns = {"a": (source, left), "b": (source, right)}
    hidden = [Box(0, 0, 10, 12), Box(6, 0, 10, 12), Box(48, 0, 16, 16)]
    left.crop(image)[:12] = 123
    sample = frame(image)
    assert terrain_pattern_candidates(sample, patterns, min_visible=64, occluded=iter(hidden)) == {
        left: ("a", "b"), right: ("b",), unknown: (),
    }
    assert terrain_pattern_candidates(sample, patterns, min_visible=65, occluded=hidden) == {
        right: ("b",), unknown: (),
    }
    assert terrain_pattern_candidates(sample, {}, min_visible=1, occluded=hidden) == {
        left: (), right: (), unknown: (),
    }


def test_terrain_candidates_validate_patterns_even_with_no_visible_blocks(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import terrain_pattern_candidates

    sample = frame(np.zeros((16, 16), dtype=np.uint8))
    hidden = [Box(0, 0, 16, 16)]
    with pytest.raises(ValueError, match="visibles"):
        terrain_pattern_candidates(sample, {}, min_visible=False)
    for region in (Box(0, 0, 16, 15), Box(1, 0, 16, 16)):
        with pytest.raises(ValueError):
            terrain_pattern_candidates(sample, {"a": (sample, region)}, min_visible=1, occluded=hidden)


def test_terrain_candidates_use_exposed_floor_without_counting_hidden_blocks(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import TerrainReference, terrain_pattern_candidates

    left, right = Box(0, 0, 16, 16), Box(16, 0, 16, 16)
    background = np.tile(np.arange(16, dtype=np.uint8), (16, 2))
    background[7, 24] = 90
    source = frame(background)
    patterns = {"a": (source, left), "b": (source, right)}
    before = background.copy()
    before[:12, :16] = 170
    options = dict(occluded=[Box(0, 0, 16, 12), right], min_visible=64)
    after = np.full_like(before, 200)
    after[:10, 3:19] = left.crop(background)[2:12]
    ref = TerrainReference(frame(after), (-3, 2), (Box(0, 10, 32, 6),))

    def review(*refs):
        return terrain_pattern_candidates(frame(before), patterns, references=iter(refs), **options)

    assert review() == {left: ("a", "b")}
    assert review(ref) == {left: ("a",)}
    assert review(ref._replace(shift=(32, 0))) == review()
    options["min_visible"] = 65
    assert review(ref) == {}
    with pytest.raises(ValueError, match="enteros"):
        review(ref._replace(shift=(False, 0)))
    with pytest.raises(ValueError, match="dimensiones"):
        review(TerrainReference(frame(after[:, :-1])))


def test_terrain_candidates_reject_conflicts_even_under_original_occlusion(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import TerrainReference, terrain_pattern_candidates

    left, right = Box(0, 0, 16, 16), Box(16, 0, 16, 16)
    image = np.zeros((16, 32), dtype=np.uint8)
    plain = frame(image)
    image[0, 0] = 255
    marked = frame(image)
    patterns = {"a": (plain, left), "b": (marked, left)}
    for refs in ((plain, marked), (marked, plain)):
        result = terrain_pattern_candidates(plain, patterns, min_visible=1, occluded=[Box(0, 0, 1, 1)],
                                            references=map(TerrainReference, refs))
        assert result == {left: (), right: ("a",)}


def test_visible_block_search_checks_all_origins_and_only_exposed_pixels(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import matching_visible_blocks

    reference = np.random.default_rng(38).integers(0, 256, (21, 22), dtype=np.uint8)
    region = Box(5, 2, 16, 16)
    target = np.zeros((29, 48), dtype=np.uint8)
    shifted, corner = Box(3, 5, 16, 16), Box(32, 13, 16, 16)
    for box in (shifted, corner):
        box.crop(target)[:] = region.crop(reference)
    shifted.crop(target)[12:] ^= 255
    exclusions = [Box(3, 17, 12, 4), Box(11, 17, 8, 4)]

    def search(minimum, hidden=()):
        return matching_visible_blocks(frame(target), frame(reference), region,
                                       min_visible=minimum, occluded=iter(hidden))

    assert search(192) == search(193, exclusions) == {corner: 256}
    assert search(192, exclusions) == {shifted: 192, corner: 256}
    shifted.crop(target)[11, 0] ^= 255
    assert search(192, exclusions) == {corner: 256}
    assert not search(1, [Box(0, 0, 48, 29)])
    for minimum in (0, 257, True, 1.5):
        with pytest.raises(ValueError, match="visibles"):
            search(minimum)
    with pytest.raises(ValueError, match="16 × 16"):
        matching_visible_blocks(frame(target), frame(reference), Box(0, 0, 16, 12), min_visible=1)


def test_visible_block_search_keeps_overlapping_alternatives(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import matching_visible_blocks

    image = np.tile(np.arange(8, dtype=np.uint8), (16, 3))
    sample = frame(image)
    region = Box(0, 0, 16, 16)
    assert matching_visible_blocks(sample, sample, region, min_visible=256) == {
        region: 256, Box(8, 0, 16, 16): 256,
    }
    assert not matching_visible_blocks(frame(image[:15]), sample, region, min_visible=1)


def test_visible_pixels_follow_shift_and_exclude_occlusions_in_both_views(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import compare_visible_pixels

    before = np.arange(120, dtype=np.uint8).reshape(10, 12)
    after = np.roll(before, (2, -3), axis=(0, 1))
    after[:2] = 255
    after[:, 9:] = 255
    after[3, 0:3] = 255
    masks = dict(before_occluded=[Box(3, 1, 1, 1)], after_occluded=[Box(1, 3, 1, 1)])
    result = compare_visible_pixels(frame(before), frame(after), shift=(-3, 2), **masks)
    assert (result.compared, result.changed) == (70, 1)
    assert compare_visible_pixels(frame(after), frame(before), shift=(3, -2),
                                  before_occluded=masks["after_occluded"],
                                  after_occluded=masks["before_occluded"]) == result
    for region, expected in [(Box(0, 3, 2, 1), (0, 0)), (Box(2, 3, 1, 1), (1, 1)),
                             (Box(8, 1, 4, 3), (2, 0))]:
        assert compare_visible_pixels(frame(before), frame(after), shift=(-3, 2),
                                      region=region, **masks) == expected


def test_visible_masks_separate_revealed_floor_from_changes_and_scrolling(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import visible_pixel_masks

    before = np.zeros((16, 32), dtype=np.uint8)
    before[4:8, 8:16] = 90
    after = np.zeros_like(before)
    after[3:7, 10:18] = 150
    after[7, 17] = 150  # Un píxel fuera de la caja anotada.
    after[:2] = 255
    after[:, -3:] = 255
    masks = visible_pixel_masks(frame(before), frame(after), shift=(-3, 2),
                                before_occluded=[Box(8, 4, 8, 4)], after_occluded=[Box(10, 3, 8, 4)])
    expected = np.zeros_like(before, dtype=bool)
    expected[6:10, 5:13] = True
    expected[6, 10:13] = False
    assert np.array_equal(masks.revealed, expected)
    assert np.argwhere(masks.changed).tolist() == [[7, 17]]
    assert masks.common[7, 17] and not (masks.common & masks.revealed).any()
    assert all(not m[:2].any() and not m[:, -3:].any() for m in masks)


def test_visible_masks_restrict_revealed_pixels_to_the_comparison_region(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import visible_pixel_masks

    sample = frame(np.zeros((16, 32), dtype=np.uint8))
    hidden = Box(0, 0, 16, 16)
    masks = visible_pixel_masks(sample, sample, before_occluded=[hidden, hidden],
                                region=Box(8, 0, 16, 16))
    assert masks.common.sum() == masks.revealed.sum() == 128
    assert not masks.changed.any()
    assert not any(m.any() for m in visible_pixel_masks(sample, sample, shift=(32, 0)))


def test_visible_pixels_distinguish_no_overlap_from_identical_views(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import compare_visible_pixels

    sample = frame(np.zeros((12, 16), dtype=np.uint8))
    assert compare_visible_pixels(sample, sample) == (192, 0)
    for shift in [(16, 0), (0, -13)]:
        assert compare_visible_pixels(sample, sample, shift=shift) == (0, 0)
    with pytest.raises(ValueError, match="enteros"):
        compare_visible_pixels(sample, sample, shift=(True, 1))
    with pytest.raises(ValueError, match="dimensiones"):
        compare_visible_pixels(sample, frame(np.zeros((11, 16), dtype=np.uint8)))
    with pytest.raises(ValueError, match="fuera"):
        compare_visible_pixels(sample, sample, region=Box(1, 0, 16, 12))


def test_terrain_review_separates_newly_exposed_blocks_from_visible_changes(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import compare_terrain_blocks

    before = np.zeros((32, 48), dtype=np.uint8)
    after = before.copy()
    after[0, 0] = 1
    after[16:] = 255
    changes = compare_terrain_blocks(
        frame(before), frame(after), before_occluded=[Box(16, 15, 1, 1)],
        after_occluded=[Box(0, 16, 48, 16)],
    )
    assert changes == {Box(0, 0, 16, 16): 1, Box(16, 0, 16, 16): None, Box(32, 0, 16, 16): 0}


def test_terrain_review_applies_background_shift_before_checking_occlusion(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import compare_terrain_blocks

    before = np.random.default_rng(42).integers(0, 256, (32, 49), dtype=np.uint8)
    after = np.roll(before, (16, -8), axis=(0, 1))
    changes = compare_terrain_blocks(
        frame(before), frame(after), shift=(-8, 16), before_occluded=[Box(39, 0, 1, 1)],
        after_occluded=[Box(0, 0, 32, 16)],
    )
    assert changes == {Box(32, 0, 16, 16): None, Box(0, 16, 16, 16): 0,
                       Box(16, 16, 16, 16): None, Box(32, 16, 16, 16): None}
    with pytest.raises(ValueError, match="dimensiones"):
        compare_terrain_blocks(frame(before), frame(after[:, :-1]))
    with pytest.raises(ValueError, match="enteros"):
        compare_terrain_blocks(frame(before), frame(after), shift=(0, 0.5))


def test_terrain_references_distinguish_changes_from_missing_views(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import BlockEvidence, TerrainReference, compare_terrain_references

    image = np.random.default_rng(23).integers(0, 256, (16, 48), dtype=np.uint8)
    left, middle, right = (Box(x, 0, 16, 16) for x in (0, 16, 32))
    target = frame(image)
    shifted = TerrainReference(frame(np.roll(image, -16, axis=1)), (16, 0))
    image[0, 16] ^= 1
    changed = TerrainReference(frame(image), occluded=(Box(0, 0, 1, 1),))
    refs = [TerrainReference(target), shifted, changed, shifted]
    assert compare_terrain_references(target, refs, occluded=iter([right])) == {
        left: BlockEvidence(0, 0, 2), middle: BlockEvidence(1, 1, 0),
    }
    assert compare_terrain_references(target, [], occluded=[left, middle]) == {right: BlockEvidence(0, 0, 0)}
    for conflict in (shifted._replace(shift=(0, 0)), shifted._replace(occluded=(left,))):
        with pytest.raises(ValueError, match="incompatibles"):
            compare_terrain_references(target, [shifted, conflict])


def test_stable_changes_require_repeated_exposure_and_exclude_motion(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import TerrainReference, stable_terrain_changes

    original = np.arange(32, dtype=np.uint8).reshape(4, 8)
    revised = original.copy()
    revised[1, 1:5] += 50
    before = [TerrainReference(frame(original)),
              TerrainReference(frame(np.roll(original, 1, axis=1)), (-1, 0), (Box(3, 1, 1, 1),))]
    moving = revised.copy()
    moving[1, 3] += 1
    after = [TerrainReference(frame(revised)), TerrainReference(frame(moving)),
             TerrainReference(frame(np.roll(revised, -1, axis=0)), (0, 1))]
    result = stable_terrain_changes(iter(before), iter(after))
    expected = np.ones_like(original, dtype=bool)
    expected[:, -1] = False  # El borde no se ve dos veces en el primer grupo.
    expected[1, 2:4] = False  # Una oclusión y una discrepancia entre tres vistas.
    assert np.array_equal(result.comparable, expected)
    assert np.argwhere(result.changed).tolist() == [[1, 1], [1, 4]]
    assert not stable_terrain_changes(before * 2, after, min_views=3).comparable.any()
    assert not stable_terrain_changes(before, [after[0]] * 2).changed.any()


def test_stable_changes_can_require_all_distinct_views_per_group(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import TerrainReference, stable_terrain_changes

    pixels = np.arange(48, dtype=np.uint8).reshape(6, 8)
    other = pixels.copy()
    other[2, 1:4] += 50
    before = [TerrainReference(frame(pixels)),
              TerrainReference(frame(np.roll(pixels, 1, axis=0)), (0, -1))]
    after = [TerrainReference(frame(other)),
             TerrainReference(frame(np.roll(other, 1, axis=1)), (-1, 0), (Box(3, 2, 1, 1),)),
             TerrainReference(frame(np.roll(other, -1, axis=0)), (0, 1))]
    assert stable_terrain_changes(before, after).changed.sum() == 3
    result = stable_terrain_changes(iter(before * 2), iter(after), require_all=True)
    expected = np.zeros_like(pixels, dtype=bool)
    expected[1:5, :7] = True
    expected[2, 2] = False
    assert np.array_equal(result.comparable, expected)
    assert np.argwhere(result.changed).tolist() == [[2, 1], [2, 3]]
    assert not stable_terrain_changes(before * 2, after, min_views=3, require_all=True).comparable.any()


def test_stable_changes_validate_groups_and_alignment(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import TerrainReference, stable_terrain_changes

    ref = TerrainReference(frame(np.zeros((4, 8), dtype=np.uint8)))
    with pytest.raises(ValueError, match="antes y después"):
        stable_terrain_changes([ref], [])
    with pytest.raises(ValueError, match="booleano"):
        stable_terrain_changes([ref], [ref], require_all=1)
    for minimum in (1, True, 2.5):
        with pytest.raises(ValueError, match="dos vistas"):
            stable_terrain_changes([ref], [ref], min_views=minimum)
    with pytest.raises(ValueError, match="incompatibles"):
        stable_terrain_changes([ref, ref._replace(shift=(1, 0))], [ref])
    with pytest.raises(ValueError, match="dimensiones"):
        stable_terrain_changes([ref], [TerrainReference(frame(np.zeros((8, 4), dtype=np.uint8)))])


def test_terrain_variations_group_exact_sequences_and_keep_returns(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import TerrainReference, TerrainVariation, terrain_variations

    a = np.arange(256, dtype=np.uint8).reshape(16, 16)
    b = np.flipud(a)
    c = np.fliplr(a)
    start = frame(np.hstack([a, a, a, b, a]))
    middle = frame(np.hstack([b, b, c, b, b]))
    end = frame(np.hstack([c, c, c, b, a]))
    boxes = [Box(16*i, 0, 16, 16) for i in range(5)]
    refs = map(TerrainReference, [middle, end, start])
    assert terrain_variations(start, refs) == [
        TerrainVariation(tuple(boxes[:2]), (0, 1, 2, 0)),
        TerrainVariation((boxes[2],), (0, 1, 1, 0)),
        TerrainVariation((boxes[4],), (0, 1, 0, 0)),
    ]
    assert not terrain_variations(start, [])
    assert not terrain_variations(start, [TerrainReference(start)])


def test_terrain_variations_exclude_partial_or_missing_views(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import TerrainReference, TerrainVariation, terrain_variations

    image = np.zeros((16, 80), dtype=np.uint8)
    other = image.copy()
    other[:, 8:72] = 128
    shifted = TerrainReference(frame(other), (-8, 0), (Box(24, 0, 1, 1),))
    assert terrain_variations(frame(image), [shifted], occluded=[Box(47, 15, 1, 1)]) == [
        TerrainVariation((Box(0, 0, 16, 16), Box(48, 0, 16, 16)), (0, 1)),
    ]
    with pytest.raises(ValueError, match="dimensiones"):
        terrain_variations(frame(image), [TerrainReference(frame(image[:, :-1]))])
    with pytest.raises(ValueError, match="enteros"):
        terrain_variations(frame(image), [shifted._replace(shift=(0.5, 0))])


def test_terrain_shifts_keep_repeated_patterns_and_reject_uniform_evidence(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import matching_terrain_shifts

    tile = np.arange(256, dtype=np.uint8).reshape(16, 16)
    sample = frame(np.tile(tile, (1, 3)))
    assert matching_terrain_shifts(sample, sample, min_blocks=2) == {
        (-16, 0): 2, (0, 0): 3, (16, 0): 2,
    }
    blank = frame(np.zeros((32, 48), dtype=np.uint8))
    assert matching_terrain_shifts(blank, blank, min_blocks=1) == {}
    with pytest.raises(ValueError, match="entero positivo"):
        matching_terrain_shifts(sample, sample, min_blocks=0)


def test_terrain_shift_evidence_counts_patterns_per_alignment(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import TerrainShiftEvidence, terrain_shift_evidence

    tile = np.arange(256, dtype=np.uint8).reshape(16, 16)
    image = np.hstack([tile, 255 - tile, tile, np.zeros_like(tile)])
    sample = frame(image)
    evidence = terrain_shift_evidence(sample, sample, min_blocks=1)
    assert evidence == {(0, 0): TerrainShiftEvidence(3, 2)}
    # Al tapar el segundo motivo y el bloque uniforme reaparecen dos alternativas.
    masks = [Box(16, 0, 1, 1), Box(48, 0, 1, 1)]
    masked = terrain_shift_evidence(sample, sample, min_blocks=1,
                                    before_occluded=masks, after_occluded=masks)
    assert masked == {(-32, 0): (1, 1), (0, 0): (2, 1), (32, 0): (1, 1)}


def test_terrain_shifts_exclude_masks_and_veto_a_single_changed_pixel(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from label_vision import matching_terrain_shifts

    before = np.random.default_rng(16).integers(0, 256, (48, 64), dtype=np.uint8)
    before[0:16, 16:32] = 0
    after = np.zeros_like(before)
    after[16:, :-16] = before[:-16, 16:]
    after[32, 16] ^= 1
    masks = dict(before_occluded=[Box(32, 16, 1, 1)], after_occluded=[Box(32, 16, 16, 16)])
    assert matching_terrain_shifts(frame(before), frame(after), min_blocks=3, **masks) == {(-16, 16): 3}
    assert not matching_terrain_shifts(frame(before), frame(after), min_blocks=3)
    after[16, 0] = 1
    assert not matching_terrain_shifts(frame(before), frame(after), min_blocks=3, **masks)


def test_tracker_requires_consecutive_frames_and_resets_after_rewind():
    tracker = SceneTracker()

    def observe(scene, number):
        return tracker.update(Observation(scene, 0.9, number, "hash")).scene

    assert observe(Scene.MAP, 4) == Scene.UNKNOWN
    assert observe(Scene.MAP, 5) == Scene.MAP
    assert observe(Scene.MENU, 6) == Scene.UNKNOWN
    assert observe(Scene.MENU, 7) == Scene.MENU
    assert observe(Scene.MENU, 2) == Scene.UNKNOWN
    assert observe(Scene.UNKNOWN, 3) == Scene.UNKNOWN
    assert observe(Scene.MENU, 4) == Scene.UNKNOWN


@pytest.mark.parametrize("collision", ["sesion", "ubicacion", "checkpoint", "similar", "ninguna"])
def test_corpus_blocks_cross_split_leakage(tmp_path, collision):
    image = np.random.default_rng(42).integers(15, 235, (144, 160), dtype=np.uint8)
    other = image + 10 if collision == "similar" else np.flip(image, axis=1)
    (tmp_path / "first.rgb").write_bytes(frame(image).rgb)
    (tmp_path / "second.rgb").write_bytes(frame(other).rgb)
    first = dict(split="entrenamiento", sesion="A", ubicacion="Casa", escena="mapa", fotograma=0,
                 archivo="first.rgb")
    second = dict(split="prueba", sesion="B", ubicacion="Pueblo", escena="mapa", fotograma=1,
                  archivo="second.rgb")
    if collision in ("sesion", "ubicacion"):
        second[collision] = first[collision].lower()
    if collision == "checkpoint":
        first["checkpoint_sha256"] = second["checkpoint_sha256"] = "a" * 64
    (tmp_path / "manifest.jsonl").write_text(
        "\n".join(map(json.dumps, (first, second))), encoding="utf-8"
    )
    if collision == "ninguna":
        assert len(read_corpus(tmp_path)) == 2
    else:
        with pytest.raises(ValueError, match="compartida|compartido|similar"):
            read_corpus(tmp_path)


def test_recognizes_visible_entity_at_a_new_position():
    marker = np.arange(16, dtype=np.uint8).reshape(4, 4) * 16
    pixels = np.full((16, 20), 255, dtype=np.uint8)
    pixels[5:9, 7:11] = marker
    recognizer = EntityRecognizer([(Entity.DOOR, frame(marker), Box(0, 0, 4, 4))])
    detections = recognizer.observe(frame(pixels), stride=1, threshold=1)
    assert [(d.entity, d.box) for d in detections] == [(Entity.DOOR, Box(7, 5, 4, 4))]


def test_spanish_glyphs_and_unknown_cells():
    enye = np.full((8, 8), 255, dtype=np.uint8)
    enye[:, 1:3] = 0
    accented = np.flip(enye, axis=1)
    unknown = np.zeros((8, 8), dtype=np.uint8)
    cell = Box(0, 0, 8, 8)
    reader = SpanishGlyphReader([("ñ", frame(enye), cell), ("ó", frame(accented), cell)])
    screenshot = frame(np.hstack((enye, np.full_like(enye, 255), accented, unknown)))
    assert reader.read(screenshot, Box(0, 0, 32, 8)) == "ñ ó�"


def test_calibration_warns_when_an_accent_can_be_lost(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from calibrate_glyphs import build

    image = np.full((144, 160), 255, dtype=np.uint8)
    for x, marks in enumerate((0, 2, 1, 5)):
        image[3:7, 8*x:8*x+4] = 0
        image[0, 8*x:8*x+marks] = 0
    screen = frame(image)
    (tmp_path / "cells.rgb").write_bytes(screen.rgb)
    label = dict(archivo="cells.rgb", x=0, y=0, texto="eéèX")
    catalog = build(tmp_path, [label, label])
    assert catalog["near_matches"] == [
        {"characters": ["e", "è"], "pixels": 1},
        {"characters": ["e", "é"], "pixels": 2},
        {"characters": ["è", "é"], "pixels": 1},
    ]
    assert catalog["collisions"] == []
    examples = [(g["character"], screen, Box(*g["box"])) for g in catalog["glyphs"]]
    region = Box(0, 0, 16, 8)
    assert SpanishGlyphReader(examples[:1]).read(screen, region) == "ee"
    assert SpanishGlyphReader(examples).read(screen, region) == "eé"

    # La distancia mínima entre variantes es cero si hay una colisión exacta.
    conflict = build(tmp_path, [label, dict(label, texto="é")])
    assert conflict["collisions"] == [["e", "é"]]
    assert conflict["coverage"]["é"] == 2
    assert [row["characters"] for row in conflict["near_matches"]] == [["e", "è"], ["è", "é"]]


def test_dialogue_patterns_match_across_rows_padding_offsets_and_arrows(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from calibrate_glyphs import dialogue_line_patterns

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    assert dialogue_line_patterns(frame(pixels)) == {}
    pixels[115:118, 18:21] = 0
    pattern = dialogue_line_patterns(frame(pixels))[Box(8, 112, 144, 8)]
    assert len(pattern) == 1
    shifted = np.full_like(pixels, 255)
    shifted[113:116, 13:16] = 0
    shifted[129:132, 141:144] = 0
    for row, inset in enumerate((0, 0, 1, 2, 3), start=1):
        shifted[126 + row, 147 + inset:154 - inset] = 0
    assert dialogue_line_patterns(frame(shifted), (3, -2)) == {
        Box(11, 110, 144, 8): pattern, Box(11, 126, 136, 8): pattern,
    }


def test_dialogue_patterns_keep_internal_spaces_and_single_pixel_accents(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from calibrate_glyphs import dialogue_line_patterns

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    for x in (11, 27):
        pixels[115:119, x] = 0
    box = Box(8, 112, 144, 8)
    plain, space, repeated = dialogue_line_patterns(frame(pixels))[box]
    assert plain == repeated and space == 0
    pixels[112, 28] = 0
    first, space, accented = dialogue_line_patterns(frame(pixels))[box]
    assert first == plain and space == 0 and (accented ^ plain).bit_count() == 1


def test_dialogue_review_finds_missing_accents_even_when_ocr_returns_letters(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from calibrate_glyphs import review_dialogue_glyphs

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    original = Box(11, 110, 8, 8)
    accented = Box(27, 110, 8, 8)
    for box in (original, accented):
        box.crop(pixels)[3:7, 2:6] = 0
    accented.crop(pixels)[0, 4] = 0
    accented.crop(pixels)[1, 3] = 0
    screen = frame(pixels)
    base = ("a", screen, original)
    reader = SpanishGlyphReader([base])
    assert reader.read(screen, Box(11, 110, 24, 8)) == "a a"
    assert review_dialogue_glyphs(screen, reader, (3, -2)) == {accented: "a"}
    expanded = SpanishGlyphReader([base, ("á", screen, accented)])
    assert review_dialogue_glyphs(screen, expanded, (3, -2)) == {}
    assert expanded.read(screen, Box(11, 110, 24, 8)) == "a á"


def test_dialogue_review_preserves_unknowns_and_faint_cells_but_excludes_arrow(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from calibrate_glyphs import review_dialogue_glyphs

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    pixels[112:120, 8:16] = 0
    pixels[128, 136] = 0
    arrow = Box(144, 128, 8, 8)
    for row, inset in enumerate((0, 0, 1, 2, 3), start=1):
        arrow.crop(pixels)[row, inset:7-inset] = 0
    reader = SpanishGlyphReader([])
    expected = {Box(8, 112, 8, 8): "�", Box(136, 128, 8, 8): " "}
    assert review_dialogue_glyphs(frame(pixels), reader) == expected
    arrow.crop(pixels)[5, 3] = 255
    assert review_dialogue_glyphs(frame(pixels), reader) == {**expected, arrow: "�"}


def test_calibration_distinguishes_missing_digits_from_unreadable_variants(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from calibrate_glyphs import build

    image = np.full((144, 160), 255, dtype=np.uint8)
    image[:8, 0:16] = 0
    image[:8, 24:28] = 0
    screen = frame(image)
    (tmp_path / "digits.rgb").write_bytes(screen.rgb)
    labels = [dict(archivo="digits.rgb", x=0, y=0, texto="6786")]
    catalog = build(tmp_path, labels)
    assert catalog["missing_digits"] == list("0123459")
    assert catalog["ambiguous_digits"] == ["7", "8"]
    reader = SpanishGlyphReader((g["character"], screen, Box(*g["box"])) for g in catalog["glyphs"])
    assert [reader.read_integer(screen, Box(x, 0, 8, 8), minimum=0, maximum=9)
            for x in (0, 8, 16, 24)] == [None, None, None, 6]


def test_glyph_ties_distinguish_variants_from_conflicting_characters():
    cell = Box(0, 0, 8, 8)
    target = np.full((8, 8), 255, dtype=np.uint8)
    target[:, 3:5] = 0
    left, right = target.copy(), target.copy()
    left[0, 0] = right[-1, -1] = 0
    variants = [("á", frame(left), cell), ("á", frame(right), cell)]
    reader = SpanishGlyphReader(variants)
    assert reader.read(frame(target), cell, max_errors=0) == "�"
    assert reader.read(frame(target), cell, max_errors=1) == "á"
    collision = SpanishGlyphReader([*variants, ("é", frame(left), cell), *variants])
    assert collision.read(frame(left), cell, max_errors=0) == "�"
    assert collision.read(frame(target), cell, max_errors=1) == "�"
    assert collision.read(frame(right), cell, max_errors=1) == "á"


def test_glyph_distance_matches_pixel_count_in_offset_multiline_region():
    rng = np.random.default_rng(42)
    pixels = rng.integers(0, 256, (21, 31, 3), dtype=np.uint8)
    screen = ScreenFrame(0, 31, 21, pixels.tobytes())
    cell = Box(3, 5, 8, 8)
    reference = pixels[5:13, 3:11].copy()
    pixels[5:13, 11:19] = 255
    pixels[13:21, 3:11] = reference
    pixels[13:21, 11:19] = reference
    pixels[13, 3] = 255 - reference[0, 0]
    pixels[20, 10] = 255 - reference[7, 7]
    changed = ScreenFrame(1, 31, 21, pixels.tobytes())
    reader = SpanishGlyphReader([("X", screen, cell)])
    region = Box(3, 5, 16, 16)
    assert reader.read(changed, region, max_errors=1) == "X\n�X"
    assert reader.read(changed, region, max_errors=2) == "X\nXX"


def test_entity_metrics_match_only_once_and_report_missing_support():
    box = Box(5, 5, 8, 8)
    duplicates = [Detection(Entity.DOOR, box, 0.9), Detection(Entity.DOOR, box, 0.8)]
    result = entity_metrics([(duplicates, [(Entity.DOOR, box), (Entity.NPC, box)])])
    assert result[Entity.DOOR] == {"tp": 1, "fp": 1, "fn": 0, "precision": 0.5, "recall": 1}
    assert result[Entity.NPC]["recall"] == 0
    assert result[Entity.PATH]["recall"] is None


def test_terrain_requires_spatially_distributed_texture():
    pixels = (np.indices((144, 160)).sum(axis=0) % 2 * 255).astype(np.uint8)
    assert has_dense_terrain(frame(pixels))
    pixels[0:80, 80:] = 255
    assert not has_dense_terrain(frame(pixels))
