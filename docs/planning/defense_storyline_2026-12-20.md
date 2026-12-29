# Doctoral defense: storyline

**Status:** draft for the author, 2026-12-20; updated 2026-12-29 for Papers H, I and J. Not part of the thesis text, so not under the claim registry.
**Sources:** `thesis/*.qmd` on `main` at `ed8ea487` (7 chapters), `pub/fragments/thesis_abstract_en.qmd`,
`docs/context/ACTIVE_CONTEXT.md` (status as of 2026-12-29 on `main`). Papers G, H and I appear only on the
"beyond the thesis" slide, because the thesis does not report them. Paper J publishes the thesis's own
taxonomy (Chapter 5) and supports slide 14, without printing any of its counts.
**Number rule:** every number below is copied from the thesis. On the slides, print only thesis values, so
the committee can find each one in the document.

---

## 1. The one-sentence thesis

> **"SHAP is better than LIME" is not a property of SHAP. It is a property of a tuple: method,
> configuration, feature space, metric and protocol. This thesis builds the machinery that makes such a
> claim defensible, measures it under that machinery, and then maps how far it travels.**

In Spanish, for the opening and the closing slide:

> *Una afirmación del tipo "el explicador X es mejor que Y" no describe al explicador, sino a la tupla
> método–configuración–espacio de características–métrica–protocolo. Esta tesis construye la maquinaria que
> hace defendible esa afirmación, la mide bajo esa maquinaria y delimita hasta dónde se sostiene.*

Every slide answers to that sentence. If a slide doesn't serve it, cut it or move it to backup.

## 2. Why this storyline, rather than "three contributions"

The thesis is written as three parallel contributions (FOM-7, benchmark, taxonomy) plus follow-ups. If you
present it in that order, it sounds like three projects stapled together. The committee will ask what holds
them together.

The stronger story has a **turning point**. The headline result (SHAP beats LIME, d_z = 4.82, 75 of 75
pairs) looks like the end. Then the thesis's own checks show that LIME's near-zero stability (0.014 on
Adult) goes up to 0.748–0.927 on Breast Cancer and German Credit with the same configuration. From that
point the question changes: no longer *which explainer wins*, but *under which conditions a verdict about
explainers holds*. That makes the follow-up studies the payoff of the thesis rather than an appendix. It
also turns the most dangerous committee question ("isn't your main result an artefact of one dataset?")
into something you raised and answered yourself.

## 3. Three-act arc

| Act | Question the audience has | What you give them | Time |
|---|---|---|---|
| **I. The problem** | Why does XAI evaluation need a PhD? | An evaluation crisis: many metrics, few rigorous comparisons, nothing linking experiment → inference → claim, plus regulation that requires verifiable explanations | ~7 min |
| **II. The machinery and the verdict** | Can we produce a defensible verdict? | FOM-7 + benchmark → H1–H3 confirmed with very large effects; taxonomy → Gap 3 → LLM judges fail (P2 negative, replicated) | ~18 min |
| **III. The turn: how far the verdict travels** | Is the verdict about the methods or about the setup? | LIME instability depends on the feature space; four follow-up studies map the scope; selection guide + three reporting rules | ~13 min |
| **Close** | What do I take away? | Three contributions, honest limits, agenda | ~4 min |

About 42 minutes. Adjust to your university's slot; the backup slides absorb questions.

## 4. Slide by slide

Each slide has a **headline that is a claim** (the sentence the committee should remember), not a topic
label. Example: "SHAP is more faithful than LIME in all 75 paired cells", not "H3 results".

### Act I: The problem (slides 1–5)

**1. Title.** Thesis title, name, tutor (Dr. Miguel Herrero Uceda), date.

**2. Hook: an explanation that changes when you ask again.**
Open with one Adult instance explained twice by LIME under the reference configuration: two almost
orthogonal explanations (mean cosine similarity ≈ 0.014 across replicas). Ask: "Which one would you show an
auditor?" Keep the explanation of *why* for Act III. Here it only creates the tension.
*Figure:* two bar charts side by side for the same instance (make it from the EXP2 artefacts).

**3. Why it matters now.** GDPR Art. 22, the EU AI Act (high-risk systems, transparency, traceability),
FDA/EMA governance. Explanation methods are becoming evidence, so their quality has to be verifiable.
One line per regulation, no more.

**4. The evaluation crisis.** 90+ distinct metric constructs (Pawlicki et al., 2024); about 14% of studies
use rigorous quantitative evaluation (Abdul Kadir et al., 2023); out-of-distribution bias in perturbation
metrics; Quantus and OpenXAI standardise *measurement*, but no framework governs the chain from design to
artefact to inference to claim. **That missing chain is the gap of the thesis.**

**5. Research question and plan.**
The question from Chapter 1, verbatim (Spanish), then the map of the thesis (`fig_mapa_tesis_es.png`):
confirmatory core (H1–H3, P1), exploratory P2, post-plan follow-ups. Showing the three tiers here earns
credibility: it signals epistemic discipline before any result.

### Act II: The machinery and the verdict (slides 6–15)

**6. Contribution 1: FOM-7, seven gates.** Freeze protocol → seeded batch runs → artefact integrity audit
→ harmonisation → deterministic inferential export → reproducibility profile → claim-traced reporting.
Headline: **"No inferential claim can be made unless every earlier gate has passed."** The contribution is
the sequential closure, not the seven steps, each of which is known on its own. Say that plainly; the
committee will respect it.

**7. Benchmark design.** UCI Adult; SHAP, LIME, Anchors, DiCE; five model families; five seeds; three sample
sizes; five metrics (faithfulness, stability, parsimony, faithfulness gap, cost); 275 qualified artefacts;
EXP1 calibration kept apart from EXP2 confirmatory runs; stratified sampling by error quadrant. One diagram,
not a table.

**8. The statistical plan was fixed before the data.** Friedman over 15 (model × N) blocks + Nemenyi
(H1, H2); paired two-sided Wilcoxon over 75 cells with Holm correction (H3); CV < 15% for P1. Brief slide,
but it pre-empts "did you choose tests after seeing results?".

**9. H1 and H2: the methods differ, a lot.** Friedman χ²_F = 42.12 (faithfulness), 40.68 (stability); the
targeted SHAP–LIME follow-up is positive in 15 of 15 blocks, p_Holm = 3.05 × 10⁻⁴.
*Figure:* critical-difference diagram or per-method profile.

**10. H3: SHAP vs LIME, quality against cost.** d_z = +4.82 (faithfulness), +3.00 (stability), 75 of 75
pairs positive. **Caution (see section 8): Paper B's revision 1 does not reproduce the stability advantage; keep the headline on faithfulness and present stability as conditional.** LIME pays back in latency: 52–122 ms per instance on logreg, XGBoost and MLP. Headline:
**"SHAP is more faithful and more stable in every paired cell; LIME is the fast option."**

**11. But the average hides the families.** SHAP's mean faithfulness 0.808 reaches ≥ 0.80 only on logreg
(0.946) and SVM (0.882); its stability drops to 0.575 on XGBoost and 0.331 on MLP. TreeSHAP costs 21 ms
per instance on XGBoost; KernelSHAP 54,231 ms on SVM. This slide plants the theme of Act III: **the
verdict is conditional, even inside one dataset.**

**12. P1: is the protocol reproducible? Partly, and the "partly" is informative.** SHAP faithfulness
CV = 0.8%; pooled CV 11.4% (SHAP) and 12.0% (LIME), under 15%. LIME stability CV = 86.2%. The protocol is
stable; what varies is LIME's output. Disclose here that the random-forest model was not kept for part of
the runs, so public artefacts reproduce every model except RF (the paired SHAP–LIME comparison is
unaffected). Saying it yourself is far better than having it found.

**13. Anchors and DiCE answer different questions.** Anchors: IF–THEN rules, coverage down to 76.0% from
non-convergence, 15,564–48,955 ms per instance on non-linear models. DiCE: counterfactual recourse; its low
attribution faithfulness is beside the point, but its cost (mean 28,209 ms) is real. Headline: **"Attribution
metrics don't measure what rules and counterfactuals optimise."** This bridges to the taxonomy.

**14. Contribution 3: a four-axis taxonomy, and the three gaps it exposes.** Evaluation target, evidence
source, quality property, task context. Map the five benchmark metrics onto it and show the empty cells.
Gap 1: proxy ≠ construct. Gap 2: no human-grounded or application-grounded evidence. **Gap 3: semantic
evaluation is growing faster than its validation base.** End on Gap 3: it is the hand-off to the next slide.
Say in one line that the taxonomy is being published on its own (Paper J, AAIR, in preparation), where it is
applied to the two main open evaluation toolkits. Give no counts from Paper J: they are not in the thesis.

**15. Testing Gap 3: can LLM judges replace humans? No.** ICC(1,1) 0.321–0.601 across seven dimensions
(n = 147, three judges); a second panel on the same cases: −0.025 to 0.731 (n = 192); in the primary
condition no dimension reaches 0.75 in either cohort. State that P2 is exploratory and was formulated after
the taxonomy found Gap 3. A negative, replicated result for an instrument the field is rushing to adopt is
one of your strongest messages, so give it its own slide.

### Act III: The turn (slides 16–22)

**16. The turning point: LIME's instability is not LIME's.** On Adult, LIME stability ≈ 0.014. Same
configuration on Breast Cancer and German Credit: 0.748–0.927. On Adult, `kernel_width = 10` raises it to
0.664 at a cost in faithfulness (0.518 → 0.441); `num_samples` 500–2,000 changes nothing. Mechanism: a
108-dimension, mostly binary one-hot space, with Gaussian noise pushing perturbed points off the data
manifold. Headline: **"Instability is a property of the (configuration, feature space) pair, not of the
method."** Return to the hook from slide 2 and resolve it.
Then the pivot line: *"So the real question is not which explainer wins, but where a verdict holds."*

**17. Map of the follow-up studies.** Four probes on the scope of validity, each post-plan and declared as
such: error, explainer, dataset, judge. One diagram with four arrows coming out of the core verdict.

**18. When the model is wrong, explanations are less stable.** 265 runs, 122,529 explained instances.
Stability is lower on misclassified instances for all four explainers; SHAP d_z = −1.36. After adjusting for
the prediction margin, DiCE's deficit almost disappears (β −0.014) but SHAP's remains (β −0.042).
**Reporting rule 1: report quality separately for correct and incorrect predictions.**

**19. SHAP and LIME don't name the same features.** Top-5 Jaccard between SHAP and LIME: 0.393 on Adult
(0.203 between unrelated instances), 0.714 on Breast Cancer. Neither fully reproduces itself on repeat.
**Rule 2: report each explainer's repeatability with any comparison between explainers.**

**20. Across 16 datasets the ranking mostly transfers, except where it shouldn't.** Rank concordance 0.67
(faithfulness gap), 0.88 (stability), 0.79 (parsimony), all p < 0.001; LIME cheapest on 15 of 16; the
LIME–SHAP order is preserved on 13 of the other 15 datasets; the Anchors–DiCE order does not transfer.
EXP3 adds SHAP > Anchors in 12 of 12 paired combinations.
**Rule 3: declare the protocol a ranking depends on before you call it a property of the methods.**

**21. Judges agree, but on the wrong thing.** The agreement LLM judges do reach concerns the method and the
visible form of an explanation, not its correctness. This closes the P2 loop.

**22. What changes and what doesn't.** Reproduce `tbl-seg-sintesis`: every core conclusion stands, each
with its precision. Headline: **"The follow-up studies sharpen the conclusions without overturning any."**

### Close (slides 23–26)

**23. Practical payoff: a selection guide.** `fig_guia_seleccion_es.png`. SHAP when faithfulness or
consistency must be verifiable (check the threshold in your model family); LIME when latency dominates and
explanations won't be compared across runs; Anchors when the IF–THEN form is required and the model is
simple; DiCE when recourse is the goal. Plus the three reporting rules.

**24. Contributions, separated from closest work.** Methodological (FOM-7 vs OpenXAI, Quantus, Canha et al.);
empirical (factorial benchmark with effect sizes and multiplicity control); theoretical (four-axis taxonomy
with admissible inferential scope per metric). One row each, from `tbl-contribucion-separacion`.

**25. Limits and agenda.** One tabular primary dataset; masking and Gaussian operationalisations;
no human-centred evaluation; reference configurations. Turn each into an item from
`tbl-fronteras-generalizacion`: what would extend it. Short, confident, not apologetic.

**26. Closing: return to the sentence of section 1.** Show the opening sentence again. End on the
regulatory implication: under a regime that demands consistent explanations, an explainer's stability
has to be measured in the actual deployment space before it can count as evidence.

### Beyond the thesis (optional slide, after 25 or in backup)

**Publications from this research.** A (RIMI, published), E (AAIR, published 2026-12-16), F (JCSI, accepted,
Vol. 41), B (C&I, revision 1 submitted), C and D (*Tecnología en Marcha*, submitted), G (*Informática y
Sistemas*, in review), H (JCSI, submitted 2026-12-26), J (AAIR, in preparation: the taxonomy of Chapter 5).
**Work after the thesis that extends Act III:**
- *Do faithfulness metrics agree?* (in review): seven faithfulness metrics broadly agree on rankings of
  explainers but only weakly on individual explanations. **The metric is part of the tuple.**
- *How many samples are enough?* (submitted to JCSI, 2026-12-26): library defaults for KernelSHAP and LIME
  budgets silently cap quality. **The configuration is part of the tuple.**
- *Same accuracy, different explanation?* (Paper I, planned; analysis plan prespecified 2026-12-28, no
  confirmatory run yet): does retraining a model of the same accuracy change its explanations, separately
  from the explainer's own noise? **The trained model instance is part of the tuple.** Present it as a
  question, not a result.

Present these only as follow-on work, without numbers: none is in the thesis, H has no review decision yet
and I has no results.
They show the thesis opened a research line. Before the deposit, also check item 6 of
`ACTIVE_CONTEXT.md` (prior-publication policies, Paper E's CC BY-NC licence).

## 5. Backup slides: anticipated committee questions

| Likely question | Answer, with where it sits in the thesis |
|---|---|
| "One dataset: isn't the main result Adult-specific?" | You raised it yourself (slide 16). EXP3 (12/12) and the 16-dataset transfer study scope it: order transfers, magnitudes are Adult-specific (Ch. 7 `sec-fronteras`, Ch. 6) |
| "Was LIME configured unfairly?" | `num_samples` sweep rules out convergence; `kernel_width` < 3.0 degenerates in 108-D; 10.0 trades faithfulness for stability (Appendix C, `tbl-appendix-lime-kw-sensitivity`) |
| "Does masking favour SHAP?" | Disclosed: correlated features + independent masking go out of distribution; part of the gap may be differential sensitivity (Ch. 7 `sec-limitaciones`) |
| "P2 and the follow-ups were post hoc: aren't you p-hacking?" | Declared as exploratory/post-plan in Ch. 1 and Ch. 6; none changes H1–H3 or P1; that declaration is gate 7 of FOM-7 applied to your own thesis |
| "P1 was only partly confirmed: does the protocol work?" | Protocol variance is low (CV 0.8% to 12.0%); the 86.2% is LIME's output, not protocol noise |
| "Why not humans instead of LLM judges?" | Gap 2 is about coverage, closed by user studies (future work 2); P2 shows the automated shortcut isn't reliable yet, which strengthens the case for human studies |
| "What is genuinely new in FOM-7?" | Sequential closure with failure criteria and claim traceability, which OpenXAI/Quantus don't regulate and Canha et al. state only as principles (`tbl-contribucion-separacion`) |
| "Can I reproduce it?" | Public code and Zenodo archives; every model except RF reproduces from public artefacts (say this plainly) |
| "Why Friedman over 15 blocks and not instance level?" | To avoid pseudo-replication: blocks are (model, N), runs are the observations, and instances are never the inferential unit; the paired study uses the 75 (model, seed, N) cells (Ch. 3, "Jerarquía de análisis y unidad inferencial", `fig-unidades-analisis`) |
| "The taxonomy has not been peer reviewed: how was it built, and why these four axes?" | Built as a structured narrative review, not PRISMA (Ch. 5 `sec-taxonomia-metodo`); it has already produced a testable prediction (Gap 3), tested in the LLM-judge study. It is being submitted on its own (Paper J, AAIR), applied to Quantus and OpenXAI; say so without giving its counts |
| "Anchors coverage 76%: biased comparison?" | Coverage loss from non-convergence is reported (Ch. 3 `sec-cobertura`); the 8.3% missing data was analysed for impact |

## 6. Presentation craft

- **Headline = claim.** Every slide title is a full sentence the committee could repeat.
- **One number per slide** in large type; the rest in the figure or the backup.
- **Reuse thesis figures** (29 exist): `fig_mapa_tesis_es`, `fig_seg_error_es`, `fig_guia_seleccion_es`
  and the Ch. 4 visualisations. Same numbers, same visuals, no new values to defend.
- **Signal the status of each result** with one consistent marker: confirmatory / exploratory / post-plan.
  It shows the discipline FOM-7 argues for.
- **Recurring visual:** the tuple (method · configuration · feature space · metric · protocol), shown
  empty on slide 2 and filled in as each act adds an element.
- **Language:** the thesis is in Spanish, so the slides probably will be too. Keep study names functional
  (*Estudio Omnibus Multimétrico*, *Estudio Pareado LIME–SHAP*, ...) as in the thesis, not paper letters.

## 7. Next steps

1. Author: agree or change the one-sentence thesis (section 1); everything else follows from it.
2. Confirm the slot length and language with the university.
3. Build the deck (Spanish slide titles from the headlines above), then a dry run timed against section 3.

## 8. How the ten papers map to the storyline

| Paper | Status (2026-12-29) | Where it sits | Slides | Element of the tuple it supports |
|---|---|---|---|---|
| **A**: framework, operation protocol, multi-metric benchmark | Published (RIMI) | Act II core: FOM-7, EXP1/EXP2, Friedman for H1/H2 (χ² 42.12, 40.68), 275 analysable runs, caveats | 4, 6–9, 12, 13 | Protocol |
| **B**: *When does SHAP outperform LIME?* | Revision 1 submitted (C&I) | Act II H3, then the turn of Act III | 10, 11, 16 | Method × configuration × feature space |
| **C**: LLM judges, two panels | Submitted | Act II, Gap 3 / P2; Act III judges agree on method and form | 15, 21 | Instrument |
| **D**: explanations when the model is wrong | Submitted | Act III, error | 18 | Data regime (correct vs wrong predictions) |
| **E**: SHAP–LIME agreement per instance | Published (AAIR) | Act III, explainer | 19 | Method |
| **F**: dataset dependence, 16 datasets | Accepted (JCSI, Vol. 41) | Act III, dataset | 20 | Feature space / dataset |
| **G**: do faithfulness metrics agree? | In review (*Informática y Sistemas*) | Beyond the thesis | optional | Metric |
| **H**: how many samples are enough? | Submitted 2026-12-26 (JCSI 11066) | Beyond the thesis | optional | Configuration (budget, library defaults) |
| **I**: same accuracy, different explanation? | Planning; plan prespecified 2026-12-28, no confirmatory run; venue open | Beyond the thesis (proposed later for the follow-up chapter, ADR-0025) | optional | Trained model instance (seed, training sample) |
| **J**: four-axis taxonomy of evaluation metrics | Planning; manuscript draft 0 for AAIR; second coder pending | Act II, contribution 3 | 14, backup | None: it maps the metric axis itself (which question each metric answers) |

**What this shows.** Each paper isolates one element of the tuple in the one-sentence thesis, so the
publication list reads as the storyline itself: A builds the protocol, B produces the verdict and
finds it is conditional, C tests the instrument, and D, E, F, G, H and I each vary one element. J is the
exception: it publishes the map (the taxonomy) that says which question each metric of the tuple answers.

**Gaps and risks:**

1. **Paper B revision 1 versus the thesis (the main risk).** The revised abstract (cohort B2, one
   recorded host) reports SHAP's fidelity lead in all 25 model-seed cells on Adult, but *its stability
   advantage over LIME and Anchors is not significant*, and LIME is the more stable explainer on six
   further datasets and on Adult with category-preserving noise or a wider kernel. The thesis still
   prints H3 stability d_z = 3.00 (75 of 75) from EXP2. The reconciliation of 2026-11-23/24 kept Paper B's
   revision-1 numbers out of the thesis on purpose. A committee member who has read Paper B will ask.
   Options for the author and tutor (decision not taken here): (a) keep the thesis as is and say at the
   defense that a later re-run with stricter provenance confirms the faithfulness lead and makes the
   stability result conditional, which is the argument of Act III; (b) add a disclosed paragraph to Ch. 6
   or Ch. 7 before deposit. Either way, slide 10 should lead with faithfulness.
2. **The taxonomy is not yet peer reviewed.** It is defended from Chapter 5, and Paper J (AAIR, in
   preparation) now publishes it on its own. Expect questions on how it was built (`sec-taxonomia-metodo`).
   Paper J's method (a coding of the two toolkits with a codebook and a second coder) differs from the
   thesis's narrative review; if asked, say the paper extends and tests the chapter, it does not replace it.
   Its counts are not in the thesis: do not print them.
3. **G, H and I are not in the thesis.** Present them only as later work, without numbers. Whether G, H
   or I enter the thesis before deposit is open (ADR-0025, point 6; `ACTIVE_CONTEXT.md` item 13); if one
   does, it moves from "beyond the thesis" into Act III, and this table changes.
4. **Prior publication** (`ACTIVE_CONTEXT.md` item 6): the thesis carries results of B, C, D and F while
   they are under review, and E is CC BY-NC 4.0. Check before deposit.

Note: `publications/book_chapters/2026_cifie_xai_fom7/` already holds three narrative documents
(`STORY_PhD_NARRATIVE_BEGINNER`, `_INTERMIDIATE`, `_PhD`) that explain the research at three levels; they
can feed the speaker notes.
