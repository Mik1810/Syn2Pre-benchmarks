# Audio UI 1.1 — identifiable interface build

Header displays Audio UI 1.1. Sound panel label: Sample representation (sensory filter). Local GET /version identifies the serving directory. Existing lab_state.json remains untouched by installation.

# SynPre 2.0 — Sensory laboratory

The original `synpre/core.py`, `synpre/os.py`, `console.py` and `browser.py` are unchanged. This adds a new browser instrument (`lab.py`, `lab.html`) and an explicitly external sensory bootstrap policy. The original interface remains available on port 8772.

## Launch on Ubuntu

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python lab.py --state lab_state.json
```

Open http://127.0.0.1:8773 in a browser. Use `--port 8774` for a different local port. Run from the extracted directory. Existing SynPre 2.0 checkpoints can be opened via `:restore PATH`; save a separate copy before experimenting. The laboratory autosaves its machine to the selected state file on successful requests; restart restores memory, counters and recent trace, not the browser stimulus buffer or an unfinished presentation. Use `--state fresh.json` for a new experiment or the Newborn button (confirmation). `:save PATH` makes a separate checkpoint. Do not expose this trusted, single-user local service to a network.

## Open sequence — automatic sensory selection (dashboard update)

Use the global **Open sequence…** button; no terminal command is needed. It recognizes audio and image signatures, MIME types and common extensions, and inspects UTF-8 files for rectangular numerical data. The matching workspace and filter are selected automatically, and the decoded sequence is previewed before presentation. In Coupled mode the global button targets A; **Open A…** and **Open B…** choose each modality independently and preserve the other channel. Existing per-workspace file inputs explicitly select that workspace's filter, useful for ambiguous files.

- Text: UTF-8 byte stream by default; unseparated digits in a .txt file remain text. Unicode and one-hot encodings are selectable.
- Numeric: headerless CSV/TSV, whitespace-delimited rows, or numeric JSON arrays; fixed-width finite numeric vectors. CSV/TSV with headers or missing entries are rejected rather than silently interpreted. Open in Text to inspect literal content.
- Sound: browser-supported audio; channel 0; default 40-dimensional log-Mel frames, 16 kHz, 512-sample Hann window, 10 ms hop. FFT power, cochlear-style ERB/gammatone power and raw waveform are selectable.
- Vision: browser-supported still image, default 32×32 RGB raster, adjustable resolution. Video and arbitrary binary formats are unsupported.

Opening or changing a filter does not invoke the machine: only Start presentation followed by Step or Run sends sensory samples. The acquisition policy is not changed automatically. Keep Capture only to inspect the stream without growth. The existing 20,000-sample limit remains; long text and numerical sequences must be shortened explicitly, never silently truncated. Files are read locally by the browser. Type detection is heuristic, not learned by SynPre.

## First experiment

1. Text workspace: raw `ababbbabbbabba` (preloaded in the input buffer).
2. Choose UTF-8 bytes/scalar. The browser maps `a` to [97], `b` to [98]. One-hot bytes and Unicode code points are also available. No character or punctuation is interpreted as a command in this panel.
3. Choose Capture only. Start presentation; then Step or Run. All 14 samples enter the adapter, but memory and native ticks stay at zero.
4. Choose Empirical witness acquisition. Start presentation again, then Step or Run. The first two samples only populate the external rolling horizon. Each subsequent sample makes one temporal triple. From empty memory, this yields 12 triples, five distinct witnesses with total mass 12, 11 native completion calls. Before each acquisition after the first, the original core is called using only the left endpoint; the target is withheld from the kernel. There is no prediction before the third sample or from an empty instruction. The center is included in witness identity but is not supplied as an observed cue to completion. The native output is a weighted expectation, not necessarily a realized character. Compatible witnesses are highlighted in the memory table.
5. Choose Frozen memory, repeat. No witness or mass changes; native completion still runs.

## Sensory workspaces

- Text: input text or UTF-8 text file; scalar byte, scalar Unicode code point or fixed 256-dimensional one-hot byte vectors. File decoding follows the browser's UTF-8 text reader. The text area normalizes line endings to LF.
- Sound: browser-supported audio file; channel 0. Spectral filters use browser resampling to 16 kHz, 256/512-sample Hann windows, configurable hops, FFT power (128/256 coordinates, excluding Nyquist), log-Mel or ERB/gammatone-shaped log-power (24/40/64 coordinates). The cochlear option is a frequency-domain approximation, not a time-domain cochlear model. Raw waveform retains the previous decoded-rate/stride schema and decimates without anti-alias filtering. Spectral preview is a heatmap; the exact next frame is printed. No microphone or playback.
- Vision: browser-supported image (tested PNG), explicit resize to 16/32/64 square and row-major RGB raster scan, channels normalized to [0,1]. No camera/video or learned feature detector yet.
- Numerical: CSV/whitespace-separated numeric rows, or JSON array of numbers/vectors; no header. First coordinate plotted. Fixed dimension per stream.
- Coupled: two independently configurable modalities; sample index alignment, not physical-time synchronization. Only min(length A,length B) samples presented; unmatched tails are not sent. A is the left endpoint and B is the right endpoint. No temporal triple in paired mode.

Capture-only is deliberately the default. Start transduces and opens a new episode; Step sends one sample, Run advances through samples; Pause stops after an in-flight sample completes. Browser buffers stay outside machine memory. Every presentation starts with a fresh rolling temporal horizon, while acquired couplings persist. The empirical adapter merges exact repeated triples/pairs by incrementing witness mass and otherwise creates a witness. This is external, teacher-specified structure creation, not autonomous learning or the original core's native growth mechanism. Real geometry does not imply meaningful ordinal distances for scalar text. For continuous signals exact witness matching is often too strict; no clustering is claimed. Different named memories remain distinct, not one globally integrated field.

## Controls and observability

`:status`, `:new`, `:save PATH`, `:restore PATH`, `:load CURRICULUM`, `:help`, `:objects`, `:inspect NAME`. Human control uses colon commands exclusively. Examples: `:educate identity 0->0 1->1`, `:complete identity minus=1`, `:compose identity identity twice`, `:quotient twice reduced`. For partial vectors use `?`, for absent boundaries omit the argument or use `*`. `:complete` defaults to hard support; use `hard=false` for graded completion. `:help` lists every command and option. `:load` is external curriculum execution, not raw sensory loading. Quote paths containing spaces. Use only trusted files. Existing JSON checkpoint and curriculum formats and HTTP transport are unchanged; legacy console.py/browser.py remain archival interfaces.

The activity panel shows observed left constraint, compatible support, predicted right realization and actual sensory sample/target separately. The memory panel pages 100 witness rows at a time; green indicates support from the last completion, before any subsequent acquisition. Native work is the number of examined witnesses, not wall time or total processing work; the current exact core scans the selected table, and the adapter itself also does linear searches/reallocation. Sparse compatible support does not imply sparse computational access. Activity is an execution snapshot, not an independently persistent dynamical field. Native audit excludes external capture/acquisition. The trace retains up to 200 events in the checkpoint, 40 visible/exportable in the dashboard. Limits: 20,000 browser samples per presentation, 256 dimensions per vector, 10,000 empirical witnesses per named coupling. Large presentations are intentionally not optimized (per-step autosave and UI refresh).

## Verification

```sh
python verify.py
python verify_lab.py
```

Original numerical verification and deterministic sensory smoke tests passed. Browser JS syntax checked; UI tested in headless Chromium using an offline test bridge to the actual Lab methods, since direct browser navigation was blocked by the test environment. Text, frozen replay, paired input, WAV, PNG and numeric paths were exercised. HTTP endpoints tested separately. No third-party JS libraries or web services required.

## Interface revision

Run `python verify_interface.py` for all colon operations and `node verify_audio.js` for deterministic filter checks (Node is optional for testing, not required for running the dashboard). The core accepts fixed-dimensional numerical vectors, including scalar and bit-vector encodings. It does not natively process arbitrary Python objects. Each encoding/filter configuration has its own schema; reuse the same settings for frozen replay or give a new memory name. The empirical bootstrap still uses exact tuple identity and hard completion: continuous spectral frames will rarely repeat exactly. This is an interface update, not a solution to acoustic generalization.
