"""qc-render <datatype> <validator dir>: QC images for one output, after App jobs only. Always exits 0."""
import sys
from collections.abc import Callable
from pathlib import Path

from .context import Context, load_context
from .qcjson import Item, add_warning, write_qc_json

Renderer = Callable[[Context, Path], tuple[list[Item], list[str]]]
RENDERERS: dict[str, Renderer] = {}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print("usage: qc-render <datatype> <validator dir>", file=sys.stderr)
        return 0
    datatype, vdir = argv[0], Path(argv[1])
    try:
        ctx = load_context(vdir)
        render = RENDERERS.get(datatype)
        if not ctx.is_app_job or render is None:
            return 0
        out_dir = vdir / "secondary" / "qc"
        items, skipped = render(ctx, out_dir)
        if items or skipped:
            write_qc_json(out_dir, items, skipped)
    except Exception as e:  # QC must never fail validation
        add_warning(vdir, f"QC images could not be made: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
