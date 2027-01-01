import 'package:flutter/material.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../services/local_cache.dart';
import '../widgets/nature_background.dart';

class AuthScreen extends StatefulWidget {
  final CropCastApiClient api;
  final LocalCache cache;
  final String lang;
  final VoidCallback onToggleLang;
  final void Function({
    required bool needsOtp,
    required bool needsConsent,
    String email,
    String otpDelivery,
    String? devOtpPreview,
  }) onAuthenticated;

  const AuthScreen({
    super.key,
    required this.api,
    required this.cache,
    required this.lang,
    required this.onToggleLang,
    required this.onAuthenticated,
  });

  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> {
  bool _isRegister = false;
  bool _busy = false;
  String? _error;

  final _nameCtrl = TextEditingController();
  final _identifierCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _passwordCtrl = TextEditingController();

  @override
  void dispose() {
    _nameCtrl.dispose();
    _identifierCtrl.dispose();
    _emailCtrl.dispose();
    _passwordCtrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      Map<String, dynamic> data;
      if (_isRegister) {
        final rawPhone = _identifierCtrl.text.trim();
        final looksLikeEmail = rawPhone.contains('@');
        final emailVal = looksLikeEmail ? rawPhone : _emailCtrl.text.trim();
        data = await widget.api.register(
          fullName: _nameCtrl.text.trim(),
          email: emailVal.isEmpty ? null : emailVal,
          phone: (looksLikeEmail || rawPhone.isEmpty) ? null : rawPhone,
          password: _passwordCtrl.text,
          lang: widget.lang,
        );
      } else {
        data = await widget.api.login(
          identifier: _identifierCtrl.text.trim(),
          password: _passwordCtrl.text,
        );
      }

      final user = data['user'] as Map<String, dynamic>;
      await widget.cache.saveSession(
        token: data['access_token'] as String,
        fullName: user['full_name'] as String,
        lang: widget.lang,
      );

      final needsOtp = data['requires_verification'] == true;
      final consent = await widget.api.getLatestConsent();
      final needsConsent = consent == null ||
          consent['location_consent'] != true ||
          consent['photo_storage_consent'] != true;

      widget.onAuthenticated(
        needsOtp: needsOtp,
        needsConsent: needsConsent,
        email: (user['email'] ?? '').toString(),
        otpDelivery: (data['otp_delivery'] ?? 'none').toString(),
        devOtpPreview: data['dev_otp_preview'] as String?,
      );
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _openDevServerDialog() async {
    final s = AppStrings(widget.lang);
    final current = await widget.cache.getServerUrl();
    final ctrl = TextEditingController(text: current);
    if (!mounted) return;
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(s.advancedDev),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(s.advancedDevHint, style: TextStyle(fontSize: 12, color: Colors.grey.shade700)),
            const SizedBox(height: 12),
            TextField(
              controller: ctrl,
              keyboardType: TextInputType.url,
              decoration: InputDecoration(
                labelText: s.serverUrl,
                hintText: 'http://192.168.1.10:8000',
                border: const OutlineInputBorder(),
              ),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text(s.cancel)),
          FilledButton(
            onPressed: () async {
              await widget.cache.setServerUrl(ctrl.text);
              if (ctx.mounted) Navigator.pop(ctx);
            },
            child: Text(s.saveServer),
          ),
        ],
      ),
    );
    ctrl.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings(widget.lang);
    return Scaffold(
      appBar: AppBar(
        title: GestureDetector(
          onLongPress: _openDevServerDialog,
          child: Text(s.appName, style: const TextStyle(fontWeight: FontWeight.bold)),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings_ethernet, size: 20),
            tooltip: s.advancedDev,
            onPressed: _openDevServerDialog,
          ),
          TextButton(
            onPressed: widget.onToggleLang,
            child: Text(s.toggleLangLabel, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
      body: NatureBackground(
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              children: [
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(20),
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                      colors: [Color(0xFF0F3B1E), Color(0xFF1F6E3A)],
                    ),
                    borderRadius: BorderRadius.circular(20),
                    boxShadow: [
                      BoxShadow(
                        color: const Color(0xFF0F3B1E).withValues(alpha: 0.22),
                        blurRadius: 18,
                        offset: const Offset(0, 8),
                      ),
                    ],
                  ),
                  child: Row(
                    children: [
                      const CropCastLogoMark(size: 52, showShadow: false),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              s.welcomeFarmer,
                              style: const TextStyle(
                                color: Color(0xFFF6D379),
                                fontWeight: FontWeight.bold,
                                fontSize: 13.5,
                              ),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              s.subtitleAuth,
                              style: const TextStyle(
                                color: Colors.white,
                                fontSize: 16.5,
                                fontWeight: FontWeight.bold,
                                height: 1.25,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                Card(
                  color: Colors.white.withValues(alpha: 0.92),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
                  child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      _isRegister ? s.register : s.login,
                      style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 16),
                    if (_isRegister) ...[
                      TextField(controller: _nameCtrl, decoration: InputDecoration(labelText: s.fullName, prefixIcon: const Icon(Icons.person_outline), border: const OutlineInputBorder())),
                      const SizedBox(height: 12),
                    ],
                    TextField(
                      controller: _identifierCtrl,
                      decoration: InputDecoration(
                        labelText: _isRegister ? s.phoneOptional : s.emailOrPhone,
                        prefixIcon: const Icon(Icons.phone_android_outlined),
                        border: const OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 12),
                    if (_isRegister) ...[
                      TextField(
                        controller: _emailCtrl,
                        keyboardType: TextInputType.emailAddress,
                        decoration: InputDecoration(
                          labelText: s.emailLabel,
                          prefixIcon: const Icon(Icons.email_outlined),
                          border: const OutlineInputBorder(),
                        ),
                      ),
                      const SizedBox(height: 12),
                    ],
                    TextField(
                      controller: _passwordCtrl,
                      obscureText: true,
                      decoration: InputDecoration(
                        labelText: s.password,
                        prefixIcon: const Icon(Icons.lock_outline),
                        border: const OutlineInputBorder(),
                      ),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 12),
                      Text(_error!, style: const TextStyle(color: Colors.red)),
                    ],
                    const SizedBox(height: 20),
                    FilledButton(
                      style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(vertical: 14)),
                      onPressed: _busy ? null : _submit,
                      child: _busy
                          ? const SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                          : Text(_isRegister ? s.register : s.login),
                    ),
                    TextButton(
                      onPressed: _busy ? null : () => setState(() => _isRegister = !_isRegister),
                      child: Text(_isRegister ? s.login : s.register),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
      ),
      ),
    );
  }
}
