import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme.dart';
import '../../providers/app_providers.dart';

class CalculatorsScreen extends ConsumerStatefulWidget {
  const CalculatorsScreen({super.key});

  @override
  ConsumerState<CalculatorsScreen> createState() => _CalculatorsScreenState();
}

class _CalculatorsScreenState extends ConsumerState<CalculatorsScreen> {
  final _qtyCtrl = TextEditingController(text: '500');
  final _priceCtrl = TextEditingController(text: '7.5');
  double _grossEarnings = 3750;
  List<dynamic> _districts = [];
  List<Map<String, dynamic>> _offlineDrafts = [];

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    _offlineDrafts = ref.read(offlineCacheProvider).getDraftListings();
    try {
      final res = await ref.read(apiClientProvider).dio.get('/analytics/village-impact');
      if (mounted) {
        setState(() => _districts = (res.data['districts'] as List?) ?? []);
      }
    } catch (_) {}
  }

  void _recalculate() {
    final qty = double.tryParse(_qtyCtrl.text) ?? 0;
    final rate = double.tryParse(_priceCtrl.text) ?? 0;
    setState(() => _grossEarnings = qty * rate);
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(stringsProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(s.tr('கணிப்பான்கள் & கிராம தாக்கம்', 'Calculators & Village Impact')),
        leading: IconButton(icon: const Icon(Icons.arrow_back), onPressed: () => context.go('/')),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 780),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(s.tr('விவசாயி வருமானக் கணிப்பான்', 'Farmer Gross Earnings Calculator'), style: Theme.of(context).textTheme.titleLarge),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Expanded(
                              child: TextField(
                                controller: _qtyCtrl,
                                keyboardType: TextInputType.number,
                                decoration: const InputDecoration(labelText: 'Quantity (kg)'),
                                onChanged: (_) => _recalculate(),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: TextField(
                                controller: _priceCtrl,
                                keyboardType: TextInputType.number,
                                decoration: const InputDecoration(labelText: 'Expected Price (₹/kg)'),
                                onChanged: (_) => _recalculate(),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 14),
                        Text(
                          'Estimated Gross Earnings: ₹${_grossEarnings.toStringAsFixed(2)}',
                          style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: AppColors.deepPaddyGreen),
                        ),
                        const SizedBox(height: 4),
                        const Text(
                          'Note: Transport, loading, moisture deduction, and handling charges may apply.',
                          style: TextStyle(fontSize: 12, color: AppColors.textMuted),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(s.tr('ஆஃப்லைன் வரைவுகள்', 'Offline Farmer Drafts (${_offlineDrafts.length})'), style: Theme.of(context).textTheme.titleMedium),
                        if (_offlineDrafts.isEmpty)
                          const Padding(padding: EdgeInsets.only(top: 8), child: Text('No unsynchronized offline drafts.'))
                        else
                          ..._offlineDrafts.map((d) => ListTile(
                                leading: const Icon(Icons.cloud_off, color: Colors.orange),
                                title: Text(d['title']?.toString() ?? 'Draft'),
                                subtitle: Text('${d['quantity']} kg • ${d['district']} (Unsynchronized)'),
                              )),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(s.tr('கிராம / மாவட்ட தாக்கப் பலகை', 'Village & District Impact Board'), style: Theme.of(context).textTheme.titleLarge),
                        const SizedBox(height: 10),
                        if (_districts.isEmpty)
                          const Text('Connect to backend to view live district totals.')
                        else
                          ..._districts.map((d) => ListTile(
                                leading: const CircleAvatar(backgroundColor: AppColors.freshMint, child: Icon(Icons.location_on, color: AppColors.deepPaddyGreen)),
                                title: Text(d['district'].toString()),
                                subtitle: Text('Farmers: ${d['farmers_participating']} • Listed: ${d['materials_listed_kg']} kg'),
                                trailing: Text('₹${d['estimated_farmer_earnings_inr']}'),
                              )),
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
