"""Safe URL structural detector with honest threat-intelligence status."""

import ipaddress
import re
from urllib.parse import urlparse

from app.schemas import AnalysisResponse, RiskLevel
from app.services.explainer import build_explanation

SUSPICIOUS_TLDS = {".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top", ".click", ".buzz"}
SUSPICIOUS_KEYWORDS = ("verify", "login", "secure", "update", "telebirr", "cbe", "mpesa", "otp", "wallet", "bonus")

# Known safe test-fixture indicators (SRS Section 16 Demo 2)
TEST_THREAT_FIXTURES = {
    "testsafebrowsing.appspot.com",
    "phishing-test-fixture.example",
    "scam-demo.example.com",
}


def analyze_url(url: str, explanation_language: str = "am") -> AnalysisResponse:
    raw = url.strip()
    if not raw:
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "url")
        return AnalysisResponse(
            input_type="url",
            risk_level="unknown",
            checks_performed=["url_validation"],
            indicators=[],
            evidence=["URL input was empty."],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=["No URL provided."],
            threat_intel_status="unavailable",
        )

    candidate = raw if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", raw) else f"https://{raw}"
    parsed = urlparse(candidate)
    host = (parsed.hostname or "").lower()

    if parsed.scheme not in {"http", "https"} or not host or "." not in host:
        exp, recs, res_lang = build_explanation("unknown", [], explanation_language, "url")
        return AnalysisResponse(
            input_type="url",
            risk_level="unknown",
            checks_performed=["url_parsing"],
            indicators=[],
            evidence=["URL could not be parsed into a valid HTTP/HTTPS hostname."],
            explanation_language=res_lang,
            explanation=exp,
            recommendations=recs,
            limitations=["Malformed URL; no live fetching was performed."],
            threat_intel_status="unavailable",
            normalized_url=candidate,
        )

    indicators: list[str] = []
    evidence: list[str] = []

    # 1. IP address host
    try:
        ipaddress.ip_address(host)
        indicators.append("ip_address_host")
        evidence.append(f"Host is a raw IP address ({host}).")
    except ValueError:
        pass

    # 2. Embedded credentials
    if parsed.username or parsed.password:
        indicators.append("embedded_credentials")
        evidence.append("URL contains embedded username/password credentials before '@'.")

    # 3. Punycode / IDN homograph
    if "xn--" in host:
        indicators.append("punycode_or_idn")
        evidence.append("Domain uses punycode (xn--) which can hide lookalike characters.")

    # 4. Excessive subdomains
    if len(host.split(".")) >= 4:
        indicators.append("excessive_subdomains")
        evidence.append(f"Hostname has {len(host.split('.'))} dot-separated labels.")

    # 5. Suspicious TLD or phishing keyword in host/path
    combined_path = f"{host}{parsed.path}".lower()
    if any(host.endswith(tld) for tld in SUSPICIOUS_TLDS) or any(kw in combined_path for kw in SUSPICIOUS_KEYWORDS):
        indicators.append("suspicious_tld_or_keyword")
        evidence.append("URL contains high-risk TLD or credential/payment-related keywords.")

    # 6. Unencrypted HTTP
    if parsed.scheme == "http":
        indicators.append("insecure_http")
        evidence.append("URL uses unencrypted HTTP instead of HTTPS.")

    # 7. Threat-intel check (local fixture + honest unavailable external feed)
    if host in TEST_THREAT_FIXTURES:
        threat_status = "match_test_fixture"
        indicators.append("threat_intel_match")
        evidence.append(f"Matched permitted local test threat fixture: {host}.")
    else:
        threat_status = "unavailable_offline_mvp"
        evidence.append("External threat-intelligence feeds (PhishTank/URLhaus) are offline/unavailable in local MVP mode.")

    if threat_status == "match_test_fixture" or len(indicators) >= 3:
        risk_level: RiskLevel = "high_risk"
    elif len(indicators) >= 1:
        risk_level = "suspicious"
    else:
        # Honest: no structural indicators, but external feed unavailable -> unknown or low_risk with clear caveat
        risk_level = "unknown"
        evidence.append("No structural anomalies detected, but external threat feeds were unavailable.")

    exp, recs, res_lang = build_explanation(risk_level, indicators, explanation_language, "url")
    return AnalysisResponse(
        input_type="url",
        risk_level=risk_level,
        checks_performed=["safe_url_parsing", "structural_inspection", "local_fixture_lookup"],
        indicators=indicators,
        evidence=evidence,
        explanation_language=res_lang,
        explanation=exp,
        recommendations=recs,
        limitations=[
            "URL was never opened or fetched by the backend (SSRF protection).",
            "External threat-intelligence feeds are not queried in offline MVP mode.",
        ],
        threat_intel_status=threat_status,
        normalized_url=parsed.geturl(),
    )

