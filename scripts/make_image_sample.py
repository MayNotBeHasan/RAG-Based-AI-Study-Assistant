"""Create a printed single-line image for the OCR demonstration."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 38)
image = Image.new("RGB", (1150, 90), "white")
ImageDraw.Draw(image).text((20, 17), "The median is the middle value of sorted observations.",
                           font=font, fill="black")
image.save(ROOT/"data/Median-Image.png")
