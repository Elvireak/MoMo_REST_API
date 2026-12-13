import json
import os
import time
from bisect import bisect_left


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_FILE = os.path.join(ROOT, "dsa", "transactions.json")


# 1. LINEAR SEARCH
def linear_search(records, target_id):
    for record in records:
        if record["id"] == target_id:
            return record
    return None


# 2. DICTIONARY LOOKUP
def dict_lookup(index, target_id):
    return index.get(target_id)


# 3. BINARY SEARCH
def binary_search(records, ids, target_id):
    position = bisect_left(ids, target_id)

    if position < len(ids) and ids[position] == target_id:
        return records[position]

    return None


# Select transaction IDs that exist in the data
def pick_targets(records, k=200):
    step = max(1, len(records) // k)
    return [record["id"] for record in records[::step]]


# Measure the average time taken by a search method
def measure_time(search_function, targets, repeats):
    start = time.perf_counter()

    for _ in range(repeats):
        for target in targets:
            search_function(target)

    elapsed = time.perf_counter() - start

    return elapsed / (repeats * len(targets))


# Compare all three search methods
def benchmark(records, repeats=10):

    # Create dictionary index
    index = {record["id"]: record for record in records}

    # Prepare sorted IDs for binary search
    sorted_records = sorted(records, key=lambda record: record["id"])
    ids = [record["id"] for record in sorted_records]

    # IDs that exist in the data, and an ID that does NOT exist
    found_targets = pick_targets(records)
    missing_targets = [-1] * 50

    # Check that all three methods return the same results
    for target in found_targets + missing_targets:
        linear_result = linear_search(records, target)
        dictionary_result = dict_lookup(index, target)
        binary_result = binary_search(sorted_records, ids, target)

        assert linear_result == dictionary_result == binary_result

    results = {}
    for label, targets in (("found", found_targets), ("missing", missing_targets)):
        results[label] = (
            measure_time(lambda t: linear_search(records, t), targets, repeats),
            measure_time(lambda t: dict_lookup(index, t), targets, repeats),
            measure_time(lambda t: binary_search(sorted_records, ids, t), targets, repeats),
        )

    return results


def print_table(title, sizes, all_results, key):
    print(f"\n{title}\n")
    print(f"{'Records':>8} | {'Linear':>12} | {'Dictionary':>12} | {'Binary':>12}")
    print("-" * 55)
    for size in sizes:
        linear, dictionary, binary = all_results[size][key]
        print(
            f"{size:>8} | "
            f"{linear * 1_000_000:>12.3f} | "
            f"{dictionary * 1_000_000:>12.3f} | "
            f"{binary * 1_000_000:>12.3f}"
        )


# Main program
if __name__ == "__main__":

    # Load the actual transaction data
    with open(JSON_FILE, "r", encoding="utf-8") as file:
        transactions = json.load(file)

    print("MOMO TRANSACTION SEARCH COMPARISON", "\n")

    print("Total transactions:", len(transactions))

    if len(transactions) < 20:
        print("At least 20 transactions are required.")
        raise SystemExit

    # Test with different numbers of actual transactions
    sizes = [20, 100, 500, len(transactions)]
    all_results = {size: benchmark(transactions[:size]) for size in sizes}

    print("\nAverage search time per lookup (microseconds). Lower is faster.")
    print_table("TEST 1: searching for IDs that EXIST", sizes, all_results, "found")
    print_table("TEST 2: searching for an ID that does NOT exist (worst case)",
                sizes, all_results, "missing")

    print("\nTIME COMPLEXITY")
    print("Linear Search: O(n)")
    print("Dictionary Lookup: O(1) average")
    print("Binary Search: O(log n)")

    print("\nAll three methods successfully found the same transactions.")
