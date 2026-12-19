# Syn²Pre School 04 and Syn²Pre LF3 benchmarks

Michael Piccirilli · Machine Learning

[Academic slides](slides/Syn2Pre_Academic.pdf) · [Illustrated slides](slides/Syn2Pre_Illustrated.pdf) · [Methods and data](notebook/README.md)

The slides follow 13 experiments. Each experiment compares Syn²Pre School 04, Syn²Pre LF3 and the best reference model, then reports cost measurements. Keep the engines and notebook folders together. No server, personal session or external language model is required. The supplied datasets and CNN checkpoints work offline after package installation.

## Folder layout

| Path | Content |
| --- | --- |
| [slides](slides/) | The two PDF presentations and their Beamer sources in [slides/source](slides/source/) |
| [engines/school04](engines/school04/) | The unmodified Syn²Pre School 04 modules used by the notebooks |
| [engines/core3_lf3](engines/core3_lf3/) | The unmodified Syn²Pre Core 3 LF3 distribution, with its SHA-256 lists |
| [notebook/benchmarks_school04.ipynb](notebook/benchmarks_school04.ipynb) | All 13 experiments with Syn²Pre School 04 and the reference models |
| [notebook/benchmarks_lf3.ipynb](notebook/benchmarks_lf3.ipynb) | The same 13 experiments with Syn²Pre LF3 on the reduced settings used in the slides. Its appendix compares training time, prediction time, RAM and file size for 02, 04 and 05 (Syn²Pre, LF3, CNN and 1-NN) under one protocol |
| notebook/benchmark_support | Helpers shared by the notebooks |
| notebook/data | Inputs of each experiment, with the archived reference results that the School 04 notebook reads back |
| notebook/models | The supplied fitted models |
| notebook/results/lf3 | LF3 reports, timing tables, the [MNIST timing note](notebook/results/lf3/LF3_TIMING.md) and the archived LF3 tables in archive |
| notebook/results/costs | One folder per resource run: a JSON file per model and case, `summary.csv` and `syn2pre_native_json.csv` |

The LF3 notebook keeps the outputs of its recorded run. Its LF3 caches were removed to save space, so running it again recomputes every LF3 model and can take many hours.

Third-party datasets, software and images keep their own licences. Sources, licences and changes are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Quick start on WSL

Open a terminal in this folder. Use CPython 3.12 and a fresh environment. The following commands select the CPU build of PyTorch.

```bash
cd notebook
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt jupyterlab
python -m benchmark_support.image_models
```

The last command tests the saved CNNs for experiments 04 and 05. For a single experiment, append `--experiment 04` or `--experiment 05`. Add `--details` for individual seeds.

To run all 13 experiments, start JupyterLab with `jupyter lab benchmarks_school04.ipynb` and choose **Restart Kernel and Run All Cells**. The final cell reports School 04 calls and model reuse. The project includes 292 fitted model files in notebook/models/fits. Keep this folder in place and use the dependency versions in requirements.txt to reuse the models. Only load joblib files from a trusted source. The tables labelled as replicas report new CNN runs. Experiment 03 includes the position sweep shown in the slides. Its three CNN and three ViT weights are in models/03 under the notebook folder.

## Resource comparison

The appendix of `benchmarks_lf3.ipynb` measures every model in a fresh four-thread CPU process, one test image per request, with the same data checked by SHA-256. It writes one JSON file per model and a `summary.csv` in each run folder under notebook/results/costs. Completed models are skipped when the appendix runs again. The protocol is described at the start of the appendix. The earlier timing scripts for the School 04 notebook are described in the [methods](notebook/README.md#image-timing-study).

## Slide sources

Both PDF files are in [slides](slides/). The two Beamer sources share a theme and figures in [slides/source](slides/source/). From that directory, run the following commands twice to resolve cross-references.

```bash
pdflatex Syn2Pre_Academic.tex
pdflatex Syn2Pre_Illustrated.tex
```

## Syn²Pre engines

[engines/school04](engines/school04/) contains the unmodified School 04 modules and language resources needed for the benchmarks and the native memory measurements. The original authorship and version are in [RELEASE.json](engines/school04/RELEASE.json). This subset is intended for the notebooks. The standalone classroom UI and teaching materials belong to the full distribution. [engines/core3_lf3](engines/core3_lf3/) is the complete LF3 distribution; its file list can be checked with `sha256sum -c CORE3_LF3_SHA256SUMS` from that folder.
