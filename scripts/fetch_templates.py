"""Build time: fetch every file in qc_render.templates.TEMPLATES from TemplateFlow into $QC_TEMPLATE_DIR
(default /opt/templates). Names that share a file (MNI152_1mm, HCP_MNI and MNI152NLin6Asym) are fetched once."""
import shutil
import sys

import templateflow.api as tf

from qc_render.templates import TEMPLATES, template_dir


def main():
    out = template_dir()
    out.mkdir(parents=True, exist_ok=True)
    for fname in sorted(set(TEMPLATES.values())):
        space = fname.split("_")[0][len("tpl-"):]
        res = int(fname.split("res-")[1][:2])
        desc, suffix = ("brain", "mask") if fname.endswith("_desc-brain_mask.nii.gz") else (None, "T1w")
        shutil.copy(tf.get(space, resolution=res, desc=desc, suffix=suffix), out / fname)
    missing = [f for f in set(TEMPLATES.values()) if not (out / f).exists()]
    if missing:
        sys.exit(f"missing templates: {missing}")
    print(f"{len(set(TEMPLATES.values()))} template files for {len(TEMPLATES)} names in {out}")


if __name__ == "__main__":
    main()
