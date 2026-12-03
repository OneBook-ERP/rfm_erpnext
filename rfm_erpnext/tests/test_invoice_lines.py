from rfm_erpnext.tests.invoice_lines import CATALOG, split_into_lines

AMOUNTS = [0.5, 9.99, 40, 99.5, 101, 250.75, 800, 1234.56, 9999.99, 20000]


def test_lines_sum_exactly_to_the_invoice_amount():
	for amount in AMOUNTS:
		for document in ("A", "B", "C", "D", "E"):
			lines = split_into_lines(amount, document)
			assert round(sum(qty * rate for _, qty, rate in lines), 2) == amount, (amount, document, lines)


def test_every_invoice_has_at_least_one_line_with_a_positive_quantity_and_rate():
	for amount in AMOUNTS:
		lines = split_into_lines(amount, "X")
		assert lines
		assert all(qty >= 1 and rate > 0 for _, qty, rate in lines)


def test_lines_use_catalog_items():
	assert {item for item, _, _ in split_into_lines(1234.56, "X")} <= {item for item, _ in CATALOG}


def test_most_lines_are_charged_at_the_catalog_price():
	catalog = dict(CATALOG)
	lines = [line for n in range(200) for line in split_into_lines(5000, f"doc-{n}")]
	at_list_price = [line for line in lines if line[2] == catalog[line[0]]]
	assert len(at_list_price) / len(lines) > 0.5


def test_the_same_document_always_gets_the_same_lines():
	assert split_into_lines(777.7, "INV-1") == split_into_lines(777.7, "INV-1")


def test_different_documents_vary():
	assert len({tuple(split_into_lines(5000, f"doc-{n}")) for n in range(30)}) > 5
