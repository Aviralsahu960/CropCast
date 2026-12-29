/// Bilingual English / Hindi string table for CropCast v1 (Objective O4).
class AppStrings {
  final String lang; // "en" or "hi"

  const AppStrings(this.lang);

  bool get isHi => lang == 'hi';

  String t(String en, String hi) => isHi ? hi : en;

  String get appName => 'CropCast';
  String get toggleLangLabel => isHi ? 'English' : 'हिंदी';

  // Auth
  String get login => t('Sign In', 'लॉग इन करें');
  String get register => t('Create Account', 'नया खाता बनाएं');
  String get fullName => t('Full Name', 'पूरा नाम');
  String get emailOrPhone => t('Email or Phone Number', 'ईमेल या मोबाइल नंबर');
  String get phoneOptional => t('Phone Number', 'मोबाइल नंबर');
  String get emailOptional => t('Email (optional)', 'ईमेल (वैकल्पिक)');
  String get password => t('Password (min 6 chars)', 'पासवर्ड (कम से कम 6 अक्षर)');
  String get subtitleAuth => t(
        'Field photo + 5-day weather → one clear action',
        'खेत की फ़ोटो + 5-दिन का मौसम → एक साफ़ सलाह',
      );

  // Consent
  String get consentTitle => t('Privacy & Consent', 'गोपनीयता और सहमति');
  String get consentIntro => t(
        'Before using CropCast, please confirm how your field location and crop photos are used.',
        'CropCast उपयोग करने से पहले कृपया अपने खेत के स्थान और फसल की फ़ोटो के उपयोग की सहमति दें।',
      );
  String get consentLocation => t(
        'Allow using plot coordinates to fetch local 5-day Open-Meteo weather forecasts.',
        'स्थानीय 5-दिन का मौसम पूर्वानुमान लाने के लिए खेत के स्थान के उपयोग की अनुमति दें।',
      );
  String get consentPhotos => t(
        'Allow storing compressed crop photos privately for growth-stage advice and photo diary.',
        'सलाह और फ़ोटो डायरी के लिए संपीड़ित फसल फ़ोटो निजी रूप से सेव करने की अनुमति दें।',
      );
  String get consentNote => t(
        'You can delete individual photos or your entire account anytime in Settings.',
        'आप सेटिंग्स से कभी भी कोई फ़ोटो या पूरा खाता हटा सकते हैं।',
      );
  String get continueLabel => t('Save & Continue', 'सहमति दें और आगे बढ़ें');

  // Fields / Home
  String get myFields => t('My Field Plots', 'मेरे खेत');
  String get addField => t('Add Field', 'खेत जोड़ें');
  String get noFields => t(
        'No fields added yet. Tap "Add Field" to set up your crop profile.',
        'अभी कोई खेत नहीं जोड़ा गया है। शुरुआत करने के लिए "खेत जोड़ें" पर टैप करें।',
      );
  String get plotName => t('Plot Name (e.g., North Plot)', 'खेत का नाम (जैसे: उत्तरी खेत)');
  String get cropType => t('Crop', 'फसल');
  String get variety => t('Variety (optional)', 'किस्म (वैकल्पिक)');
  String get irrigation => t('Irrigation', 'सिंचाई');
  String get latitude => t('Latitude', 'अक्षांश (Latitude)');
  String get longitude => t('Longitude', 'देशांतर (Longitude)');
  String get locationLabel => t('Village / District', 'गांव / ज़िला');
  String get save => t('Save', 'सेव करें');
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

  // Settings
  String get settings => t('Settings', 'सेटिंग्स');
  String get language => t('Language / भाषा', 'भाषा / Language');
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
