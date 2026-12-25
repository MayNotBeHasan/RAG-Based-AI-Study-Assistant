# API guide

Start the application with `python -m study_assistant`. The interactive OpenAPI page is at `http://127.0.0.1:8000/docs`. The Gradio interface is at `/ui`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Process health |
| GET | `/v1/documents` | IDs of the three built-in PDFs |
| POST | `/v1/ask` | Grounded answer, citations and usage |
| POST | `/v1/ask/stream` | Server-sent answer chunks and final metadata |
| POST | `/v1/summary` | Representative sentences for one document |
| POST | `/v1/practice` | Five practice prompts with reference answers |
| GET | `/v1/usage` | Recent process-level usage totals |

Use a document ID returned by `/v1/documents` in the `scope` array. The optional `history` array contains prior questions and their scopes. Only matching scopes are used to resolve a follow-up.

```json
{
  "question": "What does the F1 score combine?",
  "scope": ["Machine-Learning.pdf:adb7c0d697f9"],
  "history": []
}
```

Document IDs depend on file contents. The example ID can change when the PDFs are regenerated. The summary and practice endpoints accept `{"document": "<document ID>"}`.

The streaming endpoint returns JSON events in SSE `data:` lines. `delta` events carry text. The final `done` event carries citations and usage. Each generated sentence is checked against its selected source before being released in chunks. This introduces a delay before the first chunk.

Run `python -m scripts.api_demo` to see the stream in a terminal. API routes use the built-in collection. Uploaded documents are available within the Gradio session.
