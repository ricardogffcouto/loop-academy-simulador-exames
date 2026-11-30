"""Question bank: loading, validation and exam definitions."""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK_DIR = ROOT / "data" / "bank"
MOCKS_FILE = ROOT / "data" / "mocks.json"

# Official NCA-GENL domains and weights (nvidia.com, Nov 2026).
DOMAINS = {
    "core": ("Core Machine Learning and AI Knowledge", 0.30),
    "sw": ("Software Development", 0.24),
    "exp": ("Experimentation", 0.22),
    "da": ("Data Analysis and Visualization", 0.14),
    "tai": ("Trustworthy AI", 0.10),
}
# A 50-question exam split by those weights.
QUOTA_50 = {"core": 15, "sw": 12, "exp": 11, "da": 7, "tai": 5}

EXAM_MINUTES = 60
DRILL_SIZE = 20
DRILL_MINUTES = 24


# The 8 study themes from the class report on mock results (LoopFuture_Academy_AI_Exame_Simulados.pdf).
# Each bank topic belongs to exactly one, so students can see which theme a missed question trains.
TEMAS = {
    "Stack NVIDIA": ["NVIDIA stack", "NVIDIA NIM", "NeMo", "RAPIDS", "TensorRT", "TensorRT-LLM",
                     "Triton Inference Server"],
    "Inferência e desempenho": ["Inference optimization", "Quantization", "Parallelism", "GPU sizing",
                                "Hardware selection", "Training efficiency", "Training optimization", "ONNX",
                                "Deployment", "Deployment metrics"],
    "Arquitetura e deep learning": ["Transformer architecture", "Transformer attention", "Model architecture",
                                    "Model families", "Deep learning", "ML fundamentals", "Generative models",
                                    "Multimodal", "LLM fundamentals", "Tokenization", "Embeddings", "Decoding",
                                    "Scaling laws", "Classic NLP"],
    "Fine-tuning e alinhamento": ["Fine-tuning", "PEFT", "PEFT / LoRA", "PEFT / QLoRA", "Alignment",
                                  "Alignment / RLHF", "Alignment / DPO", "Customization strategy"],
    "Avaliação e métricas": ["Classification metrics", "Regression metrics", "Retrieval metrics", "Benchmarks",
                             "LLM evaluation metrics", "LLM-as-a-judge", "Human evaluation", "RAG evaluation",
                             "Testing LLM apps", "Model comparison", "Training curves", "Evaluating technologies"],
    "Trustworthy AI": ["NIST AI RMF", "Bias", "Privacy", "Privacy and consent", "Safety", "Transparency",
                       "Explainability", "Accountability", "NVIDIA Trustworthy AI", "NeMo Guardrails",
                       "Prompt injection"],
    "RAG e aplicações com LLMs": ["RAG", "Vector databases", "Prompt engineering", "LLM application development"],
    "Dados e experimentação": ["Data preparation", "Data analysis", "Data mining", "Data wrangling", "Statistics",
                               "Visualization", "Experiment design", "Experiment tracking", "Python libraries"],
}
TEMA_OF = {topic: tema for tema, topics in TEMAS.items() for topic in topics}

# Where each question is taught in the 2026 AI Track: labs and study sheets, as students know them.
# The review shows them under every question ("Onde estudar").
MATERIAIS = {
    "lab0": "Lab 0 · Setup", "lab1": "Lab 1 · Embeddings", "lab1b": "Lab 1B · Classificar",
    "lab2": "Lab 2 · Primeiro RAG", "lab3": "Lab 3 · Ingestão e chunking", "lab4": "Lab 4 · Bases vetoriais",
    "lab5": "Lab 5 · Avaliar RAG", "lab6": "Lab 6 · Otimizar RAG", "lab7": "Lab 7 · Prompting e descodificação",
    "lab8": "Lab 8 · LangGraph e estado", "lab9": "Lab 9 · Reflexão e avaliação", "lab10": "Lab 10 · Ferramentas e ReAct",
    "lab11": "Lab 11 · LoRA e fine-tuning", "lab12": "Lab 12 · Guardrails e enviesamento",
    "lab13": "Lab 13 · Inferência e quantização", "lab14": "Lab 14 · Stack NVIDIA", "lab15": "Lab 15 · Dados e estatística",
    "lab16": "Lab 16 · Treinar uma rede", "lab17": "Lab 17 · Texto antes dos Transformers",
    "dia1": "Ficha Exame · Dia 1 (prompt, tokens, fine-tuning)", "dia2": "Ficha Exame · Dia 2 (Transformers, métricas)",
    "dia3": "Ficha Exame · Dia 3 (agentes, LoRA, dados)", "dia4": "Ficha Exame · Dia 4 (alinhamento, guardrails)",
    "dia5": "Ficha Exame · Dia 5 (stack NVIDIA, quantização)",
    "tema1": "Ficha Tema 1 · Deep learning", "tema2": "Ficha Tema 2 · Texto e Transformers",
    "tema3": "Ficha Tema 3 · Dados e estatística", "tema4": "Ficha Tema 4 · Inferência e desempenho",
    "tema5": "Ficha Tema 5 · Stack NVIDIA", "tema6": "Ficha Tema 6 · IA de confiança e alinhamento",
    "tema7": "Ficha Tema 7 · RAG e aplicações",
    "simulados": "Ficha Simulados (o que estão a falhar)", "metricas": "Ficha Métricas (semana 1)",
    "avaliar": "Ficha Avaliação RAG (semana 1)", "otimizar": "Ficha Otimização RAG (semana 1)",
    "deploy": "Ficha Deploy (semana 1)", "skills": "Ficha Skills e MCP (semana 1)",
    "golden": "Ficha Golden dataset (semana 1)", "dli": "Curso DLI Fundamentals of Deep Learning",
}
# Default materials per topic, for questions without their own "study" list. A new question on a known topic
# gets these automatically; a new topic must be added here or the bank won't load.
TOPIC_STUDY = {
    "Accountability": ["lab12", "tema6"], "Alignment": ["lab12", "tema6"], "Alignment / DPO": ["lab12", "dia4"],
    "Alignment / RLHF": ["lab12", "dia4", "tema6"], "Benchmarks": ["lab9", "dia2", "tema7"],
    "Bias": ["lab12", "tema6"], "Classic NLP": ["lab17", "tema2"], "Classification metrics": ["lab15", "metricas", "tema3"],
    "Customization strategy": ["lab2", "dia1"], "Data analysis": ["lab15", "tema3"], "Data mining": ["lab15", "tema3"],
    "Data preparation": ["lab9", "dia3", "tema6"], "Data wrangling": ["lab15", "tema3"], "Decoding": ["lab7", "dia1"],
    "Deep learning": ["lab16", "tema1"], "Deployment": ["lab13", "tema4", "deploy"],
    "Deployment metrics": ["lab13", "tema4"], "Embeddings": ["lab1", "lab17", "tema2"],
    "Evaluating technologies": ["lab1", "deploy"], "Experiment design": ["lab9", "dia2"],
    "Experiment tracking": ["tema1"], "Explainability": ["lab12", "tema6"], "Fine-tuning": ["lab11", "dia1", "dia3"],
    "GPU sizing": ["tema4", "dia3"], "Generative models": ["lab17", "tema2"], "Hardware selection": ["lab13", "tema4"],
    "Human evaluation": ["avaliar"], "Inference optimization": ["lab13", "tema4"],
    "LLM application development": ["lab8", "lab10", "tema7"], "LLM evaluation metrics": ["lab9", "dia2", "tema7"],
    "LLM fundamentals": ["lab17", "dia1", "tema2"], "LLM-as-a-judge": ["lab9", "avaliar"],
    "ML fundamentals": ["lab16", "tema1"], "Model architecture": ["dia2", "tema4", "simulados"],
    "Model comparison": ["tema7"], "Model families": ["dia2"], "Multimodal": ["lab17", "tema2"],
    "NIST AI RMF": ["lab12", "tema6"], "NVIDIA NIM": ["lab14", "tema5"], "NVIDIA Trustworthy AI": ["dia4"],
    "NVIDIA stack": ["lab14", "tema5"], "NeMo": ["lab11", "dia3", "tema5"], "NeMo Guardrails": ["lab12", "dia4"],
    "ONNX": ["lab14", "tema5"], "PEFT": ["lab11", "dia1", "tema6"], "PEFT / LoRA": ["lab11", "dia3", "tema6"],
    "PEFT / QLoRA": ["lab11", "dia3"], "Parallelism": ["lab14", "tema4"], "Privacy": ["lab12", "tema6"],
    "Privacy and consent": ["lab12", "dia4"], "Prompt engineering": ["lab7", "tema7"],
    "Prompt injection": ["lab7", "tema6"], "Python libraries": ["lab15", "tema3"], "Quantization": ["lab13", "dia5", "tema4"],
    "RAG": ["lab2", "otimizar", "tema7"], "RAG evaluation": ["lab5", "avaliar"], "RAPIDS": ["lab14", "tema5"],
    "Regression metrics": ["lab15", "tema3"], "Retrieval metrics": ["lab6", "metricas", "avaliar"],
    "Safety": ["lab12", "tema6"], "Scaling laws": ["dia3"], "Statistics": ["lab15", "tema3"],
    "TensorRT": ["lab14", "tema5"], "TensorRT-LLM": ["tema5", "tema4"], "Testing LLM apps": ["lab5", "golden", "deploy"],
    "Tokenization": ["lab7", "dia1"], "Training curves": ["lab16", "tema1"], "Training efficiency": ["lab13", "tema4"],
    "Training optimization": ["lab16", "tema1"], "Transformer architecture": ["lab17", "dia2", "simulados"],
    "Transformer attention": ["dia2"], "Transparency": ["lab12", "dia4", "tema6"],
    "Triton Inference Server": ["lab14", "tema5"], "Vector databases": ["lab4", "tema7"],
    "Visualization": ["lab15", "tema3"],
}


def study_of(q: dict) -> list[str]:
    """Material labels for a question: its own "study" list, or its topic's default."""
    return [MATERIAIS[k] for k in q.get("study") or TOPIC_STUDY[q["topic"]]]

# Bank versions. v1 (ids 001-200, 22-25 Nov) was memorized by the class, so it was retired on 30 Nov 2026:
# retired questions never enter a new exam, but stay loaded forever so every old attempt, review and
# "As que erraste" keeps working. v2 ids start at 201.
V2_FIRST_ID = 201


def is_v1(q: dict) -> bool:
    return int(q["id"].rsplit("-", 1)[1]) < V2_FIRST_ID


# Single questions can also be retired with a "retired" field (the reason). On 30 Nov 2026 the v2 questions
# that went deeper than the NCA-GENL (inference internals, configs, product trivia, calculations) were retired
# this way: test-takers report "which tool, and why" questions, not internals. Like v1, they stay loaded forever.
def is_active(q: dict) -> bool:
    """Questions new exams (random, drills, Simulados 7-12) and "As que erraste" can draw on."""
    return not is_v1(q) and not q.get("retired")


# "As que erraste": up to 50 questions at the real exam's pace (72 s each).
REVIEW_MAX = 50
REVIEW_S_PER_Q = 72


class BankError(ValueError):
    pass


def validate(q: dict, where: str) -> None:
    required = ["id", "domain", "topic", "type", "question", "options", "answer", "explanation", "source"]
    missing = [k for k in required if k not in q]
    if missing:
        raise BankError(f"{where}: missing {missing}")
    if q["domain"] not in DOMAINS:
        raise BankError(f"{where}: unknown domain {q['domain']}")
    if q["topic"] not in TEMA_OF:
        raise BankError(f"{where}: topic {q['topic']!r} has no tema: add it to TEMAS in app/bank.py")
    if q["topic"] not in TOPIC_STUDY:
        raise BankError(f"{where}: topic {q['topic']!r} has no study material: add it to TOPIC_STUDY in app/bank.py")
    unknown = [k for k in q.get("study", []) if k not in MATERIAIS]
    if unknown:
        raise BankError(f"{where}: unknown study material {unknown}: see MATERIAIS in app/bank.py")
    n = len(q["options"])
    if q["type"] == "single":
        if n != 4 or len(q["answer"]) != 1:
            raise BankError(f"{where}: single needs 4 options and 1 answer")
    elif q["type"] == "multi":
        if n != 5 or len(q["answer"]) != 2:
            raise BankError(f"{where}: multi needs 5 options and 2 answers")
        if "(Select two.)" not in q["question"]:
            raise BankError(f"{where}: multi stem must say (Select two.)")
    else:
        raise BankError(f"{where}: unknown type {q['type']}")
    if len(set(q["options"])) != n:
        raise BankError(f"{where}: duplicate options")
    if any(not 0 <= a < n for a in q["answer"]) or len(set(q["answer"])) != len(q["answer"]):
        raise BankError(f"{where}: bad answer indices")
    if "retired" in q and not (isinstance(q["retired"], str) and q["retired"]):
        raise BankError(f"{where}: retired must say why")
    src = q["source"]
    if not (isinstance(src, dict) and src.get("url", "").startswith("http") and src.get("title")):
        raise BankError(f"{where}: source needs title and url")


def load_bank() -> dict[str, dict]:
    bank: dict[str, dict] = {}
    for path in sorted(BANK_DIR.glob("*.json")):
        for i, q in enumerate(json.loads(path.read_text())["questions"]):
            where = f"{path.name}#{i} ({q.get('id')})"
            validate(q, where)
            if q["id"] in bank:
                raise BankError(f"{where}: duplicate id")
            bank[q["id"]] = q
    return bank


def load_mocks(bank: dict[str, dict]) -> list[dict]:
    if not MOCKS_FILE.exists():
        return []
    mocks = json.loads(MOCKS_FILE.read_text())["mocks"]
    for m in mocks:
        unknown = [qid for qid in m["question_ids"] if qid not in bank]
        if unknown:
            raise BankError(f"{m['id']}: unknown questions {unknown}")
    return mocks


def by_domain(bank: dict[str, dict]) -> dict[str, list[str]]:
    """Active question ids per domain: the only pool new random mocks and drills draw from."""
    groups: dict[str, list[str]] = {d: [] for d in DOMAINS}
    for qid, q in bank.items():
        if is_active(q):
            groups[q["domain"]].append(qid)
    return groups


def random_exam(bank: dict[str, dict], rng: random.Random) -> list[str]:
    groups = by_domain(bank)
    ids: list[str] = []
    for d, n in QUOTA_50.items():
        ids += rng.sample(groups[d], min(n, len(groups[d])))
    rng.shuffle(ids)
    return ids


def unseen_exam(bank: dict[str, dict], seen: set[str], rng: random.Random) -> list[str]:
    """"Só perguntas novas": the random mock's domain split, drawn only from active questions this student
    has never had in an attempt. A domain with too few unseen questions gives what it has."""
    ids: list[str] = []
    for d, n in QUOTA_50.items():
        pool = [q for q in by_domain(bank)[d] if q not in seen]
        ids += rng.sample(pool, min(n, len(pool)))
    rng.shuffle(ids)
    return ids


def drill_exam(bank: dict[str, dict], domain: str, rng: random.Random) -> list[str]:
    pool = by_domain(bank)[domain]
    return rng.sample(pool, min(DRILL_SIZE, len(pool)))


def exam_catalog(bank: dict[str, dict], mocks: list[dict]) -> list[dict]:
    """Every exam a student can start: the fixed mocks, a random mock and one drill per domain."""
    # Mocks made only of retired v1 questions stay startable (and every old attempt reviewable), listed apart.
    exams = [
        {"id": m["id"], "title": m["title"], "kind": "mock-v1" if all(is_v1(bank[q]) for q in m["question_ids"]) else "mock",
         "n": len(m["question_ids"]), "minutes": EXAM_MINUTES}
        for m in mocks
    ]
    exams.append({"id": "erradas", "title": "As que erraste", "kind": "review", "n": REVIEW_MAX,
                  "minutes": REVIEW_MAX * REVIEW_S_PER_Q // 60})
    exams.append({"id": "aleatorio", "title": "Simulado aleatório", "kind": "random", "n": sum(QUOTA_50.values()),
                  "minutes": EXAM_MINUTES})
    exams.append({"id": "inedito", "title": "Simulado aleatório · só perguntas novas", "kind": "unseen",
                  "n": sum(QUOTA_50.values()), "minutes": EXAM_MINUTES})
    counts = {d: len(v) for d, v in by_domain(bank).items()}
    for d, (name, _) in DOMAINS.items():
        exams.append({"id": f"treino-{d}", "title": f"Treino · {name}", "kind": "drill", "domain": d,
                      "n": min(DRILL_SIZE, counts[d]), "minutes": DRILL_MINUTES, "pool": counts[d]})
    return exams


def pick_questions(exam_id: str, bank: dict[str, dict], mocks: list[dict]) -> tuple[str, list[str], int] | None:
    """(title, question ids, time limit in seconds) for an exam id, or None if unknown."""
    rng = random.Random()
    for m in mocks:
        if m["id"] == exam_id:
            return m["title"], list(m["question_ids"]), EXAM_MINUTES * 60
    if exam_id == "aleatorio":
        return "Simulado aleatório", random_exam(bank, rng), EXAM_MINUTES * 60
    if exam_id.startswith("treino-") and exam_id[7:] in DOMAINS:
        d = exam_id[7:]
        return f"Treino · {DOMAINS[d][0]}", drill_exam(bank, d, rng), DRILL_MINUTES * 60
    return None


def review_exam(failed: list[str], rng: random.Random) -> tuple[str, list[str], int]:
    """The student's currently-failed questions, shuffled, capped at REVIEW_MAX."""
    ids = rng.sample(failed, min(REVIEW_MAX, len(failed)))
    return "As que erraste", ids, len(ids) * REVIEW_S_PER_Q


def new_order(q: dict, rng: random.Random) -> list[int]:
    """A fresh option order for one attempt: display position i shows original option order[i].
    Answers are always stored as original indices, so the bank and old attempts never depend on it."""
    order = list(range(len(q["options"])))
    rng.shuffle(order)
    return order


def is_correct(q: dict, chosen: list[int] | None) -> bool:
    # All-or-nothing, as on the real exam: a "select two" question needs both right picks.
    return chosen is not None and sorted(chosen) == sorted(q["answer"])
