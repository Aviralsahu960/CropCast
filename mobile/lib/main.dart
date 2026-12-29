import 'package:flutter/material.dart';

import 'screens/auth_screen.dart';
import 'screens/consent_screen.dart';
import 'screens/home_screen.dart';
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
  bool _hasConsent = false;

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
        // Offline or unreachable backend: let user open cached Home screen.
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
        scaffoldBackgroundColor: const Color(0xFFF6F9F6),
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
                  onAuthenticated: (needsConsent) {
                    setState(() {
                      _signedIn = true;
                      _hasConsent = !needsConsent;
                    });
                  },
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
                        _hasConsent = false;
                      }),
                    ),
    );
  }
}
