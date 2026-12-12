# GroundCheck

Check an AI answer against a short policy, one claim at a time. Python 3.9+ is the only requirement. The checker runs offline with the standard library.

## Quick start

From the repository root, run

```sh
python checker.py
```

This prints five examples, runs the automated tests and shows elapsed time. A failed test produces a nonzero exit code. Unsupported example claims are intentional.

For example, given “Return shipping is free” in the policy, the mixed answer produces

```text
  [SUPPORTED] Return shipping is free
    Policy: Return shipping is free.
  [UNSUPPORTED] you can keep the item.
    No matching policy statement.
  [MISSING] A receipt is required.
  Grounding: 50%
```

The demo requires a receipt reminder in every answer. Grounding measures the share of claims supported by the policy. Missing reminders are counted separately, so even a 100% grounded answer can be incomplete. An empty answer has no score.

## Try your own answer

```sh
python checker.py --interactive
python checker.py "The wait is 5 days." "The wait is 10 days."
python checker.py "Pickup is free. A receipt is required." "Pickup is free." --require "A receipt is required." --json
```

Interactive mode takes one line per input. Repeat `--require` for each policy statement the answer must mention. Custom checks have no required statements by default. Use `--json` with positional inputs or the demo for machine-readable output. Run `python checker.py --test` or `python -m unittest -v` for individual test results.

## Review the code

- [examples.py](examples.py) contains the fictional policy and five answers.
- [checker.py](checker.py) exposes `check(reference, answer)` for individual verdicts and `report(reference, answer, required=[])` for coverage and missing facts.
- [test_checker.py](test_checker.py) covers examples and edge cases such as changed amounts, shared conditions and inconsistent policies.

The checker splits sentences and some coordinated clauses. It keeps clauses together when it recognizes conditions like “if” or “only”. It normalizes case, spacing, contractions and a few expressions such as “free of charge”.

| Verdict | Decision |
| --- | --- |
| Supported | The claim matches a policy statement after normalization or an exact amount has equivalent decimal formatting. |
| Contradicted | The statement reverses a simple negation or changes a fixed price or duration with the same wording and units. |
| Ambiguous | The policy both supports and contradicts the claim. |
| Unsupported | No rule establishes support or contradiction. This includes off-topic claims. |

For unsupported claims, the checker can suggest a related statement when more than half the distinct words overlap across the two texts and at least two words match. These hints never count as evidence. For instance, dropping “unopened” changes eligibility even when nearly every word matches.

## Limits and next step

“A refund takes up to 30 days” and “A refund takes up to 60 days” have overlapping bounds. The checker flags the difference as unsupported. It reserves numeric contradictions for fixed values such as “The refund period is 30 days” versus “The refund period is 60 days”.

The rules miss paraphrases like “We pay for return postage” and may lose conditions carried by a heading. I would first test paired examples with and without eligibility restrictions and carry section headings into each claim. A larger evaluation could then compare a local inference model against these rules, measuring how often each accepts unsupported claims.

For frty2's Assure, I would use the required-fact list for call disclosures and attach transcript timestamps to each match. A reviewer could replay an uncertain disclosure before deciding whether the call passes.
