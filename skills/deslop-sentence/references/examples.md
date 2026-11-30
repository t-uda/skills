# Worked examples

The repairs below illustrate distinct checks. The cited cases document observed failures; suggested alternative wording and constructed controls are labeled separately.

## Observed cases

### The thing being moved and its destination

“Reeb ordering の定義を共通部品に置く” → “Reeb ordering の定義のスライド部品を，共通部品置き場 `modules/lean-reeb-gap` に置く” (adapted from [the original correction](https://github.com/t-uda/skills/issues/210#issuecomment-7275514376)). The noun at the head is a slide component, and the identifier names a directory. Adding the two roles matters more than shortening the chain of の.

### What was optional, and what was strengthened

“任意の強化 1 命題が残った” → “受け入れ条件に含まれない命題が 1 つ，未証明で残った．” If the logical relationship matters, identify the earlier proposition and state that the remaining proposition implies it, after checking the source. In the original report, the parenthesis described the remaining proposition but left its relation to the earlier proposition implicit. “任意の” also invited a quantifier reading. See [the recorded correction](https://github.com/t-uda/skills/issues/210#issuecomment-7275295669).

### What changes: a quantity or its representation

“モデル A の分が縮む” → “モデル A のトークン使用量が減った” for the measured quantity, or “モデル A のトークン使用量を示すバーが短くなった” for the graphical mark. These are alternative repairs for different intended claims. For “localhost の指摘,” replace the ambiguous relationship with the relevant condition and symptom: “localhost で開くと質問を送信できない，というレビュー指摘.” See [the adapted cases](https://github.com/t-uda/skills/issues/210#issuecomment-7275188486).

### When to remove the claim

A figure caption's “the same data points” can imply identity of mathematical objects where the correspondence exists only between drawn marks. If the caption only needs to contrast the three settings, say what each panel depicts and drop the identity claim. See [the adapted figure case](https://github.com/t-uda/skills/issues/210#issuecomment-7275188486).

### Which variable or object is involved

“点別曲線の畳み込み形” hides the distinction between the curves being convolved and the time at which the result is evaluated; state each role. “第三スロット Galerkin 辺” does not name the object with a third argument: identify the trilinear form and the restriction of its third argument to the Galerkin test space. See [convolution](https://github.com/uda-lab/leray-hopf-notes/pull/57) and [Galerkin restriction](https://github.com/uda-lab/leray-hopf-notes/pull/58).

## Constructed controls

- Leave “この補題の強化として” as written when the preceding sentence already identifies the lemma and the relationship is supported.
- Leave “翌月は減った” when the preceding sentence makes one measure the unmistakable subject. In a standalone caption with competing measures and no disambiguating label, name the measure.
- If a sentence asserts that two technical expressions are synonymous, restoring an omitted phrase cannot validate that assertion; verify it against the appropriate terminology or semantic source.
