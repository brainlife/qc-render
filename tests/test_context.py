from pathlib import Path

from qc_render.context import load_context


def test_app_job_is_detected(job):
    ctx = load_context(job.vdir)
    assert ctx.is_app_job and ctx.app_config["template"] == "MNI152_1mm"
    assert ctx.app_dir == job.app_dir


def test_upload_is_not_an_app_job(job):
    (job.app_dir / "config.json").unlink()
    assert not load_context(job.vdir).is_app_job


def test_config_without_inputs_is_not_an_app_job(job):
    (job.vdir / "config.json").write_text('{"t1": "x.nii.gz"}')
    ctx = load_context(job.vdir)
    assert ctx.app_dir is None and not ctx.is_app_job


def test_dot_as_the_validator_dir(job, monkeypatch):
    """The validator's main runs `qc-render anat .` from its own task dir."""
    monkeypatch.chdir(job.vdir)
    ctx = load_context(Path("."))
    assert ctx.is_app_job and ctx.app_dir == job.app_dir
