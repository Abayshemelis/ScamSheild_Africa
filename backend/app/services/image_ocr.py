"""Secure image validation and OCR-assisted text extraction service."""

import io
import os
import shutil
import subprocess
import tempfile
from PIL import Image, UnidentifiedImageError

from app.schemas import AnalysisResponse
from app.services.explainer import build_explanation
from app.services.message_detector import message_detector

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_DIMENSION = 4096


def analyze_image_bytes(
    data: bytes,
    language: str = "am",
    explanation_language: str = "am",
) -> AnalysisResponse:
    if not data or len(data) > MAX_IMAGE_BYTES:
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "image")
        return AnalysisResponse(
            input_type="image",
            risk_level="unknown",
            language=language,
            checks_performed=["image_validation"],
            indicators=[],
            evidence=["Image is empty or exceeds the 5 MB upload limit."],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=["Invalid upload size."],
            ocr_status="validation_failed",
        )

    try:
        with Image.open(io.BytesIO(data)) as img:
            img_format = (img.format or "").upper()
            width, height = img.size
            img.verify()
    except (UnidentifiedImageError, Exception):
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "image")
        return AnalysisResponse(
            input_type="image",
            risk_level="unknown",
            language=language,
            checks_performed=["image_validation"],
            indicators=[],
            evidence=["File signature is not a valid supported image."],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=["Malformed or unsupported image file."],
            ocr_status="validation_failed",
        )

    if img_format not in ALLOWED_FORMATS or width > MAX_DIMENSION or height > MAX_DIMENSION:
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "image")
        return AnalysisResponse(
            input_type="image",
            risk_level="unknown",
            language=language,
            checks_performed=["image_validation"],
            indicators=[],
            evidence=[f"Unsupported format ({img_format}) or dimensions ({width}x{height})."],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=["Only JPEG, PNG, and WebP up to 4096x4096 are supported."],
            ocr_status="validation_failed",
        )

    tesseract_bin = shutil.which("tesseract")
    if not tesseract_bin:
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "image")
        return AnalysisResponse(
            input_type="image",
            risk_level="unknown",
            language=language,
            checks_performed=["image_validation", "ocr_check"],
            indicators=[],
            evidence=["OCR engine (tesseract) is not installed on this server."],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=["OCR unavailable; visual authenticity was not assessed."],
            ocr_status="ocr_unavailable",
        )

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=f".{img_format.lower()}", delete=False) as tmp:
            tmp.write(data)
            tmp_path = tmp.name

        proc = subprocess.run(
            [tesseract_bin, tmp_path, "stdout", "--oem", "3", "--psm", "6"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        extracted = proc.stdout.strip()
    except Exception as exc:
        extracted = ""
        ocr_err = str(exc)
    else:
        ocr_err = ""
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

    if not extracted or len(extracted) < 3:
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "image")
        return AnalysisResponse(
            input_type="image",
            risk_level="unknown",
            language=language,
            checks_performed=["image_validation", "ocr"],
            indicators=[],
            evidence=[ocr_err or "OCR did not extract usable text from the uploaded image."],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=[
                "OCR may fail on blurry, stylized, or non-English scripts if tessdata packs are missing.",
                "Visual authenticity (logos, layout, manipulation) was not assessed.",
            ],
            ocr_status="no_usable_text",
            extracted_text=extracted,
        )

    msg_result = message_detector.analyze(
        extracted,
        language=language,
        explanation_language=explanation_language,
        input_type="image",
    )
    msg_result.checks_performed = ["image_validation", "ocr"] + msg_result.checks_performed
    msg_result.ocr_status = "text_extracted"
    msg_result.extracted_text = extracted
    msg_result.limitations.append("OCR may misread text; visual authenticity was not assessed.")
    return msg_result

