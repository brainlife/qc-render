import os

from qc_render.budget import DPI, MAX_IMAGES, MAX_TOTAL_BYTES, enforce_budget
from qc_render.qcjson import Item


def fake_png(d, name, kb):
    (d / name).write_bytes(os.urandom(kb * 1000))
    return Item(name, name, "slices", None)


def test_constants_match_the_design():
    assert (MAX_IMAGES, MAX_TOTAL_BYTES, DPI) == (6, 600_000, 80)


def test_budget_keeps_six_and_drops_oversize(tmp_path):
    items = [fake_png(tmp_path, f"{i}.png", kb=150) for i in range(8)]
    kept, skipped = enforce_budget(tmp_path, items)
    assert len(kept) == 4 and sum((tmp_path / i.file).stat().st_size for i in kept) <= 600_000
    assert skipped[0].startswith("budget: dropped") and not (tmp_path / "7.png").exists()


def test_small_images_beyond_six_are_dropped(tmp_path):
    kept, skipped = enforce_budget(tmp_path, [fake_png(tmp_path, f"{i}.png", kb=10) for i in range(7)])
    assert [i.file for i in kept] == [f"{i}.png" for i in range(6)] and skipped == ["budget: dropped 6.png"]


def test_within_budget_is_untouched(tmp_path):
    items = [fake_png(tmp_path, "a.png", kb=90)]
    assert enforce_budget(tmp_path, items) == (items, [])
