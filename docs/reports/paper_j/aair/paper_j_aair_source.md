% Paper J, edition for Advances in Artificial Intelligence Research (AAIR).
% SOURCE FILE. Read by docs/reports/paper_j/aair/scripts/build_paper_j_aair.py, which replaces every
% double-angle placeholder with a value computed from ../inventory/*.csv, numbers the citations,
% tables and figures, writes paper_j_aair_resolved.md, generated/claims_paper_j.toml and the Word
% manuscript in the AAIR layout. Do not type a count by hand.
%
% Markup: "# " section, "## " subsection, "- " bullet, [@key; @key] citations, @tbl:id and @fig:id
% cross-references, **bold**, *italic*, {{PENDING: ...}} highlighted text for the author.
% [[named:...]] and [[blind:...]]: text of the copy with the author's name and of the blinded copy.
% Status: DRAFT 0 (2026-12-28), written for the author's review; not submitted.

@title: Which Question Does an Explanation Metric Answer? A Four-Axis Taxonomy of Evaluation Metrics for Post-Hoc Explanations, Applied to Two Evaluation Toolkits

% Turkish title: machine-assisted translation, to be checked; the cover letter asks the editorial
% office to correct it if needed (as for Paper E).
@titletr: Bir Açıklama Metriği Hangi Soruyu Yanıtlar? Sonradan Açıklamalar için Değerlendirme Metriklerinin Dört Eksenli Bir Taksonomisi ve İki Değerlendirme Araç Setine Uygulanması

@abstract
Evaluation metrics for post-hoc explanations are now computed with a few lines of code, but a
metric's name rarely says what the metric tests, which operation produces the evidence, or which
claim the score supports. This study proposes a four-axis taxonomy for such metrics (evaluation
target, evidence source, quality property and task context), pairs each target with the claim it
admits, and turns the taxonomy into a codebook of ordered yes/no questions, from which the codes are
derived by rule. The codebook was applied to every metric implemented in two open toolkits, Quantus
and OpenXAI. The <<n_impl>> implementations reduce to <<n_cons>> constructs, of which only
<<n_initial_ok>> fitted the categories first derived from the literature on the first three axes. By
the use their sources declare, <<n_C6>> constructs serve to evaluate or compare explanation methods,
<<n_C4>> to inspect a model, and none to support audit, real-time use or recourse. No construct
measures cost, human reception or recourse, and none relies on a user study or an automated judge.
Constructs under one toolkit category, such as faithfulness, answer different questions. A reporting
checklist is proposed, so that a score is stated with its operator and the claim it admits. The
coding was assisted by a language model, and its agreement with independent coders remains to be
measured.
@end

@keywords: Explainable artificial intelligence; evaluation metrics; taxonomy; faithfulness; robustness; benchmarking.

# 1. Introduction

Post-hoc explanation methods attribute a model's prediction to its input features, select rules that
hold around an instance, or propose counterfactual changes. Whether such an explanation is any good
is decided, in most studies, by quantitative metrics computed without human participants
[@nauta2023; @canha2025]. The number of these metrics has grown quickly, and open toolkits now make
dozens of them available through a common interface [@hedstrom2023; @agarwal2022; @sithakoul2024].
A study can report faithfulness, robustness and complexity scores for several explainers in an
afternoon.

That convenience has a cost. Metrics that carry the same name are not interchangeable: fidelity
metrics give different verdicts for the same explanation [@mironicolau2025], operationalisations
of faithfulness disagree with one another [@shanklin2026; @zaman2025], rankings of explainers
change with the evaluation setting [@duan2024; @klein2024], and quantitative measures for visual
explanations are not coherent with each other [@vandersmissen2024], nor aligned with subjective
evaluation measures [@kares2027]. Perturbation-based scores depend on the replacement value, the
data distribution and the model [@edin2025; @nieradzik2024; @simic2025; @ababneh2026], and for
moderately rich model classes, complete and linear attribution methods such as SHAP can provably
fail to improve on random guessing when used to infer model behaviour [@bilodeau2024]. When the evaluation of explanations is described as
a field "in trouble", limited and inconsistent evaluation is one of the reasons given
[@weber2024; @longo2024].

Part of the problem is a reporting gap. A score called *faithfulness* may come from removing
features and measuring the change in the output, from correlating attribution values with output
changes over random subsets, both of which Quantus lists under faithfulness [@hedstrom2023], or from
comparing the explanation with a known ground truth, which OpenXAI calls ground-truth faithfulness
[@agarwal2022]. Each operation supports a different claim, and none of them supports a claim about human understanding.
Existing taxonomies organise the field by evaluation level [@doshivelez2017], by desirable property
[@nauta2023], by method and concept [@schwalbe2023] or by metric family
[@abdulkadir2023; @pawlicki2024], but they do not tie each metric to the operation that produces its
evidence and to the claim that evidence can carry. The context of use, which decides which property
matters, is usually left implicit [@bhattacharya2024; @velmurugan2025].

A small example shows the consequence. Let a credit score be 10 max(income, savings) + 3 (no late
payments), with every feature equal to 1 and removal setting a feature to 0. Explanation A gives the
exact Shapley values, <<ex_expl_a>>; explanation B gives <<ex_expl_b>>. Removing the feature ranked first
favours B: the output falls by <<ex_drop_b>>, whereas under A it does not change, because savings
replaces income. Correlating summed attributions with output changes over all subsets favours A
(<<ex_corr_a>> against <<ex_corr_b>>). Comparing the two top-ranked features with a reference that names
income and savings also favours A. Each result is correct, but "more faithful" without the operation is
not a claim that a reader can interpret.

The question that motivates this study is therefore what a given metric score shows about an
explanation, and what it does not show. This study proposes a four-axis taxonomy of evaluation metrics
for post-hoc explanations: the
*evaluation target* (what the metric interrogates), the *evidence source* (which operation produces
the signal), the *quality property* (which quality the score is taken to show) and the *task
context* (for which use the property matters). Each target is paired with an *admissible scope*:
the claim a score on that target can support, and what it does not establish. The taxonomy is
turned into a codebook of closed categories and ordered yes/no questions, and the codebook is applied to
every metric implemented in two widely used open toolkits. The research questions (RQ) are:

- **RQ1.** Can every metric implemented in the two toolkits be placed on the four axes with closed categories, and which categories does that require?
- **RQ2.** Which categories do the toolkits cover, which do they leave empty, and for which use were their metrics introduced?
- **RQ3.** Which claim does each class of metric admit, and where do the toolkits' own labels obscure it?

The contributions are: (i) the four-axis taxonomy with admissible scopes; (ii) a codebook with
closed categories and ordered questions that derive the codes, and a record of the
categories that coding forced; (iii) a coded inventory of the <<n_impl>> metric implementations of
Quantus and OpenXAI at pinned versions, released with the script that builds it; and (iv) a
reporting checklist for studies that use these metrics.

# 2. Related Work

**Levels and properties of evaluation.** Doshi-Velez and Kim [@doshivelez2017] separated
application-grounded, human-grounded and functionally-grounded evaluation, a distinction that most
later work keeps. Mohseni et al. [@mohseni2021] related evaluation measures to the goals of
different user groups. Nauta et al. [@nauta2023] organised quantitative evaluation around twelve conceptual
properties and found that evaluation with anecdotal evidence remained common. Schwalbe and Finzel [@schwalbe2023] built a taxonomy of methods and concepts
from a survey of surveys. Rong et al. [@rong2024] surveyed user studies of explanations and the
measures they use. These works classify *what* is evaluated; they do not tie a metric to the
operation that produces its evidence.

**Reviews and taxonomies of metrics.** Abdul Kadir et al. [@abdulkadir2023] proposed a taxonomy of
evaluation metrics with practical applications. Pawlicki et al. [@pawlicki2024] examined whether the
many metrics in use are all necessary and found considerable conceptual overlap. Canha et al.
[@canha2025] reviewed functionally-grounded evaluation and proposed a benchmark framework;
Bhattacharya and Verbert [@bhattacharya2024] argued for evaluating several dimensions of
explainability at once; Velmurugan et al. [@velmurugan2025] derived guidelines for
functionally-grounded evaluation on tabular data. Bommer et al. [@bommer2024] used a set of
properties to guide the choice of an explanation method in climate science. None of these works
attaches to each metric the claim it can support, and none audits what the toolkits that the field
uses actually implement.

**Evaluating the metrics.** A growing literature evaluates the metrics themselves. Fidelity metrics
can disagree on the same explanation [@mironicolau2025]; faithfulness criteria rest on different
assumptions and need not agree [@shanklin2026]; meta-evaluation with explanations of known
faithfulness exposes weak metrics [@zaman2025]; area-under-perturbation-curve scores mislead when
compared across models [@edin2025]; and metrics can be manipulated adversarially [@chowdhury2024].
Rankings change with the evaluation setting [@duan2024; @klein2024; @fresz2024], removal-based scores
suffer from out-of-distribution inputs [@nieradzik2024], and the choice of perturbation shapes the
verdict [@simic2025; @ababneh2026]. Ground truth from interpretable or synthetic models avoids
blaming the explainer for the model [@rahnama2024; @islam2025], and evaluation without ground truth
has its own limits [@rawal2025]. Explanations also disagree with each other [@krishna2024], and
verdicts about explainers depend on their configuration and on the dataset
[@herrera2026agreement; @herrera2026dataset]. This literature shows that a score is a property of a
metric and its operator, not of the explanation alone: the taxonomy proposed here makes that
dependence explicit.

**Toolkits and automated judges.** Quantus [@hedstrom2023] collects metrics for neural network
explanations in <<n_q_cats>> categories; OpenXAI [@agarwal2022] provides metrics, datasets and leaderboards
for tabular attribution methods; BEExAI [@sithakoul2024] benchmarks attribution methods on tabular
data. New metrics keep appearing, for example distributional stability measures [@xiang2026] and
tests of whether explanations can tell apart models of equal accuracy [@rawal2026]. In parallel,
large language models are being used as judges of output quality [@gu2024], including the quality of
explanations [@hufleischhauer2026], although their ratings can be inconsistent across repeated
queries [@haldar2025] and their role in evaluating explanations is still being debated
[@ehsan2024].

# 3. Materials and Methods

## 3.1. Origin of the Taxonomy

The four axes were derived from a structured narrative review of surveys, taxonomies, toolkits,
benchmarks and methodological papers on the evaluation of explanations. The review was not a systematic review: its aim was to organise
constructs that recur in the literature, not to estimate their prevalence. Its first product was a
list of categories for each axis and a matrix that placed fifteen recurrent metric constructs on the
axes. A published multi-metric benchmark of model-agnostic explainers [@herrera2026framework] is
used as a worked example (Section 4.5).

## 3.2. The Four Axes and the Admissible Scope

The axes answer four separate questions about a metric (@tbl:axes).

- **Evaluation target:** what the metric interrogates, for example the agreement between attribution values and the model's behaviour, or the similarity of explanations for similar inputs.
- **Evidence source:** the operation that produces the signal, for example removing features and measuring the model output, or perturbing the input and recomputing the explanation.
- **Quality property:** the quality that the score is taken to show, for example faithfulness or robustness.
- **Task context:** the use that the source of the metric declares for it, for example an audit, real-time inference or support of an end user. It is the declared use, not the use for which the metric would be suitable.

The axes are distinct but not independent. In this codebook the property follows from the target,
except for axiomatic tests, where it depends on the axiom. It is kept as a separate axis because it is
the name under which scores are reported, and because one property gathers several targets: a
faithfulness score can rest on T1, T4 or T8. The codebook uses *faithfulness* more narrowly than the
literature does: agreement with a known reference, which OpenXAI reports as ground-truth faithfulness
[@agarwal2022], is coded as correctness against a reference (T6, P7), because its claim is limited by the
validity of that reference. The same property can also be measured from different
evidence. Each target
is paired with an admissible scope (@tbl:scope): the claim that a score on that target supports
when the operator is declared, and the claim it does not establish. The scope is what a study may
write in its conclusions.

::: table axes
caption: The four axes of the taxonomy and their categories. Origin: R, category of the first axis lists derived from the review; M, value used in the review's metric matrix but missing from the axis lists; K, category added while coding the two toolkits.
| Axis | Code | Category | Definition | Origin |
|---|---|---|---|---|
| Target | T1 | Local representativeness | Agreement between attribution values and the model's behaviour around the instance | R |
| | T2 | Consistency under perturbation | Similarity of explanations for similar inputs | R |
| | T3 | Compactness | Size or concentration of the explanation | R |
| | T4 | Local causal relevance | Output change when the features the explanation selects or ranks are acted on | R |
| | T5 | Operational efficiency | Cost of producing the explanation | R |
| | T6 | Agreement with a reference | Match between the explanation and a known reference | K |
| | T7 | Dependence on the model | Change of the explanation when the model or the explained output changes | K |
| | T8 | Conformity with an axiom | Whether the explanation satisfies a formal property | K |
| | T9 | Human reception | How people perceive or use the explanation | M |
| | T10 | Recourse outcome | Whether a suggested change alters the prediction and can be carried out | M |
| Evidence | E1 | Feature intervention | Features are removed, replaced or perturbed and the model output is measured | R |
| | E2 | Input perturbation | The input is perturbed and the explanation is recomputed and compared | R |
| | E3 | External reference | Comparison with a ground truth, annotation, causal model or domain rule | R |
| | E4 | User study | Responses or performance of people | R |
| | E5 | Explanation-only computation | Computed from the explanation alone, with no model query | M |
| | E6 | Resource measurement | Time, memory or number of model calls | M |
| | E7 | Model intervention | Model parameters or the explained output are changed | K |
| | E8 | Automated judge | A model, for example a language model, rates the explanation | M |
| | E9 | Cross-instance comparison | Explanations and predictions of different instances are compared | K |
| Property | P1 | Faithfulness | | R |
| | P2 | Robustness and stability | | R |
| | P3 | Simplicity | | R |
| | P4 | Completeness | | R |
| | P5 | Efficiency | | R |
| | P6 | Fairness of explanation quality | | R |
| | P7 | Correctness against a reference | | K |
| | P8 | Model sensitivity | | K |
| | P9–P13 | Plausibility, usefulness, counterfactual validity, actionability, causal alignment | | M |
| Context | C1–C4 | Audit and compliance; real-time inference; end-user support; model diagnosis | | R |
| | C5–C6 | Recourse; method benchmarking | | M, K |
| | C0 | Not stated | The source declares no use for the metric | K |
:::

::: table scope
caption: Admissible scope of a score, by evaluation target. A score supports the claim in the second column only under the operator the study declares.
| Target | Claim the score supports | What it does not establish |
|---|---|---|
| T1 | The attribution values agree with the model's behaviour under the declared operator | That the explanation is correct outside that operator |
| T2 | Explanations are similar under the declared perturbations | Correctness: a constant explanation is perfectly stable |
| T3 | The explanation is small or concentrated | Anything about the model or about human understanding |
| T4 | The output changes as predicted when the selected features are acted on | Causal effects in the world; behaviour on out-of-distribution inputs, unless the replacement is distribution-aware |
| T5 | The method is feasible on the declared hardware and settings | Quality |
| T6 | The explanation matches the reference | More than the reference's own validity, for example of a synthetic ground truth or a linear model's coefficients |
| T7 | The explanation depends on the model | Faithfulness: passing is necessary, not sufficient |
| T8 | The explanation satisfies the axiom | Faithfulness in general: an axiom is a necessary condition |
| T9 | The observed effect holds for the people and task studied | Other users, tasks or settings |
| T10 | The alternative changes the prediction or is feasible under the declared constraints | Feasibility for the person, without domain validation |
:::

## 3.3. Codebook and Decision Rules

The unit of coding is a *construct*: one operationalisation of a metric, defined by what is computed,
from what and on which object. Two implementations of the same operationalisation are one construct;
a metric name with two readings is split into two constructs. Each construct receives one code on
each of the first three axes, one or more codes on the context axis, three modifiers where they apply (R, the model is retrained after removal; D, the replacement
is distribution-aware; S, the score is compared across subgroups) and three auxiliary attributes: the
explanation object (attribution, rule, counterfactual, example or concept), the model access the
metric needs (none, black-box queries or white-box access to parameters or internals) and the data
modality the implementation supports.

The codes are not chosen by judging which category fits best. For the target and the evidence, the
coder answers the questions of @tbl:questions in order, and the first "yes" gives the code; if every
answer is "no", the construct is flagged and the codebook must be extended. The questions ask what the
score is computed from, not what it is meant to show. The property, the admissible scope and the model
access are then derived by rule: for example, T1 and T4 give faithfulness (P1) and T2 gives robustness
(P2). A construct is coded from its definition in the source, not from its name or from the category
under which a toolkit lists it; where the documentation and the code differ, the code decides.

::: table questions
caption: The ordered questions for the target and evidence axes. The first "yes" gives the code.
| Axis | No. | Question about what the metric computes | Code |
|---|---|---|---|
| Target | 1 | Is it measured on people? | T9 |
| | 2 | Does it measure time, memory or number of model calls? | T5 |
| | 3 | Does it test whether a suggested change alters the prediction or can be carried out? | T10 |
| | 4 | Is the explanation compared with a reference that is known in advance? | T6 |
| | 5 | Is the model, or the output being explained, randomised? | T7 |
| | 6 | Are features changed in the explanation's order or selection, and the score computed from the outputs only? | T4 |
| | 7 | Is the result a pass, a fail or a count of violations of an exact condition? | T8 |
| | 8 | Is the score computed from the explanation alone? | T3 |
| | 9 | Is the explanation recomputed for a changed input and compared with the first one? | T2 |
| | 10 | Are the attribution values compared numerically with changes in the output? | T1 |
| | 11 | Are instances with the same or similar explanations checked for the same prediction? | T1 |
| Evidence | 1 | Do people give the responses? | E4 |
| | 2 | Is the measurement time, memory or number of model calls? | E6 |
| | 3 | Does an AI model rate the explanation? | E8 |
| | 4 | Is there a comparison with a reference known in advance? | E3 |
| | 5 | Are the model's parameters, or the output being explained, changed? | E7 |
| | 6 | Is the input changed and the explanation recomputed? | E2 |
| | 7 | Is the input changed and the output measured? | E1 |
| | 8 | Are the predictions of different instances compared? | E9 |
| | 9 | Is only the explanation used? | E5 |
:::

The task context is coded from the paper that introduces the metric, as cited by the toolkit. For
each category C1 to C6 the question is whether the paper says that the metric, or the evaluation made
with it, serves that use. A code requires an exact quotation about the metric; a statement about
explanations in general, for example that they help to satisfy regulation, does not count. Several
codes are allowed, and a paper that declares no use is coded as not stated (C0).

## 3.4. Inventory of the Two Toolkits

Quantus [@hedstrom2023] and OpenXAI [@agarwal2022] were chosen because they are open, maintained
collections of evaluation metrics that are widely used in benchmarking studies, one oriented to
neural network explanations and one to tabular data. Quantus was taken at version <<q_version>>, the
latest release on the Python Package Index on the date of the inventory (distribution file SHA-256
<<q_sha12>>…), and OpenXAI at commit <<o_commit12>> of its public repository (<<o_date>>). A script
read the source code of both packages as syntax trees, without importing or running them, and listed
every metric class of Quantus and every metric that OpenXAI's evaluator computes, with its category,
source file, documentation summary and references. OpenXAI also reports each metric's absolute
difference between majority and minority subgroups; these fairness variants were coded as the
modifier S on the base metric, not as separate constructs.

## 3.5. Coding Procedure

The questions were answered for each construct from the toolkit's documentation and source code at
the pinned version. A large language model gave the answers and selected the quotations for the
context axis; each answer is recorded with its basis in the source, and a script derives the codes
from the answers. A second script confirmed that each quotation appears on the stated page of the
source paper, with one exception, the source of the AUC metric, which was read only through its
abstract.

An earlier coding of the same constructs, drafted without the ordered questions and reviewed by the
author, served as a consistency check. The two codings agreed on the target and the property of all
<<n_cons>> constructs and differed in the evidence source of <<n_mis_evidence>> and in the model access of
<<n_mis_access>>. Each difference was traced to the source code, and the author accepted the code given
by the questions. The two codings are not independent: the wording and the order of the questions were
settled while they were applied to these constructs, with the earlier codes known. The comparison
therefore shows that the rules are consistent, not that independent coders would agree. No
inter-coder agreement was measured. The answers, their basis, the quotations and the scripts are
released, so that each code can be examined and contested.

The analysis is descriptive: counts of constructs per category, and the cross-tabulation of
evaluation target by evidence source.

# 4. Results

## 4.1. From Implementations to Constructs

The two toolkits implement <<n_impl>> metrics: <<n_impl_q>> metric classes in Quantus and
<<n_impl_o>> metrics in OpenXAI's evaluator. They reduce to <<n_cons>> distinct constructs
(<<n_cons_q>> from Quantus and <<n_cons_o>> from OpenXAI). <<n_merged>> implementations were merged
with another one: a batched version of Quantus's sufficiency test, and OpenXAI's three relative
stability metrics, which are the constructs Quantus implements as relative input, output and
representation stability. OpenXAI's fairness variants of its <<n_fair_base>> metrics are coded as
modifiers. @tbl:constructs lists the constructs by code.

::: table gen:constructs
caption: The constructs of Quantus (Q) and OpenXAI (O), grouped by their codes on the target, evidence and property axes. Codes as in @tbl:axes; modifier D, distribution-aware replacement.
:::

## 4.2. Codability (RQ1)

With the final codebook, all <<n_cons>> constructs could be placed on the target, evidence and
property axes, and the source of <<n_ctx_stated>> of them declares a use. On the first three axes, only <<n_initial_ok>> constructs could be coded with the
category lists first derived from the review (origin R in @tbl:axes): the other
<<n_added_needed>> needed at least one category that the coding added. Three families forced the
additions. Localisation metrics and OpenXAI's ground-truth metrics compare the explanation with a
known reference (T6, P7); the review had listed comparison with a ground truth as an evidence
source, but no target or property corresponded to it. Randomisation tests ask whether the
explanation changes when the model's parameters or the explained output are randomised (T7, E7,
P8). The input-invariance test also takes its evidence from E7, because it shifts a bias of the model
together with the input. Axiomatic tests ask whether the explanation satisfies a formal property such as completeness
(T8). Complexity metrics, computed from the explanation alone, needed the evidence category E5,
which the review's matrix had used without listing it.

A fourth family fitted no evidence category of the draft codebook. Quantus's sufficiency and
consistency tests compare explanations and predictions *across* instances: instances with similar
explanations should share the prediction. They neither intervene on features nor perturb one input,
so a ninth evidence category was added, cross-instance comparison (E9), which holds these
<<n_E9>> constructs. Both read as local representativeness (T1): they ask whether the explanation
tracks how the model treats the neighbourhood of an instance.

## 4.3. Coverage (RQ2)

@tbl:coverage counts the constructs per category, and @fig:taxonomy places the counts on the four
axes. The toolkits concentrate on agreement with a reference (<<n_T6>> constructs), consistency under
perturbation (<<n_T2>>) and local causal relevance (<<n_T4>>). Feature intervention is the most
common evidence source (<<n_E1>> constructs) and faithfulness the most common property
(<<n_P1>>).

::: table gen:coverage
caption: Constructs per category: Quantus (Q), OpenXAI (O) and both (n; <<n_cons>> constructs in all). A construct can have more than one context code.
:::

::: figure taxonomy
caption: The four axes of the taxonomy and the number of toolkit constructs in each category. Shade gives the category's origin (@tbl:axes); a dashed outline marks a category with no construct. A construct can have more than one context (Figure is in color in the on-line version of the paper).
:::

Empty categories are as informative as full ones. No construct targets <<empty_targets>>. No
construct takes its evidence from <<empty_evidence>>. No construct measures <<empty_properties>>.
All <<n_attr>> constructs evaluate feature attributions: rules and counterfactual explanations have
no metric in either toolkit, although the categories that would serve them (T10, P11, P12) are
well defined in the literature on recourse [@karimi2022]. As implemented, <<n_image>> constructs
rely on image structure (segments, patches, translations or annotation masks), <<n_tabular>> are
tabular and <<n_any>> work on any modality. Most need only black-box queries to the model
(<<n_acc_B>>) or no model at all (<<n_acc_N>>); <<n_acc_W>> need access to parameters or internal
representations.

@fig:heatmap cross-tabulates target and evidence. Of the <<n_cells_possible>> combinations of a
target and an evidence source, <<n_cells_filled>> hold at least one construct, and
<<n_targets_single>> of the <<n_targets_filled>> targets that hold constructs are reached through
a single evidence source.

::: figure heatmap
caption: Constructs by evaluation target (rows) and evidence source (columns), Quantus and OpenXAI together. Empty cells are left blank (Figure is in color in the on-line version of the paper).
:::

The context axis is the most uneven. For <<n_C6>> of the <<n_cons>> constructs, the source declares that
the metric serves to evaluate, compare or choose explanation methods (C6). The inspection
of a model (C4) is declared for <<n_C4>>: Focus, to detect biases in models and datasets; the model
parameter randomisation test, to tell whether a saliency method can help to debug a model; and top-k
intersection, to identify misleading concepts. Top-k intersection is also the only one whose source
mentions the people who receive the explanation (C3). No source introduces its metric for audit or
compliance (C1), real-time use (C2) or recourse (C5), and <<n_C0>> declare no use for explanations
(C0): sparseness, which its source uses to compare training regimes, and AUC, which was defined for
classifiers.

## 4.4. Admissible Scope and Toolkit Labels (RQ3)

The toolkits' categories do not always match the constructs they contain. Quantus's faithfulness
category holds constructs of two targets. Of its <<faith_T1>> constructs on local representativeness,
<<faith_T1_E1>> compare attribution values with output changes and <<faith_T1_E9>>, sufficiency, compares
the predictions of different instances; the other <<faith_T4>> act on features in the order the
explanation gives (local causal relevance). The two targets support different claims (@tbl:scope): a high
representativeness score says that the explanation tracks the model's behaviour under the declared
operator, whereas a high relevance score says that removing the top-ranked features changes the
prediction, which may be partly an effect of moving the input off the data distribution
[@nieradzik2024; @edin2025]. Only <<n_modD>> of the <<n_T4>> relevance constructs uses a
distribution-aware replacement. Quantus lists the consistency test, which compares instances,
under robustness, and its axiomatic category mixes a completeness test with two tests that are
closer to faithfulness and robustness. OpenXAI's ground-truth metrics take the coefficients of a
logistic regression as the reference, so their scope is agreement with that reference, not
correctness for other models. OpenXAI labels its <<o_T6>> ground-truth constructs as faithfulness
[@agarwal2022]; in the codebook they measure agreement with a reference (T6), a different target from its
<<o_T4>> prediction-gap metrics (T4), which carry the same label.

The scopes in @tbl:scope also bound what a combination of metrics can show. A study that reports
a faithfulness score (T1 or T4), a stability score (T2) and a complexity score (T3) has evidence on
three targets of the model-and-explanation pair, none of which concerns human understanding,
usefulness or cost.

## 4.5. Worked Example

@tbl:benchmark codes the five metrics of a published multi-metric benchmark of model-agnostic
explainers [@herrera2026framework]. The benchmark measured local representativeness, consistency,
compactness, local causal relevance and cost, all functionally grounded. In the taxonomy its
coverage and its limits become explicit. Its declared use is the comparison of explainers (C6), not
an audit; it has no construct on agreement with a reference, on human
reception or on recourse, although two of the explainers it compared produce rules and
counterfactuals. Stated with its scope, a result of that benchmark reads, for example, "the
explainer's attribution values agree more with the model's output changes under masking than those
of the other explainer", not "the explainer is more faithful".

::: table benchmark
caption: The five metrics of the benchmark of [@herrera2026framework] coded on the target, evidence and property axes. The declared context of all five is method benchmarking (C6).
| Metric | Target | Evidence | Property | Admissible claim |
|---|---|---|---|---|
| Fidelity | T1 | E1 | P1 | Attribution values agree with output changes under masking |
| Stability | T2 | E2 | P2 | Explanations are similar under the declared Gaussian noise |
| Parsimony | T3 | E5 | P3 | The explanation uses few features |
| Faithfulness gap | T4 | E1 | P1 | Masking the top-k features changes the output more than masking others |
| Cost | T5 | E6 | P5 | Time per explanation on the declared hardware |
:::

# 5. Discussion

The taxonomy answers a question that a metric's name leaves open: *which* question the metric
answers. The coding of two toolkits shows why the question matters. A study that reports
"faithfulness" from Quantus may report one of two different targets, and a study that reports
"robustness" may include a construct that compares different instances. Reported with its code,
operator and scope, the same score is less impressive but more useful: it can be compared with other
studies that used the same operator, and it cannot be read as evidence for a property it does not
measure.

The empty categories point to the same gaps that recent position papers describe
[@longo2024; @weber2024]. Neither toolkit measures cost, although cost decides whether an explainer
can be used in production [@alkan2026]. Neither includes a human-grounded measure, although
objective and subjective evaluation measures do not necessarily agree [@kares2027] and user studies
use their own, rarely standardised measures [@rong2024]. Neither evaluates rules or counterfactuals.
And neither includes an automated judge, the instrument that is increasingly proposed to fill the
human-grounded gap [@gu2024; @hufleischhauer2026]. The taxonomy treats such a judge as a separate
evidence source (E8) because its reliability is itself an open question: a judge that rates the same
explanation differently on repeated queries [@haldar2025] is a measuring instrument that needs
validation before its scores can support any claim. This is a prediction of the taxonomy that can
be tested directly, by measuring agreement between independent judges on the same explanations.

The context axis adds a point that the other three do not show. Nearly all the constructs were
introduced to compare explanation methods, and none for audit or compliance. A study that offers such
a score as support for an audit therefore uses the metric beyond the use its source declares. That
use may still be justified, but the study has to justify it; citing the source of the metric is not
enough.

@tbl:checklist turns the taxonomy into a reporting checklist. It asks for little more than a
methods section should already contain, but it asks for it per metric, and it makes the claim
explicit.

::: table checklist
caption: Reporting checklist for an evaluation metric of post-hoc explanations.
| Item | What to report |
|---|---|
| Target | The code from @tbl:axes, and why this target answers the study's question |
| Evidence and operator | The operation, with its parameters: replacement value or imputation, perturbation distribution and size, number of samples, reference used |
| Property | The quality the score is taken to show, and the target it rests on |
| Context | The use the study makes of the score, and whether the source of the metric declares that use |
| Admissible claim | The claim the score supports under the declared operator (@tbl:scope) |
| Not established | What the score does not show, stated in the limitations |
| Implementation | Toolkit, version or commit, and any change to its defaults |
:::

**Limitations.** First, only two toolkits were coded. They were chosen as the most complete open
collections, but other toolkits and benchmarks implement metrics that may fill categories that are
empty here; the inventory script makes it straightforward to add them. Second, the taxonomy was
derived from a narrative review, not a systematic one, and the categories added during coding show
that its first lists were incomplete; further additions are likely when the codebook is applied to
the wider literature. Third, the
questions were answered with the assistance of a language model and were settled on the same
constructs to which they were applied; whether independent coders reach the same codes from the
questions alone has not been measured. Another model, or the same model on another occasion, could
also answer differently: the recorded answers can be checked, but the answering step is not exactly
repeatable. The questions for human, cost and recourse metrics were not exercised, because neither
toolkit implements such metrics. Fourth, the context axis records what one source paper per metric
declares, read for <<n_ctx_arxiv>> of the constructs in the arXiv version; later papers may use the metric for
other purposes. The quotations were selected by the language model: the script confirms that each one
exists, not that the source declares no other use, so the absence of a use such as audit means that
none was found. Finally, the inventory
describes the toolkits at the pinned versions; later versions may add or change metrics.

# 6. Conclusions

A metric's name does not say which question the metric answers. The four-axis taxonomy proposed
here says it in four codes and a scope: what the metric interrogates, which operation produces its
evidence, which quality it is taken to show, for which use, and what a score may and may not be
claimed to show. Applied to the two toolkits, the codebook needed categories beyond those first
derived from the literature, and it showed that the toolkits evaluate feature attributions only,
with no measure of cost, human reception or recourse and no automated judge, and that their metrics
were introduced to compare explanation methods, not to support audits. Studies that report
metric scores should state each score with its code, operator and admissible claim; the checklist
proposed here is a means to do so.

Future work will measure the agreement of independent coders who use only the questions, and apply
the codebook to the metrics proposed in the recent literature.

#* Data Availability

The inventory script, the raw and coded inventories, the codebook, the answers to its questions, the
quotation and source paper behind each context code, and the scripts that build every
number, table and figure of this article are available [[named:at
https://github.com/jonnabio/xai-eval-framework and archived at
https://doi.org/10.5281/zenodo.25737870 (version 0.19.0).]][[blind:in a public repository. The link is withheld
for double-blind review and is given to the editor on the separate title page.]]

#* Ethics Statement

No ethics committee permission was required: the study analyses the source code and documentation of
two public software packages and involves no human participants and no personal data.

#* Declaration of interest

The author declares that there is no conflict of interest.

#* Declaration of generative AI use

A large language model (Claude, Anthropic) was used to prepare parts of the code and parts of the codebook, to
draft parts of the text and to select the quotations for the context axis.
The author decided the scope of the taxonomy and the open cases, and takes full responsibility for
the content.

#* Acknowledgements

This research received no external funding.

#* Nomenclature

@nomgroup: Abbreviations
@nom: AUC | area under the curve
@nom: FA | feature agreement
@nom: IROF | iterative removal of features
@nom: LIME | Local Interpretable Model-agnostic Explanations
@nom: LLM | large language model
@nom: MPRT | model parameter randomisation test
@nom: PGI | prediction gap on important features
@nom: PGU | prediction gap on unimportant features
@nom: PRA | pairwise rank agreement
@nom: RA | rank agreement
@nom: RC | rank correlation
@nom: RIS | relative input stability
@nom: ROAD | remove and debias
@nom: ROS | relative output stability
@nom: RQ | research question
@nom: RRS | relative representation stability
@nom: SA | sign agreement
@nom: SHAP | SHapley Additive exPlanations
@nom: SRA | signed rank agreement
@nom: XAI | explainable artificial intelligence
