import 'package:flutter/material.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../services/local_cache.dart';

class SettingsScreen extends StatefulWidget {
  final CropCastApiClient api;
  final LocalCache cache;
  final String lang;
  final VoidCallback onToggleLang;
  final VoidCallback onSignedOut;

  const SettingsScreen({
    super.key,
    required this.api,
    required this.cache,
    required this.lang,
    required this.onToggleLang,
    required this.onSignedOut,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  final _serverCtrl = TextEditingController();
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    widget.cache.getServerUrl().then((url) {
      if (mounted) _serverCtrl.text = url;
    });
  }

  @override
  void dispose() {
    _serverCtrl.dispose();
    super.dispose();
  }

  Future<void> _saveServer() async {
    await widget.cache.setServerUrl(_serverCtrl.text);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Server URL updated')));
  }

  Future<void> _signOut() async {
    await widget.cache.clearSession();
    widget.onSignedOut();
  }

  Future<void> _deleteAccount() async {
    final s = AppStrings(widget.lang);
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(s.deleteAccount),
        content: Text(s.deleteConfirm),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(s.cancel)),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.red),
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(s.confirmDelete),
          ),
        ],
      ),
    );
    if (ok != true) return;

    setState(() => _busy = true);
    try {
      await widget.api.deleteAccount();
      await widget.cache.clearSession();
      widget.onSignedOut();
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings(widget.lang);
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          child: ListTile(
            leading: const Icon(Icons.language, color: Color(0xFF144B27)),
            title: Text(s.language, style: const TextStyle(fontWeight: FontWeight.bold)),
            trailing: FilledButton.tonal(
              onPressed: widget.onToggleLang,
              child: Text(s.toggleLangLabel),
            ),
          ),
        ),
        const SizedBox(height: 12),
        Card(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          child: ExpansionTile(
            leading: const Icon(Icons.developer_mode_rounded, color: Colors.grey),
            title: Text(s.advancedDev),
            subtitle: Text(s.advancedDevHint, style: const TextStyle(fontSize: 12)),
            childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
            children: [
              TextField(
                controller: _serverCtrl,
                decoration: InputDecoration(
                  labelText: s.serverUrl,
                  hintText: 'https://your-backend-url',
                  border: const OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 10),
              SizedBox(
                width: double.infinity,
                child: OutlinedButton(onPressed: _saveServer, child: Text(s.saveServer)),
              ),
            ],
          ),
        ),
        const SizedBox(height: 20),
        OutlinedButton.icon(
          style: OutlinedButton.styleFrom(padding: const EdgeInsets.symmetric(vertical: 14)),
          onPressed: _busy ? null : _signOut,
          icon: const Icon(Icons.logout),
          label: Text(s.signOut),
        ),
        const SizedBox(height: 12),
        FilledButton.icon(
          style: FilledButton.styleFrom(backgroundColor: Colors.red, padding: const EdgeInsets.symmetric(vertical: 14)),
          onPressed: _busy ? null : _deleteAccount,
          icon: const Icon(Icons.delete_forever),
          label: Text(s.deleteAccount),
        ),
      ],
    );
  }
}
