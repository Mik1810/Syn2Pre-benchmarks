# Local experiments — School 03

`tree.json` controls the Local experiments section of the browser. `scripts/` contains reviewable colon commands. `batch.json` is the independent benchmark manifest. `data/` contains the data files referenced by both. See `reference/school03_manual/SCHOOL_MANUAL.md` for the exact commands and schemas.

## Data provenance

- Iris: the original bundled `school/data/iris.csv` (see its source note). The new fixed stratified split uses seed 42, 30/10/10 examples per class for train/validation/test. String labels replace original class IDs. This is separate from the original three-seed benchmark.
- Sine: deterministic scalar values of sin(x) on the training grid [-2,2], interleaved validation/test points, plus test points at -3 and 3. No noise; extrapolation outside the training target range is a known limitation.
- Recurrence: all 25 initial pairs of the modular sum recurrence, length 8 for training and length 12 for testing. Tests reuse familiar local transitions and do not establish discovery of a new recurrence rule.
- Graph: small hand-authored directed edge relation and separate endpoint/horizon queries. The educational input does not contain solutions. Tests cover a found path, insufficient horizon, disconnected components and a zero-step goal.

Recreate the CSV and recurrence example files in a separate directory:

```bash
.venv/bin/python school/experiments/prepare_examples.py --output-dir school/results/regenerated_examples
```

The graph data is a small explicit JSON specification. Keep original examples unchanged; add new files for independent investigations. Use separate train/validation/test paths, preserve the original data split and preprocessing, and keep final test data out of model selection.
