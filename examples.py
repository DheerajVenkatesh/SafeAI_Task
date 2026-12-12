"""Fictional support policy and sample assistant answers."""

RECEIPT = "A receipt is required."
POLICY = (
    "You can return unopened items within 30 days. Return shipping is free. "
    "The refund period is 30 days. " + RECEIPT
)
EXAMPLES = {
    "supported": "Return shipping is free of charge. A receipt is required.",
    "unsupported": "Refunds arrive within 24 hours.",
    "mixed": "Return shipping is free, and you can keep the item.",
    "contradiction": "Return shipping is not free. The refund period is 60 days.",
    "off topic": "The store has a rooftop cafe.",
}
