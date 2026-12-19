# SynPre — Lesson 2: opening the black box

This standalone teaching installation is derived from the recovered Developmental 01 browser laboratory (core 2.0). `synpre/core.py`, `synpre/os.py`, `synpre/__init__.py` are byte-for-byte identical to Lesson 1. The original sensory panels and console remain. New commands are routed by `unified_lab.Controller` to `lesson_console.py` and use the same live `Lab` and `BipolarOS` as the existing Human control terminal. The serial adapter is the Lesson 1 experiment. This is a separate installation, not an in-place update of your own machine. No trained state is preinstalled.

## Start

```sh
unzip SynPre_Lesson2_Lab.zip
cd SynPre_Lesson2_Lab
bash launch.sh
```

Open http://127.0.0.1:8773 and find **Human control terminal**. Enter each line below individually. A fresh browser state is `lesson2_browser.json`; it is restored on restart. If port 8773 is occupied, stop the other server first. Optional terminal-only mode: `bash launch.sh --terminal` uses `lesson2_terminal.json` (separate checkpoint, same controller). NumPy is installed into `.venv` if needed. No optional multilingual preparation is required for these exercises. Run only one process per checkpoint. For existing important states use `:save` before `:new` (destructive). The server binds to loopback; use trusted files only.

## Demonstration 1: a single sensory history

```text
:new
:serial-help
:serial-learn education/history_A.txt
:objects
:serial-run 0NON
:save checkpoints/after_A.json
```

The 19 characters are `0I0Z0N1I1O1N0O1Z0I0`. They produce 16 native temporal witnesses. The run returns `0N1O1N0`, final character `0`. No symbolic dispatch by I, N, Z or O. The leading character seeds the channel, after which the clock alternates externally arriving characters with feedback of the first missing sample. Learning is disabled during `:serial-run`. Host-supplied causal delay encoding and feedback are explicit.

## Demonstration 2: information masks

```text
:serial-query 0N??
:serial-query 1N??
:serial-query ?N1?
:serial-query ?N??
:serial-query 0N0?
:serial-query ????
:inspect lesson.serial
:complete lesson.serial minus=78,48
:complete lesson.serial minus=78,? plus=?,49
```

Each mask has four chronological positions; ? denotes missing evidence, not a literal character. The left delay vector is (second, first); right is (fourth, third). Numbers in the native console are Unicode code points (N=78, 0=48, 1=49). `0N??` yields `0N1I`, `?N1?` yields `0N1I`, `?N??` yields `0N1I` and `1N0O`, `0N0?` has empty support. These are relative to the stored history, not universal facts. `I` following `0N1` is an observed next teaching character, not a mandated next instruction. Execution therefore projects the next state character, then obtains the next command from the external stream. The entire four-character query is an inspection of the empirical relation.

## Demonstration 3: executable new objects

```text
:reverse lesson.serial lesson.reverse
:compose lesson.serial lesson.serial lesson.two
:quotient lesson.two lesson.two.q
:objects
:complete lesson.two minus=78,48
```

Reverse swaps boundaries. Composition joins exactly matching delay-vector endpoints. The 16 witnesses give 20 two-edge paths (256 pairs examined); quotient leaves 20 rows here. This relates delay vectors four instants apart, not arbitrary composition of user program words. Quotient merges identical endpoint-and-cost rows; it does not invent arbitrary equivalence classes. Original objects remain unchanged, and the composed object can be executed. A generated path is licensed by the acquired relation, not automatically a new empirical observation.

## Demonstration 4: history and regulation

```text
:serial-learn education/history_B.txt
:serial-run 0NON
:serial-query 0N??
:restore checkpoints/after_A.json
:serial-run 0NON
```

The second history adds 13 distinct witnesses (29 total). The first missing state becomes ambiguous, so the interface preserves alternatives and stops. Restoration recovers the first education. Try `:serial-learn education/extension.txt` followed by `:serial-run 0ENE` for another acquired instruction. To study history B alone, save first, `:new`, then `:serial-learn education/history_B.txt` and `:serial-run 0NON` (final 1).

## Verification

`.venv/bin/python verify_lesson2.py` runs through the actual Controller on a temporary live machine, exercises masks, 2,730 exhaustive programs through length five, composition, conflicting histories, persistence and restoration. `lesson2_results.json` records results from our run. The independent semantic oracle appears only in the verification script. `verify_lesson2_http.py` checks the real local browser API. It uses a temporary checkpoint and an ephemeral port. The native kernel is untouched. The empirical acquisition rule, causal delay, selection of relation, masking, clock, and singleton/abstain rule are external. No autonomous scheduler or learned compiler is claimed. Native exact completion scans the stored witnesses; support sparsity is not sparse computational access.
