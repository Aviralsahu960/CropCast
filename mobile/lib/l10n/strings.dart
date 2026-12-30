/// Bilingual English / Hindi string table for CropCast v1.1 (Objective O4).
class AppStrings {
  final String lang; // "en" or "hi"

  const AppStrings(this.lang);

  bool get isHi => lang == 'hi';

  String t(String en, String hi) => isHi ? hi : en;

  String get appName => 'CropCast';
  String get toggleLangLabel => isHi ? 'English' : 'हिंदी';

  // Localized crop labels
  String cropLabel(String code) {
    switch (code.toLowerCase()) {
      case 'wheat':
        return t('Wheat', 'गेहूं');
      case 'corn':
      case 'maize':
        return t('Corn (Maize)', 'मक्का');
      case 'pulses':
        return t('Pulses (Dal)', 'दलहन (दालें)');
      default:
        return code;
    }
  }

  // Localized irrigation labels
  String irrigationLabel(String code) {
    switch (code.toLowerCase()) {
      case 'rainfed':
        return t('Rainfed', 'वर्षा आधारित');
      case 'canal':
        return t('Canal', 'नहर');
      case 'borewell':
        return t('Borewell', 'बोरवेल / ट्यूबवेल');
      case 'drip':
        return t('Drip', 'ड्रिप (टपक सिंचाई)');
      case 'sprinkler':
        return t('Sprinkler', 'फव्वारा (स्प्रिंकलर)');
      case 'other':
        return t('Other', 'अन्य');
      default:
        return code;
    }
  }

  // Auth
  String get login => t('Sign In', 'लॉग इन करें');
  String get register => t('Create Account', 'नया खाता बनाएं');
  String get fullName => t('Full Name', 'पूरा नाम');
  String get emailOrPhone => t('Email or Phone Number', 'ईमेल या मोबाइल नंबर');
  String get phoneOptional => t('Phone Number', 'मोबाइल नंबर');
  String get emailLabel => t('Email (for OTP confirmation)', 'ईमेल (OTP सत्यापन के लिए)');
  String get password => t('Password (min 6 chars)', 'पासवर्ड (कम से कम 6 अक्षर)');
  String get subtitleAuth => t(
        'Field photo + 5-day weather → one clear action',
        'खेत की फ़ोटो + 5-दिन का मौसम → एक साफ़ सलाह',
      );
  String get welcomeFarmer => t('Welcome, Farmer!', 'स्वागत है, किसान साथी!');

  // OTP Verification
  String get otpTitle => t('Verify Your Email', 'अपना ईमेल सत्यापित करें');
  String get otpSubtitle => t(
        'Enter the 6-digit code sent to your email address to activate your account.',
        'अपना खाता चालू करने के लिए ईमेल पर भेजा गया 6-अंकों का कोड दर्ज करें।',
      );
  String get otpCodeLabel => t('6-Digit OTP Code', '6-अंकों का OTP कोड');
  String get verifyBtn => t('Verify & Continue', 'सत्यापित करें और आगे बढ़ें');
  String get resendOtp => t('Resend Code', 'कोड फिर भेजें');
  String get skipOtpDev => t('Continue for now', 'अभी आगे बढ़ें');
  String get devOtpNote => t(
        'Testing mode: email SMTP is not set on server yet. Your code is:',
        'परीक्षण मोड: सर्वर पर ईमेल सेवा (SMTP) अभी सेट नहीं है। आपका कोड:',
      );

  // Permissions & Consent
  String get consentTitle => t('App Permissions', 'ऐप की अनुमतियाँ');
  String get consentIntro => t(
        'Allow CropCast to find your field location automatically and capture crop photos.',
        'खेत का स्थान अपने आप पता करने और फसल की फ़ोटो लेने के लिए अनुमति दें।',
      );
  String get consentLocation => t(
        'Location access — automatically detects your village/coordinates for local 5-day weather.',
        'लोकेशन अनुमति — स्थानीय 5-दिन के मौसम के लिए आपका गांव/स्थान अपने आप पता करती है।',
      );
  String get consentPhotos => t(
        'Camera & photo storage — saves compressed crop photos privately for advice & photo diary.',
        'कैमरा और फ़ोटो स्टोरेज — सलाह व डायरी के लिए संपीड़ित फसल फ़ोटो निजी रूप से सेव करती है।',
      );
  String get consentNote => t(
        'You can delete any photo or your entire account anytime in Settings.',
        'आप सेटिंग्स से कभी भी कोई फ़ोटो या पूरा खाता हटा सकते हैं।',
      );
  String get continueLabel => t('Allow & Continue', 'अनुमति दें और आगे बढ़ें');

  // Navigation & Home
  String get navHome => t('Home', 'मुख्य');
  String get navGuide => t('Crop Guide', 'फसल ज्ञान');
  String get navSettings => t('Settings', 'सेटिंग्स');
  String get myFields => t('My Field Plots', 'मेरे खेत');
  String get addField => t('Add Field', 'खेत जोड़ें');
  String get noFields => t(
        'No saved fields yet. Tap "Quick Scan Crop" above or "Add Field" below.',
        'अभी कोई खेत सेव नहीं है। ऊपर "तुरंत फसल जाँचें" या नीचे "खेत जोड़ें" पर टैप करें।',
      );
  String get localWeatherTitle => t('Local 5-Day Weather', 'स्थानीय 5-दिन का मौसम');
  String get detectingLocation => t('Detecting your location…', 'आपका स्थान पता किया जा रहा है…');
  String get useCurrentLocation => t('Use My Current Location', 'मेरा वर्तमान स्थान लें');
  String get locationDetected => t('Location captured automatically', 'स्थान अपने आप जुड़ गया है');
  String get locationDenied => t(
        'Location permission denied. Tap below to try again.',
        'लोकेशन अनुमति नहीं मिली। फिर प्रयास करने के लिए नीचे टैप करें।',
      );
  String get quickScanTitle => t('Quick Scan Crop', 'तुरंत फसल जाँचें');
  String get quickScanSubtitle => t(
        'Snap one photo — auto-adds GPS location, checks weather & gives instant advice.',
        'एक फ़ोटो लें — स्थान अपने आप जुड़ेगा, मौसम जाँचा जाएगा और तुरंत सलाह मिलेगी।',
      );
  String get scanNow => t('Take Photo & Scan', 'फ़ोटो लें और जाँचें');
  String get confirmCropTitle => t('Which crop is this?', 'यह कौन सी फसल है?');
  String get cropSavedTo => t('Saved to:', 'सेव किया गया:');

  // Add field sheet
  String get plotName => t('Plot Name (e.g., North Plot)', 'खेत का नाम (जैसे: उत्तरी खेत)');
  String get cropType => t('Crop', 'फसल');
  String get variety => t('Variety (optional)', 'किस्म (वैकल्पिक)');
  String get irrigation => t('Irrigation', 'सिंचाई');
  String get locationLabel => t('Village / District', 'गांव / ज़िला');
  String get gpsAutoHelper => t(
        'GPS coordinates are captured automatically — no typing needed.',
        'अक्षांश और देशांतर अपने आप जुड़ जाएंगे — लिखने की ज़रूरत नहीं।',
      );
  String get save => t('Save Field', 'खेत सेव करें');
  String get cachedAdvice => t('Last saved advice (offline cache)', 'पिछली सेव सलाह (ऑफ़लाइन)');

  // Field Detail Tabs
  String get tabAdvise => t('Advise', 'सलाह');
  String get tabWeather => t('Weather', 'मौसम');
  String get tabDiary => t('Diary', 'डायरी');
  String get takePhoto => t('Take Crop Photo', 'फसल की फ़ोटो लें');
  String get pickGallery => t('Choose from Gallery', 'गैलरी से चुनें');
  String get retakeTitle => t('Photo needs a retake', 'फ़ोटो दोबारा लेने की आवश्यकता');
  String get matureQuestion => t(
        'Is the crop mature and dry enough to harvest?',
        'क्या फसल कटाई के लिए पूरी तरह पक और सूख चुकी है?',
      );
  String get yesMature => t('Yes, Mature', 'हाँ, पक चुकी है');
  String get notYetMature => t('Not Yet', 'अभी नहीं');
  String get refreshWeather => t('Refresh 5-Day Forecast', '5-दिन का मौसम रिफ्रेश करें');
  String get noAlerts => t('No weather alerts in the next 5 days.', 'अगले 5 दिनों में मौसम का कोई अलर्ट नहीं है।');
  String get noDiary => t('No saved crop photos yet.', 'अभी कोई फसल फ़ोटो सेव नहीं है।');
  String get deletePhoto => t('Delete photo', 'फ़ोटो हटाएं');

  // Crop Guide
  String get guideTitle => t('Crop Study Guide', 'फसल अध्ययन मार्गदर्शिका');
  String get guideSub => t(
        'Learn growth stages, irrigation schedules, weather risks, and storage tips.',
        'विकास अवस्थाएं, सिंचाई समय, मौसम जोखिम और भंडारण की जानकारी सीखें।',
      );
  String get seasonLbl => t('Season', 'मौसम / ऋतु');
  String get cycleLbl => t('Cycle (days)', 'अवधि (दिन)');
  String get stagesLbl => t('Growth Stages', 'विकास अवस्थाएं');
  String get weatherRiskLbl => t('Weather Risk', 'मौसम जोखिम');
  String get storageLbl => t('Storage Tip', 'भंडारण सलाह');

  // Settings
  String get settings => t('Settings', 'सेटिंग्स');
  String get language => t('Language / भाषा', 'भाषा / Language');
  String get advancedDev => t('Developer / Server Settings', 'डेवलपर / सर्वर सेटिंग्स');
  String get advancedDevHint => t(
        'Farmers never need to change this once the cloud server is live.',
        'क्लाउड सर्वर चालू होने पर किसानों को इसे बदलने की ज़रूरत नहीं होती।',
      );
  String get serverUrl => t('Backend Server URL', 'बैकएंड सर्वर URL');
  String get saveServer => t('Update Server URL', 'सर्वर URL सेव करें');
  String get signOut => t('Sign Out', 'लॉग आउट');
  String get deleteAccount => t('Delete Account & All Photos', 'खाता और सभी फ़ोटो हटाएं');
  String get deleteConfirm => t(
        'This permanently deletes your profile, field plots, advice history, and stored photos.',
        'यह आपकी प्रोफ़ाइल, खेत, सलाह इतिहास और सभी सेव फ़ोटो को स्थायी रूप से हटा देगा।',
      );
  String get cancel => t('Cancel', 'रद्द करें');
  String get confirmDelete => t('Delete Permanently', 'स्थायी रूप से हटाएं');
}
