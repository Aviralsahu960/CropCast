import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../config/app_config.dart';

/// Offline-friendly local cache (proposal Section 10: save last advice for poor internet).
class LocalCache {
  static const _kToken = 'cc_jwt_token';
  static const _kLang = 'cc_language';
  static const _kServerUrl = 'cc_server_url';
  static const _kLastAdvicePrefix = 'cc_last_advice_';
  static const _kUserName = 'cc_user_name';

  Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_kToken);
  }

  Future<void> saveSession({required String token, required String fullName, required String lang}) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kToken, token);
    await prefs.setString(_kUserName, fullName);
    await prefs.setString(_kLang, lang);
  }

  Future<void> clearSession() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_kToken);
    await prefs.remove(_kUserName);
  }

  Future<String> getLanguage() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_kLang) ?? 'en';
  }

  Future<void> setLanguage(String lang) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kLang, lang);
  }

  Future<String> getServerUrl() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getString(_kServerUrl);
    if (saved == null || saved.trim().isEmpty) {
      return AppConfig.defaultApiBaseUrl;
    }
    return saved.trim().replaceAll(RegExp(r'/+$'), '');
  }

  Future<void> setServerUrl(String url) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kServerUrl, url.trim().replaceAll(RegExp(r'/+$'), ''));
  }

  Future<void> saveLastAdvice(String fieldId, Map<String, dynamic> advice) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('$_kLastAdvicePrefix$fieldId', jsonEncode(advice));
  }

  Future<Map<String, dynamic>?> getLastAdvice(String fieldId) async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString('$_kLastAdvicePrefix$fieldId');
    if (raw == null) return null;
    try {
      return jsonDecode(raw) as Map<String, dynamic>;
    } catch (_) {
      return null;
    }
  }
}
