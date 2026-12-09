"""Validate execution coverage and score the frozen response excerpts."""
from collections import Counter, defaultdict
import argparse
import hashlib
from itertools import product
import json
from pathlib import Path
from run import parse, extract

root = Path(__file__).resolve().parent
raw_case_data = (root/"cases.json").read_bytes()
cases = {c["id"]: c for c in json.loads(raw_case_data)["cases"]}
assert len(cases) == 12
assert set(Counter(c["family"] for c in cases.values()).values()) == {2}
assert all({c["supported"] for c in cases.values() if c["family"] == family} == {False, True}
           for family in {c["family"] for c in cases.values()})
case_sha = hashlib.sha256(raw_case_data).hexdigest()
conditions = ("direct","checklist","guided_direct","guided_checklist")
grid = set(product(cases, conditions, (False, True))) | set(product(cases, ("words",), (False,)))


def parsed(row):
    choice = parse(row["response"])
    allowed = {"SUPPORTED","UNSUPPORTED"} if row["condition"]=="words" else {"A","B"}
    return choice if choice in allowed else None


def validate(rows):
    keys = [(r["case"],r["condition"],r["flip"]) for r in rows]
    assert len(keys) == len(grid) and set(keys) == grid
    for row in rows:
        truth = cases[row["case"]]["supported"]
        expected = ("SUPPORTED" if truth else "UNSUPPORTED") if row["condition"]=="words" else ("A" if truth != row["flip"] else "B")
        assert row["expected"] == expected
        assert row["predicted"] == parsed(row)
        chosen = row["predicted"]
        fault = ("invalid" if chosen is None else "correct" if chosen == expected else
                 "false_clear" if not truth else "false_reject")
        assert row["fault"] == fault


def summary(rows):
    for cond in (*conditions, "words"):
        rs = [r for r in rows if r["condition"]==cond]
        counters = Counter(r["fault"] for r in rs)
        by_case = defaultdict(list)
        for r in rs:
            by_case[r["case"]].append(r["fault"])
        stable = sum(all(x=="correct" for x in rs) for rs in by_case.values())
        wrong_letter = sum(
            all(r["predicted"]=="A" for r in rs if r["case"]==c)
            for c in by_case
        )
        print(rs[0]["model"], cond, dict(sorted(counters.items())),
              "" if cond=="words" else f"both mappings correct {stable}/12; picked A on both for {wrong_letter}/12")


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--collect", nargs=6)
    args=p.parse_args()
    if args.collect:
        bundle = {"case_sha256":case_sha,"models":{}}
        for name in args.collect:
            x=json.loads(Path(name).read_bytes())
            assert x["case_sha256"]==case_sha
            rows=[]
            for old in x["rows"]:
                r=dict(old)
                r["response"]=extract(r.pop("raw"))
                r["predicted"]=parsed(r)
                expected=r["expected"]
                truth=cases[r["case"]]["supported"]
                got=r["predicted"]
                r["fault"]=("invalid" if got is None else "correct" if got==expected else
                            "false_clear" if not truth else "false_reject")
                rows.append(r)
            assert len({r["model"] for r in rows})==1
            bundle["models"].setdefault(rows[0]["model"], []).extend(rows)
        for rows in bundle["models"].values():
            validate(rows)
        (root/"responses.json").write_text(json.dumps(bundle,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    bundle=json.loads((root/"responses.json").read_bytes())
    assert bundle["case_sha256"]==case_sha and len(bundle["models"])==2
    for rows in bundle["models"].values():
        validate(rows)
        summary(rows)
