"""Build time: write every template in qc_render.templates.TEMPLATES into $QC_TEMPLATE_DIR (default /opt/templates).

MNI152_1mm/2mm come from nilearn's bundled MNI152 (ICBM152 2009) at 1 and 2 mm; MNI152NLin2009cAsym and
MNI152NLin6Asym (res-01, with brain masks) from TemplateFlow. HCP_MNI is MNI152NLin6Asym, the space the HCP
pipelines' MNI152 is in; for an outline overlay the resolution difference does not matter.
"""
import shutil
import sys

import nibabel as nib
from nilearn import datasets

from qc_render.templates import TEMPLATES, template_dir


def main():
    out = template_dir()
    out.mkdir(parents=True, exist_ok=True)
    for res in (1, 2):
        nib.save(datasets.load_mni152_template(resolution=res), out / TEMPLATES[f"MNI152_{res}mm"])
        nib.save(datasets.load_mni152_brain_mask(resolution=res), out / TEMPLATES[f"MNI152_{res}mm_mask"])
    import templateflow.api as tf
    for space in ("MNI152NLin2009cAsym", "MNI152NLin6Asym"):
        shutil.copy(tf.get(space, resolution=1, desc=None, suffix="T1w"), out / TEMPLATES[space])
        shutil.copy(tf.get(space, resolution=1, desc="brain", suffix="mask"), out / TEMPLATES[f"{space}_mask"])
    shutil.copy(out / TEMPLATES["MNI152NLin6Asym"], out / TEMPLATES["HCP_MNI"])
    shutil.copy(out / TEMPLATES["MNI152NLin6Asym_mask"], out / TEMPLATES["HCP_MNI_mask"])
    missing = [f for f in TEMPLATES.values() if not (out / f).exists()]
    if missing:
        sys.exit(f"missing templates: {missing}")
    print(f"{len(TEMPLATES)} templates in {out}")


if __name__ == "__main__":
    main()
