import json

import pytest

from qc_render.cli import main
from qc_render.context import load_context
from qc_render.renderers.anat import render_anat


def test_aligned_output_gets_slices_and_template_overlay(job, templates):
    items, skipped = render_anat(load_context(job.vdir), job.qc_dir)
    assert [i.file for i in items] == ["slices.png", "template.png"]
    assert items[1].compares == "template:MNI152_1mm" and items[1].kind == "overlay" and skipped == []
    assert all((job.qc_dir / i.file).stat().st_size > 1000 for i in items)


def test_brain_extraction_gets_input_overlay(job, templates):
    job.make_bet_like()
    items, _ = render_anat(load_context(job.vdir), job.qc_dir)
    assert [i.file for i in items] == ["slices.png", "input.png"]
    assert items[-1].compares == "input:input" and items[-1].note == "output region outlined on the App's input"


def test_inputs_gone_still_gives_slices(job, templates):
    job.staging_t1.unlink()
    job.set_app_config(template=None)
    items, skipped = render_anat(load_context(job.vdir), job.qc_dir)
    assert [i.file for i in items] == ["slices.png"] and any("no longer on disk" in s for s in skipped)


def test_template_far_away_is_skipped(job, templates):
    import nibabel as nib
    from conftest import ellipsoid
    nib.save(ellipsoid(origin=(600.0, 0.0, 0.0)), job.output_t1)
    items, skipped = render_anat(load_context(job.vdir), job.qc_dir)
    assert "template.png" not in [i.file for i in items]
    assert "comparison skipped: the output does not overlap template MNI152_1mm" in skipped


@pytest.mark.parametrize("bad", ["4d", "corrupt_gzip", "zeros"])
def test_unrenderable_output_warns_and_leaves_nothing(job, templates, bad):
    job.break_output(bad)
    assert main(["anat", str(job.vdir)]) == 0
    assert list(job.vdir.glob("secondary/**/*.png")) == []
    assert any(w.startswith("QC") for w in json.loads((job.vdir / "product.json").read_text())["warnings"])


def test_cli_end_to_end_writes_qc_json_within_budget(job, templates):
    assert main(["anat", str(job.vdir)]) == 0
    q = json.loads((job.qc_dir / "qc.json").read_text())
    assert [i["file"] for i in q["items"]] == ["slices.png", "template.png"] and q["skipped"] == []
    assert sum(p.stat().st_size for p in job.qc_dir.glob("*.png")) <= 600_000
    assert json.loads((job.vdir / "product.json").read_text())["warnings"] == []


def test_cli_with_dot_from_the_validator_dir(job, templates, monkeypatch):
    monkeypatch.chdir(job.vdir)
    assert main(["anat", "."]) == 0
    assert (job.qc_dir / "template.png").exists()


def test_output_space_differs_from_the_apps_template(job, templates):
    vcfg = json.loads((job.vdir / "config.json").read_text())
    vcfg["_inputs"][0]["meta"] = {"Space": "T1w"}
    vcfg["_inputs"][0]["tags"] = ["space-T1w"]
    (job.vdir / "config.json").write_text(json.dumps(vcfg))
    items, skipped = render_anat(load_context(job.vdir), job.qc_dir)
    assert [i.file for i in items] == ["slices.png"]
    assert "comparison skipped: output space T1w differs from template MNI152_1mm" in skipped


def test_unreadable_input_keeps_the_output_qc(job, templates):
    job.make_bet_like()
    job.set_app_config(input="../stagingtask/ds1")           # a directory, not a file
    items, skipped = render_anat(load_context(job.vdir), job.qc_dir)
    assert [i.file for i in items] == ["slices.png"] and any(s.startswith("comparison skipped: the App's input") for s in skipped)


def test_4d_input_keeps_the_output_qc_and_names_the_input(job, templates):
    import nibabel as nib
    import numpy as np
    job.make_bet_like()
    out = nib.load(job.output_t1)
    nib.save(nib.Nifti1Image(np.stack([out.get_fdata()] * 2, -1), out.affine), job.staging_t1)
    items, skipped = render_anat(load_context(job.vdir), job.qc_dir)
    assert [i.file for i in items] == ["slices.png"] and any("input" in s and "4D" in s for s in skipped)


def test_template_value_that_is_not_text_is_ignored(job, templates):
    job.set_app_config(template=["MNI152_1mm"])
    items, skipped = render_anat(load_context(job.vdir), job.qc_dir)
    assert [i.file for i in items] == ["slices.png"]
