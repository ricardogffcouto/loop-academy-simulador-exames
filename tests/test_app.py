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


def test_bank_and_mocks_are_consistent():
    bank = load_bank()
    all_mocks = load_mocks(bank)
    mocks = [m for m in all_mocks if not m.get("themed")]
    assert len(mocks) == 6
    for m in all_mocks:
        if m.get("themed"):
            assert len(m["question_ids"]) == len(set(m["question_ids"])) == 50
    seen = [q for m in mocks for q in m["question_ids"]]
    assert len(seen) == len(set(seen)), "mocks must not share questions"
    for m in mocks:
        counts = {d: 0 for d in QUOTA_50}
        for q in m["question_ids"]:
            counts[bank[q]["domain"]] += 1
        assert counts == QUOTA_50


def test_student_flow_hides_answers_then_grades(client):
    a = client.post("/api/attempts", json={"name": "Ana Silva", "exam_id": "mock-1"}).json()
    assert len(a["questions"]) == 50
    assert all("answer" not in q and "explanation" not in q for q in a["questions"])
    import app.main
    q0, q1 = a["questions"][0], a["questions"][1]
    answers = {q0["id"]: app.main.BANK[q0["id"]]["answer"], q1["id"]: [9]}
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
    right = app.main.BANK[multi["id"]]["answer"]
    rv = client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": {multi["id"]: right[:1]}}).json()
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
    right = {q: app.main.BANK[q]["answer"] for q in ids[:5]}
    client.post(f"/api/attempts/{a['attempt_id']}/submit", json={"answers": right})
    # same student, different spacing and case
    assert client.get("/api/erradas", params={"name": " rita "}).json()["n"] == 15
    e = client.post("/api/attempts", json={"name": "RITA", "exam_id": "erradas"}).json()
    assert sorted(q["id"] for q in e["questions"]) == sorted(ids[5:])
    assert e["time_limit_s"] == 15 * 72
    # fixing two of them in the review takes them off the list; other students are not affected
    fixed = {q: app.main.BANK[q]["answer"] for q in ids[5:7]}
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
