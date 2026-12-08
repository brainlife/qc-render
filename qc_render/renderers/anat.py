"""anat (t1w, t2w, flair, mp2rage): face-safe slices; the template's brain outline when the output is in a named
template space; the output's region outlined on the App's input when both share a grid (skull-stripping).

The slices come from the output and are required; each comparison is optional, and one that fails becomes a skip
note instead of costing the rest."""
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


def _load_3d(path: Path, what: str = "the output") -> nib.Nifti1Image:
    img = nib.load(path)
    data = np.asanyarray(img.dataobj)          # reads (and checks) the whole file
    if data.ndim != 3:
        raise ValueError(f"{what} is {data.ndim}D, not 3D")
    if not np.any(data):
        raise ValueError(f"{what} is empty (all zeros)")
    return nib.Nifti1Image(data.astype(np.float32), img.affine, img.header)   # header: orientation codes


def _template_overlay(out: nib.Nifti1Image, name: str, tmp: Path) -> tuple[Item | None, str | None]:
    mask = template_path(f"{name}_mask")
    if mask is None:
        return None, f"comparison skipped: template {name} is not available"
    mask_img = nib.load(mask)
    if not overlaps(out, mask_img):
        return None, f"comparison skipped: the output does not overlap template {name}"
    fig = cut_figure(out, f"Output with the {name} brain outline", [(mask_img, "r")])
    save_png(fig, tmp, "template.png"); plt.close(fig)
    return Item("template.png", f"Alignment to {name}", "overlay", f"template:{name}"), None


def _input_overlay(ctx: Context, out: nib.Nifti1Image, src: Path, tmp: Path) -> Item | None:
    inp = _load_3d(src, "the App's input")
    if inp.shape != out.shape or not np.allclose(inp.affine, out.affine, atol=1e-3):
        return None                              # different grid (alignment, cropping): nothing to outline
    region = nib.Nifti1Image((out.get_fdata() != 0).astype(np.float32), out.affine)
    key = next(k for k in INPUT_KEYS if isinstance((ctx.app_config or {}).get(k), str))
    fig = cut_figure(inp, "Output region on the App's input", [(region, "y")])
    save_png(fig, tmp, "input.png"); plt.close(fig)
    return Item("input.png", "Output on the input", "overlay", f"input:{key}",
                "output region outlined on the App's input")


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
            try:
                item, note = _template_overlay(out, name, tmp)
                items += [item] if item else []
                skipped += [note] if note else []
            except Exception as e:
                skipped.append(f"comparison skipped: template {name} could not be drawn ({e})")

        src, note = resolve_input(ctx, INPUT_KEYS)
        if note:
            skipped.append(note)
        if src is not None:
            try:
                item = _input_overlay(ctx, out, src, tmp)
                items += [item] if item else []
            except Exception as e:
                skipped.append(f"comparison skipped: the App's input could not be read ({e})")

        items, dropped = enforce_budget(tmp, items)
        out_dir.mkdir(parents=True, exist_ok=True)
        for it in items:
            shutil.move(str(tmp / it.file), out_dir / it.file)
        return items, skipped + dropped
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
