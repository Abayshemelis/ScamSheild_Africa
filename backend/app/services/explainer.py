"""Evidence-based multilingual explanation templates.

Generates structured explanations and practical recommendations strictly from
detector findings without unsupported generative claims (FR-L10N-04).
"""

from app.schemas import RiskLevel

RISK_LABELS = {
    "am": {
        "low_risk": "ዝቅተኛ ስጋት (Low Risk)",
        "suspicious": "አጠራጣሪ (Suspicious)",
        "high_risk": "ከፍተኛ ስጋት (High Risk)",
        "unknown": "ያልታወቀ / በቂ ማስረጃ የለም (Unknown)",
    },
    "en": {
        "low_risk": "Low Risk",
        "suspicious": "Suspicious",
        "high_risk": "High Risk",
        "unknown": "Unknown / Insufficient Evidence",
    },
    "om": {
        "low_risk": "Sodaa Xiqqaa (Low Risk)",
        "suspicious": "Shakkisiisaa (Suspicious)",
        "high_risk": "Sodaa Guddaa (High Risk)",
        "unknown": "Hin Beekamne / Ragaan Gahaa Miti (Unknown)",
    },
    "sw": {
        "low_risk": "Hatari Ndogo (Low Risk)",
        "suspicious": "Inashukiwa (Suspicious)",
        "high_risk": "Hatari Kubwa (High Risk)",
        "unknown": "Haijulikani / Ushahidi Hautoshi (Unknown)",
    },
    "fr": {
        "low_risk": "Risque Faible (Low Risk)",
        "suspicious": "Suspect (Suspicious)",
        "high_risk": "Risque Élevé (High Risk)",
        "unknown": "Inconnu / Preuves Insuffisantes (Unknown)",
    },
}

INDICATOR_NAMES = {
    "am": {
        "urgency": "አስቸኳይ ግፊት",
        "account_threat": "የሂሳብ መታገድ ማስፈራሪያ",
        "otp_or_password_request": "የOTP ወይም የይለፍ ቃል ጥያቄ",
        "unusual_payment_request": "ያልተለመደ የቅድሚያ ክፍያ ጥያቄ",
        "prize_or_lottery_claim": "የሽልማት/ሎተሪ ማታለያ ምልክት",
        "impersonation_pattern": "የባንክ ወይም የፋይናንስ ተቋም ማስመሰል",
        "ip_address_host": "የIP አድራሻ ሊንክ",
        "embedded_credentials": "በURL ውስጥ የተደበቀ የተጠቃሚ መረጃ",
        "punycode_or_idn": "አጠራጣሪ የፊደል ማስመሰል (Punycode)",
        "excessive_subdomains": "ብዙ ንዑስ ጎራዎች (Subdomains)",
        "suspicious_tld_or_keyword": "አጠራጣሪ የURL ቃል ወይም TLD",
        "insecure_http": "ደህንነቱ ያልተጠበቀ HTTP",
    },
    "en": {
        "urgency": "Urgency pressure",
        "account_threat": "Account suspension threat",
        "otp_or_password_request": "OTP or password request",
        "unusual_payment_request": "Advance/unusual payment request",
        "prize_or_lottery_claim": "Prize or lottery claim",
        "impersonation_pattern": "Bank/service impersonation pattern",
        "ip_address_host": "Raw IP address host",
        "embedded_credentials": "Embedded credentials in URL",
        "punycode_or_idn": "Punycode / deceptive domain encoding",
        "excessive_subdomains": "Excessive subdomains",
        "suspicious_tld_or_keyword": "Suspicious URL keyword or TLD",
        "insecure_http": "Unencrypted HTTP link",
    },
}

RECOMMENDATIONS = {
    "am": {
        "high_risk": [
            "የOTP ቁጥር፣ PIN ወይም የይለፍ ቃል ለማንም አያጋሩ።",
            "ይህንን ሊንክ አይክፈቱ ወይም ገንዘብ አይላኩ።",
            "እርግጠኛ ለመሆን በይፋዊ የባንክ ወይም የቴሌብር ስልክ ቁጥር ደውለው ያረጋግጡ።",
        ],
        "suspicious": [
            "እርምጃ ከመውሰድዎ በፊት የመልዕክቱን ምንጭ በይፋዊ ቻናል ያረጋግጡ።",
            "ሚስጥራዊ መረጃ ወይም ክፍያ አይላኩ።",
        ],
        "low_risk": [
            "በተደረጉት ፍተሻዎች ግልጽ የማጭበርበሪያ ምልክት አልተገኘም፤ ሆኖም ይህ 100% የደህንነት ዋስትና አይደለም።",
            "ሁልጊዜ የላኪውን ማንነት ያረጋግጡ።",
        ],
        "unknown": [
            "በቂ መረጃ ስላልተገኘ ውጤቱን እንደ ደህንነቱ የተጠበቀ አይቁጠሩት።",
            "ግልጽ ጽሁፍ፣ ምስል ወይም ድምጽ በድጋሚ ያስገቡ።",
        ],
    },
    "en": {
        "high_risk": [
            "Do not share any OTP, PIN, or password.",
            "Do not open suspicious links or send advance payments.",
            "Verify directly with your bank or telecom provider using an official number.",
        ],
        "suspicious": [
            "Verify the sender through an official channel before taking any action.",
            "Avoid sharing sensitive personal or financial information.",
        ],
        "low_risk": [
            "No major scam indicators were found in the checks performed, though this is not a guarantee of safety.",
            "Always remain cautious and verify unexpected requests.",
        ],
        "unknown": [
            "Insufficient evidence was available; do not treat this as confirmed safe.",
            "Try submitting clearer text, image, or audio for analysis.",
        ],
    },
}


def build_explanation(
    risk_level: RiskLevel,
    indicators: list[str],
    explanation_language: str,
    input_type: str,
) -> tuple[str, list[str], str]:
    """Return (explanation_text, recommendations, resolved_language)."""
    lang = explanation_language if explanation_language in RISK_LABELS else "am"
    label = RISK_LABELS[lang][risk_level]

    ind_map = INDICATOR_NAMES.get(lang, INDICATOR_NAMES["en"])
    readable_inds = [ind_map.get(i, i.replace("_", " ")) for i in indicators]

    if lang == "am":
        if risk_level == "unknown":
            text = f"ውጤት፦ {label}። በቀረበው {input_type} ላይ በቂ ማስረጃ ስላልተገኘ ስጋቱን መወሰን አልተቻለም።"
        elif readable_inds:
            text = (
                f"ውጤት፦ {label}። በተደረገው ፍተሻ የሚከተሉት አጠራጣሪ ምልክቶች ተገኝተዋል፦ "
                + "፣ ".join(readable_inds)
                + "።"
            )
        else:
            text = f"ውጤት፦ {label}። በተደረጉት ፍተሻዎች ግልጽ የማጭበርበሪያ ምልክት አልተገኘም፤ ሆኖም ይህ ሙሉ የደህንነት ዋስትና አይደለም።"
    elif lang == "om":
        if risk_level == "unknown":
            text = f"Bu'aa: {label}. Ragaan gahaan waan hin argamneef sadarkaan sodaa hin murtoofne."
        elif readable_inds:
            text = f"Bu'aa: {label}. Mallattooleen shakkisiisoo argaman: {', '.join(readable_inds)}."
        else:
            text = f"Bu'aa: {label}. Qorannoo taasifameen mallattoon gowwoomsaa hin argamne; garuu kun wabii guutuu miti."
    elif lang == "sw":
        if risk_level == "unknown":
            text = f"Matokeo: {label}. Ushahidi hautoshi kubaini kiwango cha hatari."
        elif readable_inds:
            text = f"Matokeo: {label}. Viashiria vifuatavyo vimepatikana: {', '.join(readable_inds)}."
        else:
            text = f"Matokeo: {label}. Hakuna viashiria vikubwa vya utapeli vilivyopatikana, lakini hii si dhamana ya usalama."
    elif lang == "fr":
        if risk_level == "unknown":
            text = f"Résultat : {label}. Les preuves sont insuffisantes pour évaluer le risque."
        elif readable_inds:
            text = f"Résultat : {label}. Indicateurs détectés : {', '.join(readable_inds)}."
        else:
            text = f"Résultat : {label}. Aucun indicateur majeur trouvé lors des vérifications, mais cela ne garantit pas la sécurité."
    else:
        if risk_level == "unknown":
            text = f"Result: {label}. Insufficient evidence was available to determine risk."
        elif readable_inds:
            text = f"Result: {label}. Detected indicators: {', '.join(readable_inds)}."
        else:
            text = f"Result: {label}. No major scam indicators were found in the checks performed; this is not a safety guarantee."

    recs = RECOMMENDATIONS.get(lang, RECOMMENDATIONS["en"])[risk_level]
    return text, recs, lang

