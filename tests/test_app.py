import json
import importlib

import pytest
from fastapi.testclient import TestClient

from app.bank import QUOTA_50, load_bank, load_mocks


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SIM_DB", str(tmp_path / "t.db"))
    monkeypatch.setenv("SIM_ADMIN_TOKEN", "segredo")
    import app.main
    importlib.reload(app.main)
    return TestClient(app.main.app)


def shown(q: dict) -> list[int]:
    """The right answer as display positions of a question the API sent (options are shuffled per attempt)."""
    import app.main
    bank_q = app.main.BANK[q["id"]]
    return sorted(q["options"].index(bank_q["options"][a]) for a in bank_q["answer"])


def test_bank_and_mocks_are_consistent():
    bank = load_bank()
    all_mocks = load_mocks(bank)
    from app.bank import is_v1
    mocks = [m for m in all_mocks if not m.get("themed")]
    assert len(mocks) == 18
    for m in all_mocks:
        if m.get("themed"):
            assert len(m["question_ids"]) == len(set(m["question_ids"])) == 50
    v1 = [m for m in mocks if all(is_v1(bank[q]) for q in m["question_ids"])]
    v2 = [m for m in mocks if not any(is_v1(bank[q]) for q in m["question_ids"])]
    assert [m["id"] for m in v1] == [f"mock-{i}" for i in range(1, 7)]
    # 7-12 from the 30 Nov bank, 13-18 only from the 4 Dec batch: no question shared across all twelve
    assert [m["id"] for m in v2] == [f"mock-{i}" for i in range(7, 19)]
    for group in (v1, v2):
        seen = [q for m in group for q in m["question_ids"]]
        assert len(seen) == len(set(seen)), "mocks of one bank must not share questions"
    for m in mocks:
        counts = {d: 0 for d in QUOTA_50}
        for q in m["question_ids"]:
            counts[bank[q]["domain"]] += 1
        assert counts == QUOTA_50


def test_student_flow_hides_answers_then_grades(client):
    a = client.post("/api/attempts", json={"name": "Ana Silva", "exam_id": "mock-1"}).json()
    assert len(a["questions"]) == 50
    assert all("answer" not in q and "explanation" not in q for q in a["questions"])
    q0, q1 = a["questions"][0], a["questions"][1]
    answers = {q0["id"]: shown(q0), q1["id"]: [9]}
    rv = client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": answers}).json()
    assert rv["correct"] == 1 and rv["total"] == 50 and rv["pct"] == 2
    assert sum(d["total"] for d in rv["domains"]) == 50
    first = next(q for q in rv["questions"] if q["id"] == q0["id"])
    assert first["correct"] and first["explanation"] and first["source"]["url"]
    # submitting twice returns the stored result instead of regrading
    again = client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": {}}).json()
    assert again["correct"] == 1


def test_select_two_is_all_or_nothing(client):
    import app.main
    a = client.post("/api/attempts", json={"name": "Rui", "exam_id": "mock-2"}).json()
    multi = next(q for q in a["questions"] if q["type"] == "multi")
    rv = client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": {multi["id"]: shown(multi)[:1]}}).json()
    assert rv["correct"] == 0


def test_admin_needs_token_and_lists_who_missed(client):
    a = client.post("/api/attempts", json={"name": "Marta", "exam_id": "treino-tai"}).json()
    client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": {}})
    assert client.get("/api/admin/attempts").status_code == 401
    h = {"X-Admin-Token": "segredo"}
    rows = client.get("/api/admin/attempts", headers=h).json()["attempts"]
    assert rows[0]["name"] == "Marta" and rows[0]["pct"] == 0
    stats = client.get("/api/admin/questions", headers=h).json()["questions"]
    assert len(stats) == 20 and all(s["missed_by"] == ["Marta"] for s in stats)
    assert client.get("/api/admin/export.csv?token=segredo").text.startswith("nome,")
    assert client.delete(f"/api/admin/attempts/{a['attempt_id']}").status_code == 401
    assert client.delete(f"/api/admin/attempts/{a['attempt_id']}", headers=h).status_code == 200
    assert client.get("/api/admin/attempts", headers=h).json()["attempts"] == []
    import app.main
    with app.main.db() as conn:  # hidden, never removed
        assert conn.execute("SELECT deleted_at IS NOT NULL FROM attempts").fetchone()[0] == 1


def test_random_and_drill_exams(client):
    import app.main
    r = client.post("/api/attempts", json={"name": "Zé", "exam_id": "aleatorio"}).json()
    doms = [app.main.BANK[q["id"]]["domain"] for q in r["questions"]]
    assert {d: doms.count(d) for d in QUOTA_50} == QUOTA_50
    d = client.post("/api/attempts", json={"name": "Zé", "exam_id": "treino-sw"}).json()
    assert len(d["questions"]) == 20 and all(app.main.BANK[q["id"]]["domain"] == "sw" for q in d["questions"])
    assert client.post("/api/attempts", json={"name": "Zé", "exam_id": "nope"}).status_code == 404


def test_review_shows_tema_per_question(client):
    from app.bank import TEMAS
    a = client.post("/api/attempts", json={"name": "Ana", "exam_id": "mock-1"}).json()
    rv = client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": {}}).json()
    assert all(q["tema"] in TEMAS and q["domain_name"] for q in rv["questions"])
    assert sum(t["total"] for t in rv["temas"]) == 50
    assert all(q["study"] for q in rv["questions"]), "every question says where it is taught"


def test_every_question_has_its_own_study_list():
    from app.bank import MATERIAIS
    bank = load_bank()
    assert all(q.get("study") and set(q["study"]) <= set(MATERIAIS) for q in bank.values())


def test_new_question_falls_back_to_topic_and_rejects_unknowns():
    from app.bank import BankError, TOPIC_STUDY, study_of, validate
    q = dict(next(iter(load_bank().values())))
    q.pop("study")
    validate(q, "new")
    assert study_of(q) and len(study_of(q)) == len(TOPIC_STUDY[q["topic"]])
    with pytest.raises(BankError, match="study material"):
        validate({**q, "study": ["lab99"]}, "new")


def test_erradas_keeps_only_questions_still_wrong(client):
    import app.main
    assert client.post("/api/attempts", json={"name": "Rita", "exam_id": "erradas"}).status_code == 409
    a = client.post("/api/attempts", json={"name": "Rita", "exam_id": "treino-tai"}).json()
    ids = [q["id"] for q in a["questions"]]
    right = {q["id"]: shown(q) for q in a["questions"][:5]}
    client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": right})
    # same student, different spacing and case
    assert client.get("/api/erradas", params={"name": " rita "}).json()["n"] == 15
    e = client.post("/api/attempts", json={"name": "RITA", "exam_id": "erradas"}).json()
    assert sorted(q["id"] for q in e["questions"]) == sorted(ids[5:])
    assert e["time_limit_s"] == 15 * 72
    # fixing two of them in the review takes them off the list; other students are not affected
    fixed = {q["id"]: shown(q) for q in e["questions"] if q["id"] in ids[5:7]}
    client.post(f"/api/attempts/{e['attempt_id']}/submit", json={"answers": fixed})
    assert client.get("/api/erradas", params={"name": "Rita"}).json()["n"] == 13
    assert client.get("/api/erradas", params={"name": "Outro"}).json()["n"] == 0


def test_backup_returns_every_attempt(client, tmp_path):
    import sqlite3
    client.post("/api/attempts", json={"name": "Ana", "exam_id": "mock-1"})
    assert client.get("/api/admin/backup.db?token=errado").status_code == 401
    r = client.get("/api/admin/backup.db?token=segredo")
    assert r.status_code == 200
    (tmp_path / "copy.db").write_bytes(r.content)
    with sqlite3.connect(tmp_path / "copy.db") as conn:
        assert conn.execute("SELECT count(*) FROM attempts").fetchone()[0] == 1


def test_options_are_shuffled_per_attempt_but_stored_as_original_indices(client):
    import json
    import sqlite3
    import app.main
    a = client.post("/api/attempts", json={"name": "Ana", "exam_id": "aleatorio"}).json()
    q = a["questions"][0]
    bank_q = app.main.BANK[q["id"]]
    assert sorted(q["options"]) == sorted(bank_q["options"])
    # reloading the attempt shows the same order
    again = client.get(f"/api/attempts/{a['attempt_id']}").json()["questions"][0]
    assert again["options"] == q["options"]
    rv = client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": {q["id"]: shown(q)}}).json()
    item = next(i for i in rv["questions"] if i["id"] == q["id"])
    assert item["correct"] and item["options"] == q["options"] and item["chosen"] == item["answer"] == shown(q)
    with sqlite3.connect(app.main.DB_PATH) as conn:
        stored = json.loads(conn.execute("SELECT answers FROM attempts").fetchone()[0])
    assert stored[q["id"]] == bank_q["answer"]


def test_attempts_from_before_the_shuffle_review_exactly_as_before(client):
    """Rows written before 30 Nov have no option_orders: bank order, original indices, same score."""
    import json
    import app.main
    qids = next(m for m in app.main.MOCKS if m["id"] == "mock-1")["question_ids"]
    answers = {qids[0]: app.main.BANK[qids[0]]["answer"], qids[1]: [3]}
    with app.main.db() as conn:
        conn.execute("INSERT INTO attempts (id, name, name_key, exam_id, exam_title, question_ids, time_limit_s,"
                     " started_at, submitted_at, answers, correct, total) VALUES"
                     " ('old', 'Ana', 'ana', 'mock-1', 'Simulado 1', ?, 3600, 1, 2, ?, 1, 50)",
                     (json.dumps(qids), json.dumps(answers)))
    rv = client.get("/api/attempts/old").json()["review"]
    first = rv["questions"][0]
    assert first["options"] == app.main.BANK[qids[0]]["options"] and first["chosen"] == app.main.BANK[qids[0]]["answer"]
    assert rv["correct"] == 1 + sum(app.main.BANK[q]["answer"] == [3] for q in qids[1:2])


def test_v1_is_retired_from_new_exams_but_kept(client):
    import app.main
    from app.bank import is_v1
    assert any(is_v1(q) for q in app.main.BANK.values()), "v1 questions stay loaded for old attempts"
    for exam_id in ["aleatorio", "treino-core", "treino-tai"]:
        a = client.post("/api/attempts", json={"name": "Zé", "exam_id": exam_id}).json()
        assert not any(is_v1(app.main.BANK[q["id"]]) for q in a["questions"])
    kinds = {e["id"]: e["kind"] for e in client.get("/api/exams").json()["exams"]}
    assert kinds["mock-1"] == "mock-v1" and kinds["mock-lacunas"] == "mock-v1"
    assert client.post("/api/attempts", json={"name": "Zé", "exam_id": "mock-1"}).status_code == 200


def test_old_database_gets_the_new_column_without_losing_rows(tmp_path, monkeypatch):
    import importlib
    import sqlite3
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE attempts (id TEXT PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL,"
                     " exam_id TEXT NOT NULL, exam_title TEXT NOT NULL, question_ids TEXT NOT NULL,"
                     " time_limit_s INTEGER NOT NULL, started_at REAL NOT NULL, submitted_at REAL, answers TEXT,"
                     " correct INTEGER, total INTEGER NOT NULL)")
        conn.execute("INSERT INTO attempts VALUES ('x', 'A', 'a', 'mock-1', 'S1', '[]', 1, 1, 2, '{}', 0, 0)")
    monkeypatch.setenv("SIM_DB", str(path))
    import app.main
    importlib.reload(app.main)
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT count(*), max(option_orders IS NULL) FROM attempts").fetchone() == (1, 1)


def test_retired_questions_leave_new_exams_and_erradas_but_still_review(client):
    import app.main
    from app.bank import is_active
    retired = [q for q in app.main.BANK.values() if q.get("retired")]
    assert retired, "the 30 Nov depth retirement is in the bank"
    for exam_id in ["aleatorio", "treino-sw", "treino-da"]:
        a = client.post("/api/attempts", json={"name": "Rui", "exam_id": exam_id}).json()
        assert all(is_active(app.main.BANK[q["id"]]) for q in a["questions"])
    for m in app.main.MOCKS:
        if m["id"] in {f"mock-{i}" for i in range(7, 19)}:
            assert all(is_active(app.main.BANK[q]) for q in m["question_ids"])
    # an old attempt that had a retired question still reviews it, but "As que erraste" drops it
    qid = retired[0]["id"]
    with app.main.db() as conn:
        conn.execute("INSERT INTO attempts (id, name, name_key, exam_id, exam_title, question_ids, time_limit_s,"
                     " started_at, submitted_at, answers, total) VALUES ('old', 'Rui', 'rui', 'aleatorio', 'x', ?, 60,"
                     " 0, 10, '{}', 1)", (json.dumps([qid]),))
    assert [q["id"] for q in client.get("/api/attempts/old").json()["review"]["questions"]] == [qid]
    assert qid not in app.main.failed_questions("rui")


def test_overtime_grades_only_the_answers_given_in_time(client):
    import app.main
    a = client.post("/api/attempts", json={"name": "Inês", "exam_id": "mock-7"}).json()
    q0, q1, q2 = a["questions"][:3]
    # too early: the snapshot is refused
    assert client.post(f"/api/attempts/{a['attempt_id']}/time-up", json={"answers": {}}).status_code == 409
    with app.main.db() as conn:  # an hour passes
        conn.execute("UPDATE attempts SET started_at = started_at - 3700 WHERE id = ?", (a["attempt_id"],))
    in_time = {q0["id"]: shown(q0)}
    assert client.post(f"/api/attempts/{a['attempt_id']}/time-up", json={"answers": in_time}).json() == {"ok": True}
    # after 0:00 the student answers q1 right and changes nothing else
    final = {q0["id"]: shown(q0), q1["id"]: shown(q1)}
    rv = client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": final}).json()
    by = {q["id"]: q for q in rv["questions"]}
    assert rv["correct"] == 1 and rv["overtime"] and rv["overtime_n"] == 1 and rv["overtime_right"] == 1
    assert by[q0["id"]]["correct"] and not by[q0["id"]]["overtime"]
    assert not by[q1["id"]]["correct"] and by[q1["id"]]["overtime"] and by[q1["id"]]["correct_after"]
    assert not by[q2["id"]]["overtime"] and not rv["late"]
    # the late right answer still counts as known for "As que erraste"
    assert q1["id"] not in app.main.failed_questions("inês")


def test_overtime_falls_back_to_the_browser_snapshot(client):
    import app.main
    a = client.post("/api/attempts", json={"name": "Inês", "exam_id": "mock-8"}).json()
    q0 = a["questions"][0]
    with app.main.db() as conn:
        conn.execute("UPDATE attempts SET started_at = started_at - 3700 WHERE id = ?", (a["attempt_id"],))
    rv = client.post(f"/api/attempts/{a['attempt_id']}/submit",
                     json={"answers": {q0["id"]: shown(q0)}, "in_time": {}}).json()
    assert rv["correct"] == 0 and rv["overtime_n"] == 1


def test_unseen_mock_never_repeats_a_question(client):
    import app.main
    first = client.post("/api/attempts", json={"name": "Tiago", "exam_id": "inedito"}).json()
    ids = {q["id"] for q in first["questions"]}
    assert len(ids) == 50 and first["time_limit_s"] == 3600
    counts = {}
    for q in first["questions"]:
        counts[q["domain"]] = counts.get(q["domain"], 0) + 1
    assert counts == QUOTA_50
    seen = set(ids)
    for _ in range(len(app.main.BANK) // 50):  # keep going until the bank runs dry: never a repeat
        r = client.post("/api/attempts", json={"name": "tiago", "exam_id": "inedito"})
        if r.status_code == 409:
            break
        new = {q["id"] for q in r.json()["questions"]}
        assert not new & seen
        seen |= new
    else:
        raise AssertionError("the unseen pool should run out")
    assert client.get("/api/ineditas", params={"name": "Tiago"}).json() == {"n": 0, "left": 0}
    assert client.get("/api/ineditas", params={"name": "Outra"}).json()["n"] == 50
