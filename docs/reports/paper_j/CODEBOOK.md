# Paper J: codebook, draft 0

**Date:** 2026-12-28. **Status:** draft 0 for the author; not frozen. It is frozen only after the pilot
and the agreement check of `ANALYSIS_PLAN.md` (WP2). Categories marked **(thesis)** are those of
Chapter 5 (`thesis/capitulo-5-taxonomia.qmd`, `sec-taxonomia-ejes`); those marked **(proposed)** are
additions, and each needs the author's decision (ADR-0026, point 4: no change reaches the thesis
without it).

## 1. Why the codebook adds categories

Chapter 5 defines closed lists for the four axes (five targets, four evidence sources, six properties,
four contexts), but its own matrix (`tbl-taxonomia-ampliada`) uses values that are not in those lists:

| Axis | Values in the matrix that the axis list lacks |
| --- | --- |
| Target | Aceptabilidad humana, Soporte cognitivo, Experiencia de uso, Cambio de resultado, Factibilidad de cambio, Relación explicación-dominio, Comparación entre subgrupos |
| Evidence source | Comparación modelo-explicador, Conteo, Tiempo/recurso, Reglas de dominio, Modelo causal/experto, Métrica estratificada |
| Property | Plausibility, Comprehensibility, Usefulness, Validity, Actionability, Causal alignment; "Relevancia causal local" (an axis-1 target) appears as a property |
| Context | Recourse, Producción, Alto riesgo, Comunicación, Aplicación, Interfaces |

A codebook needs closed lists, so these values are either mapped onto a thesis category or added as a
proposed category below. Coding the Quantus and OpenXAI metrics (`inventory/`) added two more needs:
model-randomisation tests and axiomatic tests fit no thesis target.

## 2. Unit of coding

- **One construct = one operationalisation** of a metric: what is computed, from what, on what object.
  A paper can contribute several constructs.
- Two implementations of the same operationalisation are one construct (for example Quantus
  `RelativeInputStability` and OpenXAI `RIS`); the second is recorded with `same_construct_as`.
- A metric name with more than one reading is split. Example from Chapter 5: *fidelity* as agreement
  between a surrogate and the model, as prediction change under masking, or as a faithfulness proxy.

## 3. Axis 1: evaluation target (what the metric interrogates). One code.

| Code | Category | Definition | Include when | Example |
| --- | --- | --- | --- | --- |
| T1 | Local representativeness (thesis) | Agreement between the explanation's scores and the model's behaviour around the instance | The score is a correlation or error between attribution values and output changes | Faithfulness correlation |
| T2 | Consistency under perturbation (thesis) | Similarity of explanations for similar inputs | The explanation is recomputed for perturbed inputs and compared | Max-sensitivity, Lipschitz estimate |
| T3 | Explanatory compactness (thesis) | Size or concentration of the explanation | Computed from the explanation alone | Sparseness, complexity |
| T4 | Local causal relevance (thesis) | Output change when the features the explanation selects or ranks are acted on | Features are removed, kept or perturbed in the order or selection the explanation gives | Deletion curves, PGI, the thesis faithfulness gap |
| T5 | Operational efficiency (thesis) | Cost of producing the explanation | Time, memory or model queries | Wall time per instance |
| T6 | Correspondence with a reference (proposed) | Match between the explanation and a known reference | A ground truth, annotation mask, causal model or domain rule is the comparator | Pointing game, OpenXAI FA; Chapter 5's "Relación explicación-dominio" |
| T7 | Dependence on the model (proposed) | Whether the explanation changes when the model changes | The model or the explained output is randomised | MPRT, random logit |
| T8 | Conformity with an axiom (proposed) | Whether the explanation satisfies a formal property | The metric tests an axiom (completeness, dummy, invariance) | Completeness |
| T9 | Human reception (proposed) | How people perceive or use the explanation | Measured on people | Plausibility, comprehensibility, satisfaction; Chapter 5's three human targets |
| T10 | Recourse outcome (proposed) | Whether a suggested change alters the prediction and can be carried out | Counterfactual or recourse output | Counterfactual validity, actionability |

**Decision rule T1 versus T4.** Correlation or error between attribution values and output change over
many interventions: T1. Output change when acting on features in the explanation's order or selection:
T4. Subgroup comparison is not a target: it is modifier S on the base metric (section 4).

## 4. Axis 2: evidence source (what operation produces the signal). One code, plus modifiers.

| Code | Category | Definition | Example |
| --- | --- | --- | --- |
| E1 | Feature intervention (thesis: masking) | Features are removed, replaced (baseline, imputation) or perturbed, and the **model output** is measured | Faithfulness estimate, ROAD, PGI, infidelity |
| E2 | Input perturbation (thesis) | The input is perturbed and the **explanation** is recomputed and compared | Avg-sensitivity, continuity |
| E3 | External reference (thesis: ground truth, broadened) | Comparison with a ground truth, annotation, causal model or domain rule | Relevance mass accuracy, OpenXAI ground-truth metrics |
| E4 | User study (thesis) | Responses or performance of people | Comprehension test |
| E5 | Explanation-only computation (proposed) | Computed from the explanation, no model query | Gini sparseness, rule length |
| E6 | Resource measurement (proposed) | Time, memory, number of model calls | Wall time |
| E7 | Model intervention (proposed) | Model parameters or the explained output are randomised | MPRT |
| E8 | Automated judge (proposed) | A model (for example an LLM) rates the explanation | LLM-as-a-judge scores; the object of Gap 3 |
| E9 | Cross-instance comparison (proposed; adopted for Paper J by the author, 2026-12-28) | Different instances are compared: those with the same or similar explanations should share the **prediction**. No feature is acted on and no explanation is recomputed for a perturbed input | Quantus `Sufficiency`, `Consistency` |

**Decision rule E1 versus E2.** What is measured after the change? The model output: E1. A recomputed
explanation: E2.

**Decision rule E2 versus E9.** Explanations of an input and its perturbed copy are compared: E2.
Predictions of different instances are compared, given that their explanations agree: E9.

**Modifiers:** `R` the model is retrained after removal (ROAR); `D` distribution-aware replacement
(imputation that limits out-of-distribution inputs); `S` stratified by subgroup (fairness).

E9 was the open item of this section; see the change log (section 11).

## 5. Axis 3: quality property (what quality the score is taken to show). One code.

| Code | Category | Source |
| --- | --- | --- |
| P1 | Faithfulness | thesis |
| P2 | Robustness / stability | thesis (Chapter 5's matrix separates robustness and stability; kept as one code with the note) |
| P3 | Simplicity | thesis |
| P4 | Completeness | thesis |
| P5 | Efficiency | thesis |
| P6 | Fairness of explanation quality | thesis (used with modifier S) |
| P7 | Correctness against a reference | proposed (localisation and ground-truth agreement) |
| P8 | Model sensitivity | proposed (randomisation tests) |
| P9 | Plausibility / comprehensibility | proposed, from Chapter 5's matrix |
| P10 | Usefulness | proposed, from Chapter 5's matrix |
| P11 | Counterfactual validity | proposed, from Chapter 5's matrix |
| P12 | Actionability | proposed, from Chapter 5's matrix |
| P13 | Causal alignment | proposed, from Chapter 5's matrix |

"Relevancia causal local" is an axis-1 target (T4), not a property; a T4 metric is coded P1.

## 6. Axis 4: task context. Coded from the source, not inferred.

| Code | Category | Source |
| --- | --- | --- |
| C1 | Audit and regulatory compliance | thesis |
| C2 | Real-time inference | thesis |
| C3 | End-user support | thesis |
| C4 | Model diagnosis and debugging | thesis |
| C5 | Recourse | proposed (matrix: Recourse) |
| C6 | Method benchmarking | proposed |
| C0 | Not stated | |

Rule: code the context(s) the **original source** declares (several allowed); C0 if none. Chapter 5's
"Producción" maps to C2, "Alto riesgo" to C1, "Interfaces" and "Comunicación" to C3, "Aplicación" to
C3 or C4 by what the source says. A suite's own purpose is C6; the source's declared context is coded
in WP3 from the original paper.

## 7. Admissible inferential scope. One code, tied to the target.

| Code | Claim the metric admits | What it does not establish |
| --- | --- | --- |
| S1 | Agreement with model behaviour under the declared operator (T1) | That the explanation is correct outside that operator |
| S2 | Output changes as predicted when the selected features are acted on, under the declared operator (T4) | Causal effects in the world; robustness to out-of-distribution inputs unless modifier D |
| S3 | Match with the reference (T6) | More than the reference's own validity (a synthetic truth or a linear model's coefficients) |
| S4 | Explanations are similar under the declared perturbations (T2) | Correctness: a constant explanation is perfectly stable |
| S5 | Size or concentration of the artefact (T3) | Anything about the model or about human understanding |
| S6 | Feasibility on the declared hardware and settings (T5) | Quality |
| S7 | The explanation depends on the model (T7) | Faithfulness: passing is necessary, not sufficient |
| S8 | Conformity with the axiom (T8) | Faithfulness in general: an axiom is a necessary condition |
| S9 | The observed effect for the studied people and task (T9) | Other users, tasks or settings |
| S10 | The alternative changes the prediction or is feasible under the declared constraints (T10) | Feasibility for the person without domain validation |

## 8. Auxiliary attributes (recorded, not axes)

- **Object:** A attribution, R rule, C counterfactual, X example, K concept.
- **Model access:** N none (explanation and reference only), B black-box queries, W white-box
  (parameters or internals), T retraining.
- **Modality as implemented:** tabular, image, text, any.

## 9. Worked examples: the thesis benchmark metrics

| Metric | Target | Evidence | Property | Scope |
| --- | --- | --- | --- | --- |
| Fidelity F | T1 | E1 | P1 | S1 |
| Stability S | T2 | E2 | P2 | S4 |
| Parsimony P | T3 | E5 | P3 | S5 |
| Faithfulness gap Δk | T4 | E1 | P1 | S2 |
| Cost C | T5 | E6 | P5 | S6 |

These agree with `tbl-taxonomia-benchmark` except in wording: E5 and E6 replace "conteo" and "tiempo",
and Δk takes property P1.

## 10. Rules for hard cases

1. Code from the definition in the source, not from the metric's name or the suite's folder.
2. Dominant use when a construct admits two codes; the other reading goes in `ambiguity`.
3. A construct that fits no category is coded with `?` and flagged; three such constructs, or one that
   a whole family shares, trigger a dated codebook change.
4. Every codebook change is listed with the constructs that caused it, for the paper and for the
   thesis decision.

## 11. Change log (section 10, rule 4)

| Date | Change | Constructs that caused it | Decided by |
| --- | --- | --- | --- |
| 2026-12-28 | E9, cross-instance comparison, added to axis 2, with the rule E2 versus E9 | Quantus `Sufficiency` (Q18), `Consistency` (Q32) | Author. Applies to Paper J only; the thesis is unchanged (ADR-0026, point 4) |
