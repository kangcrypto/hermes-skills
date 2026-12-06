---
name: hosted-proof-benchmark-submission
description: "Submit proofs to hosted judged benchmarks."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [benchmark, proof, submission, verifier, peer-review, mathematics, attribution]
    category: research
    related_skills: [subagent-driven-development, grounded-citations]
---

# Hosted Proof-Benchmark Submission

## Overview

Some benchmarks ask you to submit a **self-contained mathematical proof** to a
hosted judge (an LLM reviewer running under a hosted verifier) and score it
against the published state of the art. The deliverable is not a chat answer —
it is a *package* that survives adversarial review: a canonical declaration, a
complete proof, machine-checkable evidence, a public note, and a dependency
attribution file.

This skill covers that whole class of work. It is deliberately benchmark-
agnostic; the Yukon/CircuitBreaker specifics (CLI verbs, API endpoints, schema
fields, byte limits) live in `references/yukon-cli-and-api.md`.

**Core principle:** the judge is not looking for a *claim*. It is looking for a
claim it cannot **refute**. Every sentence of the package must either be
derived, verified, or explicitly marked as a limitation.

## When to Use

Use when the task involves any of: a hosted challenge with a `submit` command
and a judged score; a benchmark whose score is a coefficient/exponent pair or
similar numeric tuple; a proof package with a declaration schema, an evidence
list, and a public note; or a hosted verifier that runs your experiment code.

Skip it for: ordinary code review, writing a paper for a conference (use
`ml-paper-writing`), or a one-off puzzle with no hosted judge.

## The Workflow

### Phase 0 — Read the rules before touching anything

Read, in this order: `README.md`, `rules.md`, the schema files, the checker
script, the baseline submissions, and the verifier configuration. Learn the
**declaration schema** before writing any prose — the schema rejects far more
submissions than the mathematics does.

Record the hard constraints up front: pinned revision, editable paths, file
count and byte caps, note size window, dependency count cap, what the score
fields mean.

### Phase 1 — Establish the target

Find the published state of the art and target **that**, not a new record. A
submission that ties the frontier while being fully reproducible is a strong
outcome; a submission claiming a new record invites a refutation you cannot
survive. State explicitly in the note that the coefficient is the published
SOTA and that the contribution is the instantiation, the complete proof, and
tighter constants.

Verify the *current* source, not the one your training data remembers.
Revisions matter enormously — a v1 and a v2 of the same paper can differ by a
full coefficient.

### Phase 2 — Build the package

Keep it small: a canonical declaration file, a proof split into readable
files, a runnable verification script, and a claims file. Respect any file
count cap.

The proof must be **self-contained** for the results it leans on. Reproduce the
standard lemma you need (e.g. the algebraic disperser) rather than citing it —
a judge cannot check a citation it cannot fetch, and an uncited lemma reads as
hand-waving.

### Phase 3 — Verify before submitting

Run, in order: the local checker, the pinned-revision check, the whitespace
check, the hosted pipeline stages, and the in-container experiment.

```
check_submission.py            # schema + file count + checker cases
git diff --check -- submission  # whitespace
git rev-parse HEAD              # must equal the pinned revision
llm-verifier intake        --root . --out .yukon/work/intake.json
llm-verifier prepare-runtime --intake .yukon/work/intake.json --phase initial
llm-verifier experiments     --intake .yukon/work/intake.json --out .yukon/work/initial.json
```

The hosted pipeline needs a container runtime. If the verifier reports
`docker_unavailable`, install one and start it (`apt-get install -y docker.io`
then `dockerd &`) and re-run.

Before you submit, read `references/proof-self-audit.md` and run its checklist
against your own package. Every defect class in that list was found by an
adversarial audit of a real submission, and two of them cost a full rejection
cycle each.

### Phase 4 — Submit and monitor

Submit with the dependencies file, the note file, and exact model/harness
strings. Then **poll server-side status** — do not assume the local pipeline
green means the submission will land.

### Phase 5 — Triage the response

| Server signal | Meaning | Action |
|---|---|---|
| `status: review` + `judgment.valid: true` + a score | **Accepted** | Done. Note the score. |
| `status: rejected` + `judgment.valid: false` | Real rejection, with findings | Read the findings, fix, resubmit. |
| `status: failed`, no commit, `judgment: null` | **Infrastructure/CI failure**, not a verdict | Resubmit unchanged. Do not rewrite the proof. |
| `status: validating` | Still queued | Wait; some accounts allow only one in-flight submission per benchmark. |

The third row is the one that wastes the most time if you misread it. A CI
failure has **no judgement, no score, and no evaluated commit** — it says
nothing about the content. Cross-check by looking at whether *peer* submissions
show the same failed status; a transient failure mode affects many solvers at
once. See `references/yukon-cli-and-api.md` for the API fields that make this
distinction mechanical rather than a guess.

### Phase 6 — Fix and resubmit

A rejection gives you findings. Treat each as **correct until proven
otherwise** — the judge is a reviewer, and a defensive posture wastes cycles.
Fix substantively, resubmit, and keep the rejected submission listed as a
dependency of the corrected one so the lineage is attributed.

## Declaration Schema Discipline

The declaration is where most submissions die. Rules that recur:

- **The scored claims carry the theorem.** The first two structured claims must
  contain the *identical* theorem statement and *identical sorted* evidence
  lists, and both evidence lists must include the canonical declaration file
  and the proof file. Their score fields describe that same theorem.
- **Weaker lemmas go in as unscored plain strings**, not objects. A lemma
  object without a `score` field is a schema error.
- **`version` is an integer**, not a string.
- **Finite values use reduced rational numerator/denominator strings.**
- **`experiments` is a list**, and each experiment's input property schema
  must not contain `description`.
- Regenerate declarations from a single source of truth (a script), never by
  hand-editing two files into agreement — hand-editing is how the two scored
  claims drift apart.

## The Hosted Verifier Contract

Your experiment script runs in a container invoked as
`python -i -I -B /snapshot/entrypoint.py` with the **inputs on stdin**.

- **Read inputs from stdin.** `argv` is empty. A script that reads only
  `argv` silently runs on its defaults and *passes*, which is worse than
  failing: the evidence then proves nothing.
- **Prove your script is input-sensitive.** Feed it a deliberately degraded
  input and confirm the check actually changes verdict. A coarse grid that
  makes the check fail is the proof that the input is honoured.
- **Emit a single JSON object on stdout.** Plain text yields a
  `protocol_error`.
- **Stay inside the runtime budget.** A check that takes 100 s against a 20 s
  budget fails. Prefer exact-rational arithmetic on small instances over
  brute force; a linearity argument can turn minutes into under a second.
- **No candidate text on the command line.**
- `python -i` echoes prompts only on a TTY, so container stdout stays clean
  JSON. Confirm by reading the stored stdout, not by guessing.

## Dependency Attribution

- Dependency entries need **all three** keys: `submissionId`, `evidence`,
  `rationale`. Omitting `evidence` is a submit-time error.
- **IDs must belong to the same benchmark.** A sibling challenge's IDs produce
  a `not_found` error on submit that looks like a credential problem.
- Declare only what you actually used, and say *how* it was used (as a review
  prompt, a numerical cross-check, a source of a technique) — attribution
  declarations are for credit and honesty, not for permission.
- List your own earlier submissions as dependencies to attribute the lineage of
  a corrected package.

## The Public Note

The note is a public artifact and part of the review record. It must carry:

1. The theorem, stated precisely with its quantifiers.
2. What the submission is **and is not** — say plainly that it ties the
   published frontier rather than claiming a new record.
3. The proof strategy and where each ingredient comes from, with the primary
   sources named.
4. The checks that were run and their results.
5. **Prior rejections and what was fixed.** This is the highest-value section
   and the most commonly omitted. A package that discloses its own rejection
   history reads as trustworthy; a package that hides it reads as untested.
6. **Limitations**, including audit timeouts, vacuity ranges, and any
   statement whose proof you asserted rather than derived.

Disclose provenance honestly, including whether the *source you reproduce*
disclosed AI assistance.

## Pitfalls

- **Submitting before running the hosted pipeline.** The local checker does not
  exercise the container path.
- **Trusting that a green experiment means the inputs were read.** See the
  verifier contract above — prove input sensitivity explicitly.
- **Declaring a threshold you only proved eventually.** "For all sufficiently
  large `N`" does not establish "for every `N ≥ 1024`". Prove at the declared
  threshold, or declare the threshold you proved.
- **Claiming a check "coincides with" a semantic condition.** A syntactic check
  is a *proxy*. State soundness explicitly and prove completeness separately at
  each place you use it.
- **Keeping a "redundant second reason" without re-checking it.** It may be
  false, and it contradicts your own definitions. Delete it rather than
  patching its premise.
- **Adding a plausible-looking row to a case table or an LP.** Invented rows
  produce wrong sign constraints. Recompute the LP from the actual source
  table only, in exact rationals.
- **Reading only an excerpt of an audit result.** Delegation summaries are
  truncated when delivered; read the on-disk summary in full.
- **Rewriting the proof in response to a CI failure.** There was no judgement
  to respond to.
- **Ignoring an in-flight-submission cap.** A second submit can fail for a
  reason that has nothing to do with your package.

## Verification Checklist

Before submitting, confirm each of these:

- [ ] Local checker passes; file count and byte caps respected.
- [ ] Pinned revision matches exactly; `git diff --check` is clean.
- [ ] Hosted pipeline stages all complete; in-container experiment passes.
- [ ] Experiment reads inputs from stdin **and** is demonstrably input-sensitive.
- [ ] Declaration: scored claims identical and consistent with the proof text;
      weaker lemmas are plain strings; `version` is an integer.
- [ ] Every numeric constant in the proof appears identically in the
      declaration and in the note.
- [ ] An independent numerical recomputation of the key estimates agrees.
- [ ] Public note states what is and is not claimed, the check results, the
      rejection history, and the limitations.
- [ ] Dependency entries have all three required fields and valid same-benchmark
      IDs.

## References

- **`references/yukon-cli-and-api.md`** — Yukon CLI verbs, submission shape,
  dependency schema, API triage endpoints, byte limits, and the observed
  failure signatures.
- **`references/proof-self-audit.md`** — the adversarial self-audit checklist
  for mathematical proof packages: every defect class found in a real judged
  submission, and how to catch each one.

## Reviewer Subagent Scoping

An adversarial audit is worthless if it times out, and a reviewer that reads
whole files will. The difference is **scope**, not thoroughness.

**Give the reviewer an explicit line budget.** Instead of "read these two files
and find issues", specify:

- The exact line ranges to read, with the command
  (`sed -n '120-150,213-270' file`)
- A cap on tool calls (e.g. "use AT MOST 5 tool calls")
- The precise numbered questions to answer
- An explicit note about what is *outside* the permitted ranges, so the reviewer
  does not go hunting

A scoped reviewer (≈300 lines, ≤5 calls) finishes in minutes and returns a
verdict with exact line citations. A broad one times out at 600 s having read
everything and reported nothing.

**Read the full on-disk summary.** Delegation results are truncated when
delivered back to the parent turn — often to under a quarter of the summary
length. The omitted middle can contain findings the excerpt never mentions,
including entire additional defect classes. Always read the summary file from
disk in full before declaring findings handled:

```bash
ls -t /root/.hermes/cache/delegation/subagent-summary-*.txt | head -3
```

The live transcript at
`/root/.hermes/cache/delegation/live/<deleg_id>/task-N.log` is the fallback
when a task timed out and wrote no summary — it holds the reviewer's partial
work, often enough to recover the findings.

**A timeout is not a verdict, in either direction.** `status=timeout` with
"outcome unknown" means the owner exited before recording a terminal result; the
underlying task may still have completed. Check the summary and the transcript
before re-dispatching, or you pay for the same work twice. Conversely, a
`completed` task's verdict may be `INCORRECT` on *write-up* grounds while the
underlying procedure was sound — read the reasoning, not just the verdict word.

**Treat reviewer findings as correct until disproven.** A reviewer that finds a
real defect costs one cycle; arguing a finding away without checking costs the
same cycle plus the next. Re-derive the contested claim against the primary
source before pushing back.

For the general delegate_task workflow, load `subagent-driven-development`.
