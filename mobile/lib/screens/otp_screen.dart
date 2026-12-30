import 'package:flutter/material.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';

class OtpScreen extends StatefulWidget {
  final CropCastApiClient api;
  final String lang;
  final String email;
  final String otpDelivery;
  final String? devOtpPreview;
  final VoidCallback onToggleLang;
  final VoidCallback onVerified;

  const OtpScreen({
    super.key,
    required this.api,
    required this.lang,
    required this.email,
    required this.otpDelivery,
    this.devOtpPreview,
    required this.onToggleLang,
    required this.onVerified,
  });

  @override
  State<OtpScreen> createState() => _OtpScreenState();
}

class _OtpScreenState extends State<OtpScreen> {
  final _codeCtrl = TextEditingController();
  bool _busy = false;
  String? _error;
  String? _info;
  String? _preview;

  @override
  void initState() {
    super.initState();
    _preview = widget.devOtpPreview;
  }

  @override
  void dispose() {
    _codeCtrl.dispose();
    super.dispose();
  }

  Future<void> _verify() async {
    final code = _codeCtrl.text.trim();
    if (code.length != 6) {
      setState(() => _error = widget.lang == 'hi' ? 'कृपया 6-अंकों का कोड डालें।' : 'Please enter the 6-digit code.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
      _info = null;
    });
    try {
      await widget.api.verifyOtp(code);
      widget.onVerified();
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _resend() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final res = await widget.api.resendOtp();
      setState(() {
        _preview = res['dev_otp_preview'] as String?;
        _info = (widget.lang == 'hi' ? res['message_hi'] : res['message_en'])?.toString();
      });
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings(widget.lang);
    return Scaffold(
      appBar: AppBar(
        title: Text(s.otpTitle),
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
            padding: const EdgeInsets.all(22),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const CircleAvatar(
                  radius: 28,
                  backgroundColor: Color(0xFFEAF3EC),
                  child: Icon(Icons.mark_email_read_rounded, size: 30, color: Color(0xFF144B27)),
                ),
                const SizedBox(height: 14),
                Text(s.otpTitle, textAlign: TextAlign.center, style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                Text('${s.otpSubtitle}\n(${widget.email})', textAlign: TextAlign.center, style: TextStyle(color: Colors.grey.shade700)),
                if (_preview != null && _preview!.isNotEmpty) ...[
                  const SizedBox(height: 14),
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: const Color(0xFFFFF4DC),
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: const Color(0xFFD49B1A)),
                    ),
                    child: Text(
                      '${s.devOtpNote} $_preview',
                      textAlign: TextAlign.center,
                      style: const TextStyle(fontWeight: FontWeight.bold, color: Color(0xFF5A3B00)),
                    ),
                  ),
                ],
                const SizedBox(height: 18),
                TextField(
                  controller: _codeCtrl,
                  keyboardType: TextInputType.number,
                  maxLength: 6,
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 24, letterSpacing: 8, fontWeight: FontWeight.bold),
                  decoration: InputDecoration(labelText: s.otpCodeLabel, border: const OutlineInputBorder()),
                ),
                if (_info != null) ...[
                  const SizedBox(height: 8),
                  Text(_info!, style: const TextStyle(color: Color(0xFF144B27))),
                ],
                if (_error != null) ...[
                  const SizedBox(height: 8),
                  Text(_error!, style: const TextStyle(color: Colors.red)),
                ],
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: _busy ? null : _verify,
                  style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(vertical: 14)),
                  child: _busy
                      ? const SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : Text(s.verifyBtn),
                ),
                const SizedBox(height: 6),
                TextButton(onPressed: _busy ? null : _resend, child: Text(s.resendOtp)),
                if (widget.otpDelivery == 'dev_console' || widget.otpDelivery == 'failed')
                  TextButton(onPressed: _busy ? null : widget.onVerified, child: Text(s.skipOtpDev)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
