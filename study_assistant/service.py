"""Grounded study answers, document summaries, practice and usage measurements."""
from collections import OrderedDict
from threading import Lock
from time import perf_counter
import os
import re
import numpy as np
from .documents import sentences

NOT_FOUND = "I could not find this in the selected documents."
STOP = set("a an the is are was were of to in on for and or what how why when where which "
           "does do did can be it its this that with from compare between both explain describe "
           "their as by than about".split())


def terms(text):
    words = set(re.findall(r"[a-z0-9]+", text.lower())) - STOP
    return {w[:-1] if w.endswith("s") and len(w) > 4 else w for w in words}


def normalized(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def resolve_question(question, history, scope):
    # Only use the most recent question from the identical document selection.
    if re.search(r"\b(it|its|that|this|they|their|those)\b", question, re.I):
        for item in reversed(history or []):
            if sorted(item.get("scope", [])) == sorted(scope):
                return question + " Previous question: " + item["question"]
    return question


class StudyService:
    def __init__(self, models):
        self.models = models
        self.cache = OrderedDict()
        self.metrics = []
        self.lock = Lock()

    def select_one(self, collection, question, scope):
        hits = collection.retrieve(question, scope, self.models, k=8)
        pages = list(dict.fromkeys((p.document, p.page) for p, _ in hits))
        candidates = [(doc, page, sentence) for doc, page in pages
                      for sentence in sentences(collection.documents[doc][page-1])]
        if not candidates:
            return []
        vectors = self.models.encode([c[2] for c in candidates])
        qvec = self.models.encode([question])[0]
        semantic = vectors @ qvec
        qterms = terms(question)
        lexical = np.array([len(qterms & terms(c[2])) / max(1, len(qterms)) for c in candidates])
        scores = semantic + 0.65 * lexical
        ranked = np.argsort(-scores, kind="stable")
        if not len(ranked) or semantic[ranked[0]] < 0.32 or lexical[ranked[0]] == 0:
            return []
        best = int(ranked[0])
        if lexical[best] < 0.30 and semantic[best] < 0.60:
            return []
        # Questions asking for a numeric value need a value in the evidence.
        if re.search(r"\b(what|which)\b.*\b(rate|depth|price|percentage|number)\b", question, re.I):
            if not re.search(r"\b(\d+|zero|one|two|three|four|five|six|seven|eight|nine|ten|hundred)\b",
                             candidates[best][2], re.I):
                return []
        return [candidates[best]]

    def select(self, collection, question, scope):
        parts = re.split(r"\s+and\s+(?=(?:how|what|when|why|where|does|is|can|which)\b)",
                         question, flags=re.I)
        expanded = []
        for part in parts:
            comparison = re.search(r"(?:how does|how do|what is|what are)\s+(.+?)\s+differ from\s+(.+?)[?]?$",
                                   part, re.I)
            if comparison:
                expanded.extend(["Describe " + comparison[1], "Describe " + comparison[2].rstrip("?")])
            else:
                expanded.append(part)
        selected = []
        for part in expanded:
            match = self.select_one(collection, part, scope)
            if not match:
                return []
            if match[0] not in selected:
                selected.append(match[0])
        return selected[:3]

    def events(self, collection, question, scope, history=None):
        question = question.strip()
        if not question or len(question) > 1000:
            raise ValueError("Enter a question of 1 to 1,000 characters.")
        if not scope or any(d not in collection.documents for d in scope):
            raise ValueError("Select valid documents.")
        resolved = resolve_question(question, history, scope)
        key = (tuple(sorted(scope)), resolved)
        start = perf_counter()
        with self.lock:
            cached = self.cache.get(key)
            if cached is not None:
                self.cache.move_to_end(key)
        in_tokens = out_tokens = replacements = 0
        if cached is not None:
            selected = cached
        else:
            selected = self.select(collection, resolved, scope)
        citations = []
        if not selected:
            yield {"type": "delta", "text": NOT_FOUND}
        for doc, page, sentence in selected:
            if cached is None:
                proposal, n_in, n_out = self.models.generate(
                    f"Question: {resolved} Answer using only this evidence. "
                    f"Copy the evidence sentence exactly: {sentence}")
                in_tokens += n_in
                out_tokens += n_out
                # Only an exact source copy is accepted. Otherwise use the source sentence.
                if normalized(proposal) == normalized(sentence):
                    sentence = proposal
                else:
                    replacements += 1
            label = f"{doc.rsplit(':', 1)[0]}, p. {page}"
            citations.append({"document": doc, "page": page, "evidence": sentence})
            # Release verified text in small chunks after each sentence is checked.
            words = f"{sentence} [{label}]\n\n".split(" ")
            for offset in range(0, len(words), 6):
                piece = " ".join(words[offset:offset+6])
                if offset + 6 < len(words):
                    piece += " "
                yield {"type": "delta", "text": piece}
        if cached is None:
            with self.lock:
                self.cache[key] = selected
                self.cache.move_to_end(key)
                while len(self.cache) > 64:
                    self.cache.popitem(last=False)
        cost = (in_tokens * float(os.getenv("INPUT_USD_PER_MILLION", "0"))
                + out_tokens * float(os.getenv("OUTPUT_USD_PER_MILLION", "0"))) / 1_000_000
        usage = {"input_tokens": in_tokens, "output_tokens": out_tokens,
                 "estimated_usd": round(cost, 8), "latency_ms": round((perf_counter()-start)*1000, 2),
                 "cache_hit": cached is not None, "grounding_replacements": replacements}
        with self.lock:
            self.metrics.append(usage)
            self.metrics = self.metrics[-1000:]
        yield {"type": "done", "citations": citations, "usage": usage}

    def ask(self, collection, question, scope, history=None):
        events = list(self.events(collection, question, scope, history))
        return {"answer": "".join(e["text"] for e in events if e["type"] == "delta").strip(),
                **{k: v for k, v in events[-1].items() if k != "type"}}

    def document_sentences(self, collection, doc):
        if doc not in collection.documents:
            raise ValueError("Select a valid document.")
        return [(page, s) for page, text in enumerate(collection.documents[doc], 1)
                for s in sentences(text)]

    def summary(self, collection, doc, limit=5):
        pairs = self.document_sentences(collection, doc)
        if not pairs:
            return "No sentences available."
        vectors = self.models.encode([s for _, s in pairs])
        center = vectors.mean(axis=0)
        ranked = np.argsort(-(vectors @ center), kind="stable")[:limit]
        return "\n".join(f"- {pairs[i][1]} [p. {pairs[i][0]}]" for i in sorted(ranked))

    def practice(self, collection, doc):
        pairs = self.document_sentences(collection, doc)
        if len(pairs) < 5:
            raise ValueError("The document needs at least five sentences for practice.")
        # Spread questions across the document.
        indices = np.linspace(0, len(pairs)-1, 5, dtype=int)
        results = []
        for i in indices:
            page, sentence = pairs[i]
            question, _, _ = self.models.generate(
                "Write one question answered by this sentence: " + sentence, max_tokens=48)
            if not question.endswith("?") or len(question) < 12:
                words = re.findall(r"\b[A-Za-z]{5,}\b", sentence)
                word = max(words, key=len) if words else sentence.split()[0]
                question = "Fill in the blank: " + sentence.replace(word, "_____", 1)
            results.append({"question": question, "answer": sentence, "page": page})
        return results
