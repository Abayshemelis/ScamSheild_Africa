"""Voice / audio validation, Speech-to-Text (STT), and scam analysis service."""

import os
import shutil
import subprocess
import tempfile

from app.schemas import AnalysisResponse
from app.services.explainer import build_explanation
from app.services.message_detector import message_detector

ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".ogg", ".webm", ".m4a"}
MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB

# Magic byte prefixes for common audio/container formats
AUDIO_SIGNATURES = (
    b"RIFF",        # WAV
    b"ID3",         # MP3 with ID3 tag
    b"\xff\xfb",    # MP3 frame sync
    b"\xff\xf3",
    b"\xff\xf2",
    b"OggS",        # OGG
    b"\x1a\x45\xdf\xa3",  # WebM / Matroska
)


def _has_valid_audio_signature(data: bytes, filename: str) -> bool:
    ext = os.path.splitext(filename.lower())[1]
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        return False
    if any(data.startswith(sig) for sig in AUDIO_SIGNATURES):
        return True
    # MP4/M4A ftyp box at offset 4
    if ext == ".m4a" and len(data) > 8 and data[4:8] == b"ftyp":
        return True
    return False


def _run_offline_stt(wav_path: str, language: str) -> tuple[str, str]:
    """Attempt offline Speech-to-Text if faster_whisper or vosk is installed.

    Returns (transcript, stt_status).
    """
    try:
        from faster_whisper import WhisperModel  # type: ignore

        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(wav_path, language=language if len(language) == 2 else None)
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return (text, "speech_transcribed") if text else ("", "no_speech_detected")
    except ImportError:
        return "", "stt_engine_unavailable"
    except Exception:
        return "", "stt_failed"


def analyze_voice_bytes(
    data: bytes,
    filename: str = "recording.wav",
    language: str = "am",
    explanation_language: str = "am",
    transcript_override: str | None = None,
) -> AnalysisResponse:
    if not data or len(data) > MAX_AUDIO_BYTES:
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "voice")
        return AnalysisResponse(
            input_type="voice",
            risk_level="unknown",
            language=language,
            checks_performed=["audio_validation"],
            indicators=[],
            evidence=["Audio file is empty or exceeds the 10 MB upload limit."],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=["Invalid audio upload size."],
            stt_status="validation_failed",
        )

    if not _has_valid_audio_signature(data, filename):
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "voice")
        return AnalysisResponse(
            input_type="voice",
            risk_level="unknown",
            language=language,
            checks_performed=["audio_validation"],
            indicators=[],
            evidence=[f"Unsupported or invalid audio signature for '{filename}'."],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=["Supported audio formats: WAV, MP3, OGG, WebM, M4A."],
            stt_status="validation_failed",
        )

    # If client provided a live-dictated / user-reviewed transcript (e.g. Web Speech API), analyze it honestly
    if transcript_override and transcript_override.strip():
        cleaned_transcript = transcript_override.strip()
        msg_result = message_detector.analyze(
            cleaned_transcript,
            language=language,
            explanation_language=explanation_language,
            input_type="voice",
        )
        msg_result.checks_performed = ["audio_validation", "client_transcript_handoff"] + msg_result.checks_performed
        msg_result.stt_status = "client_transcript_used"
        msg_result.transcript = cleaned_transcript
        msg_result.limitations.extend(
            [
                "Speech-to-Text may mishear accents, background noise, or low-quality recordings.",
                "Voice cloning, deepfake audio, and caller-ID spoofing were not assessed.",
            ]
        )
        return msg_result

    # Normalize audio with ffmpeg if available and attempt offline STT
    tmp_in = None
    tmp_wav = None
    stt_status = "stt_engine_unavailable"
    transcript = ""
    checks = ["audio_validation"]

    try:
        ext = os.path.splitext(filename.lower())[1] or ".wav"
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f_in:
            f_in.write(data)
            tmp_in = f_in.name

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            checks.append("ffmpeg_audio_normalization")
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f_wav:
                tmp_wav = f_wav.name
            subprocess.run(
                [ffmpeg_bin, "-y", "-i", tmp_in, "-ar", "16000", "-ac", "1", tmp_wav],
                capture_output=True,
                timeout=15,
                check=False,
            )
            target_wav = tmp_wav if os.path.exists(tmp_wav) and os.path.getsize(tmp_wav) > 0 else tmp_in
        else:
            target_wav = tmp_in

        checks.append("speech_to_text")
        transcript, stt_status = _run_offline_stt(target_wav, language)
    finally:
        for path in (tmp_in, tmp_wav):
            if path and os.path.exists(path):
                os.remove(path)

    if not transcript:
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "voice")
        reason = (
            "No offline STT model (e.g., faster-whisper) is installed on the server; "
            "provide a browser transcript or type the spoken message to scan."
            if stt_status == "stt_engine_unavailable"
            else "Speech-to-Text could not extract usable speech from the audio."
        )
        return AnalysisResponse(
            input_type="voice",
            risk_level="unknown",
            language=language,
            checks_performed=checks,
            indicators=[],
            evidence=[reason],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=[
                "Audio was validated and deleted after processing.",
                "Voice cloning, deepfake audio, and caller-ID spoofing were not assessed.",
            ],
            stt_status=stt_status,
            transcript="",
        )

    msg_result = message_detector.analyze(
        transcript,
        language=language,
        explanation_language=explanation_language,
        input_type="voice",
    )
    msg_result.checks_performed = checks + msg_result.checks_performed
    msg_result.stt_status = stt_status
    msg_result.transcript = transcript
    msg_result.limitations.extend(
        [
            "Speech-to-Text may mishear accents, background noise, or low-quality recordings.",
            "Voice cloning, deepfake audio, and caller-ID spoofing were not assessed.",
        ]
    )
    return msg_result

