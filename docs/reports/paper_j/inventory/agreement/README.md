# Paper J: second-coder agreement check (ANALYSIS_PLAN, section 5, option A)

**Status:** packet ready, 2026-12-28. Not yet sent.

| File | For | Content |
| --- | --- | --- |
| `coder_packet/coding_sheet.xlsx` | the coder | 20 blinded items (C01 to C20): what each metric computes, the toolkit's documentation and references; yellow cells for Target, Evidence, Modifier, Property, Confidence, Comment; a Codebook sheet with rules and worked examples |
| `coder_packet/CODER_INSTRUCTIONS.md` / `.docx` | the coder | The task, the rules, what not to do, time (about 3 to 5 minutes per item) |
| `sample_key.csv` | the author only | Item to construct, stratum, seed. **Do not send.** |

**Sample.** 20 of the 45 constructs (44%), drawn at random within each of the author's target codes so
that every target in use appears at least once (seed 20261228; `scripts/paper_j_agreement.py packet`).
The plan's example of 20% (9 constructs) would leave kappa too unstable to judge against 0.60.
The sheet carries no codes and no toolkit category (rule: code from the definition, not the name or
folder). Descriptions that named a code in the coding notes were replaced by neutral ones.

**Blinding.** The repository is public and holds the author's codes. Ask the coder not to open it
before finishing (the instructions say so), and send only the `coder_packet/` folder.

**Change after the packet was drawn.** Q32 `Consistency` is item C05. The author changed its property
from P2 to P1 on 2026-12-28, after the packet was made and after a filled sheet was already in the
working folder. `score` compares with the current coding (P1); the code when the packet was drawn was
P2. Report the property axis against P2 for this item, or disclose the change.

**When the sheet comes back:** save it over `coder_packet/coding_sheet.xlsx`, then run

```
python scripts/paper_j_agreement.py score
```

It writes `agreement_results.md` (agreement and Cohen's kappa per axis, threshold 0.60) and
`agreement_disagreements.csv`. Resolve each disagreement, record any codebook change in
`../../CODEBOOK.md` (section 11), and the manuscript's pending sentences in sections 3.5 and
Limitations can then be filled.
