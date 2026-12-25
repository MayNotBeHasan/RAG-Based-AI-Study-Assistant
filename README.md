# AI Study & Knowledge Assistant

Week 4 capstone for Generative AI & LLM Development. The assistant answers questions from course notes, cites document pages, summarizes a selected document and creates five practice prompts.

## Features

- Gradio chat with selectable document scope and scoped follow-up history
- Three original, text-based course PDFs covering machine learning, statistics and Python
- PDF and UTF-8 text uploads, plus printed-text image recognition with TrOCR
- Local MiniLM retrieval and FLAN-T5 answer proposals with source comparison
- FastAPI endpoints, server-sent response chunks and interactive OpenAPI documentation
- Explicit abstention for insufficient evidence and helpful errors for invalid uploads
- Local token counts, latency, cache hits, grounding replacements and estimated costs
- A 20-question evaluation report, automated tests and a 2:12 demonstration video

## Windows quick start

Install Python 3.13 and Git. Clone the private repository using an account with access, or open the local project folder.

```powershell
git clone https://github.com/MayNotBeHasan/Generative-AI-Week-4.git
Set-Location Generative-AI-Week-4
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m study_assistant
```

Open **http://127.0.0.1:8000/ui**. The first UI load downloads the embedding model and can take several minutes. Answer generation and image uploads download their models on first use. Internet access and several GB of free space are recommended. Stop the server with Ctrl+C.

## Use the assistant

1. Select the course documents to search.
2. Ask `What does the F1 score combine?` and check the cited PDF page.
3. Ask `What is the maximum Python recursion depth?` to see an unsupported-question response.
4. Open **Study tools** to summarize a document or generate five practice prompts.
5. Open **Usage dashboard** and refresh the recent local metrics.
6. Expand **Add your own documents** to upload a text-based PDF, UTF-8 text file, or printed-text PNG/JPEG. Select **Load uploads**.

Each upload is limited to 10 MB. Scanned PDFs need text extraction before upload. Image recognition works best on clean, printed lines. Complex layouts and handwriting may be inaccurate.

## Architecture

```text
Gradio chat / FastAPI
        |
Document extraction -> page-aware chunks -> MiniLM embeddings
        |
Scoped retrieval -> sentence ranking -> FLAN-T5 proposal
        |
Source comparison -> cited response -> usage and latency
```

The answer prompt asks FLAN-T5 to copy relevant evidence for the question. The proposal is compared with the selected source sentence. A mismatch is counted and the original sentence is returned. This conservative approach reduces unsupported generated wording. It can still select an irrelevant or misleading source sentence.

Follow-up questions containing a pronoun may reuse the previous question only when the document selection matches. Chat history resets when the selection changes. A bounded in-memory cache reuses selected evidence for repeated questions. Cache entries and metrics disappear when the process restarts.

## Models and cost

| Model | Purpose |
| --- | --- |
| [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | Normalized sentence embeddings |
| [FLAN-T5-small](https://huggingface.co/google/flan-t5-small) | Grounded answer proposals and practice prompts |
| [TrOCR small printed](https://huggingface.co/microsoft/trocr-small-printed) | Printed text recognition |

Inference runs locally without a paid API. Estimated API cost defaults to zero. For a hypothetical cost comparison, set `INPUT_USD_PER_MILLION` and `OUTPUT_USD_PER_MILLION` to numeric rates. Token counts cover answer-generation prompts and outputs. They exclude embedding, OCR, summaries and practice generation. Local hardware costs are not measured.

Model paths can be overridden with `MINILM_MODEL_PATH`, `FLAN_MODEL_PATH` and `TROCR_MODEL_PATH` when models are already available locally.

## Evaluation

The [evaluation report](evaluation/evaluation-report.md) records answers, references, correctness and latency for 10 direct, 5 multi-passage and 5 absent questions. The [raw results](evaluation/results.json) include cited pages and usage. The assistant achieved **20/20** strict reference matches and declined **5/5** absent questions on this development set.

These questions were used to tune the retrieval rules. The result is not an independent estimate of general accuracy. The exact-reference metric can reject valid paraphrases. The report includes measured timings for the test machine.

The [multimodal check](evaluation/multimodal-results.json) records an actual image transcription and a worksheet with a misleading claim. The [API smoke results](evaluation/smoke-results.json) record local checks. The [demonstration](demo/Study-Assistant-Demo.mp4) lasts 2 minutes 12 seconds.

## Test and API commands

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m scripts.evaluate
.\.venv\Scripts\python.exe -m scripts.check_multimodal
```

With the application running in another terminal

```powershell
.\.venv\Scripts\python.exe -m scripts.smoke_test
.\.venv\Scripts\python.exe -m scripts.api_demo
```

Open **http://127.0.0.1:8000/docs** for the interactive API reference. See [API guide](docs/API.md) for request and response details.

## Project structure

```text
study_assistant/    Document processing, models, retrieval, API and UI
data/               Original course PDFs, source notes and evaluation inputs
scripts/            Evaluation, smoke tests and sample generation
tests/              Fast document and history tests
evaluation/         Recorded evaluation and integration results
docs/               API documentation
demo/               Video and demonstration guide
```

## Container

A Dockerfile is included for a local container build. The container configuration was not executed on the development machine because Docker was unavailable. The working demonstration runs directly with Python.

## Limitations

- The local demo has no user authentication. Public cloud deployment has not been performed.
- The application uses the preceding coursework's page-aware retrieval approach. The NEXIS SOLUTIONS LLMs codebase was not supplied, so this implementation is independent.
- The development set is small and was used while tuning the rules. Test on new documents and questions before relying on the system.
- Multi-column PDFs, OCR and ambiguous follow-ups can reduce accuracy. The evidence checker cannot verify whether a source itself is correct.
- Responses are streamed after each sentence has been checked. The first response may wait for model loading and inference.
- Uploaded documents are held in the Gradio session. The API uses the built-in collection. Metrics are process-wide and retain the most recent 1,000 requests.

## Rebuild sample materials

The supplied PDFs and image are original teaching examples. To regenerate them, install `requirements-dev.txt` and run `python -m scripts.make_notes` and `python -m scripts.make_image_sample` from the project root. The image generator uses the Windows Arial font. Regenerating PDFs changes document IDs.
