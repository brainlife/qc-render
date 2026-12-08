"""Per-output limits (design: Budgets): at most 6 images, 80 dpi, 600 KB in total."""
from pathlib import Path

from .qcjson import Item

MAX_IMAGES = 6
MAX_TOTAL_BYTES = 600_000
DPI = 80


def save_png(fig, out_dir: Path, name: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / name
    fig.savefig(p, dpi=DPI)
    return p


def enforce_budget(out_dir: Path, items: list[Item]) -> tuple[list[Item], list[str]]:
    """Keep items in order while both limits hold; delete the rest and say so."""
    kept, skipped, total = [], [], 0
    for it in items:
        size = (out_dir / it.file).stat().st_size
        if len(kept) < MAX_IMAGES and total + size <= MAX_TOTAL_BYTES:
            kept.append(it)
            total += size
        else:
            (out_dir / it.file).unlink(missing_ok=True)
            skipped.append(f"budget: dropped {it.file}")
    return kept, skipped
