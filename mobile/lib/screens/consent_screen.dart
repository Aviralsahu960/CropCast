import 'package:flutter/material.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';

class ConsentScreen extends StatefulWidget {
  final CropCastApiClient api;
  final String lang;
  final VoidCallback onToggleLang;
  final VoidCallback onAccepted;

  const ConsentScreen({
    super.key,
    required this.api,
    required this.lang,
    required this.onToggleLang,
    required this.onAccepted,
  });

  @override
  State<ConsentScreen> createState() => _ConsentScreenState();
}

class _ConsentScreenState extends State<ConsentScreen> {
  bool _location = true;
  bool _photos = true;
  bool _saving = false;
  String? _error;

  Future<void> _save() async {
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await widget.api.saveConsent(locationConsent: _location, photoStorageConsent: _photos);
      widget.onAccepted();
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings(widget.lang);
    return Scaffold(
      appBar: AppBar(
        title: Text(s.consentTitle),
        actions: [
          TextButton(
            onPressed: widget.onToggleLang,
            child: Text(s.toggleLangLabel, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(s.consentIntro, style: const TextStyle(fontSize: 16)),
                const SizedBox(height: 16),
                CheckboxListTile(
                  value: _location,
                  onChanged: (v) => setState(() => _location = v ?? false),
                  title: Text(s.consentLocation),
                  controlAffinity: ListTileControlAffinity.leading,
                ),
                CheckboxListTile(
                  value: _photos,
                  onChanged: (v) => setState(() => _photos = v ?? false),
                  title: Text(s.consentPhotos),
                  controlAffinity: ListTileControlAffinity.leading,
                ),
                const SizedBox(height: 8),
                Text(s.consentNote, style: TextStyle(color: Colors.grey.shade700, fontSize: 13)),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Text(_error!, style: const TextStyle(color: Colors.red)),
                ],
                const SizedBox(height: 20),
                FilledButton(
                  onPressed: (_saving || !_location || !_photos) ? null : _save,
                  child: _saving ? const CircularProgressIndicator(color: Colors.white) : Text(s.continueLabel),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
