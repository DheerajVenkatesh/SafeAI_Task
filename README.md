# Grounded or not

Run all five examples with Python 3.9+ from the repository root. No installs, API keys or network access are needed.

```sh
python checker.py
```

To check your own text, pass the policy first and the answer second.

```sh
python checker.py "Return shipping is free." "Return shipping is free, and you can keep the item."
```

| Answer claim | Verdict | Policy evidence |
| --- | --- | --- |
| Return shipping is free | supported | Return shipping is free. |
| you can keep the item. | unsupported | None |

The CLI prints JSON. In Python, use `from checker import check` and call `check(reference, answer)` to get the same list of dictionaries.

## How it works

1. Split both texts at sentence boundaries, newlines, semicolons and some uses of “and” or “but” followed by a new subject and verb.
2. Normalize case, whitespace, terminal periods and exclamation marks, a few contractions and phrases such as “free of charge”. Keep word order, numbers and conditions. Dropping “unopened” from a return policy can change who qualifies.
3. Look up the whole normalized claim in the policy. A match is **supported**. A match after reversing a single explicit negation involving “can”, “is” or “are” is **contradicted**. If both versions appear, the result is **ambiguous** and includes both quotes.
4. Everything else is **unsupported**, meaning the checker found insufficient evidence. This includes off-topic claims and changed deadlines. A different deadline alone does not establish a logical contradiction.

## Tests

```sh
python -m unittest -v
```

The tests cover the demo cases, changed terms, negation, original evidence, conflicting policies and empty inputs.

## Where it fails

“We pay for return postage” may mean the same thing as “Return shipping is free” but gets flagged. The splitter keeps sentences with cues like “if” and “unless” together to preserve shared conditions. It can still miss implicit conditions. For example, “For members, shipping is free and pickup is free” could incorrectly support free pickup for everyone.

My first change would be to carry eligibility requirements from introductory phrases and section headings into each claim. I would test that with paired examples where only membership changes.
