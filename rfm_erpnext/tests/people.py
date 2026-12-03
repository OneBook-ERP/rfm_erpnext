"""Deterministic, realistic customer names for demo data."""

import random

FIRST_NAMES = (
	"Aarav Aditi Ananya Arjun Diya Farhan Gauri Harsh Ishaan Isha Kabir Kavya Karan Lakshmi Manish Meera "
	"Neha Nikhil Omkar Pooja Priya Rahul Riya Rohan Sanjay Sara Shreya Siddharth Tanvi Varun Vikram Zoya "
	"Alice Daniel Emma Grace Henry Julia Marcus Olivia"
).split()

LAST_NAMES = (
	"Agarwal Bhatt Chopra Desai Gupta Iyer Joshi Kapoor Khan Kulkarni Malhotra Menon Mehta Nair Patel Rao "
	"Reddy Saxena Shah Sharma Singh Sinha Thakur Verma Walker Brooks Carter Hughes Morgan Parker Turner Wells"
).split()


def realistic_names(count: int, seed: int = 0) -> list[str]:
	"""`count` distinct "First Last" names, in a repeatable order for the seed."""
	pool = [f"{first} {last}" for first in FIRST_NAMES for last in LAST_NAMES]
	if count > len(pool):
		raise ValueError(f"Only {len(pool)} distinct names available, asked for {count}")
	random.Random(seed).shuffle(pool)
	return pool[:count]


def demo_name_map(customers: dict[str, str], seed: int = 0) -> dict[str, str]:
	"""Map each synthetic customer id to one distinct realistic name, independent of input order."""
	ids = sorted(customers)
	return dict(zip(ids, realistic_names(len(ids), seed), strict=True))
