"""What an output is compared with, found where it already is (design: "How a validator finds comparison data")."""
from pathlib import Path

import nibabel as nib
import numpy as np

from .context import Context
from .templates import TEMPLATES


def resolve_template(ctx: Context, output_meta: dict, tags: list[str]) -> tuple[str | None, str | None]:
    """(template name, skip note). Order: the App's `template`/`space`, the output's meta Space, a `space-*` tag."""
    app = ctx.app_config or {}
    name = app.get("template") or app.get("space") or (output_meta or {}).get("Space")
    if not name:
        name = next((t[len("space-"):] for t in tags or [] if t.startswith("space-")), None)
    if not name:
        return None, None
    if name not in TEMPLATES or name.endswith("_mask"):
        return None, f"comparison skipped: template {name} is not available"
    return name, None


def resolve_input(ctx: Context, keys: tuple[str, ...]) -> tuple[Path | None, str | None]:
    """(path, skip note) for the first of `keys` in the App's config, resolved from the App task dir."""
    app = ctx.app_config or {}
    key = next((k for k in keys if isinstance(app.get(k), str) and app.get(k)), None)
    if key is None or ctx.app_dir is None:
        return None, None
    p = (ctx.app_dir / app[key]).resolve()
    if not p.exists():
        return None, f"comparison skipped: the App's input {key} is no longer on disk"
    return p, None


def _world_box(img: nib.Nifti1Image) -> tuple[np.ndarray, np.ndarray]:
    corners = np.array([[i, j, k] for i in (0, img.shape[0] - 1) for j in (0, img.shape[1] - 1)
                        for k in (0, img.shape[2] - 1)], dtype=float)
    w = nib.affines.apply_affine(img.affine, corners)
    return w.min(0), w.max(0)


def overlaps(a: nib.Nifti1Image, b: nib.Nifti1Image, min_fraction: float = 0.5) -> bool:
    """The world-space boxes overlap by at least `min_fraction` of the smaller box's volume."""
    (alo, ahi), (blo, bhi) = _world_box(a), _world_box(b)
    inter = np.clip(np.minimum(ahi, bhi) - np.maximum(alo, blo), 0, None).prod()
    smaller = min((ahi - alo).prod(), (bhi - blo).prod())
    return smaller > 0 and inter / smaller >= min_fraction
