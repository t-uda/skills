# Slow declaration patterns

Match the measured symptom, then try the fix under the original statement and default limits. Confirm it in a build that recompiled the module, not one that replayed a cached result.

- **Fast elaboration, slow kernel check.** The proof term leaves the kernel to identify two spellings of one object inside a larger term: `(f a).app X` against `(f a).app Y`, or two bracketings of a composite in a type index. It may unfold `f` before it compares the parts. State the small equality on its own, with free variables and an equality hypothesis, prove it by `subst`, and pass it at the use site (Mathlib's `NatTrans.congr` has this shape). Split an equation between long composites into typed steps.
- **`exact e` times out in `whnf` although `e` is right.** Unification with the expected type unfolds a quotient or an instance path. Give the implicit arguments explicitly, or elaborate without the expected type, `exact (e :)`, before raising `maxHeartbeats`.
- **`decide +kernel` runs out of time or memory.** The definition was written for proofs and recomputes its data at every read. Evaluate a second definition that computes and stores the data once, prove it equal to the first, and keep the evaluated examples in a module that imports only the executable layer.
