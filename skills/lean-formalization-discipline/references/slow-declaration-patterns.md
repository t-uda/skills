# Slow declaration patterns

Causes that a measurement (`SKILL.md`, "Slow declarations") may point to, each with the fix to try first. Keep the statement and the default limits unchanged. Confirm a fix in a build that recompiled the module; a log line saying the result was replayed or cached proves nothing.

## Elaboration is fast, the kernel check is slow

**Two spellings of one object under a projection.** The proof term leaves the kernel to compare `(f a).app X` with `(f a).app Y`, where `X` and `Y` are definitionally equal. Comparing `X` with `Y` alone is cheap, but the kernel may unfold `f` first.

- Prove the object equality separately by `rfl`, and transport along it with a lemma proved by `subst` (Mathlib's `NatTrans.congr` has this shape).
- State whatever does not depend on the concrete `f` for arbitrary categories, functors or types, where there is nothing to unfold.

**Reassociation or reindexing left to definitional equality.** `(a ≫ b) ≫ c` against `a ≫ (b ≫ c)`, or `(i + j) + k` against `i + (j + k)`, occurs in a type index under a functor. Each lemma passes alone; a larger term that contains it does not.

- Make the index a free variable with an equality hypothesis, prove the lemma by `subst`, and pass the equality at the use site.
- To check that no conversion is left, mark the definitions involved irreducible in a diagnostic copy and recheck. Include one declaration that must pass and one that must fail.

**One equation between long composites.** Name the intermediate terms with their types, prove one equation per step, then chain them. This also helps when elaboration itself times out on the comparison.

## Elaboration is slow

**Unification with the expected type unfolds a quotient or an instance path.** `exact e` times out in `whnf` although `e` is right. Before raising `maxHeartbeats`:

- give the implicit arguments explicitly (`(R := …) (M := …)`);
- elaborate without the expected type: `exact (e :)`.

## Kernel evaluation (`decide +kernel`) runs out of time or memory

**The definition was written for proofs.** Entries stored as functions are recomputed at every read, and a search repeats its reduction for every candidate.

- Write a second definition for evaluation that computes orders, rows and reduced forms once and stores them. Prove it equal to the reference definition and transfer the theorem.
- Put the evaluated examples in a module that imports only the executable layer; the imports of the proof layer count toward the same memory limit.

**The proof relies on how a library definition unfolds.** Unfolding a library definition by `rfl`, or evaluating a library sort in the kernel, can become slow or fail after a library update. Rewrite with API lemmas until only your own definitions and literals remain, then evaluate.
