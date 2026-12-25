"""Measure image OCR and a worksheet containing a misleading claim."""
import json
from pathlib import Path
from study_assistant.documents import Collection
from study_assistant.models import Models
from study_assistant.service import StudyService

ROOT = Path(__file__).resolve().parents[1]


def main():
    models = Models()
    service = StudyService(models)
    collection = Collection()
    image = ROOT / "data/Median-Image.png"
    image_id = collection.add(image.name, image.read_bytes(), models)
    image_answer = service.ask(collection, "What is the median?", [image_id])
    worksheet = ROOT / "data/Worksheet-Review.txt"
    worksheet_id = collection.add(worksheet.name, worksheet.read_bytes(), models)
    worksheet_answer = service.ask(collection, "Can the median and mean differ?", [worksheet_id])
    results = {"image_extracted_text": collection.documents[image_id],
               "image_answer": image_answer, "worksheet_answer": worksheet_answer}
    (ROOT/"evaluation/multimodal-results.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
