from datetime import date, timedelta

import pytest

from rfm_erpnext.engine.metrics import compute_metrics
from rfm_erpnext.engine.models import RfmConfig, Transaction

AS_OF = date(2026, 6, 30)


def days_ago(days: int) -> date:
	return AS_OF - timedelta(days=days)


def sale(customer, days, amount, document=None, is_return=False):
	document = document or f"{customer}-{days}-{amount}-{is_return}"
	return Transaction(customer, document, days_ago(days), amount, is_return)


def config(**overrides):
	return RfmConfig(as_of=AS_OF, **overrides)


def test_recency_is_days_since_last_sale():
	metrics = compute_metrics([sale("A", 40, 100), sale("A", 10, 50)], config())
	assert metrics["A"].recency_days == 10


def test_frequency_counts_distinct_documents():
	rows = [sale("A", 40, 100), sale("A", 20, 100), sale("A", 5, 100)]
	assert compute_metrics(rows, config())["A"].frequency == 3


def test_lines_of_one_document_count_once_and_sum_amounts():
	rows = [sale("A", 5, 30, document="INV-1"), sale("A", 5, 70, document="INV-1")]
	metrics = compute_metrics(rows, config())["A"]
	assert (metrics.frequency, metrics.monetary) == (1, 100)


def test_same_day_documents_collapse_when_configured():
	rows = [sale("A", 5, 10, "INV-1"), sale("A", 5, 10, "INV-2"), sale("A", 9, 10, "INV-3")]
	assert compute_metrics(rows, config())["A"].frequency == 3
	collapsed = compute_metrics(rows, config(frequency_mode="distinct_days"))
	assert collapsed["A"].frequency == 2


def test_monetary_sums_sales():
	assert compute_metrics([sale("A", 40, 100), sale("A", 5, 25.5)], config())["A"].monetary == 125.5


def test_sales_before_window_are_ignored():
	rows = [sale("A", 400, 999), sale("A", 10, 10)]
	metrics = compute_metrics(rows, config(lookback_days=365))["A"]
	assert (metrics.frequency, metrics.monetary) == (1, 10)


def test_window_start_is_inclusive():
	assert "A" in compute_metrics([sale("A", 365, 10)], config(lookback_days=365))
	assert "A" not in compute_metrics([sale("A", 366, 10)], config(lookback_days=365))


def test_sales_after_as_of_date_are_ignored():
	future = Transaction("A", "INV-F", AS_OF + timedelta(days=1), 500)
	assert compute_metrics([future, sale("A", 3, 10)], config())["A"].monetary == 10


def test_returns_reduce_monetary_by_default_and_are_reported():
	rows = [sale("A", 20, 100), sale("A", 10, 30, is_return=True)]
	metrics = compute_metrics(rows, config())["A"]
	assert (metrics.monetary, metrics.return_value, metrics.frequency) == (70, 30, 1)


def test_returns_cannot_push_monetary_below_zero():
	rows = [sale("A", 20, 100), sale("A", 10, 300, is_return=True)]
	assert compute_metrics(rows, config())["A"].monetary == 0


def test_reduce_both_also_reduces_frequency_with_floor_zero():
	rows = [sale("A", 20, 100), sale("A", 15, 100), sale("A", 10, 40, is_return=True)]
	assert compute_metrics(rows, config(returns_mode="reduce_both"))["A"].frequency == 1
	many = [*rows, sale("A", 9, 10, is_return=True), sale("A", 8, 10, is_return=True)]
	assert compute_metrics(many, config(returns_mode="reduce_both"))["A"].frequency == 0


def test_track_separately_leaves_monetary_and_frequency_untouched():
	rows = [sale("A", 20, 100), sale("A", 10, 40, is_return=True)]
	metrics = compute_metrics(rows, config(returns_mode="track_separately"))["A"]
	assert (metrics.monetary, metrics.frequency, metrics.return_value) == (100, 1, 40)


def test_returns_do_not_change_recency():
	rows = [sale("A", 20, 100), sale("A", 2, 40, is_return=True)]
	assert compute_metrics(rows, config())["A"].recency_days == 20


def test_customer_with_only_returns_is_not_evaluated():
	assert compute_metrics([sale("A", 5, 40, is_return=True)], config()) == {}


def test_customers_are_evaluated_independently():
	rows = [sale("A", 3, 10), sale("B", 90, 500)]
	metrics = compute_metrics(rows, config())
	assert (metrics["A"].recency_days, metrics["B"].recency_days) == (3, 90)


def test_empty_input_gives_empty_result():
	assert compute_metrics([], config()) == {}


@pytest.mark.parametrize(
	"overrides",
	[
		{"lookback_days": 0},
		{"frequency_mode": "weekly"},
		{"returns_mode": "ignore"},
		{"min_orders": 0},
		{"min_spend": -1},
	],
)
def test_invalid_config_is_rejected(overrides):
	with pytest.raises(ValueError):
		config(**overrides)
