"""Where a validator runs and, for an App job, the App task next to it.

brainlife runs a datatype's validator in the same workflow instance as the App that made the output, so the App's
task directory (named by `_inputs[0].task_id`) sits beside the validator's. Its `config.json` names the template and
the input files, which stay where they are: nothing is copied.
"""
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Context:
    vdir: Path
    vconfig: dict
    app_dir: Path | None
    app_config: dict | None

    @property
    def is_app_job(self) -> bool:
        """True after an App job; False for an upload (no App config, or no `_app` in it)."""
        return self.app_config is not None and "_app" in self.app_config

    @property
    def output_input(self) -> dict:
        """The validator's own `_inputs[0]`: the output being validated (meta, tags, datatype_tags)."""
        return (self.vconfig.get("_inputs") or [{}])[0]


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return None


def load_context(vdir: Path) -> Context:
    vdir = Path(vdir).resolve()   # the validator passes "."; its parent is the instance dir
    vconfig = _read_json(vdir / "config.json") or {}
    task_id = ((vconfig.get("_inputs") or [{}])[0]).get("task_id")
    app_dir = vdir.parent / task_id if task_id else None
    app_config = _read_json(app_dir / "config.json") if app_dir else None
    return Context(vdir, vconfig, app_dir, app_config)
