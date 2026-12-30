import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../config/app_config.dart';
import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../services/local_cache.dart';

class FieldDetailScreen extends StatefulWidget {
  final Map<String, dynamic> field;
  final CropCastApiClient api;
  final LocalCache cache;
  final String lang;

  const FieldDetailScreen({
    super.key,
    required this.field,
    required this.api,
    required this.cache,
    required this.lang,
  });

  @override
  State<FieldDetailScreen> createState() => _FieldDetailScreenState();
}

class _FieldDetailScreenState extends State<FieldDetailScreen> {
  final ImagePicker _picker = ImagePicker();

  bool _busy = false;
  bool _fromCache = false;
  String? _error;

  Map<String, dynamic>? _latestAdvisory;
  List<String> _retakeGuidance = [];
  Map<String, dynamic>? _weather;
  List<Map<String, dynamic>> _diary = [];

  String get _fieldId => widget.field['id'] as String;

  @override
  void initState() {
    super.initState();
    _loadCachedAdvice();
    _loadWeather();
    _loadDiary();
  }

  Future<void> _loadCachedAdvice() async {
    final cached = await widget.cache.getLastAdvice(_fieldId);
    if (!mounted || cached == null) return;
    setState(() {
      _latestAdvisory = cached;
      _fromCache = true;
    });
  }

  Future<void> _loadWeather() async {
    try {
      final data = await widget.api.getFieldWeather(_fieldId);
      if (mounted) setState(() => _weather = data);
    } catch (_) {
      // Non-fatal offline fallback
    }
  }

  Future<void> _loadDiary() async {
    try {
      final entries = await widget.api.getDiary(_fieldId);
      if (mounted) setState(() => _diary = entries);
    } catch (_) {
      // Non-fatal offline fallback
    }
  }

  Future<void> _captureAndAnalyze(ImageSource source) async {
    final picked = await _picker.pickImage(
      source: source,
      maxWidth: AppConfig.maxImageWidth,
      maxHeight: AppConfig.maxImageHeight,
      imageQuality: AppConfig.jpegQuality,
    );
    if (picked == null) return;

    setState(() {
      _busy = true;
      _error = null;
      _retakeGuidance = [];
    });

    try {
      final res = await widget.api.uploadPhotoForAdvisory(_fieldId, File(picked.path));
      if (!mounted) return;
      if (res['status'] == 'retake_required') {
        final q = res['quality'] as Map<String, dynamic>;
        final key = widget.lang == 'hi' ? 'guidance_hi' : 'guidance_en';
        setState(() => _retakeGuidance = ((q[key] as List?) ?? []).cast<String>());
      } else {
        await widget.cache.saveLastAdvice(_fieldId, res);
        setState(() {
          _latestAdvisory = res;
          _fromCache = false;
        });
        await _loadDiary();
      }
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _answerMaturity(bool isMature) async {
    final advId = _latestAdvisory?['advisory_id'] as String?;
    if (advId == null) return;

    setState(() => _busy = true);
    try {
      final res = await widget.api.confirmMaturity(advId, isMature);
      final updated = Map<String, dynamic>.from(_latestAdvisory!);
      updated['action_card'] = res['action_card'];
      await widget.cache.saveLastAdvice(_fieldId, updated);
      if (mounted) {
        setState(() {
          _latestAdvisory = updated;
          _fromCache = false;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _deleteDiaryPhoto(String photoId) async {
    await widget.api.deletePhoto(photoId);
    await _loadDiary();
  }

  Widget _buildAdviseTab(AppStrings s) {
    final card = _latestAdvisory?['action_card'] as Map<String, dynamic>?;
    final isHi = widget.lang == 'hi';

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Row(
          children: [
            Expanded(
              child: FilledButton.icon(
                onPressed: _busy ? null : () => _captureAndAnalyze(ImageSource.camera),
                icon: const Icon(Icons.camera_alt),
                label: Text(s.takePhoto),
              ),
            ),
            const SizedBox(width: 8),
            IconButton.outlined(
              onPressed: _busy ? null : () => _captureAndAnalyze(ImageSource.gallery),
              icon: const Icon(Icons.photo_library),
              tooltip: s.pickGallery,
            ),
          ],
        ),
        const SizedBox(height: 12),
        if (_busy) const LinearProgressIndicator(),
        if (_error != null) ...[
          const SizedBox(height: 8),
          Text(_error!, style: const TextStyle(color: Colors.red)),
        ],
        if (_retakeGuidance.isNotEmpty) ...[
          const SizedBox(height: 12),
          Card(
            color: const Color(0xFFFFF4DC),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(s.retakeTitle, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                  const SizedBox(height: 6),
                  ..._retakeGuidance.map((line) => Padding(
                        padding: const EdgeInsets.only(bottom: 4),
                        child: Text('• $line'),
                      )),
                ],
              ),
            ),
          ),
        ],
        if (card != null) ...[
          const SizedBox(height: 14),
          if (_latestAdvisory?['disease_check'] is Map &&
              (_latestAdvisory!['disease_check'] as Map)['model_status'] == 'trained') ...[
            Builder(builder: (_) {
              final d = _latestAdvisory!['disease_check'] as Map<String, dynamic>;
              final isHealthy = d['healthy'] == true;
              return Card(
                color: isHealthy ? const Color(0xFFEAF3EC) : const Color(0xFFFFEBEE),
                margin: const EdgeInsets.only(bottom: 12),
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(
                            isHealthy ? Icons.check_circle : Icons.biotech_rounded,
                            color: isHealthy ? const Color(0xFF144B27) : Colors.red.shade700,
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              (isHi ? d['label_hi'] : d['label_en']).toString(),
                              style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
                            ),
                          ),
                          Text('${(((d['confidence'] as num?) ?? 0) * 100).round()}%'),
                        ],
                      ),
                      if ((isHi ? d['advice_hi'] : d['advice_en']) != null) ...[
                        const SizedBox(height: 6),
                        Text((isHi ? d['advice_hi'] : d['advice_en']).toString(), style: const TextStyle(fontSize: 13)),
                      ],
                    ],
                  ),
                ),
              );
            }),
          ],
          Card(
            elevation: 2,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (_fromCache)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Chip(label: Text(s.cachedAdvice, style: const TextStyle(fontSize: 12))),
                    ),
                  Text(
                    (isHi ? card['action_hi'] : card['action_en'])?.toString() ?? '',
                    style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Color(0xFF144B27)),
                  ),
                  const SizedBox(height: 8),
                  Text((isHi ? card['reason_hi'] : card['reason_en'])?.toString() ?? '', style: const TextStyle(fontSize: 15)),
                  if ((isHi ? card['follow_up_hi'] : card['follow_up_en']) != null) ...[
                    const SizedBox(height: 10),
                    Text(
                      (isHi ? card['follow_up_hi'] : card['follow_up_en']).toString(),
                      style: const TextStyle(fontWeight: FontWeight.w600),
                    ),
                  ],
                  const SizedBox(height: 12),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text('Confidence: ${card['confidence_level']}', style: const TextStyle(fontSize: 13)),
                      if (_latestAdvisory?['weather_updated_at'] != null)
                        Text(
                          _latestAdvisory!['weather_updated_at'].toString().substring(0, 16),
                          style: TextStyle(fontSize: 12, color: Colors.grey.shade700),
                        ),
                    ],
                  ),
                  if (card['action_code'] == 'confirm_maturity') ...[
                    const Divider(height: 24),
                    Text(s.matureQuestion, style: const TextStyle(fontWeight: FontWeight.bold)),
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        Expanded(
                          child: FilledButton(
                            onPressed: _busy ? null : () => _answerMaturity(true),
                            child: Text(s.yesMature),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: OutlinedButton(
                            onPressed: _busy ? null : () => _answerMaturity(false),
                            child: Text(s.notYetMature),
                          ),
                        ),
                      ],
                    ),
                  ],
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }

  Widget _buildWeatherTab(AppStrings s) {
    final alerts = ((_weather?['alerts'] as List?) ?? []).cast<Map<String, dynamic>>();
    final days = ((_weather?['daily'] as List?) ?? []).cast<Map<String, dynamic>>();
    final isHi = widget.lang == 'hi';

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        OutlinedButton.icon(
          onPressed: _loadWeather,
          icon: const Icon(Icons.refresh),
          label: Text(s.refreshWeather),
        ),
        const SizedBox(height: 12),
        if (alerts.isEmpty)
          Card(child: Padding(padding: const EdgeInsets.all(14), child: Text(s.noAlerts)))
        else
          ...alerts.map(
            (a) => Card(
              color: a['severity'] == 'critical' ? const Color(0xFFFFEBEE) : const Color(0xFFFFF8E1),
              child: ListTile(
                leading: const Icon(Icons.warning_amber_rounded),
                title: Text((isHi ? a['message_hi'] : a['message_en']).toString()),
                subtitle: Text('${a['target_date']} • ${a['severity']}'),
              ),
            ),
          ),
        const SizedBox(height: 12),
        ...days.map(
          (d) => Card(
            child: ListTile(
              title: Text(d['date'].toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text(
                'Rain: ${d['precipitation_mm']} mm • Wind: ${d['wind_speed_max_kmh']} km/h • Max: ${d['temp_max_c'] ?? '-'} °C',
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildDiaryTab(AppStrings s) {
    if (_diary.isEmpty) {
      return Center(child: Text(s.noDiary));
    }
    final isHi = widget.lang == 'hi';
    return ListView.builder(
      padding: const EdgeInsets.all(14),
      itemCount: _diary.length,
      itemBuilder: (ctx, idx) {
        final item = _diary[idx];
        return Card(
          margin: const EdgeInsets.only(bottom: 10),
          child: ListTile(
            title: Text(
              (isHi ? item['action_hi'] : item['action_en'])?.toString() ?? 'Photo Entry',
              style: const TextStyle(fontWeight: FontWeight.bold),
            ),
            subtitle: Text(
              '${item['captured_at'].toString().substring(0, 10)} • Stage: ${item['predicted_stage'] ?? 'pending'}',
            ),
            trailing: IconButton(
              icon: const Icon(Icons.delete_outline, color: Colors.red),
              tooltip: s.deletePhoto,
              onPressed: () => _deleteDiaryPhoto(item['photo_id'] as String),
            ),
          ),
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings(widget.lang);
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: Text(widget.field['plot_name'] as String),
          bottom: TabBar(
            labelColor: Colors.white,
            unselectedLabelColor: Colors.white70,
            indicatorColor: const Color(0xFFD49B1A),
            tabs: [
              Tab(text: s.tabAdvise),
              Tab(text: s.tabWeather),
              Tab(text: s.tabDiary),
            ],
          ),
        ),
        body: TabBarView(
          children: [
            _buildAdviseTab(s),
            _buildWeatherTab(s),
            _buildDiaryTab(s),
          ],
        ),
      ),
    );
  }
}
