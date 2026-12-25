import unittest
from pathlib import Path
from study_assistant.documents import extract_pages, split_text
from study_assistant.service import resolve_question, StudyService

ROOT = Path(__file__).resolve().parents[1]


class DocumentTests(unittest.TestCase):
    def test_sample_pdfs_have_three_pages(self):
        for path in (ROOT / "data").glob("*.pdf"):
            pages = extract_pages(path.name, path.read_bytes())
            self.assertEqual(len(pages), 3)
            self.assertTrue(all(p.strip() for p in pages))

    def test_invalid_uploads(self):
        for name, content in [("bad.pdf", b"not a pdf"), ("bad.exe", b"data"), ("empty.txt", b" ")]:
            with self.assertRaises(ValueError):
                extract_pages(name, content)

    def test_chunk_bounds(self):
        chunks = list(split_text("word " * 400, 100, 15))
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(0 < len(c) <= 100 for c in chunks))

    def test_history_is_scoped(self):
        history = [{"question": "What is precision?", "scope": ["ml"]}]
        self.assertNotIn("precision", resolve_question("What is it?", history, ["python"]))
        self.assertIn("precision", resolve_question("What is it?", history, ["ml"]))

    def test_generated_wording_is_checked_against_evidence(self):
        class ExampleModel:
            def generate(self, prompt):
                return "An unsupported statement.", 10, 4
        service = StudyService(ExampleModel())
        service.select = lambda collection, question, scope: [("notes.pdf:abc", 1, "The source says 12.")]
        class ExampleCollection:
            documents = {"notes.pdf:abc": ["The source says 12."]}
        result = service.ask(ExampleCollection(), "What does the source say?", ["notes.pdf:abc"])
        self.assertIn("The source says 12.", result["answer"])
        self.assertNotIn("unsupported", result["answer"])
        self.assertEqual(result["usage"]["grounding_replacements"], 1)


if __name__ == "__main__":
    unittest.main()
