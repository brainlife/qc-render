"""Synthetic brainlife instance dirs: a staging task, an App task and its validator task, side by side, as on a
brainlife resource. Volumes are head-shaped ellipsoids, never real subject data."""
import json
from dataclasses import dataclass
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest


def ellipsoid(shape=(80, 100, 90), vox=2.0, origin=(0.0, 0.0, 0.0), radii=(0.38, 0.45, 0.42), value=1000.0):
    """A head-like ellipsoid, RAS, voxel `vox` mm, centred on world `origin`."""
    idx = np.indices(shape).astype(float)
    c = [(s - 1) / 2 for s in shape]
    r = sum(((idx[i] - c[i]) / (radii[i] * shape[i])) ** 2 for i in range(3))
    data = np.where(r <= 1, value * (1.2 - 0.4 * r), 0).astype(np.float32)
    aff = np.diag([vox, vox, vox, 1.0])
    aff[:3, 3] = np.array(origin) - np.array(c) * vox
    return nib.Nifti1Image(data, aff)


def head_with_neck_and_eyes(vox=1.0):
    """256 mm field of view: a 150 mm-tall head on a neck, with two eyes low and in front (RAS). Returns the image
    and the world z of the top of the eyes and the world y of the back of the eyes."""
    shape = (int(180 / vox), int(256 / vox), int(256 / vox))
    aff = np.diag([vox, vox, vox, 1.0]); aff[:3, 3] = [-90.0, -128.0, -128.0]
    x, y, z = [nib.affines.apply_affine(aff, np.indices(shape).reshape(3, -1).T).T[i].reshape(shape) for i in range(3)]
    head = (x / 72) ** 2 + ((y - 0) / 92) ** 2 + ((z - 40) / 75) ** 2 <= 1       # vertex at z = 115
    neck = (x / 40) ** 2 + ((y + 10) / 40) ** 2 <= 1
    neck &= (z < 0) & (z > -128)
    eyes = ((np.abs(x) - 32) / 12) ** 2 + ((y - 75) / 12) ** 2 + ((z - 30) / 12) ** 2 <= 1
    data = np.where(head | neck, 800.0, 0.0).astype(np.float32)
    data[eyes] = 1500.0
    return nib.Nifti1Image(data, aff), 30.0 + 12.0, 75.0 - 12.0


@dataclass
class Job:
    root: Path
    staging_dir: Path
    app_dir: Path
    vdir: Path

    @property
    def staging_t1(self):
        return self.staging_dir / "ds1" / "t1.nii.gz"

    @property
    def output_t1(self):
        return self.app_dir / "output" / "t1.nii.gz"

    @property
    def qc_dir(self):
        return self.vdir / "secondary" / "qc"

    def make_bet_like(self):
        """FSL BET: the output is the input with the outside of the brain zeroed, on the same grid; no template."""
        src = nib.load(self.staging_t1)
        brain = ellipsoid(radii=(0.30, 0.37, 0.34), value=1.0, origin=(3.0, -4.0, 2.0)).get_fdata() > 0
        nib.save(nib.Nifti1Image(src.get_fdata() * brain, src.affine), self.output_t1)
        self.set_app_config(template=None)

    def break_output(self, kind):
        if kind == "4d":
            nib.save(nib.Nifti1Image(np.ones((10, 10, 10, 3), np.float32), np.eye(4)), self.output_t1)
        elif kind == "corrupt_gzip":
            self.output_t1.write_bytes(self.output_t1.read_bytes()[:200])
        elif kind == "zeros":
            nib.save(nib.Nifti1Image(np.zeros((40, 40, 40), np.float32), np.eye(4)), self.output_t1)

    def set_app_config(self, **changes):
        p = self.app_dir / "config.json"
        cfg = json.loads(p.read_text())
        for k, v in changes.items():
            if v is None:
                cfg.pop(k, None)
            else:
                cfg[k] = v
        p.write_text(json.dumps(cfg))


@pytest.fixture
def job(tmp_path):
    staging, app, val = tmp_path / "stagingtask", tmp_path / "apptask", tmp_path / "validatortask"
    (staging / "ds1").mkdir(parents=True)
    (app / "output").mkdir(parents=True)
    val.mkdir()
    nib.save(ellipsoid(origin=(3.0, -4.0, 2.0)), staging / "ds1" / "t1.nii.gz")   # ACPC moves the head
    nib.save(ellipsoid(), app / "output" / "t1.nii.gz")
    (app / "config.json").write_text(json.dumps({
        "type": "T1", "template": "MNI152_1mm", "input": "../stagingtask/ds1/t1.nii.gz",
        "_app": "6542962db094062da61f1221", "_tid": 0,
        "_inputs": [{"id": "t1", "task_id": "stagingtask", "subdir": "ds1", "keys": ["input"]}]}))
    (val / "config.json").write_text(json.dumps({
        "t1": "../apptask/output/t1.nii.gz",
        "_inputs": [{"id": "output", "task_id": "apptask", "subdir": "output", "meta": {}, "tags": [],
                     "datatype_tags": ["acpc_aligned"], "keys": ["t1"]}]}))
    (val / "product.json").write_text(json.dumps({"errors": [], "warnings": [], "meta": {}}))
    return Job(tmp_path, staging, app, val)


@pytest.fixture
def templates(tmp_path_factory, monkeypatch):
    """Synthetic files under the real template names, in a dir QC_TEMPLATE_DIR points at."""
    from qc_render.templates import TEMPLATES
    d = tmp_path_factory.mktemp("templates")
    for name, fname in TEMPLATES.items():
        img = ellipsoid(radii=(0.30, 0.37, 0.34), value=1.0) if name.endswith("_mask") else ellipsoid()
        nib.save(img, d / fname)
    monkeypatch.setenv("QC_TEMPLATE_DIR", str(d))
    return d
