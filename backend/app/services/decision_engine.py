"""Deterministic advisory decision engine matching CropCast Proposal Figure 3.

Pure Python function — easy to unit test and audit against agriculture expert cases (O3).
"""

from dataclasses import dataclass
from typing import Literal

from app.services.rules import get_confidence_thresholds, get_rule_version, resolve_crop_rule
from app.services.weather import WeatherRiskSummary

CropStage = Literal["growing", "nearly_ready", "ready"]


@dataclass(frozen=True)
class AdvisoryDecision:
    action_code: str
    action_en: str
    action_hi: str
    reason_en: str
    reason_hi: str
    follow_up_en: str | None
    follow_up_hi: str | None
    confidence_level: str  # "low", "medium", "high"
    weather_summary_code: str
    rule_version: str

    def to_dict(self) -> dict:
        return {
            "action_code": self.action_code,
            "action_en": self.action_en,
            "action_hi": self.action_hi,
            "reason_en": self.reason_en,
            "reason_hi": self.reason_hi,
            "follow_up_en": self.follow_up_en,
            "follow_up_hi": self.follow_up_hi,
            "confidence_level": self.confidence_level,
            "weather_summary_code": self.weather_summary_code,
            "rule_version": self.rule_version,
        }


def _confidence_band(score: float | None, min_conf: float, high_conf: float) -> str:
    if score is None or score < min_conf:
        return "low"
    if score >= high_conf:
        return "high"
    return "medium"


def _lodging_note(lodging_detected: bool | None) -> tuple[str, str]:
    if lodging_detected:
        return (
            " Visible lodging (leaning/fallen crop) was also detected.",
            " फ़ोटो में फसल झुकने या गिरने (लॉजिंग) के संकेत भी दिखे हैं।",
        )
    return "", ""


def decide_advisory(
    *,
    crop_type: str,
    crop_stage: CropStage | None,
    stage_confidence: float | None,
    weather_summary: WeatherRiskSummary,
    farmer_confirmed_mature: bool | None = None,
    lodging_detected: bool | None = None,
) -> AdvisoryDecision:
    """Evaluate Figure 3 advisory flowchart and return one explained bilingual action."""
    min_conf, high_conf = get_confidence_thresholds()
    rule_version = get_rule_version()
    _, crop_rule = resolve_crop_rule(crop_type)
    crop_en = crop_rule["display_name_en"]
    crop_hi = crop_rule["display_name_hi"]
    stage_note_en = crop_rule.get("stage_notes_en", "")
    stage_note_hi = crop_rule.get("stage_notes_hi", "")
    lodge_en, lodge_hi = _lodging_note(lodging_detected)
    band = _confidence_band(stage_confidence, min_conf, high_conf)
    w_code = weather_summary.summary_code
    t_date = weather_summary.trigger_date

    # Gate 1: Confidence high enough?
    if crop_stage is None or stage_confidence is None or stage_confidence < min_conf:
        return AdvisoryDecision(
            action_code="retake_or_expert",
            action_en="Ask for new photo or expert advice",
            action_hi="नई फ़ोटो लें या कृषि विशेषज्ञ से सलाह लें",
            reason_en=(
                f"Model confidence is too low to safely classify the {crop_en} growth stage."
                f"{lodge_en}"
            ),
            reason_hi=(
                f"{crop_hi} की विकास अवस्था को भरोसेमंद ढंग से पहचानने के लिए मॉडल का विश्वास स्तर कम है।"
                f"{lodge_hi}"
            ),
            follow_up_en="Take a clearer daylight photo of the standing crop canopy, or consult a local expert.",
            follow_up_hi="खड़ी फसल की दिन की रोशनी में एक साफ़ फ़ोटो लें, या स्थानीय कृषि विशेषज्ञ से पूछें।",
            confidence_level="low",
            weather_summary_code=w_code,
            rule_version=rule_version,
        )

    # Gate 2: Crop stage?
    if crop_stage == "growing":
        if weather_summary.has_storm or weather_summary.has_hail:
            when_en = f" around {t_date}" if t_date else " in the next 5 days"
            when_hi = f" ({t_date} के आसपास)" if t_date else " अगले 5 दिनों में"
            return AdvisoryDecision(
                action_code="protect_field",
                action_en="Protect field; do not cut",
                action_hi="खेत की सुरक्षा करें; अभी कटाई न करें",
                reason_en=(
                    f"{crop_en} is still growing and a storm or hail is forecast{when_en}.{lodge_en}"
                ),
                reason_hi=(
                    f"{crop_hi} अभी बढ़वार अवस्था में है और{when_hi} तूफ़ान या ओलावृष्टि की संभावना है।{lodge_hi}"
                ),
                follow_up_en="Check drainage channels and loose supports before the storm arrives.",
                follow_up_hi="तूफ़ान आने से पहले जल निकासी और खेत के सहारे की व्यवस्था जाँच लें।",
                confidence_level=band,
                weather_summary_code=w_code,
                rule_version=rule_version,
            )

        return AdvisoryDecision(
            action_code="monitor",
            action_en="No action; monitor",
            action_hi="अभी कोई कार्रवाई आवश्यक नहीं; निगरानी रखें",
            reason_en=(
                f"{crop_en} is still growing and no severe storm is forecast in the next 5 days.{lodge_en}"
            ),
            reason_hi=(
                f"{crop_hi} अभी बढ़वार अवस्था में है और अगले 5 दिनों में किसी गंभीर तूफ़ान का अनुमान नहीं है।{lodge_hi}"
            ),
            follow_up_en="Upload another photo next week to track growth progress.",
            follow_up_hi="प्रगति देखने के लिए अगले सप्ताह एक नई फ़ोटो अपलोड करें।",
            confidence_level=band,
            weather_summary_code=w_code,
            rule_version=rule_version,
        )

    if crop_stage == "nearly_ready":
        if weather_summary.has_rain or weather_summary.has_hail or weather_summary.has_storm:
            when_en = f" around {t_date}" if t_date else " soon"
            when_hi = f" ({t_date} के आसपास)" if t_date else " जल्द ही"
            return AdvisoryDecision(
                action_code="wait_check_drainage",
                action_en="Wait; check drainage daily",
                action_hi="रुकें; रोज़ाना जल निकासी की जाँच करें",
                reason_en=(
                    f"{crop_en} is nearly ready and rain or hail is expected{when_en}. "
                    f"{stage_note_en}{lodge_en}".strip()
                ),
                reason_hi=(
                    f"{crop_hi} लगभग तैयार है और{when_hi} बारिश या ओलावृष्टि की संभावना है। "
                    f"{stage_note_hi}{lodge_hi}".strip()
                ),
                follow_up_en="Keep drainage clear and inspect crop moisture and lodging after rain.",
                follow_up_hi="जल निकासी साफ रखें और बारिश के बाद फसल की नमी व झुकने की स्थिति जाँचें।",
                confidence_level=band,
                weather_summary_code=w_code,
                rule_version=rule_version,
            )

        return AdvisoryDecision(
            action_code="wait_recheck",
            action_en="Wait; recheck in a few days",
            action_hi="रुकें; कुछ दिनों में फिर से जाँच करें",
            reason_en=(
                f"{crop_en} is nearly ready and no immediate rain or hail is forecast.{lodge_en}"
            ),
            reason_hi=(
                f"{crop_hi} लगभग तैयार है और अगले कुछ दिनों में बारिश या ओलों का खतरा नहीं है।{lodge_hi}"
            ),
            follow_up_en="Recheck the field in 3–4 days with a fresh photo.",
            follow_up_hi="3–4 दिन बाद नई फ़ोटो लेकर फिर से जाँच करें।",
            confidence_level=band,
            weather_summary_code=w_code,
            rule_version=rule_version,
        )

    # crop_stage == "ready"
    if farmer_confirmed_mature is None:
        return AdvisoryDecision(
            action_code="confirm_maturity",
            action_en="Confirm crop maturity before harvest",
            action_hi="कटाई से पहले फसल की परिपक्वता की पुष्टि करें",
            reason_en=(
                f"{crop_en} looks ready in the photo, but photos cannot measure grain or pod moisture.{lodge_en}"
            ),
            reason_hi=(
                f"फ़ोटो में {crop_hi} तैयार दिख रही है, लेकिन फ़ोटो से दाने या फली की नमी नहीं मापी जा सकती।{lodge_hi}"
            ),
            follow_up_en="Is the crop mature and dry enough to harvest? Check grain/pod hardness and moisture.",
            follow_up_hi="क्या फसल कटाई के लिए पूरी तरह पक और सूख चुकी है? दाने/फली की कठोरता और नमी जाँचें।",
            confidence_level=band,
            weather_summary_code=w_code,
            rule_version=rule_version,
        )

    if not farmer_confirmed_mature:
        return AdvisoryDecision(
            action_code="wait_test_maturity",
            action_en="Wait; test maturity",
            action_hi="रुकें; परिपक्वता की जाँच करें",
            reason_en=(
                f"{crop_en} looks nearly ready/ready visually, but you marked it not yet mature.{lodge_en}"
            ),
            reason_hi=(
                f"{crop_hi} देखने में तैयार लगती है, लेकिन आपने इसे अभी पूरी तरह परिपक्व नहीं बताया है।{lodge_hi}"
            ),
            follow_up_en="Test grain/pod moisture again in a couple of days before scheduling harvest.",
            follow_up_hi="कटाई तय करने से पहले कुछ दिनों बाद दाने/फली की नमी की दोबारा जाँच करें।",
            confidence_level=band,
            weather_summary_code=w_code,
            rule_version=rule_version,
        )

    # Farmer confirmed mature == True
    if (
        weather_summary.has_rain
        or weather_summary.has_hail
        or weather_summary.has_strong_wind
        or weather_summary.has_storm
    ):
        when_en = f" around {t_date}" if t_date else " in the next 5 days"
        when_hi = f" ({t_date} के आसपास)" if t_date else " अगले 5 दिनों में"
        return AdvisoryDecision(
            action_code="harvest_promptly",
            action_en="Harvest promptly",
            action_hi="जल्द से जल्द कटाई करें",
            reason_en=(
                f"Mature {crop_en} faces risky rain, hail, or strong wind{when_en}. "
                f"{stage_note_en}{lodge_en}".strip()
            ),
            reason_hi=(
                f"पकी हुई {crop_hi} के लिए{when_hi} बारिश, ओले या तेज़ हवा का खतरा है। "
                f"{stage_note_hi}{lodge_hi}".strip()
            ),
            follow_up_en="Prioritize safe harvesting and covered storage before weather deteriorates.",
            follow_up_hi="मौसम बिगड़ने से पहले सुरक्षित कटाई और ढके हुए भंडारण को प्राथमिकता दें।",
            confidence_level=band,
            weather_summary_code=w_code,
            rule_version=rule_version,
        )

    return AdvisoryDecision(
        action_code="plan_harvest",
        action_en="Plan harvest",
        action_hi="कटाई की योजना बनाएं",
        reason_en=(
            f"Mature {crop_en} has a favorable 5-day forecast with no rain, hail, or strong wind alerts.{lodge_en}"
        ),
        reason_hi=(
            f"पकी हुई {crop_hi} के लिए अगले 5 दिनों का मौसम अनुकूल है — बारिश, ओले या तेज़ हवा का कोई अलर्ट नहीं है।{lodge_hi}"
        ),
        follow_up_en="Schedule labor, machinery, and dry storage while weather stays clear.",
        follow_up_hi="मौसम साफ रहते हुए कटाई के लिए मजदूर, मशीन और सूखे भंडारण की व्यवस्था कर लें।",
        confidence_level=band,
        weather_summary_code=w_code,
        rule_version=rule_version,
    )
