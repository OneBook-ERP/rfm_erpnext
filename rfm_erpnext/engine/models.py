"""Plain data objects for the RFM engine. No Frappe imports."""

from dataclasses import dataclass
from datetime import date

FREQUENCY_MODES = ("distinct_documents", "distinct_days")
RETURNS_MODES = ("reduce_monetary", "reduce_both", "track_separately")


@dataclass(frozen=True)
class Transaction:
	"""One sale or return line. `amount` is always a positive magnitude."""

	customer: str
	document: str
	posting_date: date
	amount: float
	is_return: bool = False


@dataclass(frozen=True)
class RfmConfig:
	as_of: date
	lookback_days: int = 365
	frequency_mode: str = "distinct_documents"
	returns_mode: str = "reduce_monetary"
	min_orders: int = 1
	min_spend: float = 0

	def __post_init__(self):
		if self.lookback_days < 1:
			raise ValueError("lookback_days must be at least 1")
		if self.frequency_mode not in FREQUENCY_MODES:
			raise ValueError(f"frequency_mode must be one of {FREQUENCY_MODES}")
		if self.returns_mode not in RETURNS_MODES:
			raise ValueError(f"returns_mode must be one of {RETURNS_MODES}")
		if self.min_orders < 1:
			raise ValueError("min_orders must be at least 1")
		if self.min_spend < 0:
			raise ValueError("min_spend cannot be negative")


@dataclass(frozen=True)
class Metrics:
	customer: str
	recency_days: int | None
	frequency: int
	monetary: float
	return_value: float


@dataclass(frozen=True)
class Scores:
	recency: int
	frequency: int
	monetary: int

	@property
	def code(self) -> str:
		return f"{self.recency}{self.frequency}{self.monetary}"
