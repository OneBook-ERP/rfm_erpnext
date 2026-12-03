"""Turn raw transactions into per-customer recency, frequency and monetary values."""

from collections import defaultdict
from datetime import timedelta

from rfm_erpnext.engine.models import Metrics, RfmConfig, Transaction


def compute_metrics(transactions: list[Transaction], config: RfmConfig) -> dict[str, Metrics]:
	"""Metrics per customer. Customers with no sale inside the window are not evaluated."""
	window_start = config.as_of - timedelta(days=config.lookback_days)
	by_customer = defaultdict(list)
	for transaction in transactions:
		if window_start <= transaction.posting_date <= config.as_of:
			by_customer[transaction.customer].append(transaction)

	result = {}
	for customer, rows in by_customer.items():
		sales = [row for row in rows if not row.is_return]
		if sales:
			result[customer] = _customer_metrics(customer, sales, rows, config)
	return result


def _customer_metrics(customer, sales, rows, config) -> Metrics:
	returns = [row for row in rows if row.is_return]
	return_value = sum(row.amount for row in returns)
	monetary = sum(row.amount for row in sales)
	frequency = _count_purchases(sales, config.frequency_mode)

	if config.returns_mode != "track_separately":
		monetary = max(monetary - return_value, 0)
	if config.returns_mode == "reduce_both":
		frequency = max(frequency - len({row.document for row in returns}), 0)

	last_sale = max(row.posting_date for row in sales)
	return Metrics(customer, (config.as_of - last_sale).days, frequency, monetary, return_value)


def _count_purchases(sales: list[Transaction], frequency_mode: str) -> int:
	if frequency_mode == "distinct_days":
		return len({row.posting_date for row in sales})
	return len({row.document for row in sales})
