import 'package:flutter/material.dart';

import '../l10n/strings.dart';
import '../services/api_client.dart';

/// Bilingual Crop Study Guide (Wheat, Corn, Pulses) with offline fallback content.
class CropGuideScreen extends StatefulWidget {
  final CropCastApiClient api;
  final String lang;

  const CropGuideScreen({super.key, required this.api, required this.lang});

  @override
  State<CropGuideScreen> createState() => _CropGuideScreenState();
}

class _CropGuideScreenState extends State<CropGuideScreen> {
  List<Map<String, dynamic>> _crops = _fallbackCrops;
  String? _noticeEn;
  String? _noticeHi;

  static const List<Map<String, dynamic>> _fallbackCrops = [
    {
      'id': 'wheat',
      'name_en': 'Wheat',
      'name_hi': 'गेहूं',
      'season_en': 'Rabi (Nov – Apr)',
      'season_hi': 'रबी (नवंबर – अप्रैल)',
      'cycle_days': '115–135',
      'overview_en': 'Cool-season cereal crop. Protect from late rain, hail, and hot dry winds near harvest.',
      'overview_hi': 'ठंडे मौसम की प्रमुख फसल। कटाई के समय भारी बारिश, ओले और तेज़ हवा से बचाएं।',
      'stages': [
        {'title_en': 'Growing', 'title_hi': 'बढ़वार अवस्था', 'tip_en': 'Green canopy and tillers expanding.', 'tip_hi': 'हरी पत्तियाँ और कल्ले बढ़ रहे होते हैं।'},
        {'title_en': 'Nearly Ready', 'title_hi': 'लगभग तैयार', 'tip_en': 'Stalks turn yellow-green; grains firm up.', 'tip_hi': 'तने पीले-हरे होते हैं; दाने सख्त होते हैं।'},
        {'title_en': 'Ready', 'title_hi': 'कटाई के लिए तैयार', 'tip_en': 'Golden straw and hard grains; check moisture.', 'tip_hi': 'सुनहरी फसल और सख्त दाने; नमी जाँच लें।'},
      ],
      'irrigation_en': '4–6 irrigations at critical stages. Stop 10–15 days before harvest.',
      'irrigation_hi': 'मुख्य अवस्थाओं पर 4–6 सिंचाई। कटाई से 10–15 दिन पहले बंद करें।',
      'weather_risk_en': 'Alert at ≥10 mm rain or ≥28 km/h wind.',
      'weather_risk_hi': '≥10 मिमी बारिश या ≥28 किमी/घंटा हवा पर अलर्ट।',
      'storage_en': 'Dry grain thoroughly before bagging in clean, dry storage.',
      'storage_hi': 'दानों को अच्छी तरह धूप में सुखाकर सूखे गोदाम में रखें।',
    },
    {
      'id': 'corn',
      'name_en': 'Corn (Maize)',
      'name_hi': 'मक्का',
      'season_en': 'Kharif / Rabi / Zaid',
      'season_hi': 'खरीफ / रबी / ज़ायद',
      'cycle_days': '95–115',
      'overview_en': 'Tall cereal crop needing good drainage and protection from wind lodging.',
      'overview_hi': 'लंबी फसल जिसे अच्छी जल निकासी और तेज़ हवा से सुरक्षा चाहिए।',
      'stages': [
        {'title_en': 'Growing', 'title_hi': 'बढ़वार', 'tip_en': 'Tall green stalks; avoid waterlogging.', 'tip_hi': 'ऊँचे हरे तने; जलभराव से बचाएं।'},
        {'title_en': 'Nearly Ready', 'title_hi': 'लगभग तैयार', 'tip_en': 'Plump cobs; husks turning pale.', 'tip_hi': 'भरे भुट्टे; छिलके हल्के पीले होते हैं।'},
        {'title_en': 'Ready', 'title_hi': 'कटाई के लिए तैयार', 'tip_en': 'Dry brown husks and hard kernels.', 'tip_hi': 'सूखे भूरे छिलके और सख्त दाने।'},
      ],
      'irrigation_en': 'Critical during knee-high, tasseling, silking, and grain filling.',
      'irrigation_hi': 'घुटने तक ऊँचाई, मंजर, रेशम और दाना भरते समय सिंचाई ज़रूरी।',
      'weather_risk_en': 'Alert at ≥15 mm rain or ≥30 km/h wind.',
      'weather_risk_hi': '≥15 मिमी बारिश या ≥30 किमी/घंटा हवा पर अलर्ट।',
      'storage_en': 'Sun-dry kernels well and store off the floor with airflow.',
      'storage_hi': 'दानों को सुखाकर हवादार जगह पर ज़मीन से ऊपर रखें।',
    },
    {
      'id': 'pulses',
      'name_en': 'Pulses (Gram, Moong, Tur, Lentil)',
      'name_hi': 'दलहन (चना, मूंग, अरहर, मसूर)',
      'season_en': 'Kharif & Rabi',
      'season_hi': 'खरीफ और रबी',
      'cycle_days': '75–120',
      'overview_en': 'Fragile mature pods split easily in rain or hail.',
      'overview_hi': 'पकी हुई फलियां बेमौसम बारिश या ओलों में जल्दी फट जाती हैं।',
      'stages': [
        {'title_en': 'Growing', 'title_hi': 'बढ़वार और फूल', 'tip_en': 'Dense canopy; avoid excess water.', 'tip_hi': 'घना पौधा; अधिक पानी से बचें।'},
        {'title_en': 'Nearly Ready', 'title_hi': 'फली भरना', 'tip_en': 'Pods swell and turn yellowish.', 'tip_hi': 'फलियां भरकर हल्की पीली होती हैं।'},
        {'title_en': 'Ready', 'title_hi': 'कटाई के लिए तैयार', 'tip_en': 'Dry brown pods rattle when shaken.', 'tip_hi': 'सूखी भूरी फलियां हिलाने पर आवाज़ करती हैं।'},
      ],
      'irrigation_en': '1–2 light irrigations (branching & pod formation) for Rabi pulses.',
      'irrigation_hi': 'रबी दलहन में शाखा व फली बनते समय 1–2 हल्की सिंचाई।',
      'weather_risk_en': 'Stricter alert at ≥8 mm rain or ≥25 km/h wind.',
      'weather_risk_hi': '≥8 मिमी बारिश या ≥25 किमी/घंटा हवा पर सख्त अलर्ट।',
      'storage_en': 'Dry well and store in airtight bags/containers.',
      'storage_hi': 'अच्छी तरह सुखाकर हवा-बंद बोरी या डिब्बे में रखें।',
    },
  ];

  @override
  void initState() {
    super.initState();
    _loadRemoteGuide();
  }

  Future<void> _loadRemoteGuide() async {
    try {
      final data = await widget.api.getCropGuide();
      final list = (data['crops'] as List?)?.cast<Map<String, dynamic>>();
      final meta = data['metadata'] as Map<String, dynamic>?;
      if (!mounted || list == null || list.isEmpty) return;
      setState(() {
        _crops = list;
        _noticeEn = meta?['notice_en']?.toString();
        _noticeHi = meta?['notice_hi']?.toString();
      });
    } catch (_) {
      // Offline fallback already loaded.
    }
  }

  IconData _cropIcon(String id) {
    switch (id) {
      case 'wheat':
        return Icons.grass_rounded;
      case 'corn':
        return Icons.eco_rounded;
      default:
        return Icons.spa_rounded;
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings(widget.lang);
    final isHi = widget.lang == 'hi';

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(s.guideTitle, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Color(0xFF144B27))),
        const SizedBox(height: 4),
        Text(s.guideSub, style: TextStyle(color: Colors.grey.shade700)),
        const SizedBox(height: 14),
        ..._crops.map((c) {
          final stages = ((c['stages'] as List?) ?? []).cast<Map<String, dynamic>>();
          return Card(
            margin: const EdgeInsets.only(bottom: 14),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            child: ExpansionTile(
              leading: CircleAvatar(
                backgroundColor: const Color(0xFFEAF3EC),
                child: Icon(_cropIcon(c['id'].toString()), color: const Color(0xFF144B27)),
              ),
              title: Text(
                (isHi ? c['name_hi'] : c['name_en']).toString(),
                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 17),
              ),
              subtitle: Text('${s.seasonLbl}: ${isHi ? c['season_hi'] : c['season_en']} • ${c['cycle_days']} d'),
              childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
              children: [
                Text((isHi ? c['overview_hi'] : c['overview_en']).toString()),
                const SizedBox(height: 12),
                Align(
                  alignment: Alignment.centerLeft,
                  child: Text(s.stagesLbl, style: const TextStyle(fontWeight: FontWeight.bold, color: Color(0xFF144B27))),
                ),
                const SizedBox(height: 6),
                ...stages.map(
                  (st) => Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Icon(Icons.check_circle_outline, size: 18, color: Color(0xFF1E6B38)),
                        const SizedBox(width: 8),
                        Expanded(
                          child: RichText(
                            text: TextSpan(
                              style: const TextStyle(color: Colors.black87, fontSize: 14),
                              children: [
                                TextSpan(
                                  text: '${isHi ? st['title_hi'] : st['title_en']}: ',
                                  style: const TextStyle(fontWeight: FontWeight.bold),
                                ),
                                TextSpan(text: (isHi ? st['tip_hi'] : st['tip_en']).toString()),
                              ],
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const Divider(height: 20),
                _infoRow(Icons.water_drop_outlined, s.irrigation, (isHi ? c['irrigation_hi'] : c['irrigation_en']).toString()),
                const SizedBox(height: 8),
                _infoRow(Icons.thunderstorm_outlined, s.weatherRiskLbl, (isHi ? c['weather_risk_hi'] : c['weather_risk_en']).toString()),
                const SizedBox(height: 8),
                _infoRow(Icons.inventory_2_outlined, s.storageLbl, (isHi ? c['storage_hi'] : c['storage_en']).toString()),
              ],
            ),
          );
        }),
        if ((isHi ? _noticeHi : _noticeEn) != null)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Text(
              (isHi ? _noticeHi : _noticeEn)!,
              style: TextStyle(fontSize: 12, color: Colors.grey.shade600, fontStyle: FontStyle.italic),
            ),
          ),
      ],
    );
  }

  Widget _infoRow(IconData icon, String label, String value) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 18, color: const Color(0xFFD49B1A)),
        const SizedBox(width: 8),
        Expanded(
          child: RichText(
            text: TextSpan(
              style: const TextStyle(color: Colors.black87, fontSize: 14),
              children: [
                TextSpan(text: '$label: ', style: const TextStyle(fontWeight: FontWeight.bold)),
                TextSpan(text: value),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
