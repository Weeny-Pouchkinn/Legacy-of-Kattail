"""Measure retrieval volume, not billing. Run python -B agent_tools/benchmark_lok.py."""
from argparse import Namespace
from time import perf_counter
import lok

CASES = [
    ("focus", "CKG_at_the_heart_of_the_herzlands", "completion_reward"),
    ("effect", "CKG_increase_crown_authority", None),
    ("decision", "CKG_debug_dispatch", None),
    ("effect", "change_state_majority_species", None),
    ("state", "145", None),
]


def main():
    db = lok.index()
    db.close()
    t = perf_counter()
    db = lok.index()
    print(f"Warm refresh {perf_counter()-t:.3f}s excluding interpreter and imports")
    print("UTF-8 bytes: ID | whole source | 61-line context | exact lookup | lookup ms")
    for kind, name, part in CASES:
        rel, line = db.execute("SELECT path,line FROM hits WHERE name=? AND kind=?", (name, kind)).fetchone()
        data = (lok.ROOT / rel).read_bytes()
        context = b"".join(data.splitlines(True)[max(0, line-31):line+30])
        args = Namespace(command="show", name=name, part=part, option=None)
        start = perf_counter()
        result = "\n".join(lok.lookup(db, args)).encode()
        print(f"{name} | {len(data)} | {len(context)} | {len(result)} | {(perf_counter()-start)*1000:.2f}")
    db.close()


if __name__ == "__main__":
    main()
