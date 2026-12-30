import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../config/app_config.dart';
import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../services/local_cache.dart';
import '../services/location_service.dart';
import 'crop_guide_screen.dart';
import 'field_detail_screen.dart';
import 'settings_screen.dart';

class HomeScreen extends StatefulWidget {
  final CropCastApiClient api;
  final LocalCache cache;
  final String lang;
  final VoidCallback onToggleLang;
  final VoidCallback onSignedOut;

  const HomeScreen({
    super.key,
    required this.api,
    required this.cache,
    required this.lang,
    required this.onToggleLang,
    required this.onSignedOut,
  });

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final ImagePicker _picker = ImagePicker();

  int _tabIndex = 0;
  bool _loadingFields = true;
  bool _loadingWeather = true;
  bool _scanning = false;
  String? _error;

  double? _lat;
  double? _lon;
  String? _locationLabel;
  bool _locationDenied = false;

  Map<String, dynamic>? _homeWeather;
  List<Map<String, dynamic>> _fields = [];

  @override
  void initState() {
    super.initState();
    _initDashboard();
  }

  Future<void> _initDashboard() async {
    await Future.wait([_loadFields(), _detectLocationAndWeather()]);
  }

  Future<void> _loadFields() async {
    setState(() => _loadingFields = true);
    try {
      final list = await widget.api.listFields();
      if (!mounted) return;
      setState(() {
        _fields = list;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loadingFields = false);
    }
  }

  Future<void> _detectLocationAndWeather({bool requestPermission = true}) async {
    setState(() {
      _loadingWeather = true;
      _locationDenied = false;
    });
    final loc = await LocationService.getCurrentLocation(requestPermission: requestPermission);
    if (!loc.ok) {
      // Fallback to first saved field coordinates if available.
      if (_fields.isNotEmpty) {
        final f = _fields.first;
        _lat = (f['latitude'] as num).toDouble();
        _lon = (f['longitude'] as num).toDouble();
        _locationLabel = f['location_label']?.toString();
      } else {
        if (mounted) {
          setState(() {
            _locationDenied = true;
            _loadingWeather = false;
          });
        }
        return;
      }
    } else {
      _lat = loc.latitude;
      _lon = loc.longitude;
    }

    try {
      final weather = await widget.api.getLocalWeather(
        lat: _lat!,
        lon: _lon!,
        crop: _fields.isNotEmpty ? _fields.first['crop_type'].toString() : 'wheat',
      );
      if (!mounted) return;
      setState(() {
        _homeWeather = weather;
        _locationLabel = weather['location_label']?.toString();
      });
    } catch (_) {
      // Non-fatal offline state.
    } finally {
      if (mounted) setState(() => _loadingWeather = false);
    }
  }

  Future<void> _quickScanCrop() async {
    final s = AppStrings(widget.lang);
    final picked = await _picker.pickImage(
      source: ImageSource.camera,
      maxWidth: AppConfig.maxImageWidth,
      maxHeight: AppConfig.maxImageHeight,
      imageQuality: AppConfig.jpegQuality,
    );
    if (picked == null) return;

    setState(() => _scanning = true);
    try {
      final loc = await LocationService.getCurrentLocation(requestPermission: true);
      final lat = loc.latitude ?? _lat ?? 23.2599;
      final lon = loc.longitude ?? _lon ?? 77.4126;

      // Let backend auto-detect both crop species and disease using EfficientNet!
      final res = await widget.api.quickScanCrop(
        imageFile: File(picked.path),
        latitude: lat,
        longitude: lon,
      );
      if (!mounted) return;

      if (res['status'] == 'retake_required') {
        final q = res['quality'] as Map<String, dynamic>;
        final key = widget.lang == 'hi' ? 'guidance_hi' : 'guidance_en';
        final tips = ((q[key] as List?) ?? []).cast<String>();
        await showDialog<void>(
          context: context,
          builder: (ctx) => AlertDialog(
            title: Text(s.retakeTitle),
            content: Text(tips.map((t) => '• $t').join('\n')),
            actions: [FilledButton(onPressed: () => Navigator.pop(ctx), child: const Text('OK'))],
          ),
        );
      } else {
        final card = res['action_card'] as Map<String, dynamic>;
        final disease = res['disease_check'] as Map<String, dynamic>?;
        final isHi = widget.lang == 'hi';
        await widget.cache.saveLastAdvice(res['field_id'].toString(), res);
        await _loadFields();
        if (!mounted) return;
        await showModalBottomSheet<void>(
          context: context,
          isScrollControlled: true,
          builder: (ctx) => Padding(
            padding: const EdgeInsets.all(22),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.location_on, color: Color(0xFF144B27), size: 18),
                    const SizedBox(width: 4),
                    Expanded(
                      child: Text(
                        '${s.cropSavedTo} ${res['location_label']} (${s.cropLabel(res['crop_type'].toString())})',
                        style: TextStyle(color: Colors.grey.shade700, fontWeight: FontWeight.w600),
                      ),
                    ),
                  ],
                ),
                if (disease != null && disease['model_status'] == 'trained') ...[
                  const SizedBox(height: 12),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: disease['healthy'] == true ? const Color(0xFFEAF3EC) : const Color(0xFFFFEBEE),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: disease['healthy'] == true ? const Color(0xFF1E6B38) : Colors.red.shade400,
                      ),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(
                              disease['healthy'] == true ? Icons.check_circle : Icons.biotech_rounded,
                              color: disease['healthy'] == true ? const Color(0xFF144B27) : Colors.red.shade700,
                              size: 20,
                            ),
                            const SizedBox(width: 6),
                            Expanded(
                              child: Text(
                                (isHi ? disease['label_hi'] : disease['label_en']).toString(),
                                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
                              ),
                            ),
                            Text(
                              '${(((disease['confidence'] as num?) ?? 0) * 100).round()}%',
                              style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
                            ),
                          ],
                        ),
                        if ((isHi ? disease['advice_hi'] : disease['advice_en']) != null) ...[
                          const SizedBox(height: 6),
                          Text(
                            (isHi ? disease['advice_hi'] : disease['advice_en']).toString(),
                            style: const TextStyle(fontSize: 13),
                          ),
                        ],
                      ],
                    ),
                  ),
                ],
                const SizedBox(height: 12),
                Text(
                  (isHi ? card['action_hi'] : card['action_en']).toString(),
                  style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: Color(0xFF144B27)),
                ),
                const SizedBox(height: 6),
                Text((isHi ? card['reason_hi'] : card['reason_en']).toString(), style: const TextStyle(fontSize: 14)),
                const SizedBox(height: 16),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(onPressed: () => Navigator.pop(ctx), child: const Text('OK')),
                ),
              ],
            ),
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
    } finally {
      if (mounted) setState(() => _scanning = false);
    }
  }

  Future<void> _openAddFieldDialog() async {
    final s = AppStrings(widget.lang);
    final nameCtrl = TextEditingController();
    final varietyCtrl = TextEditingController();
    final locLabelCtrl = TextEditingController(text: _locationLabel ?? '');
    String crop = 'wheat';
    String irrigation = 'canal';
    double? capturedLat = _lat;
    double? capturedLon = _lon;
    bool detecting = false;

    final created = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) {
          Future<void> captureGps() async {
            setSheetState(() => detecting = true);
            final loc = await LocationService.getCurrentLocation(requestPermission: true);
            if (loc.ok) {
              capturedLat = loc.latitude;
              capturedLon = loc.longitude;
              try {
                final geo = await widget.api.reverseGeocode(lat: loc.latitude!, lon: loc.longitude!);
                locLabelCtrl.text = geo['location_label'].toString();
              } catch (_) {
                locLabelCtrl.text = '${loc.latitude!.toStringAsFixed(4)}, ${loc.longitude!.toStringAsFixed(4)}';
              }
            }
            if (ctx.mounted) setSheetState(() => detecting = false);
          }

          return Padding(
            padding: EdgeInsets.only(
              left: 20,
              right: 20,
              top: 20,
              bottom: MediaQuery.of(ctx).viewInsets.bottom + 20,
            ),
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(s.addField, style: Theme.of(ctx).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 12),
                  TextField(controller: nameCtrl, decoration: InputDecoration(labelText: s.plotName, border: const OutlineInputBorder())),
                  const SizedBox(height: 10),
                  DropdownButtonFormField<String>(
                    value: crop,
                    decoration: InputDecoration(labelText: s.cropType, border: const OutlineInputBorder()),
                    items: ['wheat', 'corn', 'pulses']
                        .map((code) => DropdownMenuItem(value: code, child: Text(s.cropLabel(code))))
                        .toList(),
                    onChanged: (v) => setSheetState(() => crop = v ?? 'wheat'),
                  ),
                  const SizedBox(height: 10),
                  TextField(controller: varietyCtrl, decoration: InputDecoration(labelText: s.variety, border: const OutlineInputBorder())),
                  const SizedBox(height: 10),
                  DropdownButtonFormField<String>(
                    value: irrigation,
                    decoration: InputDecoration(labelText: s.irrigation, border: const OutlineInputBorder()),
                    items: ['rainfed', 'canal', 'borewell', 'drip', 'sprinkler', 'other']
                        .map((code) => DropdownMenuItem(value: code, child: Text(s.irrigationLabel(code))))
                        .toList(),
                    onChanged: (v) => setSheetState(() => irrigation = v ?? 'rainfed'),
                  ),
                  const SizedBox(height: 10),
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: const Color(0xFFEAF3EC),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: const Color(0xFFB7D2BF)),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            const Icon(Icons.my_location_rounded, color: Color(0xFF144B27), size: 18),
                            const SizedBox(width: 6),
                            Expanded(
                              child: Text(
                                capturedLat != null
                                    ? '${s.locationDetected}: ${locLabelCtrl.text.isNotEmpty ? locLabelCtrl.text : '${capturedLat!.toStringAsFixed(3)}, ${capturedLon!.toStringAsFixed(3)}'}'
                                    : s.gpsAutoHelper,
                                style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        SizedBox(
                          width: double.infinity,
                          child: OutlinedButton.icon(
                            onPressed: detecting ? null : captureGps,
                            icon: detecting
                                ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                                : const Icon(Icons.gps_fixed_rounded),
                            label: Text(detecting ? s.detectingLocation : s.useCurrentLocation),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),
                  FilledButton(
                    style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(vertical: 14)),
                    onPressed: () async {
                      if (nameCtrl.text.trim().isEmpty) return;
                      await widget.api.createField({
                        'plot_name': nameCtrl.text.trim(),
                        'crop_type': crop,
                        if (varietyCtrl.text.trim().isNotEmpty) 'variety': varietyCtrl.text.trim(),
                        'location_label': locLabelCtrl.text.trim().isEmpty ? null : locLabelCtrl.text.trim(),
                        'latitude': capturedLat ?? 23.2599,
                        'longitude': capturedLon ?? 77.4126,
                        'irrigation_type': irrigation,
                      });
                      if (ctx.mounted) Navigator.pop(ctx, true);
                    },
                    child: Text(s.save),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );

    if (created == true) {
      await _loadFields();
      await _detectLocationAndWeather(requestPermission: false);
    }
  }

  Widget _buildWeatherBanner(AppStrings s) {
    final isHi = widget.lang == 'hi';
    final daily = ((_homeWeather?['daily'] as List?) ?? []).cast<Map<String, dynamic>>();
    final alerts = ((_homeWeather?['alerts'] as List?) ?? []).cast<Map<String, dynamic>>();

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: const LinearGradient(colors: [Color(0xFF144B27), Color(0xFF1E6B38)]),
        borderRadius: BorderRadius.circular(18),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.cloud_outlined, color: Color(0xFFF6D379)),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  _locationLabel != null ? '${s.localWeatherTitle} • $_locationLabel' : s.localWeatherTitle,
                  style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 15),
                ),
              ),
              IconButton(
                icon: const Icon(Icons.refresh, color: Colors.white, size: 20),
                onPressed: _detectLocationAndWeather,
              ),
            ],
          ),
          if (_loadingWeather)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 12),
              child: Text(s.detectingLocation, style: const TextStyle(color: Colors.white70)),
            )
          else if (_locationDenied && daily.isEmpty)
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(s.locationDenied, style: const TextStyle(color: Colors.white70, fontSize: 13)),
                const SizedBox(height: 8),
                FilledButton.tonal(
                  onPressed: () => _detectLocationAndWeather(requestPermission: true),
                  child: Text(s.useCurrentLocation),
                ),
              ],
            )
          else if (daily.isNotEmpty) ...[
            if (alerts.isNotEmpty)
              Container(
                margin: const EdgeInsets.only(bottom: 10),
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                decoration: BoxDecoration(color: const Color(0xFFD49B1A), borderRadius: BorderRadius.circular(8)),
                child: Text(
                  (isHi ? alerts.first['message_hi'] : alerts.first['message_en']).toString(),
                  style: const TextStyle(color: Color(0xFF142218), fontWeight: FontWeight.bold, fontSize: 12),
                ),
              ),
            SizedBox(
              height: 84,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: daily.length,
                separatorBuilder: (_, __) => const SizedBox(width: 8),
                itemBuilder: (_, idx) {
                  final d = daily[idx];
                  final dayStr = d['date'].toString().substring(5); // MM-DD
                  final rain = d['precipitation_mm'];
                  return Container(
                    width: 86,
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.14),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text(dayStr, style: const TextStyle(color: Colors.white70, fontSize: 11)),
                        const SizedBox(height: 4),
                        Text(
                          '${d['temp_max_c']?.round() ?? '-'}°C',
                          style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16),
                        ),
                        const SizedBox(height: 2),
                        Text('💧 $rain mm', style: const TextStyle(color: Color(0xFFF6D379), fontSize: 11)),
                      ],
                    ),
                  );
                },
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildQuickScanCard(AppStrings s) {
    return Card(
      color: const Color(0xFFFFF8E6),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: Color(0xFFD49B1A)),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            const CircleAvatar(
              radius: 26,
              backgroundColor: Color(0xFFD49B1A),
              child: Icon(Icons.camera_alt_rounded, color: Colors.white, size: 28),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(s.quickScanTitle, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16, color: Color(0xFF144B27))),
                  const SizedBox(height: 3),
                  Text(s.quickScanSubtitle, style: const TextStyle(fontSize: 12.5, color: Colors.black87)),
                  const SizedBox(height: 10),
                  FilledButton.icon(
                    onPressed: _scanning ? null : _quickScanCrop,
                    icon: _scanning
                        ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Icon(Icons.document_scanner_outlined, size: 18),
                    label: Text(s.scanNow),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildHomeBody(AppStrings s) {
    return RefreshIndicator(
      onRefresh: _initDashboard,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _buildWeatherBanner(s),
          const SizedBox(height: 14),
          _buildQuickScanCard(s),
          const SizedBox(height: 18),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(s.myFields, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Color(0xFF144B27))),
              TextButton.icon(
                onPressed: _openAddFieldDialog,
                icon: const Icon(Icons.add_circle_outline, size: 18),
                label: Text(s.addField),
              ),
            ],
          ),
          if (_loadingFields)
            const Padding(padding: EdgeInsets.all(24), child: Center(child: CircularProgressIndicator()))
          else if (_error != null)
            Text(_error!, style: const TextStyle(color: Colors.red))
          else if (_fields.isEmpty)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Text(s.noFields, style: TextStyle(color: Colors.grey.shade700)),
              ),
            )
          else
            ..._fields.map((f) {
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: const Color(0xFF144B27),
                    child: Text(
                      s.cropLabel(f['crop_type'].toString()).substring(0, 1),
                      style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
                    ),
                  ),
                  title: Text(f['plot_name'].toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text(
                    '${s.cropLabel(f['crop_type'].toString())} • ${s.irrigationLabel(f['irrigation_type'].toString())}\n${f['location_label'] ?? ''}',
                  ),
                  isThreeLine: true,
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => FieldDetailScreen(
                        field: f,
                        api: widget.api,
                        cache: widget.cache,
                        lang: widget.lang,
                      ),
                    ),
                  ),
                ),
              );
            }),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings(widget.lang);
    final titles = [s.appName, s.navGuide, s.navSettings];

    return Scaffold(
      appBar: AppBar(
        title: Text(titles[_tabIndex], style: const TextStyle(fontWeight: FontWeight.bold)),
        actions: [
          TextButton(
            onPressed: widget.onToggleLang,
            child: Text(s.toggleLangLabel, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
      body: IndexedStack(
        index: _tabIndex,
        children: [
          _buildHomeBody(s),
          CropGuideScreen(api: widget.api, lang: widget.lang),
          SettingsScreen(
            api: widget.api,
            cache: widget.cache,
            lang: widget.lang,
            onToggleLang: widget.onToggleLang,
            onSignedOut: widget.onSignedOut,
          ),
        ],
      ),
      floatingActionButton: _tabIndex == 0
          ? FloatingActionButton.extended(
              onPressed: _openAddFieldDialog,
              icon: const Icon(Icons.add),
              label: Text(s.addField),
            )
          : null,
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
        destinations: [
          NavigationDestination(icon: const Icon(Icons.home_outlined), selectedIcon: const Icon(Icons.home), label: s.navHome),
          NavigationDestination(icon: const Icon(Icons.menu_book_outlined), selectedIcon: const Icon(Icons.menu_book), label: s.navGuide),
          NavigationDestination(icon: const Icon(Icons.settings_outlined), selectedIcon: const Icon(Icons.settings), label: s.navSettings),
        ],
      ),
    );
  }
}
