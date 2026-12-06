# qc-render

Quality-control images and plots for brainlife.io validators.

When an App job finishes, brainlife.io runs the validator of each output's datatype. Validators that call
`qc-render` also write a few small images into `secondary/qc/`, which brainlife.io archives with the output, so that
users can see whether a job worked without downloading anything.

```
qc-render <datatype> <validator task dir>
```

## What it does

- **App jobs only.** It reads the App task next to the validator (named by `_inputs[0].task_id`). For an upload
  there is no App task, and it does nothing.
- **Nothing is copied.** Comparisons use the template the App names (shipped in the image) or the App's inputs where
  they already are. Only PNGs and `qc.json` are written.
- **No faces.** There are no sagittal slices. Axial cuts are anchored below the top of the head and coronal cuts in
  front of the back of the head, both clear of the eyes. A file with no orientation gets no slices.
- **Small.** At most 6 images per output, at 80 dpi and 600 KB in total.
- **Never blocks validation.** It always exits 0. A problem becomes a warning in `product.json`, and a comparison
  that can't be made becomes a note in `qc.json`.

## Datatypes

| Datatype | Images |
|---|---|
| `anat` (t1w, t2w, flair, mp2rage) | `slices.png`; `template.png` (template brain outline, when the App names a template and the output is in that space); `input.png` (output region on the App's input, when both share a grid, as with brain extraction) |

More datatypes are planned (dwi, mask, freesurfer, tracts, stats). See the design in brainlife/warehouse-next,
`docs/superpowers/specs/2026-12-05-validator-qc-design.md`.

## `secondary/qc/qc.json`

```json
{"version": 1,
 "items": [{"file": "template.png", "title": "Alignment to MNI152_1mm", "kind": "overlay",
            "compares": "template:MNI152_1mm", "note": ""}],
 "skipped": ["comparison skipped: the App's input input is no longer on disk"]}
```

## Use in a validator

```bash
timeout 300 singularity exec -e docker://brainlife/qc-render:0.1.0 qc-render anat . || true
```

## Templates in the image

MNI152NLin6Asym (FSL's MNI152, also used for `MNI152_1mm`, `MNI152_2mm` and `HCP_MNI`) and MNI152NLin2009cAsym,
with brain masks, from [TemplateFlow](https://www.templateflow.org).

## Development

```bash
python -m venv .venv && .venv/bin/pip install -e '.[test]' && .venv/bin/python -m pytest -q
docker build -t brainlife/qc-render:0.1.0 .
scripts/real_check.sh <local instance dir> <validator task dir>   # real data stays local; never commit it
```

Tests use synthetic volumes only.

## License

MIT
