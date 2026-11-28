"""Multilingual baseline message scam detector (TF-IDF + Logistic Regression + indicator rules)."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.data.languages import INDICATOR_KEYWORDS, LANGUAGE_MAP, LANGUAGES
from app.schemas import AnalysisResponse, RiskLevel
from app.services.explainer import build_explanation


class MessageDetector:
    """Baseline text classifier trained on curated 10-language sample fixtures."""

    def __init__(self) -> None:
        texts: list[str] = []
        labels: list[int] = []
        for lang in LANGUAGES:
            for sample in lang.samples:
                texts.append(sample.text)
                labels.append(1 if sample.label == "scam" else 0)

        # Character + word n-grams work well across Ethiopic and Latin scripts
        self._pipeline: Pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)),
                ("clf", LogisticRegression(max_iter=500, class_weight="balanced")),
            ]
        )
        self._pipeline.fit(texts, labels)

    def extract_indicators(self, text: str) -> tuple[list[str], list[str]]:
        lowered = text.lower()
        found_indicators: list[str] = []
        evidence: list[str] = []
        for indicator, keywords in INDICATOR_KEYWORDS.items():
            matched = [kw for kw in keywords if kw.lower() in lowered]
            if matched:
                found_indicators.append(indicator)
                evidence.append(f"Matched {indicator} cue(s): {', '.join(matched[:3])}")
        return found_indicators, evidence

    def analyze(
        self,
        text: str,
        language: str = "am",
        explanation_language: str = "am",
        input_type: str = "message",
    ) -> AnalysisResponse:
        cleaned = text.strip()
        if not cleaned or len(cleaned) < 3:
            exp, recs, res_lang = build_explanation("unknown", [], explanation_language, input_type)
            return AnalysisResponse(
                input_type=input_type,  # type: ignore[arg-type]
                risk_level="unknown",
                language=language,
                checks_performed=["input_validation"],
                indicators=[],
                evidence=["Submitted text is too short or empty for reliable classification."],
                explanation_language=res_lang,
                explanation=exp,
                recommendations=recs,
                limitations=["Text must contain sufficient content for analysis."],
            )

        lang_supported = language in LANGUAGE_MAP
        indicators, evidence = self.extract_indicators(cleaned)
        scam_prob = float(self._pipeline.predict_proba([cleaned])[0][1])
        evidence.append(f"Baseline TF-IDF + LogisticRegression scam score: {scam_prob:.2f}")

        if not lang_supported:
            risk_level: RiskLevel = "unknown"
            evidence.append(f"Language '{language}' is not in the enabled sample baseline set.")
        elif len(indicators) >= 2 or (scam_prob >= 0.72 and len(indicators) >= 1):
            risk_level = "high_risk"
        elif len(indicators) == 1 or scam_prob >= 0.55:
            risk_level = "suspicious"
        else:
            risk_level = "low_risk"

        exp, recs, res_lang = build_explanation(risk_level, indicators, explanation_language, input_type)
        limitations = [
            "Trained on synthetic/curated hackathon sample baselines; not yet evaluated on large-scale held-out field data.",
            "A low-risk result is not a guarantee of safety.",
        ]

        return AnalysisResponse(
            input_type=input_type,  # type: ignore[arg-type]
            risk_level=risk_level,
            language=language,
            checks_performed=["input_validation", "indicator_lexicon", "tfidf_logreg_baseline"],
            indicators=indicators,
            evidence=evidence,
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=limitations,
            model_confidence=round(scam_prob, 3),
        )


message_detector = MessageDetector()

