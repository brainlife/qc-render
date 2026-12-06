import json

from qc_render.cli import main
from qc_render.qcjson import Item, add_warning, write_qc_json


def test_upload_writes_nothing(job):
    (job.app_dir / "config.json").unlink()
    before = (job.vdir / "product.json").read_bytes()
    assert main(["anat", str(job.vdir)]) == 0
    assert not job.qc_dir.exists()
    assert (job.vdir / "product.json").read_bytes() == before


def test_unknown_datatype_is_a_noop_with_exit_0(job):
    assert main(["nope", str(job.vdir)]) == 0 and not job.qc_dir.exists()


def test_bad_arguments_still_exit_0(job):
    assert main([]) == 0


def test_qc_json_shape(tmp_path):
    p = write_qc_json(tmp_path, [Item("a.png", "A", "slices", None)], ["comparison skipped: x"])
    assert json.loads(p.read_text()) == {"version": 1, "skipped": ["comparison skipped: x"],
        "items": [{"file": "a.png", "title": "A", "kind": "slices", "compares": None, "note": ""}]}


def test_add_warning_creates_and_appends(tmp_path):
    add_warning(tmp_path, "one")
    (tmp_path / "product.json").write_text('{"errors": [], "meta": {}}')
    add_warning(tmp_path, "two")
    assert json.loads((tmp_path / "product.json").read_text())["warnings"] == ["two"]
