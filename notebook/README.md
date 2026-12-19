# Syn²Pre School 04 · 13 experiments

Open **benchmarks_school04.ipynb** to run all 13 experiments.

One more notebook completes the study. **benchmarks_lf3.ipynb** repeats the 13 experiments with Syn²Pre LF3 on the reduced settings used in the slides and writes its reports to results/lf3. Its LF3 caches were removed, so a new run recomputes every LF3 model. Its appendix measures training time, prediction time, process RAM and file size for Syn²Pre, LF3, the CNN and 1-NN in experiments 02, 04 and 05 under one protocol. Its run folders are in results/costs (04_counting and 02_05_digits_pets).

## Run locally

From this directory, launch JupyterLab with the following command (if you have `uv` installed).

```sh
uv run --python 3.12 --with jupyterlab --with-requirements requirements.txt jupyter lab benchmarks_school04.ipynb
```

Choose **Restart Kernel and Run All Cells**. You can also run the two setup cells followed by one numbered section. A full run can take over an hour on CPU. In particular, experiments 04 and 05 process every image separately. The largest image and timing tests require several GB of available memory. PyTorch is used for the photo transformations in experiment 05. No Syn²Pre server, personal checkpoint, GPU or remote language model is required.

## Replay settings

The second code cell controls the full run. Leave REFIT_BARS, RETIME_SETUP and USE_LOCAL_TIMINGS off to reuse the saved weights and published measurements. Set REPLAY_ALL_MNIST to True to run all 4,500 native queries instead of the two spot checks. The remaining image experiments use the native backend for each uncached query. The 41 supplied image checkpoints load automatically (2 for digits, 6 for bars, 18 for counting and 15 for photos). Four additional CPU timing checkpoints belong to the separate resource measurements.

## Fitted models

The 292 files in models/fits plus the two MNIST networks and the translation Transformer account for 295 loads in the final cache report. The saved notebook output records an earlier run that populated this cache. A fresh run with the pinned versions should show 295 loads and zero training events. Use Python 3.12 and install requirements.txt before starting Jupyter. Run the setup cells and then any numbered section. The cache keys depend on training data, settings and library versions. Missing or incompatible entries can trigger training. Only load joblib files from a trusted source.

| Section | Model reuse |
| --- | --- |
| 01 | Ridge and the three MLP regression candidates |
| 02 | Two masks for the 8×8 SVM, MLP and CNN. The shifted images use the intact training set. MNIST uses an RBF SVM and two supplied CPU neural networks. |
| 03–05 | Missing CNN and ViT files are rebuilt from the corresponding training and validation sets. |
| 06 | MLP for each seed and split |
| 07 | Logistic regression and MLP per training size and seed |
| 08 | Seven-state HMM emission and transition matrices per noise level and seed |
| 09 | LSTM and Transformer per window length and seed |
| 10 | Gemma, Qwen and the hybrid use recorded responses. No external model was trained on the evaluation prompts. |
| 11 | Homework 3 Transformer in models/11. If absent, the notebook trains on train.csv and selects weights on validation.csv. |
| 12 | Native retrieval on the training index |
| 13 | Logistic regression per training size |

Nearest neighbours and empirical transition counts are rebuilt from the data. The final notebook cell reports cache events. It counts only the models managed by benchmark_support/fitted.py.

## What executes

Keep **notebook** and **engines** together in **the same parent folder**. The first code cell loads Syn2Pre directly from **../engines/school04** and checks the SHA-256 digests of the modules used. The release metadata and authorship are in **../engines/school04/RELEASE.json**. The **benchmark_support** package contains the grading and augmentation helpers.

For VS Code, open the repository or the **final_project** folder in WSL. Choose the same Python environment for Pylance and for the Jupyter kernel. The notebook sets the import paths at startup. Restart the kernel if an older copy of the package was previously imported.

| Experiment | Runtime path |
| --- | --- |
| 01 | Core.execute on all 80,000 regression queries |
| 02 | Core.execute for digit classification, including 30 canvas inputs reconstructed from the UI paths |
| 03 | BipolarOS.execute on the nine vertical offsets in both soft and hard mode. The position sweep also loads three CNN and three ViT checkpoints. |
| 04–05 | BipolarOS.execute calls the original Core.execute once per image at all sizes |
| 06 | Core.execute across both split strategies |
| 07 | Developmental.observe, cycle and predict with and without Boolean logic |
| 08–09 | dyad.append and Probe.observe on training transitions and test histories |
| 10 | Multi.say on new in-memory machines, with an explicit memory edit for the update control |
| 11–12 | School 04 SQLite search, Multi.say and Multi.translate on temporary training-only indexes |
| 13 | Core.execute for each training size, with fresh timings and a separate historical plot |

The external language models, hybrid dialogue system, serialized model sizes and original timing chart use historical results. Validation choices for the image studies are documented in the notebook. Saved Syn²Pre results provide reference checks. The presentation plots are rendered by the notebook.

## Data

Each numbered folder in **data** holds that experiment's inputs. The 3,360 processed Oxford-IIIT Pet photos are cached in **05_cats_and_dogs/photos.npz** for offline execution. If the cache is absent, set **DOWNLOAD = True** before running experiment 05. Optional downloads for experiments 05 and 11 total about 820 MB. **EXPORT_PNG = True** exports visual examples and may create thousands of files. Both switches default to False. Dataset links and credits are in the notebook.


## Bar orientation

Section 03 runs the test on rows 12 through 20, with 48 images at each step. These 432 observations share the same 48 patterns. Soft scores are shown with half and zero credit for ties. Hard mode checks all observed pixels and returns no match for any of the 432 images.

The notebook loads six CPU checkpoints in models/03, using benchmark_support/bar_models.py. Set REFIT_BARS to True to repeat training with seeds 42, 43 and 44 in models/refits/03. The original upper validation data select the epoch. Equal class scores receive half credit. We score one label from scikit-learn 1-NN per test image. In this run all 432 predictions agree with the first closest example in training order. The table also reports both deterministic tie policies for Syn²Pre.

## Image backend

The lab's :complete command calls BipolarOS.execute, which invokes Core.execute. We install a School 04 Instruction for each training set, send one image at a time through the same backend method and use the largest output score to choose the class. The UI, network and HTTP server stay outside the measurement. NumPy distance calculations in the timing scripts belong to the separate 1-NN baseline.

The saved extended accuracy figures document earlier runs. Executing the notebook recomputes predictions through School 04. The last cell reports the calls actually observed in the current kernel. The independent measurement scripts use the full backend on every test image in all four CPU settings.

## Replaying CNN predictions

Run `python -m benchmark_support.image_models` from this folder. No training occurs by default. Each file in models/04 or models/05 contains a PyTorch state dictionary. Its JSON file records the configuration, validation epoch, PyTorch build, training device, SHA-256 digest and CPU predictions for verification. The program checks the digest and uses weights_only=True. It compares new predictions with ground-truth labels before reporting accuracy. The Changed column counts disagreements with the saved CPU predictions. Scores can differ slightly on other platforms.

The 18 counting and 15 pet checkpoints are newly trained replicas. The original study retained predictions but no CNN weights were found. The replicas use the training and validation procedures adapted from vision_benchmark.py, count_scale_neural.py and pet_experiment.py. The base networks use the accelerated counting training loop. Selection uses validation accuracy and loss, with 25 epochs of patience. All models were trained using PyTorch 2.11.0 with CUDA 12.8. The replay was checked on the CPU build of the same version.

- 04 uses 1,200 training images and 200 validation images. The 32 px baseline uses train.npz, validation.npz and both scene files. At 64 px the generator uses seed 400 + 10 × (model seed − 42) for training, then offsets 1 and 2 for validation and paired testing.
- 05 uses the saved split.json order. Each training set is a prefix of the 2,752 training photos. Validation uses the next 128 after the full training pool. The last 480 photos form two tests of 240 each. D, E and F use 400, 800 and 1,600 augmented originals at 32 px. I uses 1,600 at 64 px. The base condition uses 400 originals without augmentation.
- To train new replicas in models/refits, run `python -m benchmark_support.image_models --train`. This skips completed checkpoints. Use `--folder models/refits` to replay them. To start over, supply a new folder. Training can use CUDA and takes longer than replay.
- The example memories for Syn²Pre and 1-NN are determined by the training arrays, labels and settings. The notebook rebuilds the Syn²Pre instructions from the local data. The CNN replay command is specific to CNNs. The notebook replays 1-NN and the CNNs on the same test sets. The slide accuracies use the distributed CNNs.

## Reproducibility notes

The verified full run used CPython 3.12.13 in WSL with NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, Matplotlib 3.11.2, Pillow 13.0.0, sacrebleu 2.6.0 and PyTorch 2.11.0+cpu. The call monitor uses sys.monitoring. Its counts verify which methods ran. They include validation and internal work, so they cannot be interpreted as latency measurements.

For 11 and 12, the corpus already has a fixed split. During index construction the notebook temporarily disables the School 04 random holdout to avoid splitting the training rows again. Indexing, search, translation and chatbot responses use the School 04 code. Each index is temporary.

Experiment 13 times 64 individual predictions after a warm-up. The original chart remains separate from the current measurements.

## Image timing study

From the notebook folder, run these commands consecutively on an idle CPU.

```bash
python -m benchmark_support.time_cnn
python -m benchmark_support.time_images
```

To skip training, run only `python -m benchmark_support.time_images --saved`. This uses the four extra CPU checkpoints in models/cpu_times and preserves their recorded fitting times while measuring inference again.

The first command trains four new CNNs and saves their weights under models/refits/timings. The second uses those fits and runs inference for all three models. Both commands replace their own local timing outputs. The packaged checkpoints remain unchanged. Set USE_LOCAL_TIMINGS to True in the timing cell after experiment 05 to display local results. By default the notebook reads cpu_times.json from experiments 04 and 05.

The CPU run uses seed 42, four threads and warm inference. At 32 px the counting task uses 1,200 training images and the photo task uses 400. At 64 px counting uses 1,200 images with 64 objects each. The photo task uses 1,600 originals with four augmented views each. The CNN samples one view per original per epoch. Memory models keep all 8,000 views.

CNN fitting includes validation and the final restoration of the best weights. Memory setup copies the training examples and caches norms when applicable, taking the median of three builds. Temperature selection, feature conversion, file access and augmentation are excluded from fitting. Loading the saved CNN is timed separately. The one-image column uses the first test image. Full test time measures one complete pass after warm-up, combining both test groups when present. The single-image result is the median of five warm requests. Results describe these implementations and this machine. They are sensitive to system load, thread counts and batch size.

## Peak memory during image prediction

Run `python -m benchmark_support.image_memory` from this folder on Linux or WSL. The script prepares data outside each measured process. Each worker loads only the arrays and checkpoint required for its model. It reports the Linux process high-water mark (VmHWM) minus resident memory (VmRSS) immediately before loading the inputs and model. This includes temporary allocations during loading and testing. It excludes training, augmentation and initial library imports. These measurements are hardware and implementation dependent. The notebook reports a single run per configuration. RAM excludes the HTTP server and UI. Peak memory can include temporary copies created when School 04 checks and processes the instruction.

File sizes use the native School 04 JSON session, the PyTorch state dictionary and an uncompressed NumPy archive for 1-NN. For Syn²Pre we invoke Controller.control with the :save command in a fresh Syn2Lab containing only the trained instruction. The measured file includes session metadata. The earlier array-only table in experiment 05 excludes serialization overhead.

To check only the four JSON sessions, run `python -m benchmark_support.native_disk`. The script saves one temporary file at a time, measures its actual length, reloads it via BipolarOS.load and verifies a SHA-256 digest of the training instruction. It writes models/refits/timings/native_disk.json. Allow several GB of temporary storage and RAM for the largest case. Serialization is outside the inference RAM and time measurements.

## 02 · MNIST

The comparison uses the 60,000 original training digits and the official MNIST test split. Each image produces nine queries, including its original position. School 04 reads the normalized pixel vector through BipolarOS.execute and Core.execute with temperature 0.5. We sum the returned weights by digit. All rows in data/02_digits/mnist/native.csv come from that path. We use a fixed subset of 500 test digits, 50 per class, sampled with seed 42. The 4,500 predictions took about 33.2 minutes on two CPU workers.

By default, the notebook checks two predictions with the installed engine. Set REPLAY_ALL_MNIST to True for a full replay of the saved rows. The 11.1 hours for all 90,000 queries are an extrapolation. The slides use the saved Syn²Pre predictions. The notebook reruns CNN, MLP, SVM and nearest neighbours for all 4,500 inputs. The weights come from the separate memory study. The slides use the replay scores. Agreement with the earlier predictions is shown separately. The 8×8 comparison reruns the original unaugmented protocol.

From this directory, repeat the 500-image native run in Linux or WSL with the following command. Repeating the command resumes missing queries in that folder.

```sh
python benchmark_support/mnist_native.py models/refits/mnist
```

To measure CPU memory and serialized size, use fresh processes. These measurements include training or setup and one query. The memory trials retrain the networks separately from the archived accuracy runs. The resulting neural weights are in models/02. The full School 04 JSON is written to a temporary directory, measured, then discarded. The dataset and the native script suffice to reconstruct it.

```sh
for model in SynPre 1NN SVM MLP CNN; do
    python benchmark_support/mnist_memory.py "$model" models/refits/resources
done
```


## Progress and restart

The progress bars show elapsed time, throughput and estimated time remaining.
Experiments 04 and 05 and the optional full MNIST replay save labels under
`models/progress` every 16 images and on a normal kernel interrupt.
Restart the kernel, run both setup cells and rerun the interrupted section from its start.
A matching checkpoint restores completed images. The final audit counts fresh calls separately.
Set `RESUME_IMAGES = False` for fresh predictions. This replaces matching checkpoints.
The two default MNIST checks always run live. `IMAGE_BLAS_THREADS` controls BLAS only
during native image queries. Changing it starts a separate checkpoint.

## Checking the language model results in experiment 10

The notebook runs native Syn²Pre and reads the other three systems' recorded results from
[english.csv](data/10_chatbot/english.csv). From the notebook directory, run the following command to verify the scores offline.

```sh
python data/10_chatbot/evidence/verify.py
```

The [evidence folder](data/10_chatbot/evidence/) contains the original JSON benchmark records for Gemma, Qwen and Syn²Pre with Gemma. Each record includes the reported model revision, test inputs, reply, status and elapsed time. The verifier checks the cases against the notebook definitions, recomputes scores from the replies and compares them with the JSON and CSV. Each system has 56 scored cases and four unscored examples. Technical errors count as failures. In hybrid mode the system calls Gemma only when the native parser returns "unparsed".

The files document the run and allow independent scoring. They cannot authenticate the server or prove which weights generated a reply. To test generation independently, serve the recorded model revision at a local OpenAI-compatible chat endpoint. Run each command with the corresponding model loaded. Replace the example port as needed and set REVISION to the actual model identifier. The hybrid bridge needs local port 11434 free.

```sh
cd data/10_chatbot/evidence
ENDPOINT=http://127.0.0.1:19281/v1/chat/completions
# With Gemma loaded
python chatbot_benchmark.py standalone gemma --endpoint "$ENDPOINT" --revision "${REVISION:?Set the Gemma revision}"
python chatbot_benchmark.py hybrid gemma_hybrid --endpoint "$ENDPOINT" --revision "$REVISION"
unset REVISION
# Switch to Qwen and set REVISION again
python chatbot_benchmark.py standalone qwen --endpoint "$ENDPOINT" --revision "${REVISION:?Set the Qwen revision}"
```

The runner uses the original prompts and grading rules. Its paths and allowed output names are adapted to this folder. It writes new records to reruns/, preserving the originals. Model selection happens on the server. The revision argument labels the log. Server versions, chat templates and inference settings may affect replies.
