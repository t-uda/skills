---
name: deslop-sentence
description: Use by default when writing, revising, or reviewing human-facing prose. Check that the wording conveys the intended meaning.
---

# Deslop Sentence

“Put the definition in the shared component” → “Put the slide component for the definition in the shared components directory.” The item being placed is a slide component, not a mathematical definition; the destination is a directory, not another component.

Apply this check during drafting, revision, summaries, and relays, including human-readable agent briefs and handoffs. Do not wait to notice a problem or treat upstream wording as authoritative. Scale the check to the text: a short reply needs a quick pass, not a separate report.

1. **Read the literal skeleton.** For an important or suspect sentence, briefly write down the subject, predicate, and objects as written. Set aside reasons and parenthetical explanations initially; then inspect their actual attachment. Do not supply absent words in this first pass. Check that the noun denotes the kind of thing the verb acts on. Use familiar technical readings from the intended reader's field. For an identifier, name its kind if the distinction matters: a directory, a file, a command, or a component.
2. **Account for each necessary argument.** Treat relation and operation nouns like predicates: a restriction of what to where, a comparison of what by which measure, or a strengthening of which result. A modifier does not supply an argument just because it occupies the same grammatical position. Ask where the reader gets each argument: from the sentence or associated figure, from unambiguous context available at the point of entry, or only from the writer's records. The last category is not available reader context. Check the intended meaning against the source and flag unresolved ambiguity rather than guessing.
3. **Repair the smallest mismatch.** Restore the necessary noun, argument, or modifier; use the verb that describes the actual operation; make the attachment explicit; or split the sentence. If a compressed label conflates two claims, state those claims directly. Drop a claim if it is unnecessary to the passage and can be removed without changing what the passage needs to assert. In summaries and handoffs, check the rewritten sentence rather than copying a shorthand diagnosis.
4. **Re-read where the audience enters.** Remove proposed additions that would not change the reader's interpretation. Keep established terms and ordinary ellipsis when the required roles are natural and unambiguous in the actual context. A standalone caption, excerpt, or option does not necessarily inherit the preceding prose. Keep a necessary linker such as Japanese の; count the distinctions it carries, not the number of occurrences.

For more examples of missing heads, relation arguments, and acceptable shorthand, see [worked examples](references/examples.md).

When reporting a review finding, give the wording, the actual misleading reading, and the smallest supported repair. Do not print the internal audit in the finished prose.

Use `deslop-caveat` for whether a qualification changes the claim or the reader's action, `deslop-prose` for rhetorical and structural residue in near-final prose, and `exposition-flow` for placement of prerequisites. Use `math-semantic-preservation` to verify a mathematical rewrite against its source, and `wabun-math-terminology` to establish Japanese mathematical terms. This skill's check is whether the words express the intended claim, not whether that claim is true or a translation is established.
