"""Local, lazily loaded Hugging Face models."""
import os
from threading import Lock
import numpy as np
import torch
from transformers import AutoModel, AutoModelForSeq2SeqLM, AutoTokenizer


class Models:
    def __init__(self):
        self.lock = Lock()
        self.encoder = None
        self.generator = None
        self.ocr = None
        torch.set_num_threads(min(4, torch.get_num_threads()))

    def encode(self, texts):
        with self.lock:
            if self.encoder is None:
                name = os.getenv("MINILM_MODEL_PATH", "sentence-transformers/all-MiniLM-L6-v2")
                self.enc_tok = AutoTokenizer.from_pretrained(name)
                self.encoder = AutoModel.from_pretrained(name).eval()
            vectors = []
            for start in range(0, len(texts), 32):
                batch = self.enc_tok(texts[start:start+32], padding=True, truncation=True,
                                     max_length=256, return_tensors="pt")
                with torch.inference_mode():
                    hidden = self.encoder(**batch).last_hidden_state
                    mask = batch["attention_mask"].unsqueeze(-1)
                    pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1)
                    vectors.extend(torch.nn.functional.normalize(pooled, dim=1).tolist())
            return np.asarray(vectors, dtype=np.float32)

    def generate(self, prompt, max_tokens=96):
        with self.lock:
            if self.generator is None:
                name = os.getenv("FLAN_MODEL_PATH", "google/flan-t5-small")
                self.gen_tok = AutoTokenizer.from_pretrained(name)
                self.generator = AutoModelForSeq2SeqLM.from_pretrained(name).eval()
            batch = self.gen_tok(prompt, return_tensors="pt", truncation=True, max_length=512)
            with torch.inference_mode():
                output = self.generator.generate(**batch, max_new_tokens=max_tokens, do_sample=False)
            return (self.gen_tok.decode(output[0], skip_special_tokens=True).strip(),
                    int(batch["attention_mask"].sum()), int(output.shape[1] - 1))

    def read_image(self, image):
        """Recognize printed text lines using TrOCR and a simple row projection."""
        from transformers import TrOCRProcessor, VisionEncoderDecoderModel
        with self.lock:
            if self.ocr is None:
                name = os.getenv("TROCR_MODEL_PATH", "microsoft/trocr-small-printed")
                self.ocr_proc = TrOCRProcessor.from_pretrained(name, use_fast=False)
                self.ocr = VisionEncoderDecoderModel.from_pretrained(name).eval()
            gray = np.asarray(image.convert("L"))
            dark = gray < 150
            rows = np.flatnonzero(dark.sum(axis=1) > max(2, image.width * 0.005))
            if not len(rows):
                return ""
            groups = np.split(rows, np.where(np.diff(rows) > 4)[0] + 1)
            lines = []
            for group in groups[:40]:
                top, bottom = max(0, int(group[0])-4), min(image.height, int(group[-1])+5)
                crop = image.crop((0, top, image.width, bottom))
                pixels = self.ocr_proc(images=crop, return_tensors="pt").pixel_values
                with torch.inference_mode():
                    ids = self.ocr.generate(pixels, max_new_tokens=80)
                lines.append(self.ocr_proc.batch_decode(ids, skip_special_tokens=True)[0].strip())
            return " ".join(lines)
