# SynPre 2.0 — Stream laboratory 01

This add-on targets the Student Release 01 / SynPre 2.0 sensory laboratory. It adds a headless streaming runner and a separate read-only observer. The bipolar kernel (`synpre/core.py`), OS (`synpre/os.py`), educational curricula and existing HTML dashboard are unchanged. `lab.py` is a backward-compatible replacement: it makes event publication optional, permits configurable witness capacity for the runner, adds optional stream metadata to checkpoints, and supports configurable HTTP lab autosaves. The normal dashboard still behaves as before by default.

## Install on Ubuntu

Stop the old dashboard server before replacing `lab.py`. Back up your existing file and save your machine first. From your SynPre installation directory:

```bash
cp lab.py lab.py.before_stream
unzip -o ~/Downloads/SynPre_Stream_Addon_01.zip -d .
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_stream.py
```

If the virtual environment does not exist, run the original `bash launch.sh` once, or create one with `python3 -m venv .venv` and `.venv/bin/pip install -r requirements.txt`. NumPy is the only Python dependency. For direct audio streaming install FFmpeg if needed (`sudo apt install ffmpeg`). The normal dashboard remains available via `bash launch.sh`.

## 1. Run without a dashboard

From the same installation directory:

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python stream_run.py ~/Documents/book.txt \
  --format text --name book_stream --run-dir runs/book
```

There is no fixed presentation-length ceiling. The file is read incrementally, each sample is passed to the existing `Lab.step`, and temporal history spans all read-buffer boundaries. Default observation is every 10 seconds, default checkpointing every 300 seconds, plus initial and final checkpoints. Each interval can also be given in sample counts; when both are nonzero, whichever triggers first is used. Time triggers are evaluated between complete samples, not during a native execution.

The run directory contains:

* `state.json`: latest atomic full-machine checkpoint, including the input position, last two temporal objects, accumulated metrics and run configuration.
* `progress.json`: small, atomically replaced read-only observation snapshot; no full coupling table.
* `run.lock`: advisory Linux lock; protects the directory from concurrent runners.

## 2. Choose the education and the input

A new run is newborn by default. To load the student curriculum before exposing it to a stream:

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python stream_run.py book.txt \
  --curriculum curricula/student_01_all.json \
  --name book_stream --run-dir runs/educated_book
```

Or preserve an existing machine by loading its saved checkpoint into a new run directory. In the interactive console first use `:save educated_01.json`, then:

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python stream_run.py book.txt \
  --from-state educated_01.json --name book_stream --run-dir runs/educated_book2
```

The starting file is read only, not overwritten. Choose a new memory name for a new representation. Learning into an existing sensory memory requires the same adapter, temporal/paired mode and schema; an episode boundary starts with an empty temporal horizon. `--policy frozen` requires an existing sensory memory and tests without acquisition. `--policy capture` neither queries nor acquires a coupling. The curriculum can be loaded more than once by repeating `--curriculum PATH` for distinct files (avoid collisions). The interpreter still permits name overwrites; the release does not provide hard educational namespace protection.

## 3. Background execution on your own computer

```bash
mkdir -p runs
nohup env OPENBLAS_NUM_THREADS=1 .venv/bin/python stream_run.py book.txt \
  --name book_stream --run-dir runs/book_bg \
  --view-seconds 10 --checkpoint-seconds 300 \
  > runs/book_bg.log 2>&1 &
echo $! > runs/book_bg.pid
```

Inspect progress with `tail -f runs/book_bg.log` (Ctrl+C only closes tail). To request a graceful stop, verify the PID still refers to your runner, then `kill -TERM "$(cat runs/book_bg.pid)"`. A graceful SIGTERM or Ctrl+C finishes the current sample and saves the state. Do not use kill -9 if you want a final checkpoint. `nohup` permits the process to outlive its terminal, but does not survive shutdown/reboot and does not guarantee operation during laptop suspend. An unplanned crash can lose all work after the last checkpoint. The process ends on EOF (or on a limit or error); it is not an always-listening daemon.

To resume a stopped or incomplete run, repeat the input/format/name/policy/cap/audio options exactly and add `--resume`. Do not repeat `--from-state` or `--curriculum`. Timing intervals and sample limit may change. The input file must be unchanged: path, size and modification time are checked, not a cryptographic digest. Resume rereads or redecodes the prefix up to the saved sample position without submitting it to the machine. The two-sample history is restored; resumption introduces no temporal discontinuity. A completed run at EOF has nothing further to process. For a different file, start a new run with `--from-state runs/book_bg/state.json`.

## 4. Optional read-only viewer

In another terminal (before or after starting the machine):

```bash
.venv/bin/python stream_viewer.py runs/book_bg
```

Open <http://127.0.0.1:8774>. The viewer serves only the small progress snapshot on localhost; it never imports, ticks or modifies the machine. It can be started or stopped independently. Choose polling every 2, 5, 15, 60 seconds or pause. The polling interval does not change the runner's publication rate. If the machine exits unexpectedly, the last snapshot may remain marked running; check the snapshot age, process and log. You can inspect a completed run with the viewer too. This is intentionally a small observational interface, not a replacement for Human Control.

## 5. Sensory representations

| `--format` | Input / delivered object |
|---|---|
| `text` (default) | UTF-8 file; scalar Unicode code point |
| `bytes` | binary file; scalar byte |
| `onehot` | binary file; 256-coordinate byte one-hot vector |
| `numeric` | headerless whitespace/comma/semicolon-separated numeric rows |
| `jsonl` | one numeric scalar or vector per line |
| `waveform` | audio file; channel zero, resampled, every `--stride`th sample |
| `fft` | windowed one-sided power, DC included and Nyquist excluded |
| `logmel` | log power via triangular Mel bank |
| `cochlear` | log power via ERB/gammatone-shaped spectral bank |

Text preserves newline characters. Numeric rows must have consistent dimension, 1–256 coordinates. JSON arrays of all rows in a single document are not supported in headless mode; convert them to JSON Lines. Paired input is supported via `--paired PATH --paired-format FORMAT`, using aligned sample indices; unequal stream lengths cause an error rather than silent truncation. With paired audio both channels share audio settings. For precomputed audio, image or arbitrary vectors use numeric/JSONL. All acquisition remains the external empirical policy from the original lab. The headless waveform and spectral encodings use FFmpeg and NumPy; they are separate schemas from the browser's Web Audio implementation and must not be mixed into an existing browser memory without establishing encoding equivalence. The cochlear encoding is an ERB/gammatone-shaped approximation, not a physiological cochlea model.

Examples:

```bash
# Any supported FFmpeg audio file; default 16 kHz, 512-sample Hann, 10 ms hop, 40 bands.
OPENBLAS_NUM_THREADS=1 .venv/bin/python stream_run.py music.mp3 \
  --format logmel --name sound_stream --run-dir runs/music

# Vector-valued objects: one JSON array per line.
OPENBLAS_NUM_THREADS=1 .venv/bin/python stream_run.py features.jsonl \
  --format jsonl --name feature_stream --run-dir runs/features
```

Audio arguments: `--rate` (default 16000 Hz), `--nfft` (256 or 512), `--hop-ms` (default 10), `--bands` (default 40; Mel/cochlear), `--stride` (default 128; waveform only). FFmpeg streams decoded channel zero in bounded chunks; no complete audio file or list of frames is held in memory. Partial short clips get one padded spectral frame, as in the original dashboard; other partial end windows are discarded.

## 6. Resource policy and metrics

| Option | Default | Meaning |
|---|---:|---|
| `--view-seconds` | 10 | Snapshot period in seconds, 0 disables time trigger |
| `--view-every` | 0 | Snapshot every N samples, 0 disables count trigger |
| `--checkpoint-seconds` | 300 | Full checkpoint interval, 0 disables time trigger |
| `--checkpoint-every` | 0 | Full checkpoint every N samples, 0 disables count trigger |
| `--max-witnesses` | 10000 | Acquisition cap, 0 removes the cap |
| `--limit` | 0 | Stop at this total sample position, 0 means EOF |
| `--quiet` | false | Suppress progress lines; snapshots/checkpoints still written |

Setting both intervals to zero leaves the start and terminal snapshot/checkpoint. The observer publishes only occasional sampled events; cumulative counters are updated on every delivered object. `hits` counts observed future objects among compatible witnesses before acquisition; its denominator is `queries`, not all samples. `work` counts native witnesses examined. `capacity_misses` counts new-witness attempts rejected by the capacity guard. Viewer data is not input to the machine.

A large acquisition cap or zero is not free: exact native completion still scans witnesses, and adding a previously unseen witness still rebuilds a table in the existing adapter. Distinct continuous-valued vectors can fill memory and incur near-quadratic cumulative cost. The 256-coordinate dimension and composition-pair budget remain unchanged. The new runner removes browser limits, transport overhead and per-sample disk serialization; it does not solve memory consolidation or sparse activation. The 10,000-witness cap remains enabled by default to preserve existing acquisition policy; use `--max-witnesses 0` only deliberately and monitor memory/work. No autonomous consolidation policy is introduced.

## 7. Interactive lab with less frequent autosaving

If you prefer the full original dashboard, the replacement `lab.py` allows:

```bash
.venv/bin/python lab.py --state lab_state.json --port 8773 \
  --checkpoint-every 0 --checkpoint-seconds 300
```

Then open <http://127.0.0.1:8773>. Control commands and presentation starts save immediately; sensory steps checkpoint on the requested schedule. Explicitly save at the end of a presentation (`:save my_state.json`) or gracefully close the server with Ctrl+C. This mode retains the browser's 20,000 sample presentation limit, full per-step reporting, and original 10,000-witness capacity. For long streams use the headless runner.

## 8. Verification

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_lab.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_stream.py
```

`verify_stream.py` compares full and sampled stepping, tests a 25,600-object stream with stop/resume at 12,345, paired vectors, frozen evaluation, cap handling, preservation of all 26 student curriculum objects, four audio encodings and audio resumption (optional if FFmpeg is unavailable). Semantic state, ticks, temporal horizon and cumulative metrics agree; observation traces and wall-clock measurements intentionally differ. The 25,600-sample test has only ten unique witnesses; it is not evidence that many distinct audio frames or large coupling tables run at that rate.
