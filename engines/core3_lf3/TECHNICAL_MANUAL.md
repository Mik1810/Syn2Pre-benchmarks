---
title: "Syn²Pre — Technical reference manual"
subtitle: "School 04 · CoreISA 0.1 · Observation console"
author: "Graduate laboratory edition"
date: "4 December 2026"
lang: en
geometry: "a4paper,margin=22mm"
fontsize: 10pt
colorlinks: true
linkcolor: teal
toc-depth: 2
---

# Start here

**The machine has one elementary operation: complete an observation through an instruction-relation.** A teacher can construct that relation from examples. A human can observe either boundary, both boundaries, or neither. An unknown coordinate is a free variable to be completed. The same machine can be educated to classify samples, predict a future observation, reconstruct missing attributes, relate states or execute explicitly constructed relations.

School 04 is the operational edition of the School distribution. It contains the audited CoreISA 0.1 arithmetic kernel, the original bipolar OS, the Syn²Pre dyad, the original research educations and benchmarks, and a new uniform observation interface. The standard console is deliberately small. The advanced laboratory and older application-specific commands remain available, but are not prerequisites for ordinary ML work.

## Installation and first contact

On Ubuntu, extract the archive and run from a Linux terminal:

```sh
unzip Syn2Pre_School_04.zip
cd Syn2Pre_School_04
bash launch.sh
```

Open `http://127.0.0.1:8782` in a browser. The browser page shows a transcript, an input editor and a compact machine summary. A first launch creates `.venv` and installs NumPy and Pillow if needed; Python 3 (3.10 or later), its `venv` module and an internet connection for dependency installation may be required. On Ubuntu, if needed, run `sudo apt install python3-venv`. FFmpeg is optional for advanced audio streams. The server listens on localhost only. A second launcher must use a different port and checkpoint path, for example `bash launch.sh --port 8783 --state other.json`.

For exactly the same Human Control without a browser:

```sh
bash launch.sh --terminal --state my_machine.json
```

The initial checkpoint is empty if the selected state file does not exist. If it already exists, the machine resumes that memory. Use `:new` to explicitly create a newborn. `:quit` exits the terminal; Ctrl+C in the server terminal stops the local service. A browser tab closing does not stop the server. Save work with `:save my_experiment.json` before creating a newborn. Browser and terminal default checkpoints are distinct (`syn2pre_state.json` and `syn2pre_terminal.json`).

## Educate a classifier: a complete session

Enter the following lines one at a time, or paste them into Human Control and execute together. Commands begin with `:`. The other lines are observations, not programming statements.

```text
:new
:educate classifier
5.1 3.5 1.4 0.2 setosa
4.9 3.0 1.4 0.2 setosa
7.0 3.2 4.7 1.4 versicolor
6.3 3.3 6.0 2.5 virginica
5.0 3.4 1.5 0.2 ?
```

The last line returns `setosa`, with a graded energy and symbolic weights. The first labelled row established the dimension of the real input (four here). Each subsequent complete row acquired a native witness; no external classifier was fitted. The last line has an unknown output and requests completion. Once a dimension is established, `5.0 3.4 1.5 0.2` is equivalent to the line ending with `?`.

Try a missing feature as well:

```text
5.0 NaN 1.5 0.2 ?
```

For these four teaching rows the response is approximately `3.25  setosa`: the second attribute and the class. `?` and `NaN` both denote absence of evidence. A missing input contributes no residual energy. The observation itself is preserved. No imputed value is stored.

Now reverse the direction. To condition exactly on a known class, use a hard clamp:

```text
:inference hard=true
? ? ? ? setosa
```

The missing input coordinates are approximately `5  3.25  1.4  0.2`, the mean of the two supported setosa witnesses. To retrieve an actual selected witness rather than the mean, use `:inference readout=map`. To return to approximate classification, use `:inference hard=false readout=mean`. One native object serves all these queries.

To stop acquisition while retaining the memory:

```text
:freeze
5.0 3.4 1.5 0.2 setosa
```

A fully observed row in frozen mode is examined by hiding its right boundary, then reporting the prediction and reference target. `:learn` resumes acquisition. At any moment `:observation` reports the active schema, dictionary, policy and current context; `:objects` lists acquired instructions; `:inspect classifier` exposes its native rows. The commands in this session are all implemented. The exact numerical values shown are examples from the bundled small script.

## Educate a sequence predictor

```text
:new
:educate sequence
1 2 3 1 2 3 1 2 3
:context
1 2 ?
```

The final line returns `3`. The standard education declares a second-order symbolic relation: two successive observed tokens on the left, the following token on the right. Every complete temporal window supplied by the stream is one experience. Repeated windows increase witness mass. The teacher may select another order, for example `:sequence text 5 s`, or a numerical stream with `:sequence signal 4 r hard=false`. The teacher supplies the order; the machine does not yet discover it autonomously.

You can ask for completion at any time:

```text
:context
1 2
?
3
?
? 2 3
```

`?` uses the last two observed tokens. The prediction is not automatically inserted into the stream: the next complete observed token `3` is what advances the context. A full window with a missing interior coordinate, here `? 2 3`, is a read-only bilateral query. A long line ending in `?` is also a query, using its last two observed tokens as context; it does not teach the preceding tokens. Present training tokens on a separate line first. `:context` clears the rolling context between independent episodes without deleting the acquired relation.

## Same mechanism, other applications

A regressor has a real right boundary. For example:

```text
:new
:educate regression
0 0
1 2
2 4
1.1 ?
```

A Boolean relation has symbolic boundaries, for example:

```text
:new
:educate xor
0 0 0
0 1 1
1 0 1
1 1 0
1 0 ?
? 1 1
```

The outputs are respectively `1` and `0`. A directed transition relation can learn `start A`, `A B`, `B goal` under `:educate transition`. A query `start ?` asks which state is compatible with `start`; `? goal` asks for predecessors. Multi-step paths can be constructed with native `:compose` for aligned numeric representations, or examined with the original dyadic graph-search scheduler in the advanced laboratory.

These are examples of one protocol, not separate trained Python models. The familiar application names are small text education files, which declare the shape and policy of experience. For custom data, create your own relation schema rather than modifying the console.

# What the machine is

## Architectural levels

The release has four separable levels. The **CoreISA** is an arithmetic semantic model. The **OS** names and stores native instruction-relations and schedules their construction, execution and regulation. A **sensory or observation adapter** translates a human or external stream into real boundary coordinates and symbolic witness addresses. The **education** specifies examples and compositions or a bounded search procedure. The first two levels are unchanged from the audited CoreISA School 03. The new interface belongs to the third level. This distinction matters scientifically: a teacher-supplied feature encoding, context window, host scheduler, explicit algorithm or label decoder is not an acquired primitive of the core.

```
     observation / partial observation
                   |
        encoding and clamping (host)
                   |
         R−  <---- B ---->  R+
              reflect / realize
                   |
       completion / support / residual
                   |
           external human readout
```

A single native relation connects two boundary spaces through a symbolic field. In the present implementation, the symbolic field is a finite collection of witnesses. It can be observed through the compatibility of their endpoints and realized through weighted or selected endpoints. The physical distributed circuit is a separate research prototype; this release uses explicit NumPy arrays. There is no claim of constant-cost exhaustive search, general autonomous algorithm discovery, or full first-order logic completeness.

## Native instruction-relation: mathematical object

Let $R^- = \mathbb{R}^{d_-}$ and $R^+ = \mathbb{R}^{d_+}$ be the real boundary realization spaces. Let $B=\{b_1,\ldots,b_N\}$ be the finite set of witness addresses. A native instruction $I$ consists of

\[
I=(\phi^-,\phi^+,m,c),\qquad
\phi^-:B\rightarrow R^-,\quad \phi^+:B\rightarrow R^+,
\]

where $m_i>0$ is witness mass and $c_i\geq 0$ is intrinsic cost. Its extensional relation is the set (or weighted multiset) of endpoint pairs $\{(\phi^-(b_i),\phi^+(b_i)):b_i\in B\}$. One may regard the instruction as a finite relation on $R^-\times B\times R^+$. Equal endpoint pairs may have distinct witnesses and masses; equality of endpoint realizations does not by itself identify two witness addresses. Symbolic objects are addresses or structured labels, not necessarily bit-vectors. The binary-grid education is the special case in which witnesses enumerate $\{-1,1\}^q$.

The two maps correspond to realization. Reflection maps a partial boundary observation back to supported or weighted witnesses. Both endpoints take part in the same energy; neither is intrinsically an input or a target. A classifier is a relation whose chosen query direction usually observes the left endpoint and completes the right. The reverse query is equally legitimate.

## Exact software representation

`Instruction` in `synpre/core.py` is a Python dataclass. Its serialized dictionary contains precisely the following fields:

| Field | Type and shape | Meaning |
|---|---|---|
| `name` | String | OS object name; installed names may not start with `@`. |
| `minus` | finite float64 matrix, $N\times d_-$ | Row $i$ realizes the left boundary of witness $i$. |
| `plus` | finite float64 matrix, $N\times d_+$ | Row $i$ realizes the right boundary of the same witness. |
| `symbols` | list of length $N$ | Witness addresses/labels, JSON-serializable for checkpoints. |
| `mass` | float vector $N$, strictly positive | Relative multiplicity/prior weight; default ones. |
| `cost` | float vector $N$, nonnegative | Intrinsic energy penalty; default zeros. |
| `provenance` | dictionary | Construction and adapter metadata; default empty. |

`minus` and `plus` must be 2-dimensional with the same nonzero row count. The constructor verifies lengths and finite values. `I.Y` concatenates the two matrices columnwise; it is computed from them, not separately stored. The OS is a dictionary `instructions[name] = Instruction`. Native `install` replaces an existing name; some adapters add collision checks. Name an output of a composition differently if the old object must remain available.

For example, after `:educate identity 0->0 1->1`, `:inspect identity` returns the fields corresponding to this JSON checkpoint representation (the Human Control display itself is plain text):

```json
{
  "name": "identity",
  "minus": [[0.0], [1.0]],
  "plus": [[0.0], [1.0]],
  "symbols": ["w0", "w1"],
  "mass": [1.0, 1.0],
  "cost": [0.0, 0.0],
  "provenance": {"education": "paired examples"}
}
```

The direct native console works on numeric boundary coordinates. The typed observation adapter can present an opaque string class or a symbolic input. For every coordinate of type `s`, it maintains a separate vocabulary in insertion order, and realizes a symbol as a one-hot vector. For example, teaching `1 2 A`, `3 4 B` to `:relation demo r,r s` creates matrices `minus = [[1,2],[3,4]]`, `plus = [[1,0],[0,1]]`, symbols `w0,w1` and vocabulary `[[],[],["A","B"]]`. Adding `C` expands the corresponding encoded column block of previous rows with zeros. An unknown symbolic coordinate masks the entire block. A known symbol never becomes an arbitrary ordinal distance. All encoded values still reach the same native numeric instruction.

The native object stores the typed adapter identifier, schema and vocabulary in `provenance`; the active observation settings and policy are in the lab checkpoint. Numeric coordinates are represented as supplied, without automatic normalization. Scale features explicitly, using only training data if doing scientific evaluation. An `s` coordinate containing digits is a symbol: `"1"` is not the real value 1 for the typed console. A symbolic value that was never acquired in that coordinate returns `unseen_symbol` during a query. It does not get silently converted to a missing value or added to the dictionary.

## Observation and reflection

Write the concatenated realization of witness $i$ as $y_i=[\phi^-(b_i),\phi^+(b_i)]$. Let $v$ be the concatenated observed values and $M$ the set of observed encoded coordinates. For missing values the host supplies `None`; `boundary` constructs a numeric zero placeholder and a Boolean mask. The placeholder is excluded by the mask.

CoreISA `reflect` computes

\[
E_i=\sum_{j\in M}(y_{ij}-v_j)^2+c_i.
\]

In hard mode it also computes compatibility $|y_{ij}-v_j|\leq \epsilon$ on every observed coordinate. The candidate support is the set of all compatible witnesses; in graded mode every witness in the exhaustive scan is eligible. `:complete` defaults to hard mode and tolerance $10^{-8}$; the typed adapter defaults to hard for all-symbolic record schemas and temporal windows, graded for record schemas containing real coordinates. For the typed console hard mode has the native default tolerance. Missing coordinates never contribute to energy. All coordinates, including known categorical blocks, are soft evidence in graded mode; use hard mode when exact class-conditioning is required.

If no compatible witness exists in hard mode, execution returns `contradiction`, an empty support and no endpoint estimate. An empty mask leaves every witness eligible. An uneducated typed relation returns `uneducated` until at least one complete example has been acquired.

## Realization and readout

For the support $S$ and temperature $T>0$, CoreISA `realize` computes a stable normalized contraction:

\[
E_* = \min_{i\in S} E_i,\qquad
w_i=\frac{m_i\exp[-(E_i-E_*)/(2T)]}{\sum_{k\in S}m_k\exp[-(E_k-E_*)/(2T)]},\qquad
\hat y=\sum_{i\in S}w_i y_i .
\]

The selected witness is the first minimum-energy row (not necessarily the highest posterior mass). `map_minus` and `map_plus` are its endpoint realizations. `minus` and `plus` in the native execution result are weighted means. They are estimates, not automatically clamped versions of the observations. The typed console copies known values unchanged into the completed record and supplies only the missing coordinates from the chosen readout. `readout=mean` uses weighted numeric means and the maximum one-hot marginal for each missing symbolic coordinate. `readout=map` uses the selected witness coordinates instead. Marginal modes may not be jointly realized by one witness; a numeric mean may not be an actual data row. When several symbolic marginal weights tie (within $10^{-12}$), the display identifies the tied maxima; its deterministic top-one convention is the first vocabulary entry. This is not a calibrated probability of truth.

Native `execute` returns `status`, `support`, `weights`, `selected`, `index`, `minus`, `plus`, `map_minus`, `map_plus`, `energy`, `work`, `trace`, `exhaustive` on success. On contradiction, endpoint estimates are `None`, support/weights empty, energy `None`. Work counts witness evaluations in the selected execution path, not physical hardware latency. The exhaustive implementation scans the table; for binary-grid instructions, direct or local execution first predicts a binary address from the decoder and then optionally tests single-bit flips for a chosen number of sweeps. Hard mode always performs an exhaustive compatibility scan, regardless of `mode`. Non-grid instructions do not support direct/local graded execution.

Typed query results contain `relation`, `completed`, zero-based `missing_indices`, `missing_values`, `symbol_weights` for missing symbolic coordinates, `marginal_ties`, selected address, energy, support count and work. A frozen full record also returns the reference right-side `target`. The compact console prints the missing values first, then diagnostics. Batch JSON retains full structured results. `:inspect` always exposes the actual stored rows.

## The four CoreISA arithmetic families

The implementation is in `synpre/primitives.py`; the audited native methods in `synpre/core.py` call them. There are five functions in four conceptual families:

| Family | Actual primitives | Meaning |
|---|---|---|
| Reflection | `reflect(Y,v,mask,cost,tolerance)` | Compute residual energy and compatibility of witness realizations. |
| Realization | `realize(Y,E,mass,temperature)` | Select minimum energy and contract weighted realizations. |
| Coupling | `bind(left,right,tolerance)`, `consolidate(Y,cost,mass)` | Join aligned endpoint realizations; collapse equivalent rows. |
| Adaptation | `adapt(C,residual,f,eta)` | Residual-driven additive update, with optional feature vector. |

Composition of $A$ and $B$ identifies all pairs of witnesses satisfying $\phi_A^+(a)=\phi_B^-(b)$ (exact by default). It constructs rows with endpoints $\phi_A^-(a)$ and $\phi_B^+(b)$, witness labels `[a,b]`, mass $m_a m_b$, and cost $c_a+c_b$. Native `compose` limits the Cartesian pair budget to one million; an empty join is an error. When using typed symbolic objects, align the actual encoded interfaces first: the native join does not infer a shared vocabulary from column names or labels. `:reverse` exchanges boundary matrices. `:quotient` groups identical concatenated endpoints *and costs* and adds masses, preserving the weighted extensional behavior. Reified witnesses may be structured labels of component witnesses. `:assimilate` creates a student relation whose endpoints start at zero and move toward explicitly aligned teacher endpoints by residual updates. `:grid` learns real realizations over an enumerated binary witness space. `:study` performs bounded candidate construction, quotienting and selection using training and validation examples; it is not unrestricted automatic program synthesis.

Education by the typed adapter is an explicit witness acquisition protocol, not decoder training. Each new complete encoded row creates a witness; an identical complete row increments its mass. The adapter does not invent hidden examples, solve classification externally, fit a regression curve, or add target information at query time. Partial records are queries, not teacher rows. The default witness limit is 10,000 per named empirical relation; an acquisition exceeding capacity raises an error. A schema allows 1–512 coordinates per boundary, 512 symbols per categorical coordinate, and at most 4096 encoded coordinates total. Real inputs must be finite with magnitude at most $10^{12}$. Scaling and floating point numerical precision matter. Exact witness tables have memory/work costs that grow with examples and dimensions.

## From SynPre to Syn²Pre: coupled fields

The `syn2pre` architecture in the advanced laboratory additionally has two native instructions for a named dyad: `dyad.NAME.B1` and `dyad.NAME.B2`. B1 maps observed boundary pairs to stable integer witness addresses. B2 maps a B1 address to another B1 address if their adjacency was observed within a single temporal or paired episode. Repeated observations reinforce masses. Across episodes no artificial B2 adjacency is added. In the present Boolean dyad, B2 addresses are opaque integers used only with exact equality; the real numeric value of an address is meaningless.

For a chain of clamps, the host obtains exact B1 support sets $D_i$ from native reflection. B2 supports $Z_i$ are initialized to all acquired adjacency witnesses. During a cycle, an edge in $Z_i$ is retained only if both endpoint addresses are active in $D_i,D_{i+1}$. The incident projections are intersected back into the neighboring B1 supports. The sets shrink monotonically; a fixed point is reached when neither field changes. An empty B1 set is a contradiction. This is finite constraint propagation over a chain, implemented by the external `dyad.Probe` set scheduler. It is not continuous analog relaxation, and it does not prove that the fields autonomously generate an algorithm. Unique target values can be read out; ambiguous alternatives are kept. `:dyad-query` opens a probe, `:cycle` advances it, `:converge` runs to the scheduler's convergence bound, and `:dyad-last` inspects it. There are at most 63 successive boundary pairs in a manual probe.

The new ordinary observation interface uses a single typed native instruction-relation for a classification/regression record or a fixed-order window. It does not pretend that its order-two predictor discovered a dyad or a hierarchy. Use the advanced dyadic sensory commands when investigating the coupled-field architecture itself. Both use the same persistent OS and unchanged CoreISA, so they can coexist in one machine under different names.

# Human Control language

## Syntax and execution model

Human Control is line-oriented. Leading and trailing whitespace is ignored. Blank lines and lines whose first non-whitespace character is `#` are ignored. Inline comments are not stripped from data or commands. A first token starting with `:` selects a command; every other nonempty line goes to the active observation protocol. Instructions and observations can be mixed in one submitted block or a `.syn` script. Commands use shell-like quoting (Python `shlex`); quote a path or a text argument containing spaces. There is no shell execution, Python evaluation, or arbitrary arithmetic expression in Human Control. A script is trusted local input, however: commands can read or write local files with the privileges of the launching user. Never run an unknown script or checkpoint.

For ordinary data use whitespace-separated tokens (quote a symbol with spaces) or one comma-separated CSV record per line (double-quote CSV fields). There is no CSV multiline quoted-field support. Empty CSV fields are invalid: write `?` or `NaN` explicitly. `?` and case-insensitive `NaN` are reserved missing values even in a symbolic coordinate. A record is the left coordinates followed by right coordinates; no header is used interactively. The first complete record under an automatically sized schema must contain the sample **and** all output coordinates. To avoid ambiguous dimension inference, never submit an unlabeled first row without a `?`; alternatively declare an explicit input width.

There are two distinct observation layouts:

**Record:** `:relation NAME LEFT RIGHT [options]` declares types using `r` for real or `s` for symbolic. A list like `r,r,s` specifies a mixed boundary; `r*64` repeats a type. Left `r*` or `s*` defers its length to the first complete teacher row; the right type list is always fixed. If a record contains exactly the established left dimension, its entire right boundary is treated as unknown. A full record in learn mode supplies an example. A full record in freeze mode examines the right boundary; a partial record always queries its missing coordinates in either mode. A partial teacher row with known class and unknown features is thus a reconstruction query, not an incomplete training example. The current kernel only stores finite complete realizations.

**Sequence:** `:sequence NAME ORDER [r|s] [options]` declares a rolling left window and one-token right side. Default token type `s`; order 1–63. Complete data tokens advance context. In learn mode each new token after a full context teaches the window; in freeze mode the context advances without acquiring. A line with missing values is a query only. For an interior mask supply exactly `ORDER+1` tokens. A trailing `?` may also use saved context and an explicit prefix, taking the last `ORDER` known tokens; it returns `need_context` if insufficient. A query never changes the context or adds a witness. Use `:context` between independent streams. `:read ... episodes=true` resets context before each nonempty data line. `:test` maintains its own context and never changes the interactive context.

The active relation is selected by declaration or `:use`. Each name has a typed schema and per-schema inference settings; learn/freeze policy is shared by the active observation session. Declaring a previously used name with a conflicting shape is rejected. Redeclaration of a compatible schema resets context and sets the specified/default inference parameters, retaining witnesses; the named education convenience files also issue `:learn`. `:use` retains locally declared settings; a typed native object imported by `:merge` without session settings gets defaults when activated. Native commands may construct or replace objects independently of this adapter. `:freeze` is not a system-wide write lock: it governs only ordinary observations. Do not execute legacy teaching or structural commands during a frozen assessment.

Native numeric commands use the original vector grammar `V`: comma-separated finite numbers, optional square brackets, `?` for an unknown coordinate, `*` for an entirely absent boundary. `X->Y` is a pair of full numeric vectors with no spaces around the arrow unless quoted as one argument. Options are `key=value`; booleans are `true` or `false`. Native vectors do not accept string class labels or `NaN`; those belong to the typed observation grammar. A complete native `:educate NAME X->Y ...` replaces NAME with the given set of witnesses. A single-argument `:educate FILE` instead runs a text education script. The dispatch is based on argument count, so the two forms remain distinct.

In the browser, Enter executes a single line, Shift+Enter inserts a newline, Ctrl+Enter executes a block; the Execute button works for either. Select an experiment to load its source into the editor; this does not execute it. The basic page is `/`, and the advanced sensory laboratory is `/advanced` (the older full lab is `/lab`). The advanced sensory text panel treats its characters literally; `:` and `?` are data there. The Human Control panel is the only browser input interpreting commands. Terminal `input()` executes one line at a time; pass `--script` for a file or pipe lines from a file if needed. Use a single `:script PATH` submission to run a trusted file with mixed lines.

## Persistence and execution boundaries

The native checkpoint JSON contains `version`, `instructions`, `history`, `stats`, `pending`, `ticks`, `audit`. The live lab adds `lab.trace`, `lab.activity`, `lab.serial`, and under `lab.syn2pre` the selected architecture, dyad settings and typed `observation` session (schemas, active name, policy, context). A resumable background presentation can add `unified_stream` with its input identities and progress. Checkpoint writes use a temporary file followed by atomic replacement. Ordinary changes are automatically checkpointed on the live state path. Frozen queries can increment computational audit counters; the acquired witness tables remain unchanged. `:test` leaves the live context and acquisition policy unchanged. `:save PATH` creates a named snapshot. `:restore PATH` replaces the live state and restores saved background information without automatically running it. `:merge PATH` imports only native instruction objects (including their provenance), rejecting unequal name collisions; it does not merge global history, stats or typed session settings. Use `:use NAME` to activate a merged typed object.

A submitted block or `.syn` script has at most 2,000 executable lines and a 200,000 character input limit; a script file has at most 200,000 bytes. `:script PATH` must be submitted alone, and nested `:script` or nested file educations are rejected. `:educate FILE` may appear as a line in an outer experiment script; it runs its own educational script and stops the outer experiment if it fails. `:start` must be separate, not a script line. The runner reports the completed lines and the exact stopping line on an exception; earlier lines remain effective. There is no general transaction rollback. Large datasets use `:read`, which streams UTF-8 data records from a file rather than putting every record in a script. File errors include the line number and leave preceding acquisitions effective. An error partway through a sequence line may leave preceding tokens effective. Some legacy extensions have their own bounded transaction behavior, detailed in their source modules.

# Practical experiments and batch execution

## Classification and regression with ordinary data files

The built-in classifier education is only two operative lines in `education/observation/classifier.syn`:

```text
:relation classifier r* s
:learn
```

The built-in regression education substitutes `r` for the right-side `s`. The built-in sequence education is `:sequence sequence 2 s` followed by `:learn`. Open any `.syn` file in a text editor. These files are ordinary Human Control scripts, not callbacks or hidden task code. To create a 3-real-input, two-real-output regressor with a custom name, write an education file containing `:relation sensor r*3 r,r` and `:learn`; invoke `:educate my_sensor.syn` or use the commands directly. For mixed categorical/real attributes use a schema like `:relation flower r,r,s s`.

A training file may be as simple as:

```text
5.1,3.5,1.4,0.2,setosa
4.9,3.0,1.4,0.2,setosa
7.0,3.2,4.7,1.4,versicolor
```

If the first line contains column names, add `header=true`. Header names are skipped, not interpreted as schema; column order must match the education. A record with a missing value is a query and is excluded from acquisition; `:read` reports its status and result. If your data have missing training features, explicitly choose a complete-case education or supply a separately justified preprocessor; do not silently learn from the machine's own imputed values. A file containing command lines is a script and must be run with `:script`, never `:read`.

Reproduce the included fixed Iris split:

```text
:new
:educate classifier
:read school/experiments/data/iris_train.csv header=true
:freeze
:test school/experiments/data/iris_validation.csv header=true
:test school/experiments/data/iris_test.csv header=true
5.1 NaN 1.4 0.2 ?
:save iris_educated.json
```

`:test` hides the right boundary by default, obtains the completion without updating witnesses, compares to the supplied reference, and reports total cases, unresolved cases, categorical coverage/correctness/accuracy and numeric coverage/RMSE on covered targets. For reverse assessment use `mask=minus`. The evaluated targets must be fully observed; *other* evidence coordinates may be `?` or `NaN`. For a discrete target the reported accuracy counts unresolved cases as incorrect. Top-one uses the deterministic readout including ties; inspect weights when interpreting ambiguity. Numeric RMSE is on covered targets only, so report coverage with it. For temporal data each target is hidden before the next observed token is incorporated in the examination's private context; all sequence reference tokens must be known. Empty or too-short examinations may have no scored cases; check the denominator.

Select temperature on validation, then keep it fixed for the final test. For a numerical input set, the core uses raw squared distances and a fixed default $T=0.1$ unless changed. If you rescale or standardize, fit the transformation only on training data and use the identical transformation for validation/test/interactive queries. The new uniform example scripts use the raw supplied values (digits are normalized to [0,1] in the prepared file). The original School benchmarks retain their separately documented train-only scaling, binning, validation selection and comparisons. Do not confuse their results with the new uniform-interface experiments.

## Image classification and missing observations

The very same classifier accepts 64 measurements. The first full image record establishes the width automatically. The shipped digit CSV files encode 8×8 grayscale images in row-major order with values divided by 16, followed by a symbolic digit label. In the masked test file, 32 alternating pixels per image are replaced by `NaN`. Nothing in the console recognizes an image or a digit specially.

```text
:new
:educate classifier
:read school/experiments/data/digits_train.csv header=true
:freeze
:test school/experiments/data/digits_test.csv header=true
:test school/experiments/data/digits_test_masked.csv header=true
```

For vision or audio as genuine sensory streams rather than independent record samples, select the advanced laboratory (`/advanced`) and the appropriate transducer. Record features are teacher-supplied real coordinates; semantic image perception is not inferred by this simple front end.

## Sequential data and episodes

Training and exam streams are UTF-8, one or more whitespace- or comma-separated tokens per line. A file can contain independent sequences as separate lines; `episodes=true` prevents acquisition and scoring across line boundaries. Without that option, a file is one continuous stream. For example:

```text
1 2 3 0 3 3 1 4
0 1 1 2 3 0 3 3
```

```text
:new
:educate sequence
:read school/experiments/data/recurrence_train.txt episodes=true
:freeze
:test school/experiments/data/recurrence_test.txt episodes=true
1 2 ?
```

The shipped modular recurrence has $x_{t+2}=(x_t+x_{t+1})\bmod 5$. The order-two education receives all 25 possible initial contexts, so perfect held-out local continuation is expected; it does not establish discovery of the recurrence law or generalization to a new alphabet. For a different context, use `:sequence NAME ORDER s` instead of `:educate sequence`. A real-valued temporal series uses type `r`; approximate prediction requires `hard=false`. Plain words can be symbolic tokens, but there is no automatic tokenizer or language model in this protocol. The advanced raw-text and dyad streams treat each Unicode character literally.

## Build another experiment

The browser tree is an index of files, not a second language. Add a UTF-8 `.syn` script under `school/experiments/records/` or another subdirectory of `school/experiments/`. A useful experiment contains a deliberate newborn or state restoration, education, training data, frozen examination and an explicit save if desired. Put data in `school/experiments/data/` or use another trusted path. Paths in commands are relative to the release root (the launch script changes into it), not relative to the script's directory.

Example `school/experiments/records/my_problem.syn`:

```text
:new
:relation my_problem r,r s
:learn
:read school/experiments/data/my_train.csv header=true
:freeze
:test school/experiments/data/my_test.csv header=true
```

Create the referenced train/test files before executing this example. Add a record to the array in `school/experiments/tree.json`:

```json
{
  "id": "my_problem",
  "title": "My two-feature classification experiment",
  "description": "Independent training and frozen assessment",
  "script": "records/my_problem.syn"
}
```

IDs must be unique strings with letters, digits, underscore or hyphen. The registry permits at most 100 entries; the script must reside under `school/experiments`, end in `.syn`, and be no larger than 200 KB. Reload the browser. The new button inserts the script into Human Control; it does not execute until you choose Execute. Review `:new` and `:restore` carefully. You may instead open any local `.syn` text file with the file chooser, paste its contents, or type `:script school/experiments/records/my_problem.syn`.

## Batch execution is ordinary scripts on independent machines

For a single experiment from the shell:

```sh
bash launch.sh --terminal --state my_iris.json \
  --script school/experiments/records/iris.syn
```

For many independent experiments create an array of `{id, script}` records. The supplied `school/experiments/script_batch.json` is a complete example:

```json
[
  {"id":"iris", "script":"school/experiments/records/iris.syn"},
  {"id":"sequence", "script":"school/experiments/records/recurrence.syn"}
]
```

Run the batch from a Linux terminal, not Human Control:

```sh
bash launch.sh --script-batch school/experiments/script_batch.json \
  --output-dir school/results/run01
```

Each job starts a separate newborn with its own checkpoint `run01/JOB/state.json`. It executes exactly the same script dispatcher as the interactive console. Results, including per-line structured outputs and per-case examination, are in `JOB/result.json`; `summary.json` records statuses, runtime, native/adapter source hashes and declared input hashes. `manifest.json` preserves the job specification. Existing output directories are rejected; choose a fresh name. The jobs run serially and continue after an individual failure; the exit code is nonzero if any job fails. IDs are unique, safe file-name strings; `summary` and `manifest` are reserved. The dependency recorder hashes the script and directly named `:read`, `:test`, `:load`, `:restore`, `:merge`, and file-education dependencies. It cannot infer all files used indirectly by legacy code. Trusted scripts can explicitly save or restore shared paths; avoid doing so if you need isolation. There is no shell execution from the manifest.

For legacy standardized benchmarks with original controls, use `--benchmark`, `--clique-benchmark`, or the older task-specific `--batch` manifest. These are retained reference experiments, not required for using the machine as an ordinary classifier or predictor. `school/README.md` and the archived School 03 manual describe their experimental protocols and specialized manifest. The shell reference below lists the launch flags precisely.

## Measured examples in this release

The following results are from the ordinary scripts in `school/experiments/records`, executed together by `--script-batch` on the integrated CoreISA. They are not the older three-seed results and should not be substituted for an independent benchmark comparison.

| Examination | Cases | Measured result |
|---|---:|---:|
| Iris validation (fixed seed 42 split) | 30 | 29 correct (96.7%) |
| Iris held-out test | 30 | 29 correct (96.7%) |
| Digits validation (fixed seed 42) | 200 | 197 correct (98.5%) |
| Digits held-out test | 300 | 292 correct (97.3%) |
| Digits, 32/64 observed pixels | 300 | 283 correct (94.3%) |
| Modular recurrence, next token | 250 | 250 correct (100%) |
| Scalar sine regression | 22 | RMSE 0.235716 |

All these examinations had full target coverage. The Iris split is 90/30/30, digits 600/200/300; feature scaling and temperature have not been retuned for these new scripts. The regression test includes extrapolation at $x=\pm3$, outside the training grid. The fixed-order sequence test reuses known contexts. See `evidence/school04/` for the actual structured results and verification logs. The original School comparisons against nearest-neighbor, flat Markov predictors, BFS, and certificate-verified optimization remain in `school/results/`. No general advantage over those baselines is claimed by this interface redesign.

# Complete command reference

The following sections specify every command accepted by the current default `Controller`/`Syn2Lab` dispatch, including inherited research extensions. Aliases share entries. `:quit` is the terminal-only command. Square brackets around an argument in the syntax denote an optional argument (do not type the brackets); `V` and `X->Y` use the native numeric vector grammar described above. A name refers to an OS object unless the description says it is a dyad or education name. Paths are local paths. Every command uses the same dispatcher in the browser, terminal and trusted scripts unless stated otherwise. The native and observation sections are sufficient for normal ML work. Research-specific command families are included for completeness and should be treated as experimental host/education protocols.

## Lifecycle, inspection and execution

These commands manage the machine or the local session. They do not depend on a particular competence.


**:new**

```text
:new
```

Replace the live native OS with an empty one, clear observation schemas/context, trace, episode and active probe. Architecture selection and dyad settings are retained. The live checkpoint is updated; separately saved files are untouched. Destructive to unsaved live memory. **Returns:** Newborn created.

Example: `:new`


**:status**

```text
:status
```

Inspect native OS objects, construction history, core ticks/audit, regulator state and background progress. No education. **Returns:** Structured machine summary.

Example: `:status`


**:objects**

```text
:objects
```

List names, witness counts, encoded endpoint dimensions and provenance. **Returns:** Object descriptions.

Example: `:objects`


**:inspect**

```text
:inspect NAME
```

Read the full native object NAME, including all witness endpoint arrays, masses, costs and provenance. No decoding of typed symbolic labels unless you use its vocabulary. **Returns:** Native Instruction dictionary as plain report.

Example: `:inspect classifier`


**:observation**

```text
:observation
```

Read active typed relation name, schema, policy, context, declared names and vocabulary. **Returns:** Full typed observation-session summary.

Example: `:observation`


**:save**

```text
:save PATH
```

Write an atomic named checkpoint, including current lab settings and resumable background state when present. Allowed during background execution. **Returns:** Saved PATH.

Example: `:save iris_educated.json`


**:restore**

```text
:restore PATH
```

Replace current machine from a trusted checkpoint. Restore its saved context and background configuration if present, with stopped or finished background phase; also checkpoint the live path. **Returns:** Restored PATH, or error.

Example: `:restore iris_educated.json`


**:merge**

```text
:merge PATH
```

Import native instruction objects from a trusted checkpoint without replacing unequal existing names. Equal collisions are retained; any unequal collision rejects the merge. Does not import session policy or global history. **Returns:** Imported and identical counts, names.

Example: `:merge education_library/educated_132.json`


**:help**

```text
:help
```

Show the complete live command-family syntax summaries. Does not change the machine. **Returns:** Plain-text help.

Example: `:help`


**:script**

```text
:script PATH
```

Read a trusted UTF-8 file (max 200,000 bytes), ignore blank/comment lines, execute up to 2,000 command or observation lines serially. Submit alone; nested scripts and background starts rejected. Earlier lines remain effective on failure. **Returns:** Completed/failed status, stopping line, per-line results.

Example: `:script school/experiments/records/classification.syn`


**:load**

```text
:load PATH
```

Run the original JSON curriculum format, dictionary with `lessons`; each lesson has `op` and arguments. Supported ops: educate, grid, study, compose, quotient, reverse, assimilate, execute. The OS may replace named objects. This is not a .syn script. **Returns:** List of lesson results.

Example: `:load curricula/fol/00_all.json`


**:start**

```text
:start
```

Start or resume a background stream already configured through the advanced dashboard; no arguments. Submit separately. If no configured stream, error. **Returns:** Background progress and phase.

Example: `:start`


**:stop**

```text
:stop
```

Stop a running background presentation at a sample boundary and checkpoint its resumable state. Does not delete learned memory. **Returns:** Background progress and phase.

Example: `:stop`


**:quit**

```text
:quit
```

Terminal only: leave the terminal loop; stop and checkpoint in cleanup. Not a browser/API command, not a script line. **Returns:** Process returns.

Example: `:quit`


## Uniform observation protocol

These are the only commands normally needed for student ML experiments. Every observation is encoded into a native Instruction; the implementation is `observations.py`.


**:educate**

```text
:educate FILE
```

One-argument form: run a trusted .syn educational script. A bare word resolves to `education/observation/WORD.syn`; bundled words are classifier, regression, sequence, xor, transition. A path with .syn is used directly. A file education may appear in an outer experiment script; recursive file education is rejected. No implicit newborn. **Returns:** Script status and line results; the education sets the competence/schema and can acquire examples.

Example: `:educate classifier`


**:relation**

```text
:relation NAME LEFT RIGHT [hard=true|false] [temperature=0.1] [readout=mean|map]
```

Declare and select a record relation. LEFT/RIGHT are comma-separated r/s types or r*N/s*N. LEFT alone can be r* or s* for dimension learned from first complete row. A compatible existing name retains witnesses; conflicting schema rejected. Clears context. Default hard=true iff all coordinates symbolic. T must be positive. **Returns:** Active schema and witness count. A declaration by itself has no stored witness table.

Example: `:relation myclassifier r*4 s`


**:sequence**

```text
:sequence NAME ORDER [r|s] [hard=true|false] [temperature=0.1] [readout=mean|map]
```

Declare and activate a rolling temporal relation of ORDER=1–63 tokens to one next token. Default type s and hard=true. A compatible name retains witnesses; resets context. The user supplies the window order. **Returns:** Active schema and witness count.

Example: `:sequence text 3 s`


**:use**

```text
:use NAME
```

Select a declared typed relation or a native object with typed provenance. Clears temporal context. Locally stored inference settings retained; defaults for imported typed objects. Ordinary native objects without typed metadata are rejected. **Returns:** Active schema and policy.

Example: `:use classifier`


**:learn**

```text
:learn
```

Set observation policy to learn. Complete records/windows acquire or reinforce witnesses. Partial records still query; no automatic imputation learning. **Returns:** Observation status.

Example: `:learn`


**:freeze**

```text
:freeze
```

Set observation policy to freeze. Full record examines right boundary, complete temporal tokens update context only, partial inputs query. Does not prevent separate native teaching commands. **Returns:** Observation status.

Example: `:freeze`


**:context**

```text
:context
```

Clear the rolling temporal history. Does not remove any relation or alter learn/freeze policy. **Returns:** Observation status.

Example: `:context`


**:inference**

```text
:inference [hard=true|false] [temperature=T] [readout=mean|map]
```

Change the active schema’s completion parameters. Hard means exact compatible evidence (native tolerance); graded means residual weighting over all witnesses. T>0, map selects first minimum-energy row, mean uses numeric means and categorical marginal modes. No arguments reports current settings. **Returns:** Observation status.

Example: `:inference hard=false temperature=0.03 readout=mean`


**:read**

```text
:read PATH [header=true|false] [episodes=true|false]
```

Read UTF-8 text records exactly as interactive observations. Default header=false, episodes=false. Header skips first nonblank/noncomment line. For sequence only, episodes=true resets history before each data line. Stops at first error, earlier records remain. File may contain data only. **Returns:** Record/status counts, witness count and query results.

Example: `:read school/experiments/data/iris_train.csv header=true`


**:test**

```text
:test PATH [header=true|false] [episodes=true|false] [mask=plus|minus]
```

Independent frozen assessment. Default mask=plus and other options false. Masks all evaluated target coordinates; target values must be known, other evidence can be NaN. Sequence requires mask=plus, scores next tokens with a fresh private context. Never changes acquired tables, live context or policy. Increments execution audit. **Returns:** Cases, unresolved, categorical coverage/accuracy and numeric coverage/RMSE; per-case detail in structured output.

Example: `:test school/experiments/data/iris_test.csv header=true`


## Native construction, completion and regulation

These commands address the actual instruction-relations and operate on their numeric endpoint realizations. They are the original bipolar OS language. Explicit native composition requires matching encoded interfaces. Typed symbolic metadata is not inferred for a native composition, reverse or quotient.


**:educate**

```text
:educate NAME X->Y X->Y ...
```

Paired-example form (at least one full pair). Construct or replace NAME with one witness per example. All examples have equal left/right dimensions; X,Y are numeric vectors without masks. Unlike typed acquisition, duplicate native examples get separate witness rows initially. **Returns:** Native object summary.

Example: `:educate xor_native 0,0->0 0,1->1 1,0->1 1,1->0`


**:complete / :execute**

```text
:complete NAME [minus=V] [plus=V] [hard=true|false] [temperature=0.1] [mode=exact|local|direct] [sweeps=1] [tolerance=1e-8]
```

Reflect the supplied clamps into the existing relation, then realize weighted and selected endpoints. Omitted sides or * are fully free; ? masks a coordinate. Console default hard=true, exhaustive exact scan. Graded local/direct only for binary-grid instructions; sweeps>=0, temperature>0, tolerance>=0. Hard ignores local/direct. Alias `:execute` accepts the identical arguments. **Returns:** Native execution dictionary: compatibility, support/weights, weighted and selected endpoints, residual energy, work, trace; explicit contradiction.

Example: `:complete xor_native minus=1,0`


**:reverse**

```text
:reverse A NAME
```

Construct NAME from A by swapping left and right endpoint matrices; retain symbols, mass and cost. Native name replacement permitted. **Returns:** Object summary.

Example: `:reverse identity reverse_identity`


**:compose**

```text
:compose A B NAME
```

Construct NAME via exact matching of A.plus to B.minus, each row a pair of component witnesses. Mass multiplies and cost adds. Dimensions must align, Cartesian budget <=1,000,000, nonempty join. **Returns:** Object summary and composition provenance.

Example: `:compose edge edge path2`


**:quotient**

```text
:quotient A NAME
```

Group rows of A having identical left/right realizations and identical cost. Sum their masses, retain member witnesses in provenance, name the new quotient. **Returns:** Object summary and quotient metadata.

Example: `:quotient path2 qpath2`


**:assimilate**

```text
:assimilate A NAME [eta=0.2] [epochs=100]
```

Create a student relation aligned with A’s witnesses; start realizations at zero and adapt toward teacher endpoints for the given number of residual updates. Preserve masses/costs. This is explicitly aligned imitation, not unsupervised discovery. **Returns:** Object summary, including reconstruction error in provenance.

Example: `:assimilate identity student_identity eta=0.2 epochs=100`


**:grid**

```text
:grid NAME X->Y X->Y ... [bits=5] [pairs=false] [seed=0] [eta=0.05] [epochs=1]
```

Train a real decoder of an enumerated binary witness space. Bits 1–12; optional pairwise bit features; random seed initializes decoder, epochs/eta control hard-assignment residual updates. Full paired observations supplied; target not separately fed to inference. **Returns:** Native binary-grid object, learned linear and decoder coefficients in provenance.

Example: `:grid square 0->0 1->1 2->4 bits=4 epochs=20`


**:study**

```text
:study NAME primitives=A,B train=X->Y;X->Y validation=X->Y;X->Y [depth=4] [budget=512] [patience=2] [penalty=0.00001]
```

Bounded breadth-first construction of programs by native composition of named primitives. Quotient extensional duplicates; nominate on training loss; retain on validation loss plus length penalty. Depth/budget/patience positive. No test access. **Returns:** Selected composed object, program, losses, examined count and stopping status.

Example: `:study learned primitives=identity train=0->0 validation=1->1 depth=2`


**:regulate**

```text
:regulate NAME [minus=V] [plus=V] [weight=0.05] [explore=true]
```

Execute a binary-grid relation through an adaptive effort policy that chooses direct, one-sweep, four-sweep or exact inference based on prior loss, cost and exploration bonus. Requires no outstanding pending episode. Leaves pending feedback. **Returns:** Chosen mode, completion and work/situation key.

Example: `:regulate square minus=2`


**:feedback**

```text
:feedback minus=V plus=V
```

Provide full true numeric endpoints for the pending regulation episode. Score mean squared error over the previously unknown coordinates; update the effort policy and clear pending. Both endpoints required; no unknown coordinates. **Returns:** Loss scalar.

Example: `:feedback minus=2 plus=4`


## Coupled-field and sensory controls

These are the original Syn²Pre Boolean dyad interface. The typed record interface is independent of the selected sensory architecture. To observe raw text or streams, use the advanced page; its raw sensory input is never parsed as Human Control.


**:machine**

```text
:machine [synpre|syn2pre]
```

No argument reports current sensory architecture; one argument selects architecture for future presentations, invalidates the probe/episode without deleting native instructions. Use synpre for legacy raw/serial curricula. **Returns:** Architecture, settings and acquired dyads.

Example: `:machine syn2pre`


**:dyad-settings**

```text
:dyad-settings [horizon=N] [rounds=N] [quantum=Q]
```

Configure future dyad presentations: horizon 1–63, rounds 0–256 (0 convergence bound), quantum 0–1e12 (0 exact, positive bins at multiples). Incompatible quantization/schema cannot extend existing memory. No args reports settings. **Returns:** Dyad status.

Example: `:dyad-settings horizon=8 rounds=0 quantum=0`


**:dyad-status**

```text
:dyad-status
```

List B1/B2 native memories, mode/schema/quantum, settings and active probe name. **Returns:** Dyad summary.

Example: `:dyad-status`


**:dyad-learn**

```text
:dyad-learn NAME "TEXT"
```

Teach an independent 2–4000-character Unicode episode under syn2pre sensory architecture. Code points are literal, including punctuation; append witnessed transitions and within-episode B2 adjacency. Existing name must have compatible schema. **Returns:** Dyad status and object sizes.

Example: `:dyad-learn letters "abcabcabc"`


**:dyad-query**

```text
:dyad-query NAME V V V ...
```

Open a temporal manual probe with at least two vector positions, each numeric V or * (all unknown); at most 63 boundary pairs. Adjacent positions form B1 clamps. Does not converge automatically. **Returns:** Initial B1/B2 support counts and target alternatives.

Example: `:dyad-query recurrence 49 50 *`


**:dyad-text**

```text
:dyad-text NAME "TEXT" MASK
```

Open a literal Unicode temporal probe. TEXT length fixes positions; MASK is comma-separated zero-based positions to unobserve, or - for none. Needs a Unicode dyad, not an arbitrary numeric object. **Returns:** Initial supports and Unicode target alternatives.

Example: `:dyad-text letters "ab." 2`


**:dyad-next**

```text
:dyad-next NAME "PAST"
```

Append an unknown next character to the literal Unicode prefix and run the manual probe to convergence. Does not acquire the inferred character. **Returns:** Converged support summary and Unicode target alternatives.

Example: `:dyad-next letters "ab"`


**:dyad-pair**

```text
:dyad-pair NAME V->V V->V ...
```

Open paired-mode probe, one clamp pair or more. V may contain ? or be *; each pair corresponds to a B1 position. Needs acquired paired-mode dyad. **Returns:** Initial support summary.

Example: `:dyad-pair xor 0,1->* 1,0->*`


**:dyad-cycle / :cycle, :step**

```text
:dyad-cycle [N]
```

Advance the existing manual probe N internal support-propagation cycles (default 1, range 1–256); stop early if converged. Aliases :cycle, :step. Does not change acquired relations. **Returns:** New supports, trace, convergence status.

Example: `:cycle 1`


**:dyad-converge / :converge**

```text
:dyad-converge
```

Run current manual probe to convergence bound (no arguments). Alias :converge. **Returns:** Support summary, convergence and alternatives.

Example: `:converge`


**:dyad-last**

```text
:dyad-last
```

Inspect current manual probe without advancing it. Error if no active probe. **Returns:** Last support summary.

Example: `:dyad-last`


## Original School application and benchmark extensions

The following commands remain fully available for reproducing historical comparisons or investigating particular schedulers. They are not required to educate an ordinary classifier, regressor or fixed-order predictor. Teacher preprocessing and host search schedules are explicit, not new native arithmetic primitives.


**:school-help**

```text
:school-help
```

Show School extension and custom-data command syntax. **Returns:** Plain-text help.

Example: `:school-help`


**:school-demo**

```text
:school-demo TASK
```

Install an inspectable live demonstration and open a probe for TASK in classifier, sequence, graph, planner, clique. Existing conflicting object names are rejected. Clique delegates to its demonstration. **Returns:** Object names, initial support/experiment summary.

Example: `:school-demo planner`


**:school-iris**

```text
:school-iris
```

Install the original fixed-seed-0 Iris graded and Boolean models: 90 training, 30 validation, 30 test. Training-only scaling/binning and validation temperature are host protocol. **Returns:** Objects and split/next-command information.

Example: `:school-iris`


**:school-classify**

```text
:school-classify V
```

Read the installed original Iris models with exactly four real measurements. Scales/bin-encodes and performs soft class readout and Boolean paired dyad probe. No unknowns in these four values. **Returns:** Soft posterior, class index, bins, dyad supports.

Example: `:school-classify 5.1,3.5,1.4,0.2`


**:school-digits**

```text
:school-digits
```

Install the original fixed-seed-0 digit witness classifier, 600/200/300 train/validation/test, validated temperatures for full/masked observations. **Returns:** Objects and next command.

Example: `:school-digits`


**:school-digit**

```text
:school-digit INDEX [full|checkerboard]
```

Classify a held-out index 0–299 in the original digit experiment; default full, or hide alternating pixels. **Returns:** Predicted class, reference label, class weights and 8x8 observed grid.

Example: `:school-digit 0 checkerboard`


**:school-episode**

```text
:school-episode NAME temporal V V ...
```

Teach an independent sequence of at least two and at most 1000 full numeric frames, consistent dimensions, exact quantum; do not connect across episode boundaries. **Returns:** B1/B2 witness counts.

Example: `:school-episode walk temporal 0 1 2 3`


**:school-episode**

```text
:school-episode NAME paired X->Y X->Y ...
```

Teach an independent paired episode of 2–1000 full numeric pairs; consistent left/right dimensions. Uses school-specific schema. **Returns:** B1/B2 witness counts.

Example: `:school-episode pairs paired 0,1->1 1,0->1`


**:school-bench**

```text
:school-bench TASK [SEEDS]
```

Run a separate benchmark of the chosen School task, no live witness acquisition. TASK classifier, sequence, graph, planner, clique; default one seed, 1–10 in console. **Returns:** Compact original benchmark metrics.

Example: `:school-bench classifier 3`


**:school-search**

```text
:school-search NAME START GOAL [MAX]
```

Use an educated exact temporal dyad with B2 adjacency to search increasing horizons. START full V; GOAL V may contain masks; matching state dimension. MAX default 12, 1–63. **Returns:** Compatible path or explicit no path within bound, work, cycles, horizon trace.

Example: `:school-search walk 0 3 6`


**:school-path**

```text
:school-path
```

Read a compatible path from the current temporal probe, typically after :converge. **Returns:** Path or none, work/cycles; action labels for school.planner.

Example: `:school-path`


**:school-clique**

```text
:school-clique GRAPH [ROUNDS]
```

Run the original bilateral MaxClique demonstration for bundled graph case: C5, multipartite, bipartite, ER24_0.3, ER24_0.7, ER50_0.5, ER80_0.5, planted8, historical150. Default 20 rounds, 1–100. Install graph-related memories. **Returns:** Regime bounds, candidates, local reconstruction and educated solver reference; long proofs may be truncated in report.

Example: `:school-clique C5 20`


**:school-clique-educate**

```text
:school-clique-educate [MODE]
```

Install the original cyclic search curriculum in native objects. MODE plain, greedy, color (default), multi. **Returns:** Object name and row count.

Example: `:school-clique-educate color`


**:school-clique-solve**

```text
:school-clique-solve GRAPH [MODE]
```

Execute previously installed cyclic search education on bundled graph; default color. Budget 1,200,000 scheduler steps. Independent certificate verifier checks result. **Returns:** Optimality or budget-limited feasibility, clique, counters and certificate status.

Example: `:school-clique-solve C5 color`


**:school-fit**

```text
:school-fit NAME TRAIN.csv VALID.csv
```

Original custom classifier adapter: train/validation CSV final header label; complete training features, fit scaling on training, choose temperature on validation. Installs a native object and metadata; conflicting names rejected. **Returns:** Object provenance, validation scores and scaling.

Example: `:school-fit iris_custom school/experiments/data/iris_train.csv school/experiments/data/iris_validation.csv`


**:school-predict**

```text
:school-predict NAME V
```

Read a :school-fit model with numeric comma-vector or *; ? masks individual coordinates. Uses its stored scale and temperature. **Returns:** Class and class weights, observed count, work.

Example: `:school-predict iris_custom 5.1,?,1.4,0.2`


**:school-fit-regression**

```text
:school-fit-regression NAME TRAIN.csv VALID.csv
```

Original scalar regression adapter: final CSV header target, fit scaling from training, choose temperature on validation. Install native object. **Returns:** Object/provenance and validation MSE.

Example: `:school-fit-regression sine_custom school/experiments/data/sine_train.csv school/experiments/data/sine_validation.csv`


**:school-regress**

```text
:school-regress NAME V
```

Read original :school-fit-regression object, applying stored scaling and numeric masks. **Returns:** Weighted real prediction, observed count and work.

Example: `:school-regress sine_custom 0.35`


**:school-fit-sequence**

```text
:school-fit-sequence NAME TRAIN.jsonl
```

Teach integer episodes, each JSON line an array of 3–1000 integers. Separate episodes, native B1/B2. **Returns:** Dyad counts.

Example: `:school-fit-sequence recurrence_custom school/experiments/data/recurrence_train.jsonl`


**:school-next**

```text
:school-next NAME A B
```

Original integer dyad predictor using the two supplied integer tokens; compare B1 and B2 supports. **Returns:** Next-token alternatives, weights/status/top-one for both fields.

Example: `:school-next recurrence_custom 1 2`


**:school-fit-graph**

```text
:school-fit-graph NAME EDGES.json
```

Teach an explicit state-transition graph and its legal adjacent walks from JSON. **Returns:** Dyad counts.

Example: `:school-fit-graph nav_custom school/experiments/data/graph_edges.json`


## Raw Unicode and serial legacy lessons

Select `:machine synpre` first for these legacy commands (help is accessible in either architecture). They teach exact native temporal windows through the original sensory adapter. The ordinary typed observation console has a separate token grammar.


**:raw-help**

```text
:raw-help
```

Read the raw-stream syntax summary. **Returns:** Help text.

Example: `:raw-help`


**:raw-learn**

```text
:raw-learn NAME WIDTH FILE
```

Learn raw UTF-8 characters with a uniform causal delay sensor; WIDTH 2–32, stream length WIDTH+2 to 4000 chars. Includes punctuation, spaces, newlines and literal question marks. **Returns:** Delay-width, counts and capacity misses.

Example: `:raw-learn grammar 4 raw_education/history.txt`


**:raw-check**

```text
:raw-check NAME FILE
```

Check all full native windows of a raw UTF-8 file against acquired exact support; length from encoded boundary width to 4000. **Returns:** Window coverage, unsupported examples and work.

Example: `:raw-check grammar raw_education/probe_good.txt`


**:raw-text**

```text
:raw-text NAME "TEXT"
```

Same check on explicit Unicode text argument. **Returns:** Window support counts.

Example: `:raw-text grammar "abacabad"`


**:raw-mask**

```text
:raw-mask NAME "TEXT" POSITIONS
```

Supply exactly the full native window width of characters. Mask comma-separated zero-based positions, or - for none. **Returns:** Supported alternative strings, weights, work and ambiguity.

Example: `:raw-mask grammar "abacabad" 2,3`


**:raw-next**

```text
:raw-next NAME "LEFT"
```

Supply exactly the left encoded window width of literal characters; complete the entirely free right boundary. **Returns:** Supported continuation alternatives and weights.

Example: `:raw-next grammar "abac"`


**:serial-help**

```text
:serial-help
```

Show original Lesson 1–2 serial stream commands. **Returns:** Help text.

Example: `:serial-help`


**:serial-learn**

```text
:serial-learn FILE
```

Teach raw 4–100000-character history to the original lesson.serial relation, retaining prior experience. In this interface literal ? is reserved as mask marker. **Returns:** Memory and witness counts.

Example: `:serial-learn education/history_A.txt`


**:serial-run**

```text
:serial-run CHARACTERS
```

Frozen serial alternating completion of an explicit string, max 10000 characters. **Returns:** Serial trace and responses.

Example: `:serial-run "0N01"`


**:serial-query**

```text
:serial-query MASK
```

Four chronological positions, ? unobserved, internally rearranged into past/future delay coordinates. **Returns:** Supported strings, multiplicity, determinate/ambiguous/unsupported status.

Example: `:serial-query "0N??"`


## Linguistic education

These inherited teacher-aligned protocols use native memories plus host tokenization, template extraction and dialogue logic. They are research examples, not unrestricted natural language ability. ACT is assert, ask_object, ask_subject, answer or ack; ? marks a queried role.


**:ling-help**

```text
:ling-help
```

Show linguistic command syntax. **Returns:** Help text.

Example: `:ling-help`


**:ling-status**

```text
:ling-status
```

Read acquired lexical/template/fact memory status. **Returns:** Counts and status.

Example: `:ling-status`


**:ling-load**

```text
:ling-load PATH
```

Load a trusted linguistic JSON lesson file, constructing examples and relations. **Returns:** Loaded count and status.

Example: `:ling-load curricula/ling/01_contact.json`


**:ling-ground**

```text
:ling-ground "UTTERANCE" ACT RELATION SUBJECT OBJECT
```

Teach an input utterance aligned by the teacher to a semantic frame; rebuild parse memory. **Returns:** Teaching result and template status.

Example: `:ling-ground "Ada knows Bob" assert knows ada bob`


**:ling-express**

```text
:ling-express "UTTERANCE" ACT RELATION SUBJECT OBJECT
```

Teach an output realization for a teacher-provided semantic frame. **Returns:** Teaching result.

Example: `:ling-express "Ada knows Bob" assert knows ada bob`


**:ling-correct**

```text
:ling-correct "UTTERANCE" ACT RELATION SUBJECT OBJECT
```

Supersede earlier input grounding of this utterance with explicit corrected frame. **Returns:** Correction/teaching result.

Example: `:ling-correct "Ada knows Bob" assert knows ada bob`


**:ling-pair**

```text
:ling-pair "UTTERANCE" "REPLY"
```

Teach an exact dialogue exchange. **Returns:** Stored pair status.

Example: `:ling-pair "Hello" "Hello"`


**:ling-understand**

```text
:ling-understand "UTTERANCE"
```

Frozen comprehension using acquired parse templates and lexical constraints. **Returns:** Candidate frames and status.

Example: `:ling-understand "Ada knows Bob"`


**:ling-generate**

```text
:ling-generate ACT RELATION SUBJECT OBJECT
```

Generate utterance candidates from the learned emit relation for a semantic frame. **Returns:** Possible realizations.

Example: `:ling-generate assert knows ada bob`


**:ling-say**

```text
:ling-say "UTTERANCE"
```

Interpret and respond, potentially recording supported testimony in the dialogue memory. **Returns:** Status, interpretation and reply.

Example: `:ling-say "Ada knows Bob"`


## Recursive linguistic education

Semantic trees are quoted JSON arrays `[sort,head,child1,...]` (the internal curriculum format, not a shell expression); supplied sorts include np, s, q. Parsing/generation is bounded and externally scheduled.


**:rec-help**

```text
:rec-help
```

Show recursive language command syntax. **Returns:** Help text.

Example: `:rec-help`


**:rec-status**

```text
:rec-status
```

Inspect recursive example/rule/fact counts and constructors. **Returns:** Status dictionary.

Example: `:rec-status`


**:rec-load**

```text
:rec-load PATH
```

Load a recursive JSON lesson file with lessons and optional policy (default fifo); acquire constructions. **Returns:** Education report.

Example: `:rec-load curricula/ling/00_recursive_all.json`


**:rec-teach**

```text
:rec-teach "UTTERANCE" 'JSON TREE'
```

Add one explicitly aligned utterance and semantic tree to recursive education. **Returns:** Acquisition report.

Example: `:rec-teach "Ada" '["np","ada"]'`


**:rec-parse**

```text
:rec-parse "UTTERANCE" [SORT]
```

Parse to possible semantic trees of the requested sort (default s). **Returns:** Candidate trees, work/status.

Example: `:rec-parse "Ada" np`


**:rec-generate**

```text
:rec-generate 'JSON TREE'
```

Generate realizations of the supplied semantic tree using learned rules. **Returns:** Utterance candidates and work/status.

Example: `:rec-generate '["np","ada"]'`


**:rec-create**

```text
:rec-create "UTTERANCE" [SORT]
```

Parse, generate and verify equivalent paraphrases, then reify their relation. Default sort s. **Returns:** Created equivalence object and results.

Example: `:rec-create "Ada" np`


**:rec-equivalents**

```text
:rec-equivalents "UTTERANCE"
```

Query previously compiled paraphrase/equivalence relation. **Returns:** Known equivalents or unsupported status.

Example: `:rec-equivalents "Ada"`


**:rec-say**

```text
:rec-say "UTTERANCE"
```

Interpret utterance; unambiguous s testimony may be recorded, q/ask can invoke bounded propositional inference. **Returns:** Tree/status, reply, inference when applicable.

Example: `:rec-say "Ada knows Bob"`


## Multilingual and acquired-frame research

LANG, FROM and TO are en, it or es. The multilingual extension is not a general translation model. Its corpus and optional external resources are distinct from native acquisition. Ollama/OMW features may require additional software/models/corpora; no model is needed for the ordinary console.


**:ml-help**

```text
:ml-help
```

Show multilingual command syntax. **Returns:** Help text.

Example: `:ml-help`


**:ml-status**

```text
:ml-status
```

Read multilingual memory and corpus status. **Returns:** Counts/status.

Example: `:ml-status`


**:ml-load**

```text
:ml-load
```

Load supplied teacher trilingual lexicon and starter world. **Returns:** Acquisition status.

Example: `:ml-load`


**:ml-teach**

```text
:ml-teach SUBJECT PREDICATE OBJECT
```

Record an explicit canonical testimony triple with provenance. **Returns:** Recorded fact status.

Example: `:ml-teach ada knows bob`


**:ml-alias**

```text
:ml-alias LANG CONCEPT "FORM"
```

Approve a new lexical realization of a concept in the specified language. **Returns:** Updated alias status.

Example: `:ml-alias en ada "Ada"`


**:ml-pair**

```text
:ml-pair FROM TO "SOURCE" "TARGET"
```

Approve an explicit translation pair. **Returns:** Stored pair status.

Example: `:ml-pair en it "hello" "ciao"`


**:ml-retract**

```text
:ml-retract SUBJECT PREDICATE OBJECT
```

Retract exactly the specified triple. **Returns:** Retraction status.

Example: `:ml-retract ada knows bob`


**:ml-query**

```text
:ml-query LANG SUBJECT PREDICATE OBJECT
```

Query known canonical evidence; ? marks any unknown field. **Returns:** Matches and rendered response.

Example: `:ml-query en ada knows ?`


**:ml-lex**

```text
:ml-lex LANG WORD
```

Look up a native lexical concept and corpus examples. **Returns:** Lexical matches/evidence.

Example: `:ml-lex it casa`


**:ml-translate**

```text
:ml-translate FROM TO "TEXT"
```

Retrieve explicit/lexical or corpus translation evidence; exact/similar status distinguished. **Returns:** Translation evidence and provenance.

Example: `:ml-translate en it "hello"`


**:ml-say**

```text
:ml-say LANG "UTTERANCE"
```

Run the inherited multilingual dialogue parser: supported assertions, questions, translation/arithmetic patterns. May record testimony. **Returns:** Interpretation and reply or unparsed status.

Example: `:ml-say en "hello"`


**:ml-chat**

```text
:ml-chat LANG "UTTERANCE"
```

Same as :ml-say; if unparsed and SYNPRE_OLLAMA_MODEL is set, invoke optional local model assistance. **Returns:** Native reply or proposed assistance result.

Example: `:ml-chat it "ciao"`


**:ml-omw**

```text
:ml-omw LANG WORD
```

Optional Open Multilingual WordNet lookup through installed NLTK resources. **Returns:** Sense/evidence list or dependency error.

Example: `:ml-omw it cane`


**:ml-assist**

```text
:ml-assist LANG "TEXT"
```

Invoke optional locally configured Ollama assistance to propose evidence/facts; not automatically trusted. **Returns:** Proposed facts and review indices or unavailable/error.

Example: `:ml-assist en "What is a dog?"`


**:ml-accept**

```text
:ml-accept INDEX
```

Explicitly approve one proposed fact from the last assistance result. **Returns:** Recorded testimony/approval status.

Example: `:ml-accept 0`


**:ml-learn**

```text
:ml-learn LANG "INPUT" "REPLY"
```

Explicitly retain a language-specific dialogue example. **Returns:** Stored dialogue status.

Example: `:ml-learn en "hello" "hello"`


**:ac-help**

```text
:ac-help
```

Show annotated-frame acquisition commands. **Returns:** Help text.

Example: `:ac-help`


**:ac-status**

```text
:ac-status
```

Report counts of frame examples, consolidated frames, facts and corrections. **Returns:** Counts.

Example: `:ac-status`


**:ac-load**

```text
:ac-load PATH
```

Read trusted JSON list of approved annotations with language, text, kind, predicate, spans; teach on temporary copy and commit validated frame objects. **Returns:** Frame/example counts.

Example: `:ac-load curricula/multi/acquisition_frames.json`


**:ac-observe**

```text
:ac-observe LANG KIND PREDICATE "UTTERANCE" "SUBJECT SPAN" "OBJECT SPAN"
```

Teach an approved annotation. KIND assert/polar require both roles; forward requires subject, reverse requires object; write - for missing role. Each specified span must occur uniquely and not overlap. Productive frame requires distinct teacher examples per role. **Returns:** Acquired annotation/frame status.

Example: `:ac-observe en assert knows "Ada knows Bob" "Ada" "Bob"`


**:ac-parse**

```text
:ac-parse LANG "UTTERANCE"
```

Interpret using acquired frame patterns and known lexical realizations; does not assert the result. **Returns:** Candidate interpretation/status.

Example: `:ac-parse en "Ada knows Bob"`


**:ac-say**

```text
:ac-say LANG "UTTERANCE"
```

Interpret and respond via acquired frames; supported assertion may record testimony. **Returns:** Status, triple and rendered reply.

Example: `:ac-say en "Ada knows Bob"`


**:ac-correct**

```text
:ac-correct SUBJECT PREDICATE OLD_OBJECT NEW_OBJECT
```

Correct a previously recorded triple with explicit provenance. **Returns:** Old/new triples and corrected status.

Example: `:ac-correct ada knows bob charlie`


## Command coverage audit

The catalogue covers **120 distinct command names** (including aliases and terminal-only quit). The build checked the set of exact command literals in the 13 dispatch modules against this catalogue. This is a static coverage check, not an execution test of every extension or example. The full machine-readable catalogue is `docs/commands.json`.

# Advanced sensory and background operation

The default browser console is for observations and native instructions. Its Advanced laboratory link opens the original multichannel dashboard. Select the sensory architecture (SynPre or Syn²Pre), memory name, and acquisition policy (`learn`, `frozen`, or `capture`); choose input format and, if desired, a simultaneous paired stream. In temporal mode observed frames arrive sequentially; in paired mode they arrive in aligned pairs. Capture records activity without acquiring, frozen predicts using the stored relation, learn predicts before storing the newly observed target. There is no hidden character-command interpretation in the sensory input panel. The UI can upload a file to the server's `stream_inputs/` directory, or use an existing server-local path. Read the file-format labels in the advanced panel; textual, numeric rows, image and audio transducers are explicit host components. See `UNIFIED_README.md`, `STREAM_README.md`, `LAB_README.md` and the archived advanced guide for the full sensory controls.

The background controller streams data independently of browser refresh. Configure a new presentation from the advanced page, set independent publish/checkpoint intervals, witness cap and sample limit. A limit of zero reads to end of file; a positive limit ends the presentation. Background stop is resumable; start resumes the configured stream. A stopped stream's source file identity is verified before checkpoint or resumption. Mutating the machine or starting another presentation can abandon a paused presentation, so save first. While running, the controller permits the native status/objects/inspect/help/save/stop commands and read-only extension status/help calls; it rejects normal observation, examination and teaching operations. `:observation` is a read-only status call. Native `:complete` and manual dyad operations require the stream to stop (except dyad status/last/settings query as allowed by dispatch). Background max-witness setting governs the current stream; the ordinary typed protocol uses the default live capacity after the background controller is forgotten.

# Shell command reference and source map

## All launcher modes

The following are Linux shell invocations, not Human Control. The launcher changes into the release root, prepares `.venv` and sets BLAS thread defaults (2, override with `SYNPRE_BLAS_THREADS`). For parser-specific help append `--help` to that mode.

| Invocation | Purpose and options |
|---|---|
| `bash launch.sh` | Start local browser server; `--port N` (8782), `--state PATH` (syn2pre_state.json), `--architecture synpre|syn2pre` (syn2pre), `--checkpoint-every N` (1 interactive step), `--checkpoint-seconds S` (300). A restored state may supply its own architecture. |
| `bash launch.sh --terminal` | Text console; `--state PATH` (syn2pre_terminal.json), `--architecture synpre|syn2pre`, `--script PATH` for one noninteractive script. |
| `bash launch.sh --script-batch MANIFEST --output-dir DIR` | Run general `.syn` scripts on independent newborns. Manifest array of unique id/script records. |
| `bash launch.sh --benchmark TASK --seeds N --output PATH` | Original School benchmark; TASK classifier, sequence, graph, planner, clique or all (default all); default 3 seeds, 1–100; output optional. |
| `bash launch.sh --clique-benchmark` | Original bilateral optimization benchmark; `--seeds N`, `--rounds N`, `--historical`, `--graph PATH` optional DIMACS 2–200 vertices, `--output PATH` (school/results/clique_dual.json). Choose a different output path to preserve reference results. |
| `bash launch.sh --batch MANIFEST --output-dir DIR` | Retained School 03 task-specific benchmark runner (`school/experiments/batch.json`), independent built-in, classifier, regression, sequence, navigation, clique jobs. |
| `bash launch.sh --school04-verify` | New typed console, persistence, batches, HTTP and core hash verification; temporary states. |
| `bash launch.sh --school03-verify` | Retained custom-data benchmark and adapter verification; current route/version assertions adapted. |
| `bash launch.sh --school-verify` | Original School education and benchmark verification. |
| `bash launch.sh --verify` | Original Syn²Pre system checks; `--skip-http`, `--skip-resume`, `--out PATH` optional. |

Independent optional verification of the visual browser interface uses `verify_school04_browser.py` with Playwright and installed Chromium (not runtime dependencies). The legacy `verify_browser_syn2.py` tests the `/advanced` page; `verify_student.py` checks the original student curricula and proof replay. Tests run on temporary files; use a different explicit results path to preserve shipped evidence. The archived School 03 manual documents the legacy batch manifest fields and result metrics in detail. Specialized stand-alone tools such as `console.py`, `development_console.py`, `stream_run.py` and the historical `reference/` software have their own interfaces; the command catalogue above is the exhaustive **default School 04 Human Control** interface, not every command of these separate research executables.

## Implementation map

| Source | Responsibility |
|---|---|
| `synpre/core.py` | Instruction dataclass, numeric masked execution, native construction, regulator choice and decoder education. |
| `synpre/primitives.py` | CoreISA arithmetic: reflect, realize, bind, consolidate, adapt. |
| `synpre/os.py` | Named native object memory, finite construction search, effort policy, checkpoint and JSON curriculum. |
| `observations.py` | Uniform typed rows, masks, encoding, acquisition, temporal context, file read and frozen examination. |
| `control_language.py` | Original native colon grammar and plain report formatter. |
| `unified_lab.py` | Actual shared Controller dispatcher, serial scripts, HTTP routes, background scheduler and checkpoint orchestration. |
| `syn2lab.py`, `dyad.py`, `lab.py` | Live laboratory, original/dual architecture, sensory acquisition, finite dyadic support propagation. |
| `syn2_terminal.py`, `simple_console.html`, `syn2pre.html` | Shared terminal, minimal browser console, advanced browser laboratory. |
| `stream_run.py`, `stream_audio.py` | Streaming I/O and numerical/audio transducers. |
| `education/observation/*.syn` | Inspectable generic education scripts. |
| `school/experiments/records/`, `data/`, `tree.json` | Ordinary examples, data and experiment registry. |
| `school/script_batch.py` | General script batch executor and provenance recorder. |
| `school/bench.py`, `school/custom.py`, `school/batch.py`, `school/clique_dual.py` | Original experimental schedulers and controls. |
| `school/clique_education/` | Cyclic search education, host relation interpreter and independent certificate verifier. |
| `linguistic.py`, `recursive_linguistic.py`, `multilingual.py`, `assimilation.py`, `raw_stream.py`, `lesson_console.py` | Research adapters and teaching protocols. |
| `docs/commands.json`, `docs/append_reference.py` | Audited command catalogue and generator; distinct from execution. |
| `core_audit/`, `evidence/school04/` | Source hashes, earlier core-equivalence evidence, current regression logs and executed example results. |

The School 04 patch changes the observation adapter, live dispatcher, terminal label, browser console and experiment infrastructure. It does not modify the four audited native files `synpre/core.py`, `synpre/primitives.py`, `synpre/os.py`, `dyad.py`. The command catalogue is static documentation checked against dispatch code; the new observation tests, original system tests and batch examples are separately executable evidence. An earlier benchmark result is not proof of a later modification's performance. In particular, this release does not establish that the generic typed predictor has the same behavior as an advanced dyad for multistep horizons, or that a native field automatically learns a new algorithm.

# Troubleshooting and experimental discipline

| Symptom | Interpretation and remedy |
|---|---|
| First observation returns uneducated | A declaration is not a learned relation. Enter a complete labelled row first. Under auto-width, the first complete row must include the target(s). |
| Unknown coordinate or unexpected dimension | Check `:observation`. Use ? or NaN; write all expected record positions or omit the whole right side after width is established. Use `:relation` with explicit types if needed. |
| `unseen_symbol` | A supplied opaque label/token is absent from that coordinate's acquired vocabulary. A query does not add symbols; supply an actual complete observed training record if appropriate. |
| `contradiction` in hard mode | No stored witness satisfies all observed coordinates at tolerance. Inspect data/encoding. Use `:inference hard=false` only when graded completion is appropriate; do not interpret it as exact proof. |
| A categorical answer is tied | The display reports equal top marginal weights; first vocabulary entry is the deterministic tie convention. Retain the alternatives or request more evidence. |
| Strange numeric averages | A weighted mean need not be an observed row; try map or a lower temperature. Scale features consistently. A query outside the observed target range cannot extrapolate beyond witness values with this mean readout. |
| Sequence says need_context | Supply at least ORDER known prefix tokens or enter complete context tokens after :context. A masked query never advances history. |
| Training file has missing features | Partial records query; they do not train. Explicitly preprocess or choose complete-case acquisition. A test file can have missing evidence as long as evaluated targets are known. |
| Query appears to learn | Inspect :observation, :objects and :inspect. Audit ticks increase on queries but witness tables remain unchanged; full rows in learn mode legitimately acquire. Use :freeze for assessment. |
| Name collision / incompatible schema | Use a fresh name, restore an intended checkpoint, or deliberately create a newborn. The native OS allows overwrites; typed objects need their provenance. |
| Script stopped | Read the exact stopping line. Previous lines remain effective; restore a saved checkpoint if you need rollback. Use :read for large data, :script for commands and data mixed. |
| Server or files not found | Start from the extracted release root with launch.sh. Use correct quoted local paths. Different simultaneous servers need separate checkpoint files and ports. |
| Large memory/work | Native table execution scans witnesses; repeated education consolidates identical typed rows by mass. The default 10000-witness cap and 4096 encoded-coordinate cap limit growth. Native joins also have a Cartesian budget. |
| Browser doesn't show new interface | Reload `http://127.0.0.1:8782/`, inspect the displayed School 04 version, and ensure the old server has stopped. `/advanced` retains the old dashboard. |

**A useful student experiment:** define the education and fixed representation; keep training, validation and test separate; report acquisition size, coverage, errors, tie/contradiction rates and work; compare to the simplest equivalent reference (nearest neighbor, weighted kernel estimate, finite Markov table, exact relational composition, BFS). Distinguish the effect of encoded observations, native operations, host scheduling and supplied knowledge. The machine is a substrate for investigating these distinctions, not an opaque learning library.
