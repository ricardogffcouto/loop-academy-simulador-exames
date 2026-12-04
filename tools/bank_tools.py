"""Maintenance tools for the question bank.

    python3 tools/bank_tools.py check            # validate + quality report (answer length bias, positions, counts)
    python3 tools/bank_tools.py apply FIX.json   # merge per-question overrides into the bank files
    python3 tools/bank_tools.py shuffle          # shuffle option order of NEW questions only (marks them "shuffled")
    python3 tools/bank_tools.py mocks            # rebuild the v2 mocks (Simulado 7-12): 6 disjoint mocks of 50, exam split
    python3 tools/bank_tools.py mocks-new F.json ...  # 6 more mocks from only these bank files, after the last mock
    python3 tools/bank_tools.py links            # check that every source URL answers
    python3 tools/bank_tools.py similar          # v2 questions that look like a v1 question (memorized answers carry over)
"""

import collections
import json
import random
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.bank import BANK_DIR, DOMAINS, MOCKS_FILE, QUOTA_50, is_active, is_v1, load_bank  # noqa: E402

N_MOCKS = 6
FIRST_V2_MOCK = 7  # Simulados 1-6 are v1 and are never rebuilt: old attempts point at them


def files():
    return sorted(BANK_DIR.glob("*.json"))


def write(path: Path, questions: list[dict]) -> None:
    lines = ",\n".join(json.dumps(q, ensure_ascii=False) for q in questions)
    path.write_text('{"questions": [\n' + lines + "\n]}\n")


def check() -> None:
    bank = load_bank()  # raises on any schema problem
    qs = list(bank.values())
    by = collections.Counter((q["domain"], q["type"]) for q in qs)
    print(f"{len(qs)} questions")
    for d in DOMAINS:
        n = by[(d, "single")] + by[(d, "multi")]
        print(f"  {d:5} {n:4}  (multi {by[(d, 'multi')]})  need {QUOTA_50[d] * N_MOCKS} for {N_MOCKS} mocks")
    multi = sum(q["type"] == "multi" for q in qs)
    print(f"select-two share: {100 * multi / len(qs):.0f}%")
    default = [q["id"] for q in qs if not q.get("study")]
    print(f"without their own study list (using the topic default): {len(default)}", *default[:20])

    singles = [q for q in qs if q["type"] == "single"]
    longest = [q for q in singles if max(range(4), key=lambda i: len(q["options"][i])) == q["answer"][0]]
    much = [q for q in singles
            if len(q["options"][q["answer"][0]]) > 1.25 * max(len(o) for i, o in enumerate(q["options"]) if i != q["answer"][0])]
    print(f"correct option is the longest: {len(longest)}/{len(singles)} ({100 * len(longest) / len(singles):.0f}%, chance = 25%)")
    print(f"correct option >25% longer than every distractor: {len(much)}")
    for q in much:
        print("   ", q["id"])
    v2 = [q for q in qs if is_active(q)]
    print(f"active: {len(v2)} (v2 retired for depth: {sum(bool(q.get('retired')) for q in qs)})  " + "  ".join(
        f"{d} {sum(q['domain'] == d for q in v2)}/{QUOTA_50[d] * N_MOCKS}" for d in DOMAINS))
    pos = collections.Counter(a for q in qs for a in q["answer"])
    print("answer positions:", dict(sorted(pos.items())))
    texts = collections.Counter(q["question"].strip().lower() for q in qs)
    dup = [t for t, n in texts.items() if n > 1]
    if dup:
        print("DUPLICATE STEMS:", dup)


def apply(fix_path: str) -> None:
    fixes = json.loads(Path(fix_path).read_text())
    seen = set()
    for path in files():
        qs = json.loads(path.read_text())["questions"]
        for q in qs:
            if q["id"] in fixes:
                fix = dict(fixes[q["id"]])
                for i, text in fix.pop("opt", {}).items():  # replace single options by index
                    q["options"][int(i)] = text
                q.update(fix)
                seen.add(q["id"])
        write(path, qs)
    missing = set(fixes) - seen
    if missing:
        raise SystemExit(f"unknown ids in fix file: {sorted(missing)}")
    load_bank()
    print(f"applied {len(seen)} fixes")


def shuffle() -> None:
    for path in files():
        qs = json.loads(path.read_text())["questions"]
        for q in qs:
            if q.get("shuffled"):  # never reorder a live question: attempts store answers as option positions
                continue
            q["shuffled"] = True
            rng = random.Random(f"shuffle:{q['id']}")
            order = list(range(len(q["options"])))
            rng.shuffle(order)
            q["options"] = [q["options"][i] for i in order]
            q["answer"] = sorted(order.index(a) for a in q["answer"])
        write(path, qs)
    print("shuffled")


def mocks() -> None:
    """Rebuild Simulados 7-12 from all active questions."""
    bank = {qid: q for qid, q in load_bank().items() if is_active(q)}
    write_mocks(bank, FIRST_V2_MOCK, random.Random("mocks-v2"))


def mocks_new(file_names: list[str]) -> None:
    """Build 6 more mocks only from the questions in the given bank files (e.g. a new batch nobody has seen),
    numbered after the last mock. Every existing mock stays exactly as it is."""
    names = set(file_names)
    unknown = names - {p.name for p in files()}
    if unknown:
        raise SystemExit(f"unknown bank files: {sorted(unknown)}")
    batch = {q["id"] for p in files() if p.name in names for q in json.loads(p.read_text())["questions"]}
    bank = {qid: q for qid, q in load_bank().items() if qid in batch and is_active(q)}
    existing = json.loads(MOCKS_FILE.read_text())["mocks"]
    used = {qid for m in existing for qid in m["question_ids"]}
    if used & bank.keys():
        raise SystemExit(f"already in a mock: {sorted(used & bank.keys())[:10]}")
    first = max(int(n) for m in existing if (n := m["id"].split("-")[1]).isdigit()) + 1
    write_mocks(bank, first, random.Random(f"mocks-{first}"))


def write_mocks(bank: dict[str, dict], first: int, rng: random.Random) -> None:
    """Deal each domain's questions round-robin over N_MOCKS mocks numbered from `first`, sorted by topic, so
    every mock gets the same domain split, a spread of topics and a similar number of select-two items."""
    decks: list[list[str]] = [[] for _ in range(N_MOCKS)]
    multi_count = [0] * N_MOCKS
    for d, quota in QUOTA_50.items():
        pool = sorted((q for q in bank.values() if q["domain"] == d), key=lambda q: q["id"])
        if len(pool) < quota * N_MOCKS:
            raise SystemExit(f"{d}: {len(pool)} questions, need {quota * N_MOCKS}")
        # More questions than the mocks need: a seeded random pick, so no topic (or the select-two items,
        # which sort first) is cut just for its place in the sort order. The rest stay in random mocks and drills.
        pool = sorted(rng.sample(pool, quota * N_MOCKS), key=lambda q: (q["type"], q["topic"], q["id"]))
        taken = [0] * N_MOCKS
        for i, q in enumerate(pool):
            open_decks = [m for m in range(N_MOCKS) if taken[m] < quota]
            if q["type"] == "multi":  # select-two items go to the mock that has fewest so far
                m = min(open_decks, key=lambda m: (multi_count[m], taken[m]))
                multi_count[m] += 1
            else:  # singles are sorted by topic, so dealing in turn spreads the topics
                m = min(open_decks, key=lambda m: (taken[m], (m - i) % N_MOCKS))
            decks[m].append(q["id"])
            taken[m] += 1
    out = []
    for i, ids in enumerate(decks, first):
        rng.shuffle(ids)
        out.append({"id": f"mock-{i}", "title": f"Simulado {i}", "question_ids": ids})
    # Keep every other mock exactly as it is (v1 mocks for old attempts, themed ones, other batches); a rebuilt
    # mock keeps its place in the list, a new one goes at the end.
    all_mocks = json.loads(MOCKS_FILE.read_text())["mocks"] if MOCKS_FILE.exists() else []
    index = {m["id"]: i for i, m in enumerate(all_mocks)}
    for m in out:
        if m["id"] in index:
            all_mocks[index[m["id"]]] = m
        else:
            all_mocks.append(m)
    MOCKS_FILE.write_text(json.dumps({"mocks": all_mocks}, indent=1) + "\n")
    for m in out:
        dom = collections.Counter(bank[q]["domain"] for q in m["question_ids"])
        multi = sum(bank[q]["type"] == "multi" for q in m["question_ids"])
        print(m["id"], dict(dom), "multi", multi)


def links() -> None:
    bank = load_bank()
    urls = sorted({q["source"]["url"] for q in bank.values()})

    def probe(url):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (link check)"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return url, r.status
        except Exception as e:  # noqa: BLE001 - report every failure kind
            return url, getattr(e, "code", None) or type(e).__name__

    with ThreadPoolExecutor(16) as ex:
        results = list(ex.map(probe, urls))
    bad = [(u, s) for u, s in results if s != 200]
    print(f"{len(urls)} urls, {len(bad)} not 200")
    for u, s in bad:
        ids = [q["id"] for q in bank.values() if q["source"]["url"] == u]
        print(f"  {s}  {u}  {ids}")


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def similar() -> None:
    """Flag bank-v2 questions whose stem or correct answer is close to a v1 question's.
    v2 must test v1's concepts from a new angle: a student who memorized v1 should gain nothing."""
    bank = load_bank()
    v1 = [q for q in bank.values() if is_v1(q)]
    v2 = [q for q in bank.values() if not is_v1(q)]
    keyed = lambda q: words(" ".join(q["options"][a] for a in q["answer"]))  # noqa: E731
    flagged = 0
    for q in v2:
        stem, key = words(q["question"]), keyed(q)
        best = max(v1, key=lambda o: max(jaccard(stem, words(o["question"])), jaccard(key, keyed(o))))
        s_stem, s_key = jaccard(stem, words(best["question"])), jaccard(key, keyed(best))
        if s_stem >= 0.45 or s_key >= 0.6:
            flagged += 1
            print(f"{q['id']} ~ {best['id']}  stem {s_stem:.2f}  answer {s_key:.2f}")
    print(f"{len(v2)} v2 questions, {flagged} look like a v1 question")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "apply":
        apply(sys.argv[2])
    elif cmd == "mocks-new":
        mocks_new(sys.argv[2:])
    else:
        {"check": check, "shuffle": shuffle, "mocks": mocks, "links": links, "similar": similar}[cmd]()
