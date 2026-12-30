import 'package:geolocator/geolocator.dart';

class DeviceLocationResult {
  final double? latitude;
  final double? longitude;
  final String? errorCode; // "service_disabled", "denied", "denied_forever", "error"

  const DeviceLocationResult({this.latitude, this.longitude, this.errorCode});

  bool get ok => latitude != null && longitude != null;
}

/// Requests runtime location permission and captures GPS coordinates automatically.
class LocationService {
  static Future<DeviceLocationResult> getCurrentLocation({bool requestPermission = true}) async {
    try {
      final serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        return const DeviceLocationResult(errorCode: 'service_disabled');
      }

      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied && requestPermission) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied) {
        return const DeviceLocationResult(errorCode: 'denied');
      }
      if (permission == LocationPermission.deniedForever) {
        return const DeviceLocationResult(errorCode: 'denied_forever');
      }

      final pos = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.medium,
          timeLimit: Duration(seconds: 15),
        ),
      );
      return DeviceLocationResult(latitude: pos.latitude, longitude: pos.longitude);
    } catch (_) {
      try {
        final last = await Geolocator.getLastKnownPosition();
        if (last != null) {
          return DeviceLocationResult(latitude: last.latitude, longitude: last.longitude);
        }
      } catch (_) {}
      return const DeviceLocationResult(errorCode: 'error');
    }
  }
}
