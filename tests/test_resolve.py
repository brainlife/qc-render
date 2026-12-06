from conftest import ellipsoid
from qc_render.context import load_context
from qc_render.resolve import overlaps, resolve_input, resolve_template
from qc_render.templates import TEMPLATES, template_path


def test_template_from_app_config(job):
    assert resolve_template(load_context(job.vdir), {}, []) == ("MNI152_1mm", None)


def test_template_from_output_meta_space(job):
    job.set_app_config(template=None)
    assert resolve_template(load_context(job.vdir), {"Space": "MNI152NLin2009cAsym"}, [])[0] == "MNI152NLin2009cAsym"


def test_template_from_space_tag(job):
    job.set_app_config(template=None)
    assert resolve_template(load_context(job.vdir), {}, ["space-MNI152NLin6Asym"])[0] == "MNI152NLin6Asym"


def test_no_template_named(job):
    job.set_app_config(template=None)
    assert resolve_template(load_context(job.vdir), {}, []) == (None, None)


def test_unknown_template_is_skipped_with_its_name(job):
    job.set_app_config(template="custom")
    assert resolve_template(load_context(job.vdir), {}, []) == (
        None, "comparison skipped: template custom is not available")


def test_every_template_has_a_mask():
    assert all(f"{n}_mask" in TEMPLATES for n in TEMPLATES if not n.endswith("_mask"))
    assert len(TEMPLATES) == 10


def test_template_path_needs_the_file(templates, monkeypatch, tmp_path):
    assert template_path("MNI152_1mm").exists()
    monkeypatch.setenv("QC_TEMPLATE_DIR", str(tmp_path))
    assert template_path("MNI152_1mm") is None


def test_input_resolved_in_place(job):
    p, note = resolve_input(load_context(job.vdir), ("input", "t1"))
    assert p == job.staging_t1.resolve() and note is None


def test_input_gone(job):
    job.staging_t1.unlink()
    assert resolve_input(load_context(job.vdir), ("input",)) == (
        None, "comparison skipped: the App's input input is no longer on disk")


def test_no_input_key(job):
    assert resolve_input(load_context(job.vdir), ("dwi",)) == (None, None)


def test_no_overlap_in_world_space():
    assert not overlaps(ellipsoid(origin=(0, 0, 0)), ellipsoid(origin=(500, 0, 0)))


def test_overlap():
    assert overlaps(ellipsoid(origin=(0, 0, 0)), ellipsoid(origin=(5, 0, 0)))
