# Coding task: evaluation metrics for post-hoc explanations

Thank you for acting as the second coder. Your codes are compared with the author's to check
that the codebook can be applied consistently by another person. There is no right answer to
match: code what you read.

## What you receive

- `coding_sheet.xlsx`, sheet **Coding**: 20 metrics from two open evaluation toolkits (Quantus
  and OpenXAI), each with a short description of what it computes, the first lines of the
  toolkit's documentation and the papers it cites.
- Sheet **Codebook**: every code, the decision rules and five worked examples.

## What to do

For each metric, fill the yellow cells:

1. **Target**: what the metric interrogates (one code, T1 to T10).
2. **Evidence**: the operation that produces the signal (one code, E1 to E9).
3. **Modifier**: only if it applies (R, D or S); otherwise leave empty.
4. **Property**: the quality the score is taken to show (one code, P1 to P13).
5. **Confidence**: high, medium or low.
6. **Comment**: optional; required if you hesitated between two codes or nothing fitted.

Read the Codebook sheet first, then code in order. If a definition is too short, read the
original paper cited in the row. Expect about 3 to 5 minutes per metric.

## Please do not

- consult the author, the project repository or any file of the project before you finish;
- use a language model or other AI assistant to decide a code;
- change the blue-headed columns.

## Decision rules

1. Code from the DEFINITION of the metric (the summary given and, if needed, the original paper cited), not from its name.
2. T1 or T4? A correlation or error between attribution VALUES and output changes is T1. Acting on features in the explanation's ORDER or SELECTION is T4.
3. E1 or E2? If the MODEL OUTPUT is measured after the change: E1. If the EXPLANATION is recomputed and compared: E2.
4. E2 or E9? Explanations of one input and its perturbed copy are compared: E2. Predictions of DIFFERENT instances are compared, given that their explanations agree: E9.
5. Exactly one code per axis. If two fit, choose the dominant use and write the other in Comment.
6. If nothing fits, leave the cell empty and describe the metric in Comment.

## When you finish

Save the workbook under the same name and return it to the author. Please note the date and
roughly how long the coding took, in the email or in the Comment of the last row.
