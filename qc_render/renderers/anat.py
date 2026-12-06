"""anat (t1w, t2w, flair, mp2rage): face-safe slices; the template's brain outline when the output is in a named
template space; the output's region outlined on the App's input when both share a grid (skull-stripping)."""
import shutil
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np

from ..budget import enforce_budget, save_png
from ..context import Context
from ..draw import cut_figure
from ..qcjson import Item
from ..resolve import overlaps, resolve_input, resolve_template
from ..templates import template_path

OUTPUT_KEYS = ("t1", "t2", "flair", "mp2rage")
INPUT_KEYS = ("input", "t1", "anat", "t2", "flair")


def _output_path(ctx: Context) -> Path:
    cfg = ctx.vconfig
    rel = next((cfg[k] for k in OUTPUT_KEYS if isinstance(cfg.get(k), str)), None)
    if rel is None:   # mp2rage keys (inv1, uni, ...): the first NIfTI listed
        rel = next(v for k, v in cfg.items() if not k.startswith("_") and isinstance(v, str) and ".nii" in v)
    return (ctx.vdir / rel).resolve()


def _load_3d(path: Path) -> nib.Nifti1Image:
    img = nib.load(path)
    data = np.asanyarray(img.dataobj)          # reads (and checks) the whole file
    if data.ndim != 3:
        raise ValueError(f"the output is {data.ndim}D, not 3D")
    if not np.any(data):
        raise ValueError("the output is empty (all zeros)")
    return nib.Nifti1Image(data.astype(np.float32), img.affine)


def render_anat(ctx: Context, out_dir: Path) -> tuple[list[Item], list[str]]:
    out = _load_3d(_output_path(ctx))
    meta, tags = ctx.output_input.get("meta") or {}, ctx.output_input.get("tags") or []
    items, skipped = [], []
    tmp = Path(tempfile.mkdtemp(prefix=".qc-", dir=ctx.vdir))
    try:
        fig = cut_figure(out, "Output")
        save_png(fig, tmp, "slices.png"); plt.close(fig)
        items.append(Item("slices.png", "Output", "slices", None))

        name, note = resolve_template(ctx, meta, tags)
        if note:
            skipped.append(note)
        if name:
            mask = template_path(f"{name}_mask")
            if mask is None:
                skipped.append(f"comparison skipped: template {name} is not available")
            elif not overlaps(out, nib.load(mask)):
                skipped.append(f"comparison skipped: the output does not overlap template {name}")
            else:
                fig = cut_figure(out, f"Output with the {name} brain outline", [(nib.load(mask), "r")])
                save_png(fig, tmp, "template.png"); plt.close(fig)
                items.append(Item("template.png", f"Alignment to {name}", "overlay", f"template:{name}"))

        src, note = resolve_input(ctx, INPUT_KEYS)
        if note:
            skipped.append(note)
        if src is not None:
            inp = nib.load(src)
            if inp.shape[:3] == out.shape and np.allclose(inp.affine, out.affine, atol=1e-3):
                region = nib.Nifti1Image((out.get_fdata() != 0).astype(np.float32), out.affine)
                key = next(k for k in INPUT_KEYS if (ctx.app_config or {}).get(k))
                fig = cut_figure(_load_3d(src), "Output region on the App's input", [(region, "y")])
                save_png(fig, tmp, "input.png"); plt.close(fig)
                items.append(Item("input.png", "Output on the input", "overlay", f"input:{key}",
                                  "output region outlined on the App's input"))

        items, dropped = enforce_budget(tmp, items)
        out_dir.mkdir(parents=True, exist_ok=True)
        for it in items:
            shutil.move(str(tmp / it.file), out_dir / it.file)
        return items, skipped + dropped
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
