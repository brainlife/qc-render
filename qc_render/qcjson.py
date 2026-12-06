"""secondary/qc/qc.json, the index of a validator's QC images, and the one warning QC may add to product.json."""
import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Item:
    file: str
    title: str
    kind: str                 # overlay | slices | plot | render
    compares: str | None      # "template:<name>" | "input:<key>" | "output:<id>" | None
    note: str = ""


def write_qc_json(out_dir: Path, items: list[Item], skipped: list[str]) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / "qc.json"
    p.write_text(json.dumps({"version": 1, "items": [asdict(i) for i in items], "skipped": list(skipped)}, indent=1))
    return p


def add_warning(vdir: Path, msg: str) -> None:
    """Append a warning to the validator's product.json (warnings never block validation)."""
    p = Path(vdir) / "product.json"
    try:
        product = json.loads(p.read_text(encoding="utf8"))
    except (OSError, ValueError):
        product = {}
    product.setdefault("warnings", []).append(msg)
    p.write_text(json.dumps(product))
