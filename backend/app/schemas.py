"""Pydantic schemas for ScamShield Africa API."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

RiskLevel = Literal["low_risk", "suspicious", "high_risk", "unknown"]
ReportStatus = Literal["pending", "under_review", "verified", "rejected"]


class SampleMessage(BaseModel):
    id: str
    label: Literal["scam", "legitimate"]
    category: str
    text: str
    is_synthetic: bool = True


class LanguageInfo(BaseModel):
    code: str
    name: str
    native_name: str
    script: str
    region: str
    readiness: Literal["sample_baseline", "evaluated"]
    explanation_supported: bool
    samples: list[SampleMessage]


class MessageAnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    language: str = Field(default="am", min_length=2, max_length=10)
    explanation_language: str = Field(default="am", min_length=2, max_length=10)


class UrlAnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)
    explanation_language: str = Field(default="am", min_length=2, max_length=10)


class AnalysisResponse(BaseModel):
    input_type: Literal["message", "url", "image", "voice"]
    risk_level: RiskLevel
    language: str | None = None
    checks_performed: list[str]
    indicators: list[str]
    evidence: list[str]
    explanation_language: str
    explanation: str
    recommendations: list[str]
    limitations: list[str]
    # Optional fields for specific input types
    model_confidence: float | None = None
    ocr_status: str | None = None
    extracted_text: str | None = None
    stt_status: str | None = None
    transcript: str | None = None
    threat_intel_status: str | None = None
    normalized_url: str | None = None


class ScamReportCreate(BaseModel):
    report_type: Literal["message", "url", "image", "voice"]
    content_reference: str = Field(..., min_length=1, max_length=2000)
    description: str = Field(default="", max_length=2000)
    source_platform: str = Field(default="unknown", max_length=100)
    language: str | None = Field(default=None, max_length=10)


class ScamReportOut(BaseModel):
    id: str
    report_type: Literal["message", "url", "image", "voice"]
    content_reference: str
    description: str
    source_platform: str
    language: str | None = None
    status: ReportStatus
    created_at: datetime


class ReportStatusUpdate(BaseModel):
    status: ReportStatus

