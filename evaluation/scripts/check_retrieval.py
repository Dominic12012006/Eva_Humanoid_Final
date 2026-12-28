"""T2-B diagnostic, no LLM calls: is each campus question's handbook evidence quote inside the top-3 retrieved chunks?
Uses the same query text as t2b(). 'in_index' separates retrieval misses from quotes split across chunk borders."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import chromadb
from evalkit.common import dataset
from evalkit.embed import Embedder
from evalkit.paths import PRIVATE, RESULTS
norm = lambda s: re.sub(r"\W+", "", s).lower()
col = chromadb.PersistentClient(path=str(PRIVATE/"chroma_db")).get_collection("pdf_collection"); emb = Embedder(); rows = []
allc = [norm(d) for d in col.get(include=["documents"])["documents"]]
for q in dataset("t2_questions.json")["questions"]:
    if q["category"] != "campus": continue
    r = col.query(query_embeddings=[emb(f"\nUser: {q['text']} [Do not acknowledge but generate response in eng language]\nAssistant:")], n_results=3, include=["documents", "distances"]); e = norm(q["evidence_quote"])
    rows.append({"question_id": q["question_id"], "question": q["text"], "evidence_quote": q["evidence_quote"], "ids": r["ids"][0], "distances": r["distances"][0], "evidence_rank": next((i+1 for i, d in enumerate(r["documents"][0]) if e in norm(d)), None), "in_index": any(e in c for c in allc)})
out = {"chunks": col.count(), "questions": len(rows), "evidence_in_top3": sum(x["evidence_rank"] is not None for x in rows), "evidence_in_index": sum(x["in_index"] for x in rows), "rows": rows}
(RESULTS/"T2"/"t2b_retrieval_check.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print({k: v for k, v in out.items() if k != "rows"}); [print(x["question_id"], x["evidence_rank"], x["in_index"], x["question"]) for x in rows if not x["evidence_rank"]]
