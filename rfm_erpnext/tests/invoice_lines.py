"""Split a synthetic invoice amount into believable item lines."""

import random

CATALOG = [
	("RFM Basic Plan", 100),
	("RFM Plus Plan", 250),
	("RFM Add-on Pack", 75),
	("RFM Service Visit", 500),
	("RFM Annual Kit", 1200),
	("RFM Accessory", 40),
]


def split_into_lines(amount: float, document: str) -> list[tuple[str, int, float]]:
	"""(item, quantity, rate) lines summing exactly to `amount`. Same document, same lines.

	Leading lines use catalog prices; the last line carries the remainder at a custom rate.
	"""
	rng = random.Random(document)
	remaining = round(amount, 2)
	lines = []
	for _ in range(rng.choice((2, 3, 4)) - 1):
		affordable = [(item, rate) for item, rate in CATALOG if rate <= remaining - 0.01]
		if not affordable:
			break
		item, rate = rng.choice(affordable)
		qty = rng.randint(1, min(3, int((remaining - 0.01) // rate)))
		lines.append((item, qty, rate))
		remaining = round(remaining - qty * rate, 2)
	lines.append((rng.choice(CATALOG)[0], 1, remaining))
	return lines
