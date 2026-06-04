"""Tien xu ly anh truoc khi OCR (spec muc 5): grayscale, resize, denoise,
threshold, rotate correction. Chi dung Pillow de khong phu thuoc OpenCV.
"""
from __future__ import annotations

from PIL import Image, ImageFilter, ImageOps


def preprocess_for_ocr(img: "Image.Image", target_min_width: int = 1600) -> "Image.Image":
    """Chuoi xu ly giup tesseract doc tot hon anh scan chat luong thap."""
    # 1) sua xoay theo EXIF (anh chup tu dien thoai)
    img = ImageOps.exif_transpose(img)

    # 2) grayscale
    img = img.convert("L")

    # 3) resize len neu anh nho (OCR can do phan giai du lon)
    if img.width < target_min_width:
        scale = target_min_width / img.width
        new_size = (target_min_width, int(img.height * scale))
        img = img.resize(new_size, Image.LANCZOS)

    # 4) tang tuong phan tu dong
    img = ImageOps.autocontrast(img)

    # 5) denoise nhe
    img = img.filter(ImageFilter.MedianFilter(size=3))

    # 6) threshold (nhi phan hoa) — lam net chu tren nen
    img = img.point(lambda px: 255 if px > 150 else 0, mode="1")

    return img
