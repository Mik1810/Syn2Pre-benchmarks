# SynPre student laboratory 01
## Educational cycles, symbolic transformations and regulation

**Goal:** investigate how a general relational machine acquires executable objects and how two educations interact. Use the same frozen kernel for all experiments. Work individually or in small groups; the suggested sequence is progressive, not a timed exam.

### Experiment 1 — A newborn and a new object

Create a fresh state, teach XOR using `:educate`, and complete it in both directions. Inspect compatible witnesses for partially known input. Construct a second relation and compose them; explain what composition does to the witness set. Repeat the composed relation manually, recording a cycle. Explain why an ambiguous completion's numerical mean need not be a valid symbol.

### Experiment 2 — Calculus

Load the three stages separately. Predict the result of each query before executing it. Create five previously unqueried legal matching cases, including a repeated-variable contradiction. Resolve two clauses by encoding the three six-bit vectors. Try an invalid pivot and describe the result. Explain why the successful resolution test is bounded, and identify what would be required to handle `f(x,g(y))`.

### Experiment 3 — Two independent educations

Save the calculus state; add `search` education. Repeat the previous queries. Record object counts before/after, run `verify_student.py`, then repeat loading in the opposite order. In a disposable state, deliberately teach a new relation with the same name as a demonstration object; observe overwrite and restore. Explain why namespace conventions and extensional retention tests are weaker than a proof of conservative extension.

### Experiment 4 — Completion regulation

Use `search.effort_xor` for at least 40 episodes with alternating XOR input pairs. Give exactly one correct `:feedback` after each `:regulate`. Compare the first and last 20 episodes in work, modes and prediction error. Do not assume improvement; state whether the approximate grid can represent the intended mapping. Repeat with `weight=0.01` and `weight=0.5` from separately restored equal initial checkpoints, keeping the same sequence of examples. Explain what changes and what stays fixed.

### Experiment 5 — Regulated theorem proving

Run `student_search.py` with the supplied example and inspect the proof. Construct a provable and an unprovable problem of your own using the same signed-literal encoding, verify proof parents/pivots or inspect the truth-table countermodel. Run the default benchmark. On a separate development seed (e.g. 101) compare pressure thresholds 3, 5, 10 and age thresholds 6, 12, 24. Choose a policy using an explicit objective that accounts for unresolved entailed cases, expansions, peak frontier and native policy calls. Freeze the choice and test on two different seeds (e.g. 303 and 404). Use `--threshold`, `--age`, `--seed`, `--cases`, `--budget`, `--maze-budget`, and distinct `--out` paths. Never tune on the final test. Compare FIFO at identical budgets.

### Experiment 6 — Transfer and interference

Use the maze results from the same benchmark. Is the proof-selected policy useful for maze reachability? Report solved counts, expanded/generated nodes, peak frontier and policy overhead; compare path lengths where both solve. If the policy helps one domain and harms another, propose context-dependent priority objects. In a checkpoint copy, use `:educate search.priority ...` to install your own complete eight-row mapping, save under a new checkpoint name, and run the benchmark on that copy. For example, an unregulated policy that gives every candidate priority 2 is a control. Preserve the original and make sure `fol` objects still behave identically. Explain why changing selection may change search cost or success under a budget without changing sound inference.

### Report / reproducibility

Submit a brief report (PDF or Markdown, your choice), your console command transcript, all modified curricula or checkpoint(s), the exact benchmark commands and JSON outputs. Include hypothesis, representation, results, failure cases, interpretation and a clear separation between teacher-supplied relations, learned grid/statistics, host scheduler, and native composition/completion/selection. Use independent tests. Do not claim general FOL competence from this experiment. An excellent report may show a negative result with a sound explanation.
