> **School 03 note (4 December 2026):** this is the retained School 02 documentation. Commands and benchmark protocols remain valid; descriptions of the original unchanged core and original test reports refer to School 01/02. Read `SCHOOL_MANUAL.md` for CoreISA 0.1, custom experiments and batch runs.

# School 02 MaxClique update

See `CLIQUE_DUAL.md` for the new branch and installation instructions. This update builds on the School 01 distribution documented below. The new patch requires School 01, or Syn²Pre 01 with the School 01 patch applied.

# Syn²Pre School 01 — update

**Full distribution:** extract to a fresh directory, enter `Syn2Pre_School_01`, run `bash launch.sh`. Use the Student guide link and the Experimentation tree in Human Control. The existing SynPre / Syn²Pre choice, two windows, multichannel sensory interface, original curricula and optional language facilities are retained.

**Patch:** stop the old Syn²Pre 01 server, back up your installation and checkpoint, then extract the contents of `Syn2Pre_School_01_Patch.zip` directly over the original `Syn2Pre_01` directory. It replaces `unified_lab.py`, `syn2pre.html`, `launch.sh`, and `README.md`, and adds the school package, notebook, tests and evidence. It does not contain or replace your state, native kernel, OS, prior curricula or data. It requires the complete Syn²Pre 01 release (including its original `resources/ita-eng.zip`). The patch does not change checkpoint format. Restart with `bash launch.sh`.

No new runtime dependencies. NumPy and Pillow suffice for the base console. FFmpeg is still needed for audio. No PyTorch. Jupyter is optional for the notebook. The browser test requires Playwright/Chromium only if reproducing that verification; not needed by users.

Read `school/README.md` for the detailed laboratory guide and exercises. `school/results/benchmark.json` contains the reference suite, including per-query path traces. `school/results/benchmark_summary.json` omits the long per-query traces. `Syn2Pre_School.ipynb` contains executed examples. Run `bash launch.sh --benchmark all --seeds 3 --output school/results/my_run.json` to reproduce. `bash launch.sh --school-verify` runs the new controller/HTTP verification; `bash launch.sh --verify` runs original regression tests.

Verification in the development environment: 13 school integration groups and 20 original distribution groups passed. The notebook ran end to end. JavaScript syntax checked. Direct browser navigation to localhost is blocked by the environment policy; the UI was tested in actual Chromium using a fetch bridge to the real local HTTP server (no mock inference), including the planner path and masked digit visualization. The direct HTTP routes were independently tested. Browser screenshots are in `evidence/`. The optional Pythia/Ollama integrations were retained, not newly live-tested. There are no changes to `synpre/core.py`, `synpre/os.py` or `dyad.py`.
