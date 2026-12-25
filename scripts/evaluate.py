"""Run the 20-question evaluation against the actual local models."""
import json
from pathlib import Path
from time import perf_counter

from study_assistant.app import MODELS, SERVICE, sample_collection
from study_assistant.service import normalized, NOT_FOUND

ROOT = Path(__file__).resolve().parents[1]


def main():
    collection = sample_collection()
    scope = list(collection.documents)
    notes = json.loads((ROOT/"data/course-notes.json").read_text(encoding="utf8"))
    questions = json.loads((ROOT/"data/evaluation-questions.json").read_text(encoding="utf8"))
    rows = []
    for case in questions:
        start = perf_counter()
        result = SERVICE.ask(collection, case["question"], scope)
        elapsed = round((perf_counter()-start)*1000, 2)
        expected = [notes[doc][page-1][index] for doc, page, index in case["facts"]]
        expected_pages = {(doc, page) for doc, page, _ in case["facts"]}
        cited = {(c["document"].rsplit(":", 1)[0], c["page"]) for c in result["citations"]}
        declined = result["answer"] == NOT_FOUND
        correct = (declined if not expected else
                   all(normalized(fact) in normalized(result["answer"]) for fact in expected))
        source_ok = cited == expected_pages
        row = {**case, "expected_facts": expected, "answer": result["answer"],
               "citations": result["citations"], "correct": correct, "source_accurate": source_ok,
               "declined": declined, "response_ms": elapsed, "usage": result["usage"]}
        rows.append(row)
        print(case["id"], case["type"], "correct", correct, "sources", source_ok,
              "declined", declined, "ms", elapsed, flush=True)
    out = ROOT/"evaluation"
    out.mkdir(exist_ok=True)
    (out/"results.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
    lines = ["# AI Assistant Evaluation", "",
             "Measured on the three supplied PDFs with local MiniLM and FLAN-T5. "
             "Correctness requires every reference sentence to appear in the answer. "
             "Source accuracy requires exactly the reference pages to be cited. For absent questions, "
             "both measures require abstention and no citation. These strict checks can miss valid paraphrases.", ""]
    for kind in ("direct", "multi", "absent", "all"):
        group = rows if kind == "all" else [r for r in rows if r["type"] == kind]
        lines.append(f"- {kind}: correctness {sum(r['correct'] for r in group)}/{len(group)}, "
                     f"source accuracy {sum(r['source_accurate'] for r in group)}/{len(group)}, "
                     f"mean latency {sum(r['response_ms'] for r in group)/len(group):.1f} ms.")
    absent = [r for r in rows if r["type"] == "absent"]
    lines += [f"- Unsupported questions declined: {sum(r['declined'] for r in absent)}/{len(absent)}.",
              "", "Latency includes retrieval and generation. The first request can include model loading. "
              "Results depend on hardware and cache state. Review failures below.", ""]
    for r in rows:
        lines += [f"## {r['id']}. {r['question']}", "",
                  f"Type: {r['type']} | Correct: {r['correct']} | Source accurate: {r['source_accurate']} "
                  f"| Latency: {r['response_ms']} ms", "",
                  "Answer: " + r["answer"].replace("\n", " "), "",
                  "Expected: " + (" ".join(r["expected_facts"]) or "Decline."), ""]
    (out/"evaluation-report.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    main()
