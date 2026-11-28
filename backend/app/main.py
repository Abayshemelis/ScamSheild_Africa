"""FastAPI application entrypoint for ScamShield Africa MVP v1.2."""

import shutil
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.data.languages import LANGUAGES
from app.schemas import (
    AnalysisResponse,
    LanguageInfo,
    MessageAnalyzeRequest,
    ReportStatusUpdate,
    ScamReportCreate,
    ScamReportOut,
    UrlAnalyzeRequest,
)
from app.services.image_ocr import analyze_image_bytes
from app.services.message_detector import message_detector
from app.services.reports import report_store
from app.services.url_detector import analyze_url
from app.services.voice_scanner import analyze_voice_bytes

app = FastAPI(
    title="ScamShield Africa API",
    version="1.2.0",
    description="Multilingual scam detection API supporting text, URL, image OCR, and voice/audio scanning.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict:
    return {
        "service": "ScamShield Africa API",
        "version": "1.2.0",
        "docs": "/docs",
        "health": "/api/v1/health",
        "languages": "/api/v1/languages",
    }


@app.get("/api/v1/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "version": "1.2.0",
        "capabilities": {
            "languages_count": len(LANGUAGES),
            "tesseract_ocr": bool(shutil.which("tesseract")),
            "ffmpeg_audio": bool(shutil.which("ffmpeg")),
        },
    }


@app.get("/api/v1/languages", response_model=list[LanguageInfo])
def list_languages() -> list[LanguageInfo]:
    return LANGUAGES


@app.post("/api/v1/analyze/message", response_model=AnalysisResponse)
def analyze_message_endpoint(payload: MessageAnalyzeRequest) -> AnalysisResponse:
    return message_detector.analyze(
        text=payload.text,
        language=payload.language,
        explanation_language=payload.explanation_language,
        input_type="message",
    )


@app.post("/api/v1/analyze/url", response_model=AnalysisResponse)
def analyze_url_endpoint(payload: UrlAnalyzeRequest) -> AnalysisResponse:
    return analyze_url(url=payload.url, explanation_language=payload.explanation_language)


@app.post("/api/v1/analyze/image", response_model=AnalysisResponse)
async def analyze_image_endpoint(
    file: UploadFile = File(...),
    language: str = Form("am"),
    explanation_language: str = Form("am"),
) -> AnalysisResponse:
    data = await file.read()
    return analyze_image_bytes(data=data, language=language, explanation_language=explanation_language)


@app.post("/api/v1/analyze/voice", response_model=AnalysisResponse)
async def analyze_voice_endpoint(
    file: UploadFile = File(...),
    language: str = Form("am"),
    explanation_language: str = Form("am"),
    transcript_override: str | None = Form(None),
) -> AnalysisResponse:
    data = await file.read()
    return analyze_voice_bytes(
        data=data,
        filename=file.filename or "recording.wav",
        language=language,
        explanation_language=explanation_language,
        transcript_override=transcript_override,
    )


@app.post("/api/v1/reports", response_model=ScamReportOut, status_code=201)
def create_report(payload: ScamReportCreate) -> ScamReportOut:
    return report_store.create(payload)


@app.get("/api/v1/reports", response_model=list[ScamReportOut])
def get_reports() -> list[ScamReportOut]:
    return report_store.list_all()


@app.patch("/api/v1/reports/{report_id}/status", response_model=ScamReportOut)
def update_report_status(report_id: str, payload: ReportStatusUpdate) -> ScamReportOut:
    updated = report_store.update_status(report_id, payload.status)
    if not updated:
        raise HTTPException(status_code=404, detail="Report not found")
    return updated

