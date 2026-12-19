# SynPre 2.0 — Unified Stream UI 1.0

The full sensory dashboard now controls a single server-owned machine in two execution modes. No changes were made to the bipolar kernel, OS, original curriculum, or educational objects. The previous headless CLI and standalone viewer remain optional tools; the full dashboard is the standard interface.

## Upgrade an installed Student Release 01

1. Save a checkpoint in the old console, for example `:save pre_unified.json`.
2. Stop the old server gracefully (Ctrl+C in the terminal). Do not run two servers writing the same state file.
3. In the existing SynPre directory, run:

```bash
cp lab.py lab.py.before_unified
cp lab.html lab.html.before_unified
cp lab_state.json lab_state.before_unified.json  # if this file exists
unzip -o ~/Downloads/SynPre_Unified_Dashboard_Addon_01.zip -d .
bash launch.sh
```

The add-on does not contain a state file or replace the curricula. `launch.sh` uses the ordinary state file and port 8773. The header should say **Unified Stream UI 1.0**. Reload the page if an old tab is still open. To start from a fresh machine, use `:new` deliberately. The complete Student Release 02 archive includes everything required for a fresh installation; its kernel and curriculum are unchanged from Release 01. Use `bash launch.sh` in the extracted directory.

## Use the full dashboard

**Interactive:** the existing text, sound, vision, numerical and coupled panels, human control, per-step monitor, trace and memory inspection work as before. Use this mode to educate the machine and inspect short sequences. Its existing browser buffering and 20,000 sample presentation cap remain.

**Background:** select *Background · server-owned stream* at the top. Enter a local server-side path, or select a file in the background panel (which uploads a copy to `stream_inputs/` on the local server). Select its representation, coupling name and acquisition policy. An optional second file supplies simultaneous paired input. For audio, FFmpeg is required (`sudo apt install ffmpeg` on Ubuntu). Choose the correct representation; background audio encodings are identified separately from browser audio encodings. Numeric rows or JSONL contain one vector per line; raster images need to be transduced to numeric rows first for background operation. The original browser vision panel is retained in interactive mode.

- Publish interval: default 10 s. Zero means manual inspection only, plus start and final snapshots.
- Browser refresh: independently selectable; default 10 s. Pausing browser refresh has no effect on computation, publishing or checkpoints.
- Checkpoint interval: default 300 s. Zero means checkpoint at start, stop and finish only (or when manually saved).
- Witness cap: default 10,000; zero removes the cap. This can cause unbounded memory growth.
- Sample limit: default zero (read until EOF). No 20,000 presentation ceiling in background mode. A positive sample limit ends the presentation at that boundary, rather than pausing it. Start a new presentation for another experiment.

Click **Start new stream**. It processes one object at a time in a server worker with no browser-driven delay. The dashboard displays sampled activity, the full monitor, current memory pages and the console. The support list is truncated to 12 items in background snapshots; the displayed support count is exact. `:inspect NAME` returns the full object, which can be expensive for large memories. Inspection and explicit saves briefly acquire the same lock as the machine. The console's live status and memory requests are not restricted to the last periodic checkpoint.

**Stop & checkpoint** stops at a sample boundary and writes the state. **Resume** restarts from that position, retaining the previous two sensory objects and cumulative metrics. The input must remain unchanged. Resume currently replays the input decoding up to the saved offset; large files or audio can take time to reach that offset. Close the browser at any point after the server accepts the stream; the worker continues in the local server. On reopening, it discovers the active or saved presentation. No new viewer port is required.

The upload is a local copy, not a cloud transfer. Keep the uploaded file while the stream remains resumable. Direct file paths avoid that duplicate storage. The server is loopback-only and is intended for a trusted local user, not as a shared network service.

## Console

During background operation:

```
:status
:objects
:inspect stream
:save my_checkpoint.json
:stop
:help
```

`:start` resumes a configured stopped stream. A new stream is configured through the background panel. While running, other commands are rejected by the server, not just disabled in the interface. Read-only inspection does not execute the kernel or force an automatic checkpoint. `:save` is the explicit exception.

After stopping, all original console commands become available. **A modifying/executing command (including `:complete`) abandons the paused stream cursor.** The acquired objects remain unless the operation explicitly changes them; a previously saved stream checkpoint can be restored. `:restore PATH` switches the machine to that state and restores unified-stream metadata if present. An ordinary OS checkpoint restores only the machine, not a stream cursor. A checkpoint made during a run opens in the stopped state after server restart; use `:start` to resume. Older standalone `stream_run.py` checkpoint files restore their machine objects, but their cursor is not imported automatically into the unified controller. Use the original CLI to resume such a run exactly.

The default state file is `lab_state.json`. Graceful server shutdown stops the worker and checkpoints. If an input or execution error occurs, the last good checkpoint remains on disk; restore it or configure a new presentation. An abrupt termination can lose work since the last checkpoint. The uploaded/source file identity is checked before resume and checkpoint. This is a size and modification-time check, not a cryptographic content guarantee.

## Leave the machine running with the terminal closed

On Ubuntu, after the Python environment has been installed:

```bash
nohup .venv/bin/python lab.py --state lab_state.json --port 8773 > synpre.log 2>&1 &
echo $! > synpre.pid
```

Open http://127.0.0.1:8773 from the browser. Closing the browser does not stop the server. To shut down the server gracefully, use `kill -TERM "$(cat synpre.pid)"` after confirming the PID belongs to this SynPre process. The computer must remain powered and awake. `:stop` only stops the current presentation, not the server. This mode does not start a system service or automatically resume after a reboot.

## Verification

```bash
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_unified.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_unified_modes.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_student.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python verify_stream.py
```

The unified HTTP test verifies upload, 40,000 samples, live inspection, blocked mutation during execution, explicit stop, server restart and resume, exact equality with an uninterrupted run (instructions, ticks, temporal horizon and aggregate metrics), retention of all 26 educational objects, and restoration of interactive console functions. Additional tests cover paired input, frozen examination, four audio encodings, periodic publication and checkpoint timing. The original educational and headless stream tests passed as well. JavaScript syntax and original browser audio unit tests passed. A live Chromium navigation test was blocked by the execution environment, so visual and interactive browser integration is not certified end-to-end. Use the smoke test below on your installation.

1. Open the dashboard and check the header.
2. Load a short text file in Background mode. Choose Learn and a new memory name. Click Start. Inspect the acquired object after completion.
3. For a longer file use `:status`, then `:stop` and `:start`. Close and reopen the tab during execution; check that the sample count advances.
4. Stop, switch to Interactive mode, and try `:educate identity 0->0 1->1` followed by `:complete identity minus=1`.

## Remaining limits

The server is a single process with a worker thread and a synchronized shared machine. Exact completion still scans witnesses and acquisition still rebuilds coupling tables for new witnesses; sparse retrieval and regulated consolidation remain research problems. Snapshots and checkpoints are separate from the per-object update, but they still consume resources at their configured intervals. Browser upload must finish before the machine starts. This release adds asynchronous presentation, not autonomous execution without sensory input.
