/* CropCast bilingual landing page + interactive Figure 3 decision preview */

const I18N = {
  en: {
    nav_download: "Get App",
    hero_eyebrow: "VIT Bhopal • B.Tech AI/ML Prototype • 2026",
    hero_title: "One clear action from your crop photo and local forecast.",
    hero_lead:
      "Snap a standing-crop photo. CropCast checks photo clarity, estimates growth stage and lodging, reads the 5-day Open-Meteo weather forecast, and explains whether to harvest, wait, protect, or recheck.",
    cta_download: "Download Android APK (Free)",
    cta_try: "Try Rule Preview",
    hero_note: "100% Free Prototype • Wheat, Corn & Pulses • English & Hindi",
    sample_badge: "Sample Action Card",
    sample_crop: "Wheat • Ready (91%)",
    sample_weather: "Rain in 2 days",
    sample_action: "Harvest promptly",
    sample_reason:
      "Mature wheat faces risky rain (18 mm forecast). Late rain increases lodging and grain shattering risk.",
    sample_conf: "Confidence: High",
    sample_updated: "Open-Meteo 5-day forecast",
    how_title: "How CropCast Works",
    how_sub: "Five simple steps designed for fast use in the field — even on weak mobile connections.",
    step1_t: "Field Profile",
    step1_d: "Set crop (wheat, corn, pulses, or custom), variety, sowing date, location, and irrigation.",
    step2_t: "Capture Photo",
    step2_d: "Take a daylight photo. Photos are compressed (~150–250 KB) before upload to save data.",
    step3_t: "Quality Check",
    step3_d: "OpenCV checks blur, brightness, and framing, asking for a retake in EN/HI if unclear.",
    step4_t: "Stage + Weather",
    step4_d: "EfficientNet estimates stage and lodging while Open-Meteo scores 5-day rain, wind, hail, and storm risk.",
    step5_t: "Action Card",
    step5_d: "Receive one clear instruction, its reason, confidence level, maturity check, and saved diary entry.",
    crops_title: "Initial Crop Profiles",
    crop_wheat_t: "Wheat (गेहूं)",
    crop_wheat_d: "Rain alert at 10 mm • Wind at 28 km/h • Protects against lodging and shattering.",
    crop_corn_t: "Corn / Maize (मक्का)",
    crop_corn_d: "Rain alert at 15 mm • Wind at 30 km/h • Flags tall-stalk lodging and wet cob mould risk.",
    crop_pulses_t: "Pulses (दलहन)",
    crop_pulses_d: "Rain alert at 8 mm • Wind at 25 km/h • Tighter thresholds for pod-splitting risk.",
    rules_disclaimer:
      "Starting prototype thresholds — weather and confidence limits must be reviewed by an agriculture expert before field use.",
    sim_title: "Interactive Decision Preview",
    sim_sub: "Test the exact CropCast Figure 3 rule engine right in your browser.",
    sim_stage_lbl: "Growth Stage",
    sim_conf_lbl: "Model Confidence",
    sim_weather_lbl: "5-Day Forecast Risk",
    sim_mature_lbl: "Farmer Maturity Check",
    dl_title: "Safe Android APK Download",
    dl_sub: "Hosted directly on GitHub Releases — no ads, no third-party APK sites, full public source code.",
    dl_box_t: "CropCast for Android (v1.1.0)",
    dl_btn: "Download Latest APK from GitHub Releases",
    dl_safe_t: "Why Android Shows a Warning & How to Verify",
    inst_1: "Apps installed outside Google Play trigger Android's standard 'Install unknown apps' prompt — this is normal.",
    inst_2: "Only download from this official GitHub Releases link.",
    inst_3: "Optional: verify the SHA-256 hash matches before installing: certutil -hashfile cropcast.apk SHA256.",
    inst_4: "Tap the downloaded .apk, allow install from your browser/files app, then open CropCast.",
    priv_title: "Built-in Safeguards",
    sf1_t: "Explicit Consent",
    sf1_d: "Location and photo storage require clear farmer opt-in before any upload.",
    sf2_t: "One-Tap Deletion",
    sf2_d: "Delete individual photos or your entire account and stored images anytime.",
    sf3_t: "Compressed Uploads",
    sf3_d: "Images are resized and compressed for slow rural networks and saves last advice offline.",
    sf4_t: "Moisture Honesty",
    sf4_d: "Photos cannot measure grain moisture — CropCast explicitly asks the farmer to confirm maturity.",
    footer_note: "Original student project code • Powered by FastAPI, Supabase, Open-Meteo, OpenCV, EfficientNet & Flutter.",
  },
  hi: {
    nav_download: "ऐप डाउनलोड",
    hero_eyebrow: "वीआईटी भोपाल • बी.टेक AI/ML प्रोजेक्ट • 2026",
    hero_title: "खेत की फ़ोटो और मौसम पूर्वानुमान से एक साफ़ सलाह।",
    hero_lead:
      "खड़ी फसल की फ़ोटो लें। CropCast फ़ोटो की स्पष्टता जाँचता है, विकास अवस्था और गिरने (लॉजिंग) का अनुमान लगाता है, 5-दिन का मौसम देखता है और बताता है कि कटाई करें, रुकें या फसल की सुरक्षा करें।",
    cta_download: "एंड्रॉइड APK डाउनलोड करें (मुफ़्त)",
    cta_try: "नियम पूर्वावलोकन देखें",
    hero_note: "100% मुफ़्त प्रोटोटाइप • गेहूं, मक्का और दलहन • हिंदी और अंग्रेज़ी",
    sample_badge: "सलाह कार्ड उदाहरण",
    sample_crop: "गेहूं • तैयार (91%)",
    sample_weather: "2 दिन में बारिश",
    sample_action: "जल्द से जल्द कटाई करें",
    sample_reason:
      "पकी हुई गेहूं के लिए 18 मिमी बारिश का अनुमान है। अंतिम समय की बारिश से फसल गिरने और दाने झड़ने का जोखिम बढ़ता है।",
    sample_conf: "विश्वास स्तर: उच्च",
    sample_updated: "Open-Meteo 5-दिन पूर्वानुमान",
    how_title: "CropCast कैसे काम करता है",
    how_sub: "खेत में तेज़ और आसान उपयोग के लिए पाँच चरण — कमज़ोर इंटरनेट पर भी।",
    step1_t: "खेत की जानकारी",
    step1_d: "फसल (गेहूं, मक्का, दलहन या अन्य), किस्म, बुवाई की तारीख, स्थान और सिंचाई भरें।",
    step2_t: "फ़ोटो लें",
    step2_d: "दिन की रोशनी में फ़ोटो लें। डेटा बचाने के लिए अपलोड से पहले फ़ोटो संपीड़ित (~150–250 KB) होती है।",
    step3_t: "गुणवत्ता जाँच",
    step3_d: "OpenCV धुंधलेपन, रोशनी और फ्रेम की जाँच करता है और ज़रूरत पर दोबारा फ़ोटो लेने को कहता है।",
    step4_t: "अवस्था + मौसम",
    step4_d: "EfficientNet फसल की अवस्था पहचानता है और Open-Meteo 5-दिन के बारिश, हवा, ओले और तूफ़ान का जोखिम जाँचता है।",
    step5_t: "सलाह कार्ड",
    step5_d: "एक स्पष्ट निर्देश, उसका कारण, विश्वास स्तर, परिपक्वता जाँच और डायरी रिकॉर्ड प्राप्त करें।",
    crops_title: "शुरुआती फसल प्रोफ़ाइल",
    crop_wheat_t: "गेहूं (Wheat)",
    crop_wheat_d: "बारिश अलर्ट: 10 मिमी • हवा: 28 किमी/घंटा • गिरने और दाने झड़ने से बचाव।",
    crop_corn_t: "मक्का (Corn / Maize)",
    crop_corn_d: "बारिश अलर्ट: 15 मिमी • हवा: 30 किमी/घंटा • लंबी फसल गिरने और नमी जोखिम की चेतावनी।",
    crop_pulses_t: "दलहन (Pulses)",
    crop_pulses_d: "बारिश अलर्ट: 8 मिमी • हवा: 25 किमी/घंटा • फलियां फटने के खतरे के लिए सख्त मानक।",
    rules_disclaimer:
      "ये शुरुआती प्रोटोटाइप मानक हैं — खेत में उपयोग से पहले कृषि विशेषज्ञ की समीक्षा आवश्यक है।",
    sim_title: "निर्णय नियम पूर्वावलोकन",
    sim_sub: "ब्राउज़र में सीधे CropCast Figure 3 निर्णय इंजन की जाँच करें।",
    sim_stage_lbl: "फसल की अवस्था",
    sim_conf_lbl: "मॉडल का विश्वास स्तर",
    sim_weather_lbl: "5-दिन का मौसम जोखिम",
    sim_mature_lbl: "किसान परिपक्वता जाँच",
    dl_title: "सुरक्षित एंड्रॉइड APK डाउनलोड",
    dl_sub: "सीधे GitHub Releases से — कोई विज्ञापन नहीं, कोई थर्ड-पार्टी साइट नहीं, पूरा सोर्स कोड सार्वजनिक।",
    dl_box_t: "CropCast एंड्रॉइड ऐप (v1.1.0)",
    dl_btn: "GitHub Releases से नवीनतम APK डाउनलोड करें",
    dl_safe_t: "चेतावनी क्यों दिखती है और जाँच कैसे करें",
    inst_1: "Play Store के बाहर से ऐप इंस्टॉल करने पर Android की सामान्य चेतावनी दिखती है।",
    inst_2: "केवल इसी आधिकारिक GitHub Releases लिंक से डाउनलोड करें।",
    inst_3: "वैकल्पिक: इंस्टॉल से पहले SHA-256 चेकसम मिलाएं।",
    inst_4: "डाउनलोड की गई .apk फ़ाइल पर टैप करें, अनुमति दें और CropCast खोलें।",
    priv_title: "अंतर्निहित सुरक्षा उपाय",
    sf1_t: "स्पष्ट सहमति",
    sf1_d: "स्थान और फ़ोटो अपलोड से पहले किसान की स्पष्ट अनुमति ली जाती है।",
    sf2_t: "एक-टैप डिलीट",
    sf2_d: "किसी भी समय एक फ़ोटो या पूरा खाता और सभी चित्र हटाएं।",
    sf3_t: "डेटा बचत",
    sf3_d: "कमज़ोर नेटवर्क के लिए फ़ोटो छोटी होती है और पिछली सलाह ऑफ़लाइन सेव रहती है।",
    sf4_t: "नमी पर ईमानदारी",
    sf4_d: "फ़ोटो से दाने की नमी नहीं मापी जा सकती — CropCast किसान से परिपक्वता की पुष्टि पूछता है।",
    footer_note: "मौलिक छात्र प्रोजेक्ट कोड • FastAPI, Supabase, Open-Meteo, OpenCV, EfficientNet और Flutter पर आधारित।",
  },
};

let currentLang = "en";

function evaluatePreview() {
  const stage = document.getElementById("simStage").value;
  const conf = parseFloat(document.getElementById("simConf").value);
  const weather = document.getElementById("simWeather").value;
  const mature = document.getElementById("simMature").value;

  document.getElementById("simMatureWrap").style.opacity = stage === "ready" ? "1" : "0.45";
  const hi = currentLang === "hi";
  const badge = document.getElementById("simBadge");
  const action = document.getElementById("simAction");
  const reason = document.getElementById("simReason");
  const follow = document.getElementById("simFollow");

  if (conf < 0.65) {
    badge.textContent = hi ? "कम विश्वास स्तर" : "Low Confidence";
    action.textContent = hi ? "नई फ़ोटो लें या विशेषज्ञ से सलाह लें" : "Ask for new photo or expert advice";
    reason.textContent = hi ? "मॉडल का विश्वास स्तर सुरक्षित पहचान के लिए कम है।" : "Model confidence is below threshold to safely classify growth stage.";
    follow.textContent = hi ? "दिन की रोशनी में स्पष्ट फ़ोटो दोबारा लें।" : "Take a clearer daylight photo of the standing crop.";
    return;
  }

  badge.textContent = conf >= 0.82 ? (hi ? "उच्च विश्वास स्तर" : "High Confidence") : (hi ? "मध्यम विश्वास स्तर" : "Medium Confidence");

  if (stage === "growing") {
    if (weather === "storm") {
      action.textContent = hi ? "खेत की सुरक्षा करें; अभी कटाई न करें" : "Protect field; do not cut";
      reason.textContent = hi ? "फसल बढ़वार अवस्था में है और तूफ़ान का अनुमान है।" : "Crop is still growing and a severe storm is forecast.";
      follow.textContent = hi ? "जल निकासी और सहारे की व्यवस्था जाँच लें।" : "Inspect drainage channels before the storm arrives.";
    } else {
      action.textContent = hi ? "अभी कोई कार्रवाई आवश्यक नहीं; निगरानी रखें" : "No action; monitor";
      reason.textContent = hi ? "फसल बढ़वार अवस्था में है और गंभीर तूफ़ान का अलर्ट नहीं है।" : "Crop is still growing with no severe storm forecast.";
      follow.textContent = hi ? "अगले सप्ताह नई फ़ोटो अपलोड करें।" : "Upload another photo next week to track growth.";
    }
    return;
  }

  if (stage === "nearly_ready") {
    if (weather === "rain" || weather === "storm") {
      action.textContent = hi ? "रुकें; रोज़ाना जल निकासी की जाँच करें" : "Wait; check drainage daily";
      reason.textContent = hi ? "फसल लगभग तैयार है और बारिश या ओलों की संभावना है।" : "Crop is nearly ready and rain or hail is expected soon.";
      follow.textContent = hi ? "बारिश के बाद नमी और फसल झुकने की स्थिति देखें।" : "Check crop moisture and lodging after rain.";
    } else {
      action.textContent = hi ? "रुकें; कुछ दिनों में फिर से जाँच करें" : "Wait; recheck in a few days";
      reason.textContent = hi ? "फसल लगभग तैयार है और मौसम फिलहाल अनुकूल है।" : "Crop is nearly ready and no immediate rain or hail is forecast.";
      follow.textContent = hi ? "3–4 दिन में नई फ़ोटो लेकर जाँच करें।" : "Recheck in 3–4 days with a fresh photo.";
    }
    return;
  }

  // ready
  if (mature === "unknown") {
    action.textContent = hi ? "कटाई से पहले परिपक्वता की पुष्टि करें" : "Confirm crop maturity before harvest";
    reason.textContent = hi ? "फ़ोटो से दाने या फली की नमी नहीं मापी जा सकती।" : "Photos cannot measure grain or pod moisture.";
    follow.textContent = hi ? "क्या फसल कटाई के लिए पूरी तरह पक चुकी है?" : "Is the crop mature and dry enough to harvest?";
  } else if (mature === "no") {
    action.textContent = hi ? "रुकें; परिपक्वता की जाँच करें" : "Wait; test maturity";
    reason.textContent = hi ? "आपने फसल को अभी पूरी तरह परिपक्व नहीं बताया है।" : "You marked the crop as not yet mature.";
    follow.textContent = hi ? "कुछ दिन बाद दाने/फली की नमी दोबारा जाँचें।" : "Test grain/pod moisture again in a couple of days.";
  } else if (weather === "rain" || weather === "wind" || weather === "storm") {
    action.textContent = hi ? "जल्द से जल्द कटाई करें" : "Harvest promptly";
    reason.textContent = hi ? "पकी फसल के लिए बारिश, ओले या तेज़ हवा का खतरा है।" : "Mature crop faces risky rain, hail, or strong wind in the next 5 days.";
    follow.textContent = hi ? "मौसम बिगड़ने से पहले सुरक्षित कटाई और भंडारण करें।" : "Prioritize safe harvest and covered storage.";
  } else {
    action.textContent = hi ? "कटाई की योजना बनाएं" : "Plan harvest";
    reason.textContent = hi ? "पकी फसल के लिए अगले 5 दिनों का मौसम अनुकूल है।" : "Mature crop has a clear 5-day forecast with no severe weather alerts.";
    follow.textContent = hi ? "मजदूर, मशीन और सूखे भंडारण की व्यवस्था करें।" : "Schedule labor, machinery, and dry storage.";
  }
}

function applyLanguage(lang) {
  currentLang = lang;
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (I18N[lang][key]) {
      el.textContent = I18N[lang][key];
    }
  });
  document.getElementById("langToggle").textContent = lang === "en" ? "हिंदी" : "English";
  evaluatePreview();
}

document.getElementById("langToggle").addEventListener("click", () => {
  applyLanguage(currentLang === "en" ? "hi" : "en");
});

["simStage", "simConf", "simWeather", "simMature"].forEach((id) => {
  document.getElementById(id).addEventListener("change", evaluatePreview);
});

document.getElementById("copyShaBtn").addEventListener("click", async () => {
  const txt = document.getElementById("shaValue").textContent.trim();
  try {
    await navigator.clipboard.writeText(txt);
    document.getElementById("copyShaBtn").textContent = "Copied!";
    setTimeout(() => {
      document.getElementById("copyShaBtn").textContent = "Copy";
    }, 1500);
  } catch {
    document.getElementById("copyShaBtn").textContent = "Select & Copy";
  }
});

applyLanguage("en");
