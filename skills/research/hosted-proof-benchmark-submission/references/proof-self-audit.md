# Adversarial Self-Audit for Mathematical Proof Packages

A checklist for auditing your own proof package the way a hostile judge will.
Every defect class below was found by an adversarial audit of a real judged
submission. In that run, two of these cost a full rejection cycle each, and
several more were caught only by a third, tighter audit round.

Run this before every resubmission. A defect caught locally is free; the same
defect caught by the judge costs a cycle and dents the provenance.

---

## 1. Declaration ↔ proof consistency

- [ ] The scored claims' theorem statement matches the proof's own statement
      **word for word in substance** — same constants, same quantifiers, same
      inequality direction. Grep the numbers out of both and compare them
      literally; do not compare them by eye.
- [ ] The asymptotics in the declaration match the proof's asymptotics
      (`liminf` vs `limsup`, `≥` vs `>`).
- [ ] Every number that appears in the proof also appears in the declaration
      (and vice versa). Stale constants survive edits surprisingly often.
- [ ] The unscored lemma claim is a **plain string**, and its content matches
      exactly what the lemma file proves — including which quantity is bounded.
- [ ] The two scored claims are byte-identical in statement and evidence, and
      the evidence lists are sorted the same way.

**The failure mode:** a claim that asserts the *wrong* quantity. In the real
case, a lemma file claimed "the largest θ is exactly 4" when the true
statement was "the unbounded quantity is θ, while the leading coefficient is
θ − α ≤ 4". The claim was numerically wrong in a way that read as a stronger
result. **When writing a bound, check whether the thing being bounded is the
thing that is actually unbounded.**

## 2. Quantifier gaps

- [ ] Does the declaration claim a bound for **every** value in a stated range,
      and does the proof actually establish it for every one?
- [ ] Watch for the classic substitution of "for all sufficiently large N" for
      "for every N ≥ N₀". The first does **not** establish the second.
- [ ] If a threshold is declared numerically (e.g. `N ≥ 1024`), the proof must
      hold *at that exact threshold*, not asymptotically.

**The failure mode:** the real case proved the family guards hold "eventually"
and then asserted `N₀ ≥ 1024` without justification, while the declaration
claimed the bound for every integer `N ≥ 1024`. The fix was an explicit
inequality argument (Bertrand's postulate plus bounds in `v = N^{1/5} ≥ 4`)
establishing all four guards at *every* `N ≥ 1024`, with a comfortable margin.

**How to check:** state the declared quantifier, then find the exact line that
proves it at the boundary value. If the proof only says "for large enough",
there is a gap.

## 3. Invented or phantom content

- [ ] Does every case-table row exist in the source, in the source's own
      orientation? No plausible-looking extra rows.
- [ ] Do the sign conventions match? Recompute from the primary source.
- [ ] For any LP: recompute it **in exact rationals**, from the actual source
      rows only. Compare the optimum to a hand-computed expectation.

**The failure mode:** the real case contained two entirely invented rows (not in
the source, not in the author's own earlier draft) with a **wrong sign** on one
constraint. A quick patch then introduced a *second* sign error elsewhere. Both
were caught only because the LP was recomputed in exact rational arithmetic and
the optimum was checked against a hand-derived value. Invented rows look
exactly like real rows to the eye — only exact arithmetic catches them.

**Rule:** a case table in a proof is *transcribed*, not composed. Transcribe
from the source; compose only the algebra above it.

## 4. Syntactic checks vs semantic conditions

- [ ] When you claim a syntactic check "coincides with" a semantic condition,
      prove it — or weaken the claim to what is true.
- [ ] A syntactic test is typically a **proxy**: it detects some instances of
      the semantic condition, not all. Say so explicitly.
- [ ] Then prove **completeness separately at each place you use the check**,
      listing those places one by one.

**The failure mode:** the real case asserted the syntactic output check
"coincides with the two forms of Lemma 4.1" with no proof. It does not: the
check detects a literal of an XOR-type gate? No — an XOR-gate literal is
affine in the parameters but is *not* one of the two syntactic forms, so the
check misses it. The correct statement is that the check is **sound** (each
syntactic form implies a form of the lemma) and **complete for each of the
three specific places the proof uses it**, which were then enumerated. No step
depended on completeness elsewhere, so the fix was a clarification, not a
change of result — but the unsupported claim was a genuine defect.

**Rule:** "sound", "complete", and "necessary" are three different claims. Make
each one explicitly, and never let one stand in for another.

## 5. Redundant "second reasons"

- [ ] Every secondary justification gets re-checked against your own
      definitions before you keep it.

**The failure mode:** the real case argued that a deletion could not apply to
a designated parameter "even without" a syntactic check, because the
designation would make that parameter non-isolated. That was **false** and it
contradicted the file's own definitions two hundred lines earlier: the output
is a *designation*, not a child of the value it designates, so such a
parameter **can** be isolated and **can** be deleted, leaving the output
undefined. The check was therefore *necessary*, not redundant. The fix was to
delete the false reason and state necessity explicitly.

**Rule:** a "belt and braces" argument is not free. If it turns out to be
false, it is worse than no argument — it makes a reader distrust the true part.
Either verify it or delete it. Do not patch its premise to make it vacuous.

## 6. Operation-by-operation completeness

- [ ] When you enumerate "the operations are X, Y, Z, and only X can break
      invariant I", check the list against **every** operation in the
      procedure, including ones defined in a different section.
- [ ] Watch for operations that are easy to miss because they are phrased as a
      transformation rather than a named operation.

**The failure mode:** the real case enumerated deletions D1–D4 and the
reparameterisation AR, and asserted that only D4 could make the output
undefined. But the *move* operation — defined in a different subsection and
phrased as "move every eligible affine gate into the affine system" — was
missing from the enumeration. The move was harmless in fact, but the
enumeration was not exhaustive and the claim as written was false.

**Rule:** a completeness claim about a set of operations is itself a proof
obligation. List the operations from the procedure, not from your memory of the
interesting ones.

## 7. Scope of a guard

- [ ] When a safeguard runs "after each operation", check whether it is still
      running at the point the dangerous operation occurs. A guard that stops
      before the dangerous case is not a guard.

**The failure mode:** the real case ran its safeguard after each operation of
the *preparation* phase, but the same dangerous deletion was applied a second
time, later, inside a *case analysis* — after the preparation had ended and
the guard was no longer running. The fix was a second, explicitly-placed check
immediately before every such use.

**Rule:** trace the guard's lifetime against every use of the dangerous
operation. "Checked after each step" is not a guarantee if the dangerous step
happens later, outside the loop.

## 8. Ordering within a compound operation

- [ ] When one named operation contains a sub-operation, check whether the
      guard can fire *between* them.

**The failure mode:** the real case claimed that after a rename-and-delete
operation, "the output check then succeeds, so the procedure stops". But the
check runs after a *whole* operation, not between the rename and the delete
inside it. The argument was harmless in substance (the premise was already
excluded earlier) but the bullet stated it as a general claim. The fix was to
qualify it explicitly.

## 9. Numerical evidence

- [ ] Recompute the key estimates **independently**, in exact arithmetic,
      rather than trusting the script that ships with the package.
- [ ] Check the *worst case*, not just typical values — find the maximum of the
      ratio of actual loss to proven bound.
- [ ] Check the declared threshold's minimality directly (e.g. that the
      claimed integer is the *smallest* satisfying the condition).
- [ ] When checking a standard primitive (an irreducibility test, a primality
      test, a rank computation), verify it against a **brute-force** oracle on
      small instances and compare counts against a closed-form formula.

**The failure mode:** the real case verified its irreducibility test against
brute force and matched on every case — but only after four attempts, because
the *test harness* (not the proof) had three separate bugs in polynomial
arithmetic over F₂. The failures were in the checker, not the claim. Lesson:
when your verification harness produces an obviously-wrong result (e.g. zero
irreducibles of degree 2), suspect the harness first, and debug it before
drawing any conclusion.

**Rule:** a numeric check that "passes" is weak evidence if you never confirmed
the checker can *fail*. Deliberately break it and confirm it reports the
failure.

## 10. The vacuity window

- [ ] If your bound is `cN − K·N^α` with `α < 1`, compute where the right-hand
      side becomes non-negative. Below that point the bound is **vacuous** —
      true but trivial.
- [ ] Disclose it. It does not undermine an asymptotic claim, but a judge who
      notices it first will trust your other claims less.

**The failure mode:** the real case's bound is vacuous below N ≈ 4.87M. It was
disclosed in the note as a limitation, and the asymptotic content
(`liminf C(N)/N ≥ 4`) was stated separately so the claim's real force is clear.

## 11. Provenance and disclosure

- [ ] Name the primary sources for every ingredient, including the technique
      for the technique (e.g. which earlier paper introduced the three-point
      fibre trick).
- [ ] Check the source for its **own** disclosure statements. If the source
      disclosed AI assistance in producing its proof, say so in your note —
      that is a material provenance fact.
- [ ] State plainly whether your coefficient is a **new record** or the
      **published state of the art**. Tying the frontier honestly is
      respectable; claiming a record you cannot defend is fatal.
- [ ] Disclose the **rejection history**: each rejection, each finding, and what
      you changed. This is the most credibility-building section of the note and
      the most commonly omitted.

## 12. Declaration of scope

- [ ] State what the package does *not* prove.
- [ ] If the submission generalizes a source result (e.g. relaxing a structural
      assumption), the extra hypothesis must be discharged explicitly at every
      use, and the difference from the source recorded.

---

## Running the audit

Dispatch a reviewer subagent with a **tight, line-bounded scope**: name the exact
line ranges to read, cap the tool calls, and forbid reading whole files. Broad
"read these two files and find issues" tasks routinely time out without a
verdict; a scoped one finishes.

Then **read the full on-disk summary**, not just the excerpt delivered back to
you. In the real run the excerpt was 1,351 of 5,725 characters, and the omitted
middle contained a third finding that would otherwise have been missed — and
that finding was a real defect in a claim about soundness.

See the `subagent-driven-development` skill for the delegation mechanics.
