import 'package:flutter/material.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../services/local_cache.dart';

class AuthScreen extends StatefulWidget {
  final CropCastApiClient api;
  final LocalCache cache;
  final String lang;
  final VoidCallback onToggleLang;
  final ValueChanged<bool> onAuthenticated;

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
        final rawId = _identifierCtrl.text.trim();
        final looksLikeEmail = rawId.contains('@');
        data = await widget.api.register(
          fullName: _nameCtrl.text.trim(),
          email: looksLikeEmail ? rawId : (_emailCtrl.text.trim().isEmpty ? null : _emailCtrl.text.trim()),
          phone: (looksLikeEmail || rawId.isEmpty) ? null : rawId,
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

      final consent = await widget.api.getLatestConsent();
      final needsConsent = consent == null ||
          consent['location_consent'] != true ||
          consent['photo_storage_consent'] != true;
      widget.onAuthenticated(needsConsent);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _openServerSettingsDialog() async {
    final s = AppStrings(widget.lang);
    final current = await widget.cache.getServerUrl();
    final ctrl = TextEditingController(text: current);
    if (!mounted) return;
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(s.serverUrl),
        content: TextField(
          controller: ctrl,
          keyboardType: TextInputType.url,
          decoration: const InputDecoration(
            hintText: 'http://192.168.1.10:8000',
            border: OutlineInputBorder(),
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text(s.cancel)),
          FilledButton(
            onPressed: () async {
              await widget.cache.setServerUrl(ctrl.text);
              if (ctx.mounted) Navigator.pop(ctx);
            },
            child: Text(s.save),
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
        title: Text(s.appName),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings_ethernet),
            tooltip: s.serverUrl,
            onPressed: _openServerSettingsDialog,
          ),
          TextButton(
            onPressed: widget.onToggleLang,
            child: Text(s.toggleLangLabel, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  _isRegister ? s.register : s.login,
                  style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 6),
                Text(s.subtitleAuth, style: TextStyle(color: Colors.grey.shade700)),
                const SizedBox(height: 20),
                if (_isRegister) ...[
                  TextField(controller: _nameCtrl, decoration: InputDecoration(labelText: s.fullName, border: const OutlineInputBorder())),
                  const SizedBox(height: 12),
                ],
                TextField(
                  controller: _identifierCtrl,
                  decoration: InputDecoration(
                    labelText: _isRegister ? s.phoneOptional : s.emailOrPhone,
                    border: const OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 12),
                if (_isRegister) ...[
                  TextField(controller: _emailCtrl, decoration: InputDecoration(labelText: s.emailOptional, border: const OutlineInputBorder())),
                  const SizedBox(height: 12),
                ],
                TextField(
                  controller: _passwordCtrl,
                  obscureText: true,
                  decoration: InputDecoration(labelText: s.password, border: const OutlineInputBorder()),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Text(_error!, style: const TextStyle(color: Colors.red)),
                ],
                const SizedBox(height: 20),
                FilledButton(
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
      ),
    );
  }
}
