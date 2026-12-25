"""Print a streamed answer from the running local API."""
import json
import os
import requests

BASE = os.getenv("STUDY_API_URL", "http://127.0.0.1:8000")


def main():
    docs = requests.get(BASE + "/v1/documents", timeout=180).json()["documents"]
    scope = [d for d in docs if d.startswith("Machine-Learning.pdf:")]
    with requests.post(BASE + "/v1/ask/stream",
                       json={"question": "What does the F1 score combine?", "scope": scope},
                       stream=True, timeout=180) as response:
        response.raise_for_status()
        for line in response.iter_lines(decode_unicode=True):
            if line and line.startswith("data: "):
                event = json.loads(line[6:])
                if event["type"] == "delta":
                    print(event["text"], end="", flush=True)
                elif event["type"] == "done":
                    print("\nUsage:", event["usage"])
                    print("Citations:", event["citations"])


if __name__ == "__main__":
    main()
