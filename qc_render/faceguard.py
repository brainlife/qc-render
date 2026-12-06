"""Cuts that never show a face (the PI, 2026-12-05): no sagittal slices; axial cuts above the orbits, coronal cuts
behind them. Cuts are anchored in mm to the top and the back of the head, so a neck or shoulders in the field of view
do not pull them down. Computed in world (RAS) mm; a file with no real orientation (sform and qform codes both 0)
gets no cuts, because its "axial" could be anything."""
import nibabel as nib
import numpy as np
from skimage.filters import threshold_otsu

AXIAL_BELOW_TOP_MM = (55.0, 40.0, 25.0)   # adult orbits sit about 75-85 mm below the vertex
CORONAL_FROM_BACK_MM = (35.0, 65.0, 95.0)  # the back of the eyes is about 150 mm from the back of the head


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
    hdr = getattr(img, "header", None)
    if hasattr(hdr, "get_sform") and hdr.get_sform(coded=True)[1] == 0 and hdr.get_qform(coded=True)[1] == 0:
        raise ValueError("the image has no orientation (sform and qform codes are 0)")
    lo, hi = head_box(img)
    return {"z": [float(max(lo[2], hi[2] - d)) for d in AXIAL_BELOW_TOP_MM],
            "y": [float(min(hi[1], lo[1] + d)) for d in CORONAL_FROM_BACK_MM]}
