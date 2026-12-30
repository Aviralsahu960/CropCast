import 'package:flutter/material.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../services/location_service.dart';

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
      // Prompt the real Android location permission dialog right away.
      if (_location) {
        await LocationService.getCurrentLocation(requestPermission: true);
      }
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
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Card(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Icon(Icons.verified_user_rounded, size: 46, color: Color(0xFF144B27)),
                const SizedBox(height: 10),
                Text(s.consentIntro, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w500)),
                const SizedBox(height: 16),
                CheckboxListTile(
                  value: _location,
                  onChanged: (v) => setState(() => _location = v ?? false),
                  secondary: const Icon(Icons.my_location_rounded, color: Color(0xFF144B27)),
                  title: Text(s.consentLocation),
                  controlAffinity: ListTileControlAffinity.trailing,
                ),
                const Divider(),
                CheckboxListTile(
                  value: _photos,
                  onChanged: (v) => setState(() => _photos = v ?? false),
                  secondary: const Icon(Icons.camera_alt_rounded, color: Color(0xFF144B27)),
                  title: Text(s.consentPhotos),
                  controlAffinity: ListTileControlAffinity.trailing,
                ),
                const SizedBox(height: 10),
                Text(s.consentNote, style: TextStyle(color: Colors.grey.shade700, fontSize: 13)),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Text(_error!, style: const TextStyle(color: Colors.red)),
                ],
                const SizedBox(height: 20),
                FilledButton(
                  style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(vertical: 14)),
                  onPressed: (_saving || !_location || !_photos) ? null : _save,
                  child: _saving
                      ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                      : Text(s.continueLabel),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
