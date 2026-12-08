"""Templates shipped in the qc-render image (Dockerfile), looked up by the name an App or output uses."""
import os
from pathlib import Path

# FSL's MNI152_T1_1mm/2mm and the HCP pipelines' MNI152 are MNI152NLin6Asym, so those names share its files.
TEMPLATES: dict[str, str] = {
    "MNI152_1mm": "tpl-MNI152NLin6Asym_res-01_T1w.nii.gz",
    "MNI152_1mm_mask": "tpl-MNI152NLin6Asym_res-01_desc-brain_mask.nii.gz",
    "MNI152_2mm": "tpl-MNI152NLin6Asym_res-02_T1w.nii.gz",
    "MNI152_2mm_mask": "tpl-MNI152NLin6Asym_res-02_desc-brain_mask.nii.gz",
    "MNI152NLin2009cAsym": "tpl-MNI152NLin2009cAsym_res-01_T1w.nii.gz",
    "MNI152NLin2009cAsym_mask": "tpl-MNI152NLin2009cAsym_res-01_desc-brain_mask.nii.gz",
    "MNI152NLin6Asym": "tpl-MNI152NLin6Asym_res-01_T1w.nii.gz",
    "MNI152NLin6Asym_mask": "tpl-MNI152NLin6Asym_res-01_desc-brain_mask.nii.gz",
    "HCP_MNI": "tpl-MNI152NLin6Asym_res-01_T1w.nii.gz",
    "HCP_MNI_mask": "tpl-MNI152NLin6Asym_res-01_desc-brain_mask.nii.gz",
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
