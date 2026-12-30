import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../config/app_config.dart';
import 'local_cache.dart';

class ApiException implements Exception {
  final int statusCode;
  final String message;

  const ApiException(this.statusCode, this.message);

  @override
  String toString() => message;
}

/// REST client communicating with CropCast FastAPI backend.
class CropCastApiClient {
  final LocalCache cache;

  CropCastApiClient(this.cache);

  Future<Uri> _uri(String path, [Map<String, String>? query]) async {
    final base = await cache.getServerUrl();
    final parsed = Uri.parse('$base${AppConfig.apiPrefix}$path');
    return query == null ? parsed : parsed.replace(queryParameters: query);
  }

  Future<Map<String, String>> _headers({bool json = true}) async {
    final token = await cache.getToken();
    return {
      if (json) 'Content-Type': 'application/json',
      if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
    };
  }

  dynamic _decode(http.Response res) {
    final text = utf8.decode(res.bodyBytes);
    final body = text.isNotEmpty ? jsonDecode(text) : null;
    if (res.statusCode >= 400) {
      final detail = body is Map ? (body['detail'] ?? body['message_en'] ?? 'Request failed') : 'Request failed';
      throw ApiException(res.statusCode, detail.toString());
    }
    return body;
  }

  Future<Map<String, dynamic>> register({
    required String fullName,
    String? email,
    String? phone,
    required String password,
    required String lang,
  }) async {
    final res = await http.post(
      await _uri('/auth/register'),
      headers: await _headers(),
      body: jsonEncode({
        'full_name': fullName,
        if (email != null && email.isNotEmpty) 'email': email,
        if (phone != null && phone.isNotEmpty) 'phone': phone,
        'password': password,
        'preferred_language': lang,
      }),
    );
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> verifyOtp(String code) async {
    final res = await http.post(
      await _uri('/auth/verify-otp'),
      headers: await _headers(),
      body: jsonEncode({'code': code}),
    );
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> resendOtp() async {
    final res = await http.post(await _uri('/auth/resend-otp'), headers: await _headers());
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> login({required String identifier, required String password}) async {
    final res = await http.post(
      await _uri('/auth/login'),
      headers: await _headers(),
      body: jsonEncode({'identifier': identifier, 'password': password}),
    );
    return _decode(res) as Map<String, dynamic>;
  }

  Future<void> deleteAccount() async {
    final res = await http.delete(await _uri('/auth/me'), headers: await _headers());
    _decode(res);
  }

  Future<Map<String, dynamic>?> getLatestConsent() async {
    final res = await http.get(await _uri('/consent'), headers: await _headers());
    final body = _decode(res);
    return body is Map<String, dynamic> ? body : null;
  }

  Future<Map<String, dynamic>> saveConsent({
    required bool locationConsent,
    required bool photoStorageConsent,
  }) async {
    final res = await http.post(
      await _uri('/consent'),
      headers: await _headers(),
      body: jsonEncode({
        'location_consent': locationConsent,
        'photo_storage_consent': photoStorageConsent,
      }),
    );
    return _decode(res) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> listFields() async {
    final res = await http.get(await _uri('/fields'), headers: await _headers());
    final list = _decode(res) as List<dynamic>;
    return list.cast<Map<String, dynamic>>();
  }

  Future<Map<String, dynamic>> createField(Map<String, dynamic> payload) async {
    final res = await http.post(
      await _uri('/fields'),
      headers: await _headers(),
      body: jsonEncode(payload),
    );
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getLocalWeather({
    required double lat,
    required double lon,
    String crop = 'wheat',
  }) async {
    final res = await http.get(
      await _uri('/weather/local', {
        'lat': lat.toStringAsFixed(5),
        'lon': lon.toStringAsFixed(5),
        'crop': crop,
      }),
      headers: await _headers(json: false),
    );
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> reverseGeocode({required double lat, required double lon}) async {
    final res = await http.get(
      await _uri('/geocode/reverse', {
        'lat': lat.toStringAsFixed(5),
        'lon': lon.toStringAsFixed(5),
      }),
      headers: await _headers(json: false),
    );
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getCropGuide() async {
    final res = await http.get(await _uri('/rules/crop-guide'), headers: await _headers(json: false));
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> getFieldWeather(String fieldId) async {
    final res = await http.get(await _uri('/fields/$fieldId/weather'), headers: await _headers());
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> quickScanCrop({
    required File imageFile,
    required double latitude,
    required double longitude,
    String? cropType,
  }) async {
    final req = http.MultipartRequest('POST', await _uri('/advisory/quick-scan'));
    req.headers.addAll(await _headers(json: false));
    req.fields['latitude'] = latitude.toStringAsFixed(5);
    req.fields['longitude'] = longitude.toStringAsFixed(5);
    if (cropType != null && cropType.isNotEmpty) {
      req.fields['crop_type'] = cropType;
    }
    req.files.add(await http.MultipartFile.fromPath('file', imageFile.path));
    final streamed = await req.send();
    final res = await http.Response.fromStream(streamed);
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> uploadPhotoForAdvisory(String fieldId, File imageFile) async {
    final req = http.MultipartRequest('POST', await _uri('/fields/$fieldId/advisory'));
    final headers = await _headers(json: false);
    req.headers.addAll(headers);
    req.files.add(await http.MultipartFile.fromPath('file', imageFile.path));
    final streamed = await req.send();
    final res = await http.Response.fromStream(streamed);
    return _decode(res) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> confirmMaturity(String advisoryId, bool isMature) async {
    final res = await http.post(
      await _uri('/advisories/$advisoryId/confirm-maturity'),
      headers: await _headers(),
      body: jsonEncode({'farmer_confirmed_mature': isMature}),
    );
    return _decode(res) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> getDiary(String fieldId) async {
    final res = await http.get(await _uri('/fields/$fieldId/diary'), headers: await _headers());
    final list = _decode(res) as List<dynamic>;
    return list.cast<Map<String, dynamic>>();
  }

  Future<void> deletePhoto(String photoId) async {
    final res = await http.delete(await _uri('/photos/$photoId'), headers: await _headers());
    _decode(res);
  }
}
