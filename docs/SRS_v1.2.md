# SCAMSHIELD AFRICA — Software Requirements Specification (v1.2)

**Project:** ScamShield Africa  
**Document:** Software Requirements Specification  
**Version:** 1.2 — Multi-Language Samples & Voice Scanning Included  
**Stage:** Hackathon MVP  
**Initial Market:** Ethiopia; Pan-African Expansion  
**Motto:** *Detect the Threat. Understand the Risk. Stay Protected.*

---

## 1. Executive Summary

ScamShield Africa is an AI-assisted, multilingual cybersecurity awareness platform designed to help individuals and small businesses examine suspicious digital content. Version 1.2 expands the Hackathon MVP from three to **four input types**:

1. **Text messages** (SMS, WhatsApp, Telegram, email)
2. **Website links (URLs)**
3. **Images or screenshots** (via OCR-assisted text extraction)
4. **Voice messages and audio recordings** (via audio upload or browser microphone recording + Speech-to-Text transcription)

To support broader regional accessibility and demonstration, Version 1.2 also introduces an expanded **10-language sample suite** covering Ethiopia and major Pan-African languages:
- **Ethiopian languages:** Amharic (`am`), Afaan Oromo (`om`), Tigrinya (`ti`), Af-Somali (`so`), Sidama (`sid`)
- **Pan-African & international languages:** Swahili (`sw`), Yoruba (`yo`), Hausa (`ha`), English (`en`), French (`fr`)

Each language is tagged with its readiness tier (`sample_baseline` vs. `evaluated`) in accordance with Responsible AI principles—clearly distinguishing hackathon sample baselines from full production-evaluated models.

---

## 2. Scope & Release Boundaries (v1.2)

### 2.1 Hackathon MVP — Core Scope

| Capability | MVP Commitment (v1.2) |
| :--- | :--- |
| **Message Detection** | Submit text, select original language (10 languages supported with sample baselines & presets), classify with TF-IDF + Logistic Regression / Linear SVM + indicator rules, show evidence. |
| **URL Detection** | Validate and parse URL safely, inspect structural indicators (IP host, credentials, punycode/deceptive domains, suspicious TLDs/paths), check configured threat-intelligence sources. |
| **Image Scanning** | Upload supported image (`JPEG`, `PNG`, `WebP`), validate signature/size/dimensions, run OCR (`tesseract`), analyze extracted text, show OCR limitations. |
| **Voice / Audio Scanning** | Upload audio (`WAV`, `MP3`, `OGG`, `WebM`, `M4A`) or record directly via browser microphone, validate file/size/duration, run Speech-to-Text (STT), pass transcript to message detector, show STT limitations. |
| **Multi-Language Samples** | Provide curated scam & legitimate sample messages across all 10 languages for instant testing and baseline training, plus localized explanation templates. |
| **Risk Explanation** | Return `low_risk`, `suspicious`, `high_risk`, or `unknown` with structured evidence, practical recommendations, and honest limitations. |
| **Scam Reporting** | Submit a suspected scam report with type, content/reference, description, source platform, and review status (`pending`, `under_review`, `verified`, `rejected`). |
| **User Interface** | Responsive React + Vite + Tailwind CSS web interface with desktop and mobile support, sample-language picker, and live microphone recorder. |

### 2.2 Future Product Scope (Post-MVP)
- Production-scale annotated datasets and independent held-out evaluations for all 10+ African languages.
- Advanced visual analysis of logos, layouts, QR codes, and manipulated images.
- Deepfake voice / synthetic audio spoofing detection (beyond STT transcript analysis).
- Browser extension, WhatsApp/Telegram bots, and native mobile apps.
- Organization accounts, team analytics, and enterprise API access.

---

## 3. Functional Requirements Additions (v1.2)

### 3.1 Multi-Language Sample Support (`FR-LANG`)
- **FR-LANG-01:** The system shall support language selection across 10 languages: `am` (Amharic), `om` (Afaan Oromo), `ti` (Tigrinya), `so` (Af-Somali), `sid` (Sidama), `sw` (Swahili), `yo` (Yoruba), `ha` (Hausa), `en` (English), and `fr` (French).
- **FR-LANG-02:** The backend shall expose `GET /api/v1/languages` returning each language's code, display name, script, readiness status (`sample_baseline`), and curated sample messages (both scam and legitimate examples).
- **FR-LANG-03:** Sample datasets used for hackathon baselines shall be clearly marked as synthetic/curated samples and must not be represented as full real-world production evaluations.
- **FR-LANG-04:** Explanation templates shall support localized output (defaulting to Amharic or matching the user's selected explanation language: `am`, `en`, `om`, `sw`, `fr`, with structured fallback where full translation templates are pending).

### 3.2 Voice and Audio Scam Scanning (`FR-VOICE`)
- **FR-VOICE-01:** The system shall allow users to upload an audio file (`WAV`, `MP3`, `OGG`, `WebM`, `M4A`) or record audio directly in the browser for scam-content analysis.
- **FR-VOICE-02:** The system shall validate file type, file size (configurable max, e.g., 10 MB), and audio integrity before processing.
- **FR-VOICE-03:** The MVP shall convert/normalize audio safely (e.g., via `ffmpeg` when available) and run Speech-to-Text (STT) to extract spoken text.
- **FR-VOICE-04:** When STT produces usable transcript text and the selected language is supported, the system shall pass the transcript to the message-analysis pipeline.
- **FR-VOICE-05:** If STT fails, produces no usable speech, or no offline STT engine is available, the system shall return `unknown` (insufficient evidence), explain why transcription was unavailable/unsuccessful, and allow the user to provide/review a transcript or submit text directly—never inventing a classification.
- **FR-VOICE-06:** The result shall distinguish STT-transcribed evidence from acoustic/voice-biometric analysis and explicitly state that voice cloning / deepfake audio authenticity was not assessed.
- **FR-VOICE-07:** Temporary audio files shall be stored outside public web directories with generated filenames and deleted immediately after processing.

---

## 4. Proposed API Endpoints (v1.2)

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Service health and capability status (OCR, STT, ML baseline) |
| `GET` | `/api/v1/languages` | List supported languages, readiness tier, and sample messages |
| `POST` | `/api/v1/analyze/message` | Analyze submitted text in selected language |
| `POST` | `/api/v1/analyze/url` | Validate, parse, and inspect URL + threat-intel status |
| `POST` | `/api/v1/analyze/image` | Upload image, run OCR, analyze extracted text |
| `POST` | `/api/v1/analyze/voice` | Upload/record audio, run STT, analyze transcribed speech |
| `POST` | `/api/v1/reports` | Submit a suspected scam report |
| `GET` | `/api/v1/reports` | Retrieve submitted reports |
| `PATCH` | `/api/v1/reports/{id}/status` | Update report review status |

### 4.1 Example Voice-Analysis Response
```json
{
  "input_type": "voice",
  "risk_level": "suspicious",
  "stt_status": "speech_transcribed",
  "transcript": "Hello, your mobile money account will be blocked today. Share your OTP now.",
  "language": "en",
  "checks_performed": ["audio_validation", "speech_to_text", "message_analysis"],
  "indicators": ["urgency", "account_threat", "otp_request"],
  "explanation_language": "am",
  "explanation": "...",
  "limitations": [
    "Speech-to-Text may mishear accents, background noise, or low-quality recordings.",
    "Voice cloning, deepfake audio, and caller-ID spoofing were not assessed."
  ]
}
```

