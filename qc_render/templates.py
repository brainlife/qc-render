"""Templates shipped in the qc-render image (Dockerfile), looked up by the name an App or output uses."""
import os
from pathlib import Path

TEMPLATES: dict[str, str] = {
    "MNI152_1mm": "MNI152_T1_1mm.nii.gz",
    "MNI152_1mm_mask": "MNI152_T1_1mm_brain_mask.nii.gz",
    "MNI152_2mm": "MNI152_T1_2mm.nii.gz",
    "MNI152_2mm_mask": "MNI152_T1_2mm_brain_mask.nii.gz",
    "MNI152NLin2009cAsym": "tpl-MNI152NLin2009cAsym_res-01_T1w.nii.gz",
    "MNI152NLin2009cAsym_mask": "tpl-MNI152NLin2009cAsym_res-01_desc-brain_mask.nii.gz",
    "MNI152NLin6Asym": "tpl-MNI152NLin6Asym_res-01_T1w.nii.gz",
    "MNI152NLin6Asym_mask": "tpl-MNI152NLin6Asym_res-01_desc-brain_mask.nii.gz",
    "HCP_MNI": "MNI152_T1_0.7mm.nii.gz",
    "HCP_MNI_mask": "MNI152_T1_0.7mm_brain_mask.nii.gz",
}


def template_dir() -> Path:
    return Path(os.environ.get("QC_TEMPLATE_DIR", "/opt/templates"))


def template_path(name: str) -> Path | None:
    """The file for a template name, or None when the name is unknown or its file is missing."""
    fname = TEMPLATES.get(name)
    if not fname:
        return None
    p = template_dir() / fname
    return p if p.exists() else None
