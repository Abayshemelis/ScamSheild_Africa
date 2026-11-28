# ScamShield Africa (v1.2)

**Detect the Threat. Understand the Risk. Stay Protected.**

ScamShield Africa is an AI-assisted, multilingual cybersecurity awareness platform built for the Hackathon MVP. Version 1.2 adds **10 sample African & international languages** and **Voice / Audio scam scanning** alongside Text, URL, and Image (OCR) scanning.

## Supported Sample Languages (10)
- **Ethiopia:** Amharic (`am`), Afaan Oromo (`om`), Tigrinya (`ti`), Af-Somali (`so`), Sidama (`sid`)
- **Pan-African & Global:** Swahili (`sw`), Yoruba (`yo`), Hausa (`ha`), English (`en`), French (`fr`)

> All sample datasets are synthetic/curated hackathon baselines (`readiness: sample_baseline`), transparently labeled in accordance with Responsible AI principles.

## Architecture
- `docs/SRS_v1.2.md` — Updated Software Requirements Specification
- `backend/` — Python + FastAPI + Scikit-learn TF-IDF/LogisticRegression + Tesseract OCR + ffmpeg/STT voice scanner
- `frontend/` — React + Vite + Tailwind CSS web application with live microphone recording & sample language picker

## Quick Start

### 1. Backend (FastAPI)
```bash
cd backend
.venv/bin/uvicorn app.main:app --reload --port 8001
```
Run tests:
```bash
cd backend
PYTHONPATH=. .venv/bin/pytest -v
```

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```

