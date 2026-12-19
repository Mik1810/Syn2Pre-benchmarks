# School 03 overlay installation

This overlay is for **Syn2Pre_School_02** from 1 December 2026. It is not a patch for SynPre 2.0, Self Observation, CoreChip, or an arbitrary research branch. A fresh installation of `Syn2Pre_School_03_CoreISA.zip` is the simplest option.

## Existing School 02 installation

1. In Human Control save the live state with `:save checkpoints/before_coreisa.json`. Stop the local server with Ctrl+C. Back up the entire installation directory and any external checkpoint/input files. A live or paused stream may depend on uploaded inputs. Do not have two processes using one state file.
2. From the existing release root, confirm the base kernel and OS hashes:

```bash
sha256sum synpre/core.py synpre/os.py
```

Expected:

```
c9e6fb3ffb81c0b143295774dcc260f580e4567cf7ff30d5305aa0cd2f74e3d4  synpre/core.py
5a4b1404e6e49a790c7cedce6e35b502f748eff7ad66653c7c1dcea2a6bbfdf8  synpre/os.py
```

If the hashes differ, do not overlay. Use the complete release separately. The patch also assumes the original School 02 controller, scripts and UI. Review local custom changes and merge them separately.

3. From inside that School 02 directory, unpack the overlay (adjust the path to your actual downloads folder):

```bash
unzip -o ~/Downloads/Syn2Pre_School_03_CoreISA_Patch.zip -d .
bash launch.sh --school03-verify
bash launch.sh --school-verify
bash launch.sh --verify
```

The ZIP paths are relative to the existing release root; there is no extra wrapper directory. No checkpoint is included. The old OS and dyad are retained. The test scripts use isolated temporary states; run regression verification on the pristine shipped examples.

4. Restart with `bash launch.sh` and reload the browser. Confirm `http://127.0.0.1:8782/version` reports CoreISA 0.1. Open the **School 03 manual** link and try a Local experiments button. To use a separate state, specify `--state checkpoints/new_lab.json`; to restore the saved old state, use `:restore checkpoints/before_coreisa.json` after starting.

The overlay replaces `synpre/core.py`, adds `synpre/primitives.py`, updates the School controller, launcher, tests and interface, and adds `school/custom.py`, `school/tree.py`, `school/batch.py`, local example data and scripts, manual, audit oracle and evidence. The original source is preserved in `core_audit/reference_core.py`. The `patch_manifest.json` pins the installed CoreISA, unchanged OS and dyad hashes. The physical-chip prototype is not part of this software overlay.

## Rollback

Stop School 03 and use the backed-up School 02 directory and checkpoint. Keep the new directory as an independent experiment. Do not overwrite an old checkpoint with a test state inadvertently. There are no migration scripts or destructive database operations.
