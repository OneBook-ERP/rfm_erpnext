"""Deterministic synthetic customer populations for testing the RFM engine."""

import random
from collections import namedtuple
from dataclasses import dataclass
from datetime import date, timedelta

from rfm_erpnext.engine.models import Transaction

Persona = namedtuple("Persona", "orders last_order_days span_days amount")

PERSONAS = {
	"champion": Persona((12, 20), (1, 14), 200, (800, 1500)),
	"loyal": Persona((6, 9), (15, 60), 270, (400, 800)),
	"potential_loyalist": Persona((2, 3), (10, 45), 60, (200, 500)),
	"new": Persona((1, 1), (0, 10), 0, (100, 600)),
	"at_risk": Persona((8, 12), (130, 200), 150, (600, 1200)),
	"cannot_lose": Persona((15, 22), (260, 330), 30, (1000, 1800)),
	"hibernating": Persona((1, 2), (240, 340), 40, (30, 150)),
}


@dataclass(frozen=True)
class Population:
	transactions: list[Transaction]
	persona_of: dict[str, str]


def build_population(
	as_of: date, seed: int = 1, per_persona: int = 40, scale: float = 1, time_scale: float = 1
) -> Population:
	"""Customers named `<persona>-<n>`.

	`scale` multiplies amounts and `time_scale` stretches order timing, e.g. 100 and 2 for a B2B profile.
	"""
	rng = random.Random(seed)
	transactions, persona_of = [], {}
	for name, persona in PERSONAS.items():
		for index in range(per_persona):
			customer = f"{name}-{index:03d}"
			persona_of[customer] = name
			transactions.extend(_orders(customer, persona, as_of, rng, scale, time_scale))
	return Population(transactions, persona_of)


def _orders(customer, persona, as_of, rng, scale, time_scale) -> list[Transaction]:
	count = rng.randint(*persona.orders)
	last = round(rng.randint(*persona.last_order_days) * time_scale)
	span = round(persona.span_days * time_scale)
	days = {last, *(last + rng.randint(0, span) for _ in range(count - 1))}
	while len(days) < count:
		days.add(last + rng.randint(0, span + count))
	days = sorted(days)
	return [
		Transaction(
			customer,
			f"{customer}-{n}",
			as_of - timedelta(days=day),
			round(rng.uniform(*persona.amount) * scale, 2),
		)
		for n, day in enumerate(days)
	]
