"""Conservative, offline grounding checks for short policy statements."""

import argparse
import json
import re
import sys
from decimal import Decimal
from time import perf_counter

from examples import EXAMPLES, POLICY, RECEIPT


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
        if re.search(r"\b(if|unless|when|provided|only|except|for)\b", sentence, re.I):
            yield sentence
        else:
            yield from re.split(clause_boundary, sentence, flags=re.I)


def normalize(text):
    text = text.casefold().replace("’", "'").rstrip(".!")
    text = re.sub(r"\b(?:can't|can not)\b", "cannot", text)
    text = re.sub(r"\bisn't\b", "is not", text)
    text = re.sub(r"\baren't\b", "are not", text)
    text = re.sub(r"\bfree of charge\b", "free", text)
    text = re.sub(r"\bis at no cost\b", "is free", text)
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


def fixed_value(text):
    """Extract a single exact amount or duration, excluding bounds and ranges."""
    match = re.fullmatch(
        r"([^\d]+ is )([$£€₹]?)(\d+(?:\.\d+)?)( (?:business )?(?:days|hours|weeks))?",
        text,
    )
    if not match or not (match[2] or match[4]):
        return None
    return (match[1], match[2], match[4]), Decimal(match[3])


def related_statement(key, policy):
    """Suggest a nearby quote for review without changing the verdict."""
    words = set(key.split())
    best, threshold = None, 0.5
    for text, quote in policy.items():
        candidate = set(text.split())
        overlap = len(words & candidate)
        score = overlap / max(1, len(words | candidate))
        if overlap >= 2 and score > threshold:
            best, threshold = quote, score
    return best


def judge(claim, policy):
    key = normalize(claim)
    inverse = opposite(key)
    value = fixed_value(key)
    matches, conflicts = [], []
    reason = "No matching policy statement."
    for text, quote in policy.items():
        if text == key:
            matches.append(quote)
        elif text == inverse:
            conflicts.append(quote)
            reason = "The policy says the opposite."
        elif value:
            other = fixed_value(text)
            if other and other[0] == value[0]:
                if other[1] == value[1]:
                    matches.append(quote)
                else:
                    conflicts.append(quote)
                    reason = "The stated amount or duration differs."

    if matches and conflicts:
        verdict, reason = "ambiguous", "The policy contains conflicting statements."
    elif matches:
        verdict, reason = "supported", "Matches the policy after normalization."
    elif conflicts:
        verdict = "contradicted"
    else:
        verdict = "unsupported"
    row = dict(claim=claim, verdict=verdict, evidence=matches + conflicts, reason=reason)
    if verdict == "unsupported":
        row["related"] = related_statement(key, policy)
    return row


def check(reference, answer):
    """Return per-claim decisions in answer order."""
    policy = {normalize(line): line for line in claims(reference)}
    return [judge(line, policy) for line in claims(answer)]


def report(reference, answer, required=()):
    rows = check(reference, answer)
    supported = [r for r in rows if r["verdict"] == "supported"]
    covered = {normalize(line) for row in supported for line in row["evidence"]}
    missing = [fact for fact in required if normalize(fact) not in covered]
    rate = round(100 * len(supported) / len(rows), 1) if rows else None
    return dict(claims=rows, grounding_percent=rate, missing=missing)


def display(result):
    for row in result["claims"]:
        print(f"  [{row['verdict'].upper()}] {row['claim']}")
        for quote in row["evidence"]:
            print(f"    Policy: {quote}")
        if row["verdict"] != "supported":
            print("   ", row["reason"])
        if row.get("related"):
            print("    Related wording only:", row["related"])
    for fact in result["missing"]:
        print(f"  [MISSING] {fact}")
    rate = result["grounding_percent"]
    print(f"  Grounding: {rate:g}%" if rate is not None else "  No claims to check.")


def run_tests(verbose):
    import unittest
    suite = unittest.defaultTestLoader.loadTestsFromName("test_checker")
    result = unittest.TextTestRunner(verbosity=2 if verbose else 0,
                                     stream=sys.stdout).run(suite)
    return 0 if result.wasSuccessful() and result.testsRun else 1


def main():
    start = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", nargs="?")
    parser.add_argument("answer", nargs="?")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--interactive", action="store_true", help="prompt for both texts")
    mode.add_argument("--test", action="store_true", help="run the test suite")
    parser.add_argument("--json", action="store_true", help="print JSON only")
    parser.add_argument("--require", action="append", default=[], metavar="FACT",
                        help="policy statement expected in the answer (repeatable)")
    args = parser.parse_args()
    if args.test:
        if args.reference is not None or args.json or args.require:
            parser.error("use --test alone")
        return run_tests(True)
    if args.interactive:
        if args.reference is not None or args.json:
            parser.error("interactive mode takes no positional inputs or --json")
        args.reference = input("Reference policy: ")
        args.answer = input("AI answer: ")
    if args.reference is not None:
        if args.answer is None:
            parser.error("provide both reference and answer")
        policy = {normalize(s) for s in claims(args.reference)}
        if any(normalize(fact) not in policy for fact in args.require):
            parser.error("each required fact must be a statement in the policy")
        result = report(args.reference, args.answer, args.require)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            display(result)
        return 0

    if args.require:
        parser.error("--require needs a custom policy and answer")
    cases = {name: report(POLICY, answer, [RECEIPT])
             for name, answer in EXAMPLES.items()}
    if args.json:
        print(json.dumps(dict(reference=POLICY, required=[RECEIPT], examples=cases), indent=2))
        return 0
    print("GroundCheck | Return policy\n", POLICY)
    print("Every demo answer should mention:", RECEIPT)
    for name, result in cases.items():
        print(f"\n{name.upper()}")
        display(result)
    print(f"\n{len(cases)} examples | Automated checks")
    status = run_tests(False)
    print(f"Demo and tests: {perf_counter() - start:.3f}s (excluding Python startup)")
    return status


if __name__ == "__main__":
    sys.exit(main())
