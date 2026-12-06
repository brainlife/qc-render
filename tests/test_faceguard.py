import nibabel as nib
import numpy as np

from conftest import ellipsoid
from qc_render.faceguard import head_box, safe_cuts


def _lps(img):
    """The same head stored with x and y flipped (LPS), as many scanners write it."""
    data = img.get_fdata()[::-1, ::-1, :]
    flip = np.diag([-1.0, -1.0, 1.0, 1.0])
    flip[0, 3] = img.shape[0] - 1
    flip[1, 3] = img.shape[1] - 1
    return nib.Nifti1Image(data, img.affine @ flip)


def test_cuts_avoid_the_face():
    img = ellipsoid(shape=(80, 100, 90))
    lo, hi = head_box(img)
    c = safe_cuts(img)
    assert set(c) == {"z", "y"} and len(c["z"]) == 3 and len(c["y"]) == 3
    assert all(z >= lo[2] + 0.55 * (hi[2] - lo[2]) for z in c["z"])
    assert all(y <= lo[1] + 0.55 * (hi[1] - lo[1]) for y in c["y"])


def test_cuts_follow_a_flipped_affine():
    img = _lps(ellipsoid(shape=(80, 100, 90), origin=(10, -20, 5)))
    lo, hi = head_box(img)
    c = safe_cuts(img)
    assert all(z >= lo[2] + 0.55 * (hi[2] - lo[2]) for z in c["z"])
    assert all(y <= lo[1] + 0.55 * (hi[1] - lo[1]) for y in c["y"])


def test_head_box_ignores_background():
    lo, hi = head_box(ellipsoid(shape=(80, 100, 90), radii=(0.2, 0.2, 0.2)))
    assert (hi - lo).max() < 0.5 * 100 * 2


def test_cuts_stay_above_and_behind_the_eyes_with_a_neck_in_view():
    from conftest import head_with_neck_and_eyes
    img, eye_top_z, eye_back_y = head_with_neck_and_eyes(vox=2.0)
    c = safe_cuts(img)
    assert min(c["z"]) > eye_top_z + 10          # axial cuts clear the eyes by at least 1 cm
    assert max(c["y"]) < eye_back_y - 10         # coronal cuts stay behind them


def test_no_cuts_without_a_real_orientation():
    import pytest
    img = ellipsoid()
    img.header.set_sform(None, code=0)
    img.header.set_qform(None, code=0)
    with pytest.raises(ValueError, match="orientation"):
        safe_cuts(img)
