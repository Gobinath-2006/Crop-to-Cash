import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../core/theme.dart';
import '../../providers/app_providers.dart';

class TraceabilityScreen extends ConsumerStatefulWidget {
  final String identifier;
  final bool byBatchNumber;

  const TraceabilityScreen({
    super.key,
    required this.identifier,
    this.byBatchNumber = false,
  });

  @override
  ConsumerState<TraceabilityScreen> createState() => _TraceabilityScreenState();
}

class _TraceabilityScreenState extends ConsumerState<TraceabilityScreen> {
  Map<String, dynamic>? _journey;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _fetchJourney();
  }

  Future<void> _fetchJourney() async {
    try {
      final path = widget.byBatchNumber
          ? '/traceability/batch/${widget.identifier}'
          : '/traceability/product/${widget.identifier}';
      final res = await ref.read(apiClientProvider).dio.get(path);
      if (mounted) setState(() => _journey = Map<String, dynamic>.from(res.data));
    } catch (e) {
      if (mounted) setState(() => _error = 'Traceability record not found: $e');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(stringsProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(s.traceability),
        leading: IconButton(icon: const Icon(Icons.arrow_back), onPressed: () => context.go('/products')),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text(_error!))
              : SingleChildScrollView(
                  padding: const EdgeInsets.all(20),
                  child: Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 720),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Card(
                            child: Padding(
                              padding: const EdgeInsets.all(20),
                              child: Row(
                                children: [
                                  QrImageView(
                                    data: _journey!['qr_payload'].toString(),
                                    size: 110,
                                  ),
                                  const SizedBox(width: 16),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          _journey!['product_name']?.toString() ?? 'Verified Production Batch',
                                          style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                                        ),
                                        Text('Batch: ${_journey!['batch_number']}'),
                                        if (_journey!['eco_impact_score'] != null)
                                          Text(
                                            'Eco Impact Score: ${_journey!['eco_impact_score']}/100',
                                            style: const TextStyle(color: AppColors.forestGreen, fontWeight: FontWeight.w600),
                                          ),
                                        const SizedBox(height: 4),
                                        const Text(
                                          'Public QR Passport • Personal contact data hidden',
                                          style: TextStyle(fontSize: 12, color: AppColors.textMuted),
                                        ),
                                      ],
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          const SizedBox(height: 16),
                          ...((_journey!['steps'] as List).map((step) {
                            return Card(
                              margin: const EdgeInsets.only(bottom: 10),
                              child: ListTile(
                                leading: const CircleAvatar(
                                  backgroundColor: AppColors.freshMint,
                                  child: Icon(Icons.verified, color: AppColors.deepPaddyGreen),
                                ),
                                title: Text(s.isTamil ? step['title_ta'].toString() : step['title_en'].toString()),
                                subtitle: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text('${step['organization']} • ${step['location']}'),
                                    if (step['quantity_info'] != null) Text(step['quantity_info'].toString()),
                                    if (step['batch_number'] != null) Text('Batch: ${step['batch_number']}'),
                                  ],
                                ),
                              ),
                            );
                          })),
                        ],
                      ),
                    ),
                  ),
                ),
    );
  }
}
