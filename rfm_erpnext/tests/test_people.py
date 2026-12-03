import re

from rfm_erpnext.tests.people import demo_name_map, realistic_names

PERSONA_WORDS = re.compile(r"champion|loyal|potential|new|risk|cannot|lose|hibernat|lost", re.I)


def test_names_are_unique_and_the_requested_count():
	names = realistic_names(300)
	assert len(names) == len(set(names)) == 300


def test_names_look_like_people_not_segments():
	for name in realistic_names(300):
		assert re.fullmatch(r"[A-Z][a-z]+ [A-Z][a-z]+", name), name
		assert not PERSONA_WORDS.search(name), name


def test_names_are_deterministic_and_vary_with_the_seed():
	assert realistic_names(20, seed=1) == realistic_names(20, seed=1)
	assert realistic_names(20, seed=1) != realistic_names(20, seed=2)


def test_asking_for_more_names_than_exist_fails_loudly():
	import pytest

	with pytest.raises(ValueError):
		realistic_names(100_000)


def test_demo_name_map_gives_every_customer_one_distinct_name():
	customers = {f"champion-{i:03d}": "champion" for i in range(5)} | {
		f"new-{i:03d}": "new" for i in range(5)
	}
	mapping = demo_name_map(customers)
	assert set(mapping) == set(customers)
	assert len(set(mapping.values())) == 10


def test_demo_name_map_does_not_depend_on_dictionary_order():
	customers = {f"loyal-{i:03d}": "loyal" for i in range(6)}
	reversed_customers = dict(reversed(list(customers.items())))
	assert demo_name_map(customers) == demo_name_map(reversed_customers)
