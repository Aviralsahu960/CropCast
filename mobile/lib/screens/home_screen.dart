import 'package:flutter/material.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';
import '../services/local_cache.dart';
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
  List<Map<String, dynamic>> _fields = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadFields();
  }

  Future<void> _loadFields() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final list = await widget.api.listFields();
      if (!mounted) return;
      setState(() => _fields = list);
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _openAddFieldDialog() async {
    final s = AppStrings(widget.lang);
    final nameCtrl = TextEditingController();
    final varietyCtrl = TextEditingController();
    final locLabelCtrl = TextEditingController(text: 'Bhopal, MP');
    final latCtrl = TextEditingController(text: '23.2599');
    final lonCtrl = TextEditingController(text: '77.4126');
    String crop = 'wheat';
    String irrigation = 'canal';

    final created = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) => Padding(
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
                  items: const [
                    DropdownMenuItem(value: 'wheat', child: Text('Wheat / गेहूं')),
                    DropdownMenuItem(value: 'corn', child: Text('Corn (Maize) / मक्का')),
                    DropdownMenuItem(value: 'pulses', child: Text('Pulses / दलहन')),
                  ],
                  onChanged: (v) => setSheetState(() => crop = v ?? 'wheat'),
                ),
                const SizedBox(height: 10),
                TextField(controller: varietyCtrl, decoration: InputDecoration(labelText: s.variety, border: const OutlineInputBorder())),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  value: irrigation,
                  decoration: InputDecoration(labelText: s.irrigation, border: const OutlineInputBorder()),
                  items: const [
                    DropdownMenuItem(value: 'rainfed', child: Text('Rainfed')),
                    DropdownMenuItem(value: 'canal', child: Text('Canal')),
                    DropdownMenuItem(value: 'borewell', child: Text('Borewell')),
                    DropdownMenuItem(value: 'drip', child: Text('Drip')),
                    DropdownMenuItem(value: 'sprinkler', child: Text('Sprinkler')),
                  ],
                  onChanged: (v) => setSheetState(() => irrigation = v ?? 'rainfed'),
                ),
                const SizedBox(height: 10),
                TextField(controller: locLabelCtrl, decoration: InputDecoration(labelText: s.locationLabel, border: const OutlineInputBorder())),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(child: TextField(controller: latCtrl, keyboardType: TextInputType.number, decoration: InputDecoration(labelText: s.latitude, border: const OutlineInputBorder()))),
                    const SizedBox(width: 8),
                    Expanded(child: TextField(controller: lonCtrl, keyboardType: TextInputType.number, decoration: InputDecoration(labelText: s.longitude, border: const OutlineInputBorder()))),
                  ],
                ),
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: () async {
                    await widget.api.createField({
                      'plot_name': nameCtrl.text.trim(),
                      'crop_type': crop,
                      if (varietyCtrl.text.trim().isNotEmpty) 'variety': varietyCtrl.text.trim(),
                      'location_label': locLabelCtrl.text.trim(),
                      'latitude': double.tryParse(latCtrl.text.trim()) ?? 23.2599,
                      'longitude': double.tryParse(lonCtrl.text.trim()) ?? 77.4126,
                      'irrigation_type': irrigation,
                    });
                    if (ctx.mounted) Navigator.pop(ctx, true);
                  },
                  child: Text(s.save),
                ),
              ],
            ),
          ),
        ),
      ),
    );

    if (created == true) {
      await _loadFields();
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings(widget.lang);
    return Scaffold(
      appBar: AppBar(
        title: Text(s.myFields),
        actions: [
          TextButton(
            onPressed: widget.onToggleLang,
            child: Text(s.toggleLangLabel, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
          ),
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(
                builder: (_) => SettingsScreen(
                  api: widget.api,
                  cache: widget.cache,
                  lang: widget.lang,
                  onToggleLang: widget.onToggleLang,
                  onSignedOut: () {
                    Navigator.popUntil(context, (r) => r.isFirst);
                    widget.onSignedOut();
                  },
                ),
              ),
            ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openAddFieldDialog,
        icon: const Icon(Icons.add),
        label: Text(s.addField),
      ),
      body: RefreshIndicator(
        onRefresh: _loadFields,
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : _error != null
                ? ListView(
                    padding: const EdgeInsets.all(24),
                    children: [Text(_error!, style: const TextStyle(color: Colors.red))],
                  )
                : _fields.isEmpty
                    ? ListView(
                        padding: const EdgeInsets.all(24),
                        children: [Text(s.noFields, style: const TextStyle(fontSize: 16))],
                      )
                    : ListView.builder(
                        padding: const EdgeInsets.all(14),
                        itemCount: _fields.length,
                        itemBuilder: (ctx, idx) {
                          final f = _fields[idx];
                          return Card(
                            margin: const EdgeInsets.only(bottom: 12),
                            child: ListTile(
                              leading: CircleAvatar(
                                backgroundColor: const Color(0xFF144B27),
                                child: Text(
                                  (f['crop_type'] as String).substring(0, 1).toUpperCase(),
                                  style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
                                ),
                              ),
                              title: Text(f['plot_name'] as String, style: const TextStyle(fontWeight: FontWeight.bold)),
                              subtitle: Text(
                                '${f['crop_type']} • ${f['location_label'] ?? '${f['latitude']}, ${f['longitude']}'}',
                              ),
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
                        },
                      ),
      ),
    );
  }
}
