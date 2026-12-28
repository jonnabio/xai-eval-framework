% Paper J, edition for Advances in Artificial Intelligence Research (AAIR).
% SOURCE FILE. Read by docs/reports/paper_j/aair/scripts/build_paper_j_aair.py, which replaces every
% double-angle placeholder with a value computed from ../inventory/*.csv, numbers the citations,
% tables and figures, writes paper_j_aair_resolved.md, generated/claims_paper_j.toml and the Word
% manuscript in the AAIR layout. Do not type a count by hand.
%
% Markup: "# " section, "## " subsection, "- " bullet, [@key; @key] citations, @tbl:id and @fig:id
% cross-references, **bold**, *italic*, {{PENDING: ...}} highlighted text for the author.
% Status: DRAFT 0 (2026-12-28), written for the author's review; not submitted.

@title: Which Question Does an Explanation Metric Answer? A Four-Axis Taxonomy of Evaluation Metrics for Post-Hoc Explanations, Applied to Two Evaluation Toolkits

% Turkish title: machine-assisted translation, to be checked; the cover letter asks the editorial
% office to correct it if needed (as for Paper E).
@titletr: Bir Açıklama Metriği Hangi Soruyu Yanıtlar? Sonradan Açıklamalar için Değerlendirme Metriklerinin Dört Eksenli Bir Taksonomisi ve İki Değerlendirme Araç Setine Uygulanması

@abstract
Evaluation metrics for post-hoc explanations are now computed with a few lines of code, but a
metric's name rarely says which property of the explanation it tests, which operation produces the
evidence, or which claim the score can support. This study proposes a four-axis taxonomy for such
metrics (evaluation target, evidence source, quality property and task context), adds to each target
the inferential claim it admits and the claims it does not establish, and turns the taxonomy into a
codebook with closed categories and decision rules. The codebook was applied to every metric
implemented in two open evaluation toolkits, Quantus and OpenXAI, at pinned versions. The
<<n_impl>> implementations reduce to <<n_cons>> distinct constructs. Only <<n_initial_ok>> of them
could be coded with the category lists first derived from the literature; the others required
categories for agreement with a known reference, dependence on the model and conformity with an
axiom, and a new evidence category for <<n_E9>> constructs that compare explanations across
instances. The coding shows what the toolkits leave out: no construct measures cost, human
reception or recourse, none relies on a user study or an automated judge, and all <<n_attr>>
constructs evaluate feature attributions only. Constructs listed under one toolkit category, such
as faithfulness, answer different questions. A reporting checklist derived from the taxonomy is
proposed, so that a score is stated together with its operator and the claim it admits.
@end

@keywords: Explainable artificial intelligence; evaluation metrics; taxonomy; faithfulness; robustness; benchmarking.

# 1. Introduction

Post-hoc explanation methods attribute a model's prediction to its input features, select rules that
hold around an instance, or propose counterfactual changes. Whether such an explanation is any good
is decided, in most studies, by quantitative metrics computed without human participants
[@nauta2023; @canha2025]. The number of these metrics has grown quickly, and open toolkits now make
dozens of them available through a common interface [@hedstrom2023; @agarwal2022; @sithakoul2024].
A study can report a faithfulness score, a robustness score and a complexity score for several
explainers in an afternoon.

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
changes over random subsets, or from comparing the explanation with a known ground truth. Each
operation supports a different claim, and none of them supports a claim about human understanding.
Existing taxonomies organise the field by evaluation level [@doshivelez2017], by desirable property
[@nauta2023], by method and concept [@schwalbe2023] or by metric family
[@abdulkadir2023; @pawlicki2024], but they do not tie each metric to the operation that produces its
evidence and to the claim that evidence can carry. The context of use, which decides which property
matters, is usually left implicit [@bhattacharya2024; @velmurugan2025].

This study proposes a four-axis taxonomy of evaluation metrics for post-hoc explanations: the
*evaluation target* (what the metric interrogates), the *evidence source* (which operation produces
the signal), the *quality property* (which quality the score is taken to show) and the *task
context* (for which use the property matters). Each target is paired with an *admissible scope*:
the claim a score on that target can support, and what it does not establish. The taxonomy is
turned into a codebook with closed categories and decision rules, and the codebook is applied to
every metric implemented in two widely used open toolkits. The research questions (RQ) are:

- **RQ1.** Can every metric implemented in the two toolkits be placed on the four axes with closed categories, and which categories does that require?
- **RQ2.** Which categories do the toolkits cover, and which do they leave empty?
- **RQ3.** Which claim does each class of metric admit, and where do the toolkits' own labels obscure it?

The contributions are: (i) the four-axis taxonomy with admissible scopes; (ii) a codebook with
closed categories, decision rules for the cases that are hard to separate, and a record of the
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
benchmarks and methodological papers on the evaluation of explanations, carried out within the
author's doctoral research. The review was not a systematic review: its aim was to organise
constructs that recur in the literature, not to estimate their prevalence. Its first product was a
list of categories for each axis and a matrix that placed fifteen recurrent metric constructs on the
axes. The review also served to define the metrics of an earlier multi-metric benchmark of
model-agnostic explainers [@herrera2026framework], which is used here as a worked example
(Section 4.5).

## 3.2. The Four Axes and the Admissible Scope

The axes answer four separate questions about a metric (@tbl:axes).

- **Evaluation target:** what the metric interrogates, for example the agreement between attribution values and the model's behaviour, or the similarity of explanations for similar inputs.
- **Evidence source:** the operation that produces the signal, for example removing features and measuring the model output, or perturbing the input and recomputing the explanation.
- **Quality property:** the quality that the score is taken to show, for example faithfulness or robustness.
- **Task context:** the use for which the property matters, for example an audit, real-time inference or support of an end user.

The axes are meant to be independent: a metric can be valid for its target and still say nothing
about another property, and the same property can be measured from different evidence. Each target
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
| | E7 | Model intervention | Model parameters or the explained output are randomised | K |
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
a metric name with two readings is split into two constructs. Each construct receives one code per
axis, three modifiers where they apply (R, the model is retrained after removal; D, the replacement
is distribution-aware; S, the score is compared across subgroups) and three auxiliary attributes: the
explanation object (attribution, rule, counterfactual, example or concept), the model access the
metric needs (none, black-box queries or white-box access to parameters or internals) and the data
modality the implementation supports.

Four rules decide the hard cases:

- **Definition over name.** A construct is coded from its definition in the source, not from its name or from the category under which a toolkit lists it.
- **Representativeness or causal relevance.** A correlation or error between attribution values and output changes over many interventions is local representativeness (T1); an output change when features are acted on in the order or selection that the explanation gives is local causal relevance (T4).
- **Intervention or perturbation.** If the model output is measured after the change, the evidence is a feature intervention (E1); if the explanation is recomputed and compared, it is an input perturbation (E2).
- **Dominant use and flags.** A construct that admits two codes takes the code of its dominant use, and the other reading is recorded as an ambiguity; a construct that fits no category is flagged, and the codebook is revised and the revision recorded.

The task context is coded from what the original source of a metric declares; when a toolkit is the
source, its purpose is method benchmarking (C6).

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

## 3.5. Coding Procedure and Agreement

Each construct was coded from its definition in the toolkit's documentation and in the original
paper that the toolkit cites. A first coding was drafted with the assistance of a large language
model and then checked by the author construct by construct against the same sources, with a
review sheet that showed each draft code beside the toolkit's description: the author accepted
<<n_rev_accept>> of the <<n_rev_rows>> rows and changed <<n_rev_change>>, which led to the evidence
category for cross-instance comparison (Section 4.2).
To check the reliability of the codebook, a second coder coded a random subset of constructs
independently, and agreement was measured per axis with Cohen's kappa, with 0.60 as the threshold
for substantial agreement. {{PENDING: second coder, subset size and kappa per axis (ANALYSIS_PLAN, section 5).}}
Disagreements were resolved by discussion, and each resulting change to the codebook was recorded.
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
property axes. Only <<n_initial_ok>> constructs could be coded with the
category lists first derived from the review (origin R in @tbl:axes): the other
<<n_added_needed>> needed at least one category that the coding added. Three families forced the
additions. Localisation metrics and OpenXAI's ground-truth metrics compare the explanation with a
known reference (T6, P7); the review had listed comparison with a ground truth as an evidence
source, but no target or property corresponded to it. Randomisation tests ask whether the
explanation changes when the model's parameters or the explained output are randomised (T7, E7,
P8). Axiomatic tests ask whether the explanation satisfies a formal property such as completeness
(T8). Complexity metrics, computed from the explanation alone, needed the evidence category E5,
which the review's matrix had used without listing it.

A fourth family fitted no evidence category of the draft codebook. Quantus's sufficiency and
consistency tests compare explanations and predictions *across* instances: instances with similar
explanations should share the prediction. They neither intervene on features nor perturb one input,
so the review added a ninth evidence category, cross-instance comparison (E9), which holds these
<<n_E9>> constructs. Both read as local representativeness (T1): they ask whether the explanation
tracks how the model treats the neighbourhood of an instance.

## 4.3. Coverage (RQ2)

@tbl:coverage counts the constructs per category, and @fig:taxonomy places the counts on the four
axes. The toolkits concentrate on agreement with a reference (<<n_T6>> constructs), consistency under
perturbation (<<n_T2>>) and local causal relevance (<<n_T4>>). Feature intervention is the most
common evidence source (<<n_E1>> constructs) and faithfulness the most common property
(<<n_P1>>).

::: table gen:coverage
caption: Constructs per category on the target, evidence and property axes (Quantus and OpenXAI together; n = <<n_cons>>).
:::

::: figure taxonomy
caption: The four axes of the taxonomy and the number of toolkit constructs in each category. Shade gives the category's origin (@tbl:axes); a dashed outline marks a category with no construct. The context axis is not coded from the toolkits.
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
caption: Constructs by evaluation target (rows) and evidence source (columns), Quantus and OpenXAI together. Empty cells are left blank.
:::

## 4.4. Admissible Scope and Toolkit Labels (RQ3)

The toolkits' categories do not always match the constructs they contain. Quantus's faithfulness
category holds constructs of two targets: <<faith_T1>> correlate attribution values with output
changes (local representativeness) and <<faith_T4>> act on features in the order the explanation
gives (local causal relevance). The two support different claims (@tbl:scope): a high
representativeness score says that attribution values track the output under the declared
operator, whereas a high relevance score says that removing the top-ranked features changes the
prediction, which may be partly an effect of moving the input off the data distribution
[@nieradzik2024; @edin2025]. Only <<n_modD>> of the <<n_T4>> relevance constructs use a
distribution-aware replacement. Quantus lists the consistency test, which compares instances,
under robustness, and its axiomatic category mixes a completeness test with two tests that are
closer to faithfulness and robustness. OpenXAI's ground-truth metrics take the coefficients of a
logistic regression as the reference, so their scope is agreement with that reference, not
correctness for other models.

The scopes in @tbl:scope also bound what a combination of metrics can show. A study that reports
a faithfulness score (T1 or T4), a stability score (T2) and a complexity score (T3) has evidence on
three targets of the model-and-explanation pair, none of which concerns human understanding,
usefulness or cost.

## 4.5. Worked Example

@tbl:benchmark codes the five metrics of an earlier multi-metric benchmark of model-agnostic
explainers [@herrera2026framework]. The benchmark measured local representativeness, consistency,
compactness, local causal relevance and cost, all functionally grounded. In the taxonomy its
coverage and its limits become explicit: it has no construct on agreement with a reference, on human
reception or on recourse, although two of the explainers it compared produce rules and
counterfactuals. Stated with its scope, a result of that benchmark reads, for example, "the
explainer's attribution values agree more with the model's output changes under masking than those
of the other explainer", not "the explainer is more faithful".

::: table benchmark
caption: The five metrics of the benchmark of [@herrera2026framework] coded on the taxonomy.
| Metric | Target | Evidence | Property | Context | Admissible claim |
|---|---|---|---|---|---|
| Fidelity | T1 | E1 | P1 | C1, C4 | Attribution values agree with output changes under masking |
| Stability | T2 | E2 | P2 | C1 | Explanations are similar under the declared Gaussian noise |
| Parsimony | T3 | E5 | P3 | C3 | The explanation uses few features |
| Faithfulness gap | T4 | E1 | P1 | C4 | Masking the top-k features changes the output more than masking others |
| Cost | T5 | E6 | P5 | C2 | Time per explanation on the declared hardware |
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
| Context | The use for which the property matters |
| Admissible claim | The claim the score supports under the declared operator (@tbl:scope) |
| Not established | What the score does not show, stated in the limitations |
| Implementation | Toolkit, version or commit, and any change to its defaults |
:::

**Limitations.** First, only two toolkits were coded. They were chosen as the most complete open
collections, but other toolkits and benchmarks implement metrics that may fill categories that are
empty here; the inventory script makes it straightforward to add them. Second, the taxonomy was
derived from a narrative review, not a systematic one, and the categories added during coding show
that its first lists were incomplete; further additions are likely when the codebook is applied to
the wider literature. Third, the coding rests on the author's check of a first, assisted coding, to be
complemented by an independent second coder on a subset; {{PENDING: report the agreement once measured.}} Fourth, the context axis
could not be coded from the toolkits and requires the original papers. Finally, the inventory
describes the toolkits at the pinned versions; later versions may add or change metrics.

# 6. Conclusions

A metric's name does not say which question the metric answers. The four-axis taxonomy proposed
here says it in four codes and a scope: what the metric interrogates, which operation produces its
evidence, which quality it is taken to show, for which use, and what a score may and may not be
claimed to show. Applied to the two toolkits, the codebook needed categories beyond those first
derived from the literature, and it showed that the toolkits evaluate feature attributions only,
with no measure of cost, human reception or recourse and no automated judge. Studies that report
metric scores should state each score with its code, operator and admissible claim; the checklist
proposed here is a means to do so.

Future work will apply the codebook to the metrics proposed in the recent literature, measure its
reliability with independent coders on that larger set, and code the task context from the
original sources.

#* Data Availability

The inventory script, the raw and coded inventories, the codebook and the scripts that build every
number, table and figure of this article are available at
https://github.com/jonnabio/xai-eval-framework (folder docs/reports/paper_j).
{{PENDING: release tag and archive DOI.}}

#* Ethics Statement

No ethics committee permission was required: the study analyses the source code and documentation of
two public software packages and involves no human participants and no personal data.

#* Declaration of interest

The author declares that there is no conflict of interest.

#* Declaration of generative AI use

{{PENDING: to be confirmed by the author against the journal's policy.}} A large language model
(Claude, Anthropic) was used to draft parts of the text and a first coding of the toolkit metrics.
The author checked every code against the sources, revised the text and takes full responsibility
for the content.

#* Nomenclature

@nomgroup: Abbreviations
@nom: AUC | area under the curve
@nom: IROF | iterative removal of features
@nom: LIME | Local Interpretable Model-agnostic Explanations
@nom: LLM | large language model
@nom: MPRT | model parameter randomisation test
@nom: PGI, PGU | prediction gap on important, unimportant features
@nom: PRA, RC, FA, RA, SA, SRA | pairwise rank agreement, rank correlation, feature, rank, sign and signed rank agreement
@nom: RIS, ROS, RRS | relative input, output and representation stability
@nom: ROAD | remove and debias
@nom: RQ | research question
@nom: SHAP | SHapley Additive exPlanations
@nom: XAI | explainable artificial intelligence
