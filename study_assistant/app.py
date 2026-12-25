"""FastAPI service and Gradio interface for the study assistant."""
from copy import deepcopy
from pathlib import Path
from threading import Lock
import json
import os

import gradio as gr
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse, StreamingResponse
from pydantic import BaseModel, Field

from .documents import Collection
from .models import Models
from .service import StudyService

ROOT = Path(__file__).resolve().parents[1]
MODELS = Models()
SERVICE = StudyService(MODELS)
_samples = None
_sample_lock = Lock()


def sample_collection():
    global _samples
    with _sample_lock:
        if _samples is None:
            collection = Collection()
            for path in sorted((ROOT / "data").glob("*.pdf")):
                collection.add(path.name, path.read_bytes(), MODELS)
            _samples = collection
        return _samples


def usage_summary():
    with SERVICE.lock:
        rows = list(SERVICE.metrics)
    return {"requests": len(rows), "input_tokens": sum(r["input_tokens"] for r in rows),
            "output_tokens": sum(r["output_tokens"] for r in rows),
            "estimated_usd": round(sum(r["estimated_usd"] for r in rows), 8),
            "average_latency_ms": round(sum(r["latency_ms"] for r in rows)/len(rows), 2) if rows else 0,
            "cache_hits": sum(r["cache_hit"] for r in rows),
            "grounding_replacements": sum(r["grounding_replacements"] for r in rows)}


class Turn(BaseModel):
    question: str
    scope: list[str]


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    scope: list[str]
    history: list[Turn] = Field(default_factory=list)


class DocumentRequest(BaseModel):
    document: str


api = FastAPI(title="AI Study & Knowledge Assistant", version="1.0.0",
              description="Local document-grounded study tools. Interactive UI at /ui.")


def checked(fn):
    try:
        return fn()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@api.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/ui")


@api.get("/health")
def health():
    return {"status": "ok"}


@api.get("/v1/documents")
def documents():
    return {"documents": list(sample_collection().documents)}


@api.post("/v1/ask")
def ask(request: AskRequest):
    return checked(lambda: SERVICE.ask(sample_collection(), request.question, request.scope,
                                       [t.model_dump() for t in request.history]))


@api.post("/v1/ask/stream")
def stream(request: AskRequest):
    # Validate scope before opening the response stream.
    collection = sample_collection()
    if not request.question.strip() or not request.scope or any(d not in collection.documents for d in request.scope):
        raise HTTPException(status_code=400, detail="Select valid documents.")
    def generate():
        for event in SERVICE.events(collection, request.question, request.scope,
                                    [t.model_dump() for t in request.history]):
            yield "data: " + json.dumps(event) + "\n\n"
    return StreamingResponse(generate(), media_type="text/event-stream")


@api.post("/v1/summary")
def summary(request: DocumentRequest):
    return {"summary": checked(lambda: SERVICE.summary(sample_collection(), request.document))}


@api.post("/v1/practice")
def practice(request: DocumentRequest):
    return {"questions": checked(lambda: SERVICE.practice(sample_collection(), request.document))}


@api.get("/v1/usage")
def usage():
    return usage_summary()


def initialize():
    collection = deepcopy(sample_collection())
    docs = list(collection.documents)
    choices = [(d.rsplit(":", 1)[0], d) for d in docs]
    return collection, gr.update(choices=choices, value=docs), gr.update(choices=choices, value=docs[0]), "Sample notes loaded."


def upload(files, collection):
    if collection is None:
        collection = deepcopy(sample_collection())
    messages = []
    for file in files or []:
        path = Path(file)
        try:
            collection.add(path.name, path.read_bytes(), MODELS)
            messages.append(f"Loaded {path.name}.")
        except (ValueError, OSError) as exc:
            messages.append(f"{path.name} was not loaded: {exc}")
    docs = list(collection.documents)
    choices = [(d.rsplit(":", 1)[0], d) for d in docs]
    return (collection, gr.update(choices=choices, value=docs),
            gr.update(choices=choices, value=docs[0]), " ".join(messages))


def chat(question, scope, collection, messages, turns):
    if collection is None:
        raise gr.Error("Wait for the sample documents to load.")
    if not question.strip():
        yield messages, turns, ""
        return
    if not scope:
        raise gr.Error("Select at least one document.")
    messages = list(messages or []) + [{"role": "user", "content": question}]
    messages.append({"role": "assistant", "content": ""})
    text = ""
    try:
        for event in SERVICE.events(collection, question, scope, turns):
            if event["type"] == "delta":
                text += event["text"]
                messages[-1]["content"] = text
                yield messages, turns, ""
    except ValueError as exc:
        raise gr.Error(str(exc)) from exc
    turns = list(turns or []) + [{"question": question, "scope": list(scope)}]
    yield messages, turns[-12:], ""


def summarize(collection, doc):
    try:
        return SERVICE.summary(collection, doc)
    except (ValueError, AttributeError) as exc:
        raise gr.Error(str(exc)) from exc


def make_practice(collection, doc):
    try:
        return SERVICE.practice(collection, doc)
    except (ValueError, AttributeError) as exc:
        raise gr.Error(str(exc)) from exc


def build_ui():
    with gr.Blocks(title="AI Study & Knowledge Assistant") as ui:
        gr.Markdown("# AI Study & Knowledge Assistant\nAsk questions grounded in your course notes.")
        collection = gr.State(None)
        turns = gr.State([])
        status = gr.Markdown()
        with gr.Accordion("Add your own documents", open=False):
            uploads = gr.File(label="Add notes", file_count="multiple", type="filepath",
                              file_types=[".pdf", ".txt", ".png", ".jpg", ".jpeg"])
            load = gr.Button("Load uploads")
        scope = gr.CheckboxGroup(label="Documents to search")
        with gr.Tab("Study chat"):
            messages = gr.Chatbot(type="messages", label="Study conversation")
            question = gr.Textbox(label="Question", placeholder="What is overfitting?")
            submit = gr.Button("Ask")
            for event in (question.submit, submit.click):
                event(chat, [question, scope, collection, messages, turns], [messages, turns, question])
        with gr.Tab("Study tools"):
            doc = gr.Dropdown(label="Selected document")
            summary_out = gr.Markdown()
            practice_out = gr.JSON(label="Practice questions and answers")
            gr.Button("Summarize").click(summarize, [collection, doc], summary_out)
            gr.Button("Generate five questions").click(make_practice, [collection, doc], practice_out)
        with gr.Tab("Usage dashboard"):
            stats = gr.JSON(value=usage_summary, label="Recent local usage")
            gr.Button("Refresh usage").click(usage_summary, outputs=stats)
        ui.load(initialize, outputs=[collection, scope, doc, status])
        load.click(upload, [uploads, collection], [collection, scope, doc, status])
        scope.change(lambda: ([], []), outputs=[messages, turns])
    return ui


app = gr.mount_gradio_app(api, build_ui(), path="/ui")


def main():
    import uvicorn
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000")))


if __name__ == "__main__":
    main()
