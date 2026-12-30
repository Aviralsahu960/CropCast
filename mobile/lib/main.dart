import 'package:flutter/material.dart';

import 'screens/auth_screen.dart';
import 'screens/consent_screen.dart';
import 'screens/home_screen.dart';
import 'screens/otp_screen.dart';
import 'services/api_client.dart';
import 'services/local_cache.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const CropCastApp());
}

class CropCastApp extends StatefulWidget {
  const CropCastApp({super.key});

  @override
  State<CropCastApp> createState() => _CropCastAppState();
}

class _CropCastAppState extends State<CropCastApp> {
  final LocalCache _cache = LocalCache();
  late final CropCastApiClient _api = CropCastApiClient(_cache);

  String _lang = 'en';
  bool _loading = true;
  bool _signedIn = false;
  bool _needsOtp = false;
  bool _hasConsent = false;

  String _pendingEmail = '';
  String _pendingOtpDelivery = 'none';
  String? _pendingDevOtp;

  @override
  void initState() {
    super.initState();
    _bootstrap();
  }

  Future<void> _bootstrap() async {
    final lang = await _cache.getLanguage();
    final token = await _cache.getToken();
    bool hasConsent = false;
    if (token != null && token.isNotEmpty) {
      try {
        final consent = await _api.getLatestConsent();
        hasConsent = consent != null &&
            consent['location_consent'] == true &&
            consent['photo_storage_consent'] == true;
      } catch (_) {
        hasConsent = true;
      }
    }
    if (!mounted) return;
    setState(() {
      _lang = lang;
      _signedIn = token != null && token.isNotEmpty;
      _hasConsent = hasConsent;
      _loading = false;
    });
  }

  Future<void> _toggleLanguage() async {
    final next = _lang == 'en' ? 'hi' : 'en';
    await _cache.setLanguage(next);
    setState(() => _lang = next);
  }

  @override
  Widget build(BuildContext context) {
    const primaryGreen = Color(0xFF144B27);
    const goldAccent = Color(0xFFD49B1A);

    return MaterialApp(
      title: 'CropCast',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(
          seedColor: primaryGreen,
          primary: primaryGreen,
          secondary: goldAccent,
        ),
        scaffoldBackgroundColor: const Color(0xFFF5F8F5),
        appBarTheme: const AppBarTheme(
          backgroundColor: primaryGreen,
          foregroundColor: Colors.white,
          elevation: 0,
        ),
      ),
      home: _loading
          ? const Scaffold(body: Center(child: CircularProgressIndicator()))
          : !_signedIn
              ? AuthScreen(
                  api: _api,
                  cache: _cache,
                  lang: _lang,
                  onToggleLang: _toggleLanguage,
                  onAuthenticated: ({
                    required bool needsOtp,
                    required bool needsConsent,
                    String email = '',
                    String otpDelivery = 'none',
                    String? devOtpPreview,
                  }) {
                    setState(() {
                      _signedIn = true;
                      _needsOtp = needsOtp;
                      _hasConsent = !needsConsent;
                      _pendingEmail = email;
                      _pendingOtpDelivery = otpDelivery;
                      _pendingDevOtp = devOtpPreview;
                    });
                  },
                )
              : _needsOtp
                  ? OtpScreen(
                      api: _api,
                      lang: _lang,
                      email: _pendingEmail,
                      otpDelivery: _pendingOtpDelivery,
                      devOtpPreview: _pendingDevOtp,
                      onToggleLang: _toggleLanguage,
                      onVerified: () => setState(() => _needsOtp = false),
                    )
                  : !_hasConsent
                      ? ConsentScreen(
                          api: _api,
                          lang: _lang,
                          onToggleLang: _toggleLanguage,
                          onAccepted: () => setState(() => _hasConsent = true),
                        )
                      : HomeScreen(
                          api: _api,
                          cache: _cache,
                          lang: _lang,
                          onToggleLang: _toggleLanguage,
                          onSignedOut: () => setState(() {
                            _signedIn = false;
                            _needsOtp = false;
                            _hasConsent = false;
                          }),
                        ),
    );
  }
}
