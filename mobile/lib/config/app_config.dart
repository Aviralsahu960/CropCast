/// Runtime configuration for CropCast mobile app.
///
/// Override at build time with:
///   flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000
/// Or change it directly inside the app's Settings screen during Wi-Fi testing.
class AppConfig {
  static const String defaultApiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000', // Android emulator loopback to laptop localhost
  );

  static const String apiPrefix = '/api/v1';

  // Client-side photo compression limits (proposal Section 10: poor connectivity safeguard)
  static const double maxImageWidth = 1280;
  static const double maxImageHeight = 1280;
  static const int jpegQuality = 80;
}
