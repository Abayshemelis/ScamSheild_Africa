"""API tests for ScamShield Africa v1.2."""

import io
import struct
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.main import app

client = TestClient(app)


def _make_minimal_wav() -> bytes:
    """Create a valid 0.2s silent 16kHz mono PCM WAV in memory."""
    num_samples = 3200
    data_size = num_samples * 2
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,
        1,
        1,
        16000,
        32000,
        2,
        16,
        b"data",
        data_size,
    )
    return header + (b"\x00\x00" * num_samples)


def test_health_and_languages() -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["capabilities"]["languages_count"] == 10

    langs = client.get("/api/v1/languages")
    assert langs.status_code == 200
    codes = {item["code"] for item in langs.json()}
    assert {"am", "om", "ti", "so", "sid", "sw", "yo", "ha", "en", "fr"} == codes


def test_message_scam_across_languages() -> None:
    # Afaan Oromo scam sample
    res_om = client.post(
        "/api/v1/analyze/message",
        json={
            "text": "Ariifachiisaa! Herregni baankii keessan ni cufama. Amma lakkoofsa icciitii OTP keessan ergaa.",
            "language": "om",
            "explanation_language": "om",
        },
    )
    assert res_om.status_code == 200
    body = res_om.json()
    assert body["risk_level"] in {"suspicious", "high_risk"}
    assert "otp_or_password_request" in body["indicators"]

    # Swahili legitimate sample
    res_sw = client.post(
        "/api/v1/analyze/message",
        json={
            "text": "Habari, risiti yako ya malipo ya maji imetolewa kupitia mfumo rasmi wa huduma.",
            "language": "sw",
            "explanation_language": "sw",
        },
    )
    assert res_sw.status_code == 200
    assert res_sw.json()["risk_level"] == "low_risk"


def test_url_detection_and_offline_honesty() -> None:
    res_ip = client.post(
        "/api/v1/analyze/url",
        json={"url": "http://192.168.1.55/telebirr/verify-otp", "explanation_language": "en"},
    )
    assert res_ip.status_code == 200
    assert res_ip.json()["risk_level"] == "high_risk"
    assert "ip_address_host" in res_ip.json()["indicators"]

    res_clean = client.post(
        "/api/v1/analyze/url",
        json={"url": "https://example.org/info", "explanation_language": "en"},
    )
    assert res_clean.status_code == 200
    assert res_clean.json()["risk_level"] == "unknown"
    assert res_clean.json()["threat_intel_status"] == "unavailable_offline_mvp"


def test_image_ocr_scan() -> None:
    img = Image.new("RGB", (500, 120), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 40), "URGENT: Your bank account will be blocked. Send OTP now.", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    res = client.post(
        "/api/v1/analyze/image",
        files={"file": ("scam.png", buf.read(), "image/png")},
        data={"language": "en", "explanation_language": "en"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["input_type"] == "image"
    assert body["ocr_status"] == "text_extracted"
    assert body["risk_level"] in {"suspicious", "high_risk"}


def test_voice_scan_with_and_without_transcript() -> None:
    wav_bytes = _make_minimal_wav()

    # Without transcript_override and no offline whisper model -> honest unknown
    res_no_stt = client.post(
        "/api/v1/analyze/voice",
        files={"file": ("sample.wav", wav_bytes, "audio/wav")},
        data={"language": "en", "explanation_language": "en"},
    )
    assert res_no_stt.status_code == 200
    assert res_no_stt.json()["risk_level"] == "unknown"

    # With transcript_override (e.g., browser Web Speech API / user-reviewed transcript)
    res_with_tx = client.post(
        "/api/v1/analyze/voice",
        files={"file": ("sample.wav", wav_bytes, "audio/wav")},
        data={
            "language": "en",
            "explanation_language": "en",
            "transcript_override": "URGENT: Your mobile money account will be blocked. Share your OTP now.",
        },
    )
    assert res_with_tx.status_code == 200
    body = res_with_tx.json()
    assert body["input_type"] == "voice"
    assert body["stt_status"] == "client_transcript_used"
    assert body["risk_level"] in {"suspicious", "high_risk"}


def test_reports_workflow() -> None:
    create_res = client.post(
        "/api/v1/reports",
        json={
            "report_type": "voice",
            "content_reference": "Caller asked for Telebirr OTP",
            "description": "Suspicious phone call in Amharic",
            "source_platform": "Phone Call",
            "language": "am",
        },
    )
    assert create_res.status_code == 201
    report_id = create_res.json()["id"]

    patch_res = client.patch(f"/api/v1/reports/{report_id}/status", json={"status": "verified"})
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "verified"

