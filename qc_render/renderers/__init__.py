"""One renderer per datatype: render(ctx, out_dir) -> (items, skipped). Later stages add dwi, mask, ..."""
from .anat import render_anat

RENDERERS = {"anat": render_anat}
