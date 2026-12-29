# Paper J: check of 15 metrics against their sources

The codes of Paper J come from answers given by a language model. This list lets the author check 15 of
the 45 constructs against the code and the source papers. Nothing has to be filled in here: tell
Claude the numbers that look wrong, and why. "All correct" is a valid answer if it is true.

**The sample.** The 5 constructs not coded only as "comparing methods" (C6), and 10 drawn at random from the
other 40 (Python `random.Random(20261228).sample`, sorted identifiers). The doubtful ones come first.

**Two checks for each metric**

1. **Code:** open the code link. Does it do what "Computes" says, and does the target fit?
2. **Use:** open the paper at the page given. Is the sentence about the metric, and does it state that use? Does
   the paper declare another use?

To help with the last point, the papers were searched for audit, regulation, debugging, diagnosis, real-time,
recourse, end users and practitioners. No other declared use of a sampled metric was found. The search is by word, so it can miss
one. The AUC article was not searched.

## 1. TopKIntersection (Quantus, Q26)

- **Computes:** Takes the k highest attributions and measures how many fall inside a target mask. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/localisation/top_k_intersection.py#L30)
- **Coded as:** T6, agreement with a known reference; E3, comparison with a reference
- **Declared use:** C3, support for people who receive explanations; C4, inspecting a model
- **Sentence:** "to identify misleading concepts, or to provide explanatory information" ([Theiner et al. (2022), page 4](https://arxiv.org/pdf/2104.14995#page=4))
- **Look at:** **Doubtful.** Is the sentence about this metric, or about the paper's way of explaining photo locations with concepts? If the second, the metric has no stated use for people (C3) or models (C4), and the paper loses its only C3.

## 2. Completeness (Quantus, Q01)

- **Computes:** Returns whether the attributions add up to the change in output between the input and a baseline. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/axiomatic/completeness.py#L263)
- **Coded as:** T8, conformity with an axiom; E1, features changed, output measured
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "It is a sanity check that the attribution method is somewhat comprehensive in its accounting" ([Sundararajan et al. (2017), page 3](https://arxiv.org/pdf/1703.01365v2#page=3))
- **Look at:** **Doubtful.** The sentence calls the axiom a sanity check of an attribution method. Is that "evaluating methods" (C6), or no stated use (C0)?

## 3. SmoothMPRT (Quantus, Q30)

- **Computes:** As MPRT, with explanations averaged over noisy copies of the input. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/randomisation/smooth_mprt.py#L536)
- **Coded as:** T7, dependence on the model; E7, model or explained output changed
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "we need to focus on developing reliable quantitative evaluation metrics for existing explanation methods" ([Hedstrom et al. (2023), page 2](https://arxiv.org/pdf/2401.06465v1#page=2))
- **Look at:** **Indirect.** The sentence states the aim of the paper's metrics in general. The same paragraph mentions safety-critical domains, as motivation.

## 4. RandomLogit (Quantus, Q29)

- **Computes:** Recomputes the explanation for a random other class and compares it with the original. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/randomisation/random_logit.py#L262)
- **Coded as:** T7, dependence on the model; E7, model or explained output changed
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "We display the difference of saliency maps explaining the ground-truth and a random logit" ([Sixt et al. (2020), page 5](https://arxiv.org/pdf/1912.09818v7#page=5))
- **Look at:** **Indirect.** The sentence describes the experiment, which compares several methods. The authors do not write "this metric is for".

## 5. Sparseness (Quantus, Q06)

- **Computes:** Computes the Gini index of the attribution values. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/complexity/sparseness.py#L236)
- **Coded as:** T3, size of the explanation; E5, explanation only
- **Declared use:** C0, no use stated
- **Sentence:** "we will compare the sparseness of attribution vectors resulting from three types of models" ([Chalasani et al. (2020), page 6](https://arxiv.org/pdf/1810.06583v9#page=6))
- **Look at:** Coded "no use stated" because the paper compares models trained in different ways, not explanation methods. Do you agree?

## 6. AUC (Quantus, Q21)

- **Computes:** Computes the area under the ROC curve of the attributions against a target mask. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/localisation/auc.py#L248)
- **Coded as:** T6, agreement with a known reference; E3, comparison with a reference
- **Declared use:** C0, no use stated
- **Sentence:** "useful for organizing classifiers and visualizing their performance" ([Fawcett (2006), abstract](https://doi.org/10.1016/j.patrec.2005.10.010))
- **Look at:** The source is about classifiers, not explanations. Only the abstract could be read. Do you have access to the full article?

## 7. Focus (Quantus, Q22)

- **Computes:** On mosaics of images, measures the share of positive attribution on the images of the target class. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/localisation/focus.py#L319)
- **Coded as:** T6, agreement with a known reference; E3, comparison with a reference
- **Declared use:** C4, inspecting a model; C6, evaluating or comparing explanation methods
- **Sentence:** "using it to detect biases in models and dataset" ([Arias-Duart et al. (2022), page 5](https://arxiv.org/pdf/2109.15035v3#page=5))
- **Second sentence:** "This score allows us to compare methods in terms of explanation precision" ([Arias-Duart et al. (2022), page 2](https://arxiv.org/pdf/2109.15035v3#page=2))
- **Look at:** Two uses, one sentence for each.

## 8. MPRT (Quantus, Q28)

- **Computes:** Randomises the model's parameters layer by layer, recomputes the explanation and compares it with the original. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/randomisation/mprt.py#L505)
- **Coded as:** T7, dependence on the model; E7, model or explained output changed
- **Declared use:** C4, inspecting a model; C6, evaluating or comparing explanation methods
- **Sentence:** "for a saliency method to be useful for debugging a model, it ought to be sensitive to model parameters" ([Adebayo et al. (2018), page 4](https://arxiv.org/pdf/1810.03292v3#page=4))
- **Second sentence:** "can help assess the suitability of an explanation method for a given task at hand" ([Adebayo et al. (2018), page 1](https://arxiv.org/pdf/1810.03292v3#page=1))
- **Look at:** Two uses, one sentence for each. Page 1 also mentions regulation, about explanations in general, so it was not counted as an audit use (C1).

## 9. Sufficiency (Quantus, Q18)

- **Computes:** Of the instances with a similar explanation, computes the share with the same predicted class. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/faithfulness/sufficiency.py#L554)
- **Coded as:** T1, agreement with the model's behaviour; E9, different instances compared
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "With these measures in hand, we study a variety of established explanation systems" ([Dasgupta et al. (2022), page 3](https://arxiv.org/pdf/2202.00734v1#page=3))
- **Look at:** Is comparing the predictions of different instances really T1?

## 10. Consistency (Quantus, Q32)

- **Computes:** As Sufficiency, but for instances whose explanation gets the same discrete label. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/robustness/consistency.py#L258)
- **Coded as:** T1, agreement with the model's behaviour; E9, different instances compared
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "With these measures in hand, we study a variety of established explanation systems" ([Dasgupta et al. (2022), page 3](https://arxiv.org/pdf/2202.00734v1#page=3))
- **Look at:** You moved this one to T1 and P1. Same paper and sentence as Sufficiency.

## 11. PointingGame (Quantus, Q23)

- **Computes:** Checks whether the highest attribution falls inside the target mask. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/localisation/pointing_game.py#L260)
- **Coded as:** T6, agreement with a known reference; E3, comparison with a reference
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "it can evaluate different types of attention maps more fairly" ([Zhang et al. (2018), page 10](https://arxiv.org/pdf/1608.00507v1#page=10))

## 12. AvgSensitivity (Quantus, Q31)

- **Computes:** Perturbs the input several times, recomputes the explanation and averages the change. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/robustness/avg_sensitivity.py#L299)
- **Coded as:** T2, consistency when the input changes; E2, input changed, explanation recomputed
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "We consider objective evaluation measures of saliency explanations" ([Yeh et al. (2019), page 1](https://arxiv.org/pdf/1901.09392v4#page=1))

## 13. RelativeRepresentationStability (Quantus, Q38)

- **Computes:** Perturbs the input, recomputes the explanation and divides its change by the change in the model's hidden layers. [Code](https://github.com/understandable-machine-intelligence-lab/Quantus/blob/v0.6.0/quantus/metrics/robustness/relative_representation_stability.py#L283)
- **Coded as:** T2, consistency when the input changes; E2, input changed, explanation recomputed
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "we introduce metrics to quantify the stability of an explanation and show that several popular explanation methods are unstable" ([Agarwal et al. (2022a), page 1](https://arxiv.org/pdf/2203.06877v1#page=1))
- **Look at:** Needs access to the inside of the model (white-box).

## 14. SA (OpenXAI, O05)

- **Computes:** Counts how many top-k features have the same sign as in the reference, the coefficients of a logistic regression. [Code](https://github.com/AI4LIFE-GROUP/OpenXAI/blob/a18288620464250856b55234266a6d1dabb64656/openxai/metrics.py#L194)
- **Coded as:** T6, agreement with a known reference; E3, comparison with a reference
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "extensible opensource framework for evaluating and benchmarking post hoc explanation methods" ([Agarwal et al. (2022b), page 1](https://arxiv.org/pdf/2206.11104v5#page=1))

## 15. SRA (OpenXAI, O06)

- **Computes:** As SA, but the rank must match as well as the sign. [Code](https://github.com/AI4LIFE-GROUP/OpenXAI/blob/a18288620464250856b55234266a6d1dabb64656/openxai/metrics.py#L194)
- **Coded as:** T6, agreement with a known reference; E3, comparison with a reference
- **Declared use:** C6, evaluating or comparing explanation methods
- **Sentence:** "extensible opensource framework for evaluating and benchmarking post hoc explanation methods" ([Agarwal et al. (2022b), page 1](https://arxiv.org/pdf/2206.11104v5#page=1))
- **Look at:** Same paper and sentence as SA.

## Result

**2026-12-28:** the author went through this list and reported that nothing looks wrong: 15 constructs, 0 changed,
including the two marked doubtful (TopKIntersection and Completeness).

Not recorded: whether the code and the papers were opened, or only this list was read. Section 3.5 of the
manuscript does not mention the check until the author confirms which of the two it was.
