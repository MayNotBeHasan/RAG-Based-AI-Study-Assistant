"""Exercise the running local API. Start the app before running this script."""
import json
import os
from pathlib import Path
import requests

BASE = os.getenv("STUDY_API_URL", "http://127.0.0.1:8000")
ROOT = Path(__file__).resolve().parents[1]


def main():
    def post(path, data):
        response = requests.post(BASE + path, json=data, timeout=180)
        response.raise_for_status()
        return response
    health = requests.get(BASE + "/health", timeout=30).json()
    docs = requests.get(BASE + "/v1/documents", timeout=180).json()["documents"]
    assert health["status"] == "ok" and len(docs) >= 3
    ml = next(d for d in docs if d.startswith("Machine-Learning.pdf:"))
    payload = {"question": "What does the F1 score combine?", "scope": [ml]}
    answer = post("/v1/ask", payload).json()
    assert "harmonic mean" in answer["answer"] and answer["citations"][0]["page"] == 3
    stream = post("/v1/ask/stream", payload)
    events = [json.loads(line[6:]) for line in stream.text.splitlines() if line.startswith("data: ")]
    assert events[-1]["type"] == "done"
    absent = post("/v1/ask", {"question": "What is the classroom learning rate?", "scope": [ml]}).json()
    assert not absent["citations"]
    summary = post("/v1/summary", {"document": ml}).json()
    practice = post("/v1/practice", {"document": ml}).json()
    assert summary["summary"] and len(practice["questions"]) == 5
    invalid = requests.post(BASE + "/v1/ask", json={"question": "Test", "scope": ["missing"]}, timeout=30)
    assert invalid.status_code == 400
    usage = requests.get(BASE + "/v1/usage", timeout=30).json()
    results = {"health": health, "documents": len(docs), "answer": answer,
               "stream_events": len(events), "abstained": absent["answer"],
               "practice_count": len(practice["questions"]), "invalid_status": invalid.status_code,
               "usage": usage}
    (ROOT/"evaluation/smoke-results.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    print("Local API smoke tests passed.")


if __name__ == "__main__":
    main()
