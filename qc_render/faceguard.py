"""Cuts that never show a face (the PI, 2026-12-05): no sagittal slices; axial cuts above the orbits (top 45% of the
head's height); coronal cuts behind them (posterior 55% of its length). Computed in world (RAS) mm, so the voxel
orientation of the file does not matter."""
import nibabel as nib
import numpy as np
from skimage.filters import threshold_otsu

AXIAL_FRACTIONS = (0.62, 0.74, 0.86)      # of the head's height, from the bottom
CORONAL_FRACTIONS = (0.15, 0.30, 0.45)    # of the head's length, from the back


def head_box(img: nib.Nifti1Image) -> tuple[np.ndarray, np.ndarray]:
    """World-space (RAS mm) min and max of the voxels above an Otsu threshold."""
    data = np.asanyarray(img.dataobj, dtype=np.float32)
    vals = data[np.isfinite(data)]
    t = threshold_otsu(vals) if vals.max() > vals.min() else vals.min()
    ijk = np.argwhere(data > t)
    if not len(ijk):
        raise ValueError("the image is empty")
    w = nib.affines.apply_affine(img.affine, ijk)
    return w.min(0), w.max(0)


def safe_cuts(img: nib.Nifti1Image) -> dict[str, list[float]]:
    lo, hi = head_box(img)
    return {"z": [float(lo[2] + f * (hi[2] - lo[2])) for f in AXIAL_FRACTIONS],
            "y": [float(lo[1] + f * (hi[1] - lo[1])) for f in CORONAL_FRACTIONS]}
