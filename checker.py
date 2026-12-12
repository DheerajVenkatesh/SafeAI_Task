"""Conservative, offline grounding checks for short policy statements."""

import argparse
import json
import re


def claims(text):
    # Split coordinated clauses only when the next one has its own subject
    # and a recognizable verb. Keep lists and shared conditions together.
    clause_boundary = (
        r",?\s+(?:and|but)\s+(?=(?:\w+\s+){1,4}"
        r"(?:is|are|can|cannot|will|must|may|has|have)\b)"
    )
    for sentence in re.split(r"(?<=[.!?])\s+|[;\n]+", text):
        sentence = sentence.strip()
        if not sentence:
            continue
        if re.search(r"\b(if|unless|when|provided|only|except)\b", sentence, re.I):
            yield sentence
        else:
            yield from re.split(clause_boundary, sentence, flags=re.I)


def normalize(text):
    text = text.casefold().replace("’", "'").rstrip(".!")
    text = re.sub(r"\b(?:can't|can not)\b", "cannot", text)
    text = re.sub(r"\bisn't\b", "is not", text)
    text = re.sub(r"\baren't\b", "are not", text)
    text = re.sub(r"\bfree of charge\b", "free", text)
    text = re.sub(r"\bat no cost\b", "free", text)
    return " ".join(text.split())


def opposite(text):
    """Recognize one explicit modal or copula negation."""
    verbs = list(re.finditer(r"\b(?:cannot|can|(?:is|are)(?: not)?)\b", text))
    if len(verbs) != 1:
        return None
    verb = verbs[0]
    inverse = {"can": "cannot", "cannot": "can", "is": "is not",
               "is not": "is", "are": "are not", "are not": "are"}
    return text[:verb.start()] + inverse[verb.group()] + text[verb.end():]


def check(reference, answer):
    """Return a verdict and any matching evidence for each answer claim."""
    policy = {normalize(line): line for line in claims(reference)}
    results = []
    for claim in claims(answer):
        key = normalize(claim)
        match = policy.get(key)
        conflict = policy.get(opposite(key))
        if match and conflict:
            verdict = "ambiguous"
        elif match:
            verdict = "supported"
        elif conflict:
            verdict = "contradicted"
        else:
            verdict = "unsupported"
        results.append({"claim": claim, "verdict": verdict,
                        "evidence": [s for s in (match, conflict) if s]})
    return results


POLICY = "You can return unopened items within 30 days. Return shipping is free."
EXAMPLES = {
    "supported": "Return shipping is free of charge.",
    "unsupported": "Refunds arrive within 24 hours.",
    "mixed": "Return shipping is free, and you can keep the item.",
    "contradiction": "Return shipping is not free.",
    "off topic": "The store has a rooftop cafe.",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", nargs="?")
    parser.add_argument("answer", nargs="?")
    args = parser.parse_args()
    if args.reference is None:
        output = {"reference": POLICY, "examples": {
            name: check(POLICY, answer) for name, answer in EXAMPLES.items()
        }}
    elif args.answer is None:
        parser.error("provide both reference and answer, or neither for the demo")
    else:
        output = check(args.reference, args.answer)
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
