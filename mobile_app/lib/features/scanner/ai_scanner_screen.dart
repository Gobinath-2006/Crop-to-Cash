import 'dart:typed_data';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';

import '../../config/app_config.dart';
import '../../core/theme.dart';
import '../../providers/app_providers.dart';

class AIScannerScreen extends ConsumerStatefulWidget {
  const AIScannerScreen({super.key});

  @override
  ConsumerState<AIScannerScreen> createState() => _AIScannerScreenState();
}

class _AIScannerScreenState extends ConsumerState<AIScannerScreen> {
  final _picker = ImagePicker();
  Uint8List? _imageBytes;
  String _fileName = 'waste_sample.jpg';
  bool _scanning = false;
  Map<String, dynamic>? _scanResult;
  String? _error;

  Future<void> _pickImage(ImageSource source) async {
    final picked = await _picker.pickImage(source: source, maxWidth: 1600, imageQuality: 85);
    if (picked == null) return;
    final bytes = await picked.readAsBytes();
    setState(() {
      _imageBytes = bytes;
      _fileName = picked.name;
      _scanResult = null;
      _error = null;
    });
  }

  Future<void> _runScan() async {
    if (_imageBytes == null) return;
    setState(() {
      _scanning = true;
      _error = null;
    });
    try {
      final form = FormData.fromMap({
        'file': MultipartFile.fromBytes(_imageBytes!, filename: _fileName),
      });
      final res = await ref.read(apiClientProvider).dio.post('/scan', data: form);
      setState(() => _scanResult = Map<String, dynamic>.from(res.data));
    } catch (e) {
      setState(() => _error = 'Scan failed: $e');
    } finally {
      if (mounted) setState(() => _scanning = false);
    }
  }

  void _openPrefilledListingDialog() {
    if (_scanResult == null) return;
    final titleCtrl = TextEditingController(
      text: '${_scanResult!['name_en']} - Farm Fresh Lot',
    );
    final qtyCtrl = TextEditingController(text: '500');
    final priceCtrl = TextEditingController(
      text: _scanResult!['estimated_min_price_per_kg'].toString(),
    );
    final villageCtrl = TextEditingController(text: 'Pollachi');
    String district = AppConfig.tamilNaduDistricts.first;

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.fromLTRB(20, 20, 20, MediaQuery.of(ctx).viewInsets.bottom + 20),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text('Create Listing from AI Scan', style: Theme.of(ctx).textTheme.titleLarge),
              const SizedBox(height: 12),
              TextField(controller: titleCtrl, decoration: const InputDecoration(labelText: 'Title')),
              const SizedBox(height: 10),
              TextField(controller: qtyCtrl, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Quantity (kg)')),
              const SizedBox(height: 10),
              TextField(controller: priceCtrl, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Expected Price (INR/kg)')),
              const SizedBox(height: 10),
              TextField(controller: villageCtrl, decoration: const InputDecoration(labelText: 'Village')),
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                initialValue: district,
                items: AppConfig.tamilNaduDistricts
                    .map((d) => DropdownMenuItem(value: d, child: Text(d)))
                    .toList(),
                onChanged: (v) => district = v ?? district,
                decoration: const InputDecoration(labelText: 'District'),
              ),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: () async {
                  final api = ref.read(apiClientProvider);
                  try {
                    await api.dio.post('/listings', data: {
                      'category_id': _scanResult!['category_id'],
                      'ai_scan_id': _scanResult!['scan_id'],
                      'title': titleCtrl.text.trim(),
                      'description': _scanResult!['quality_suggestion'] ?? '',
                      'quantity': double.tryParse(qtyCtrl.text) ?? 500,
                      'unit': 'kg',
                      'expected_price': double.tryParse(priceCtrl.text) ?? 5,
                      'quality': 'Grade A',
                      'village': villageCtrl.text.trim(),
                      'district': district,
                      'availability_date': DateTime.now().toIso8601String().split('T').first,
                      'image_keys': [_scanResult!['image_url']],
                    });
                    if (ctx.mounted) Navigator.pop(ctx);
                    if (mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Listing published!')),
                      );
                      context.go('/materials');
                    }
                  } catch (e) {
                    // Save offline draft if unauthenticated/offline
                    await ref.read(offlineCacheProvider).saveDraftListing({
                      'title': titleCtrl.text.trim(),
                      'quantity': qtyCtrl.text,
                      'district': district,
                    });
                    if (ctx.mounted) Navigator.pop(ctx);
                    if (mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(content: Text('Saved as offline draft (login as Farmer to publish): $e')),
                      );
                    }
                  }
                },
                child: const Text('Publish Listing'),
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(stringsProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(s.scannerTitle),
        leading: IconButton(icon: const Icon(Icons.arrow_back), onPressed: () => context.go('/')),
      ),
      body: SingleChildScrollView(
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
                    child: Column(
                      children: [
                        if (_imageBytes != null)
                          ClipRRect(
                            borderRadius: BorderRadius.circular(14),
                            child: Image.memory(_imageBytes!, height: 240, fit: BoxFit.cover),
                          )
                        else
                          Container(
                            height: 200,
                            alignment: Alignment.center,
                            decoration: BoxDecoration(
                              color: AppColors.freshMint,
                              borderRadius: BorderRadius.circular(14),
                            ),
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                const Icon(Icons.eco, size: 54, color: AppColors.deepPaddyGreen),
                                const SizedBox(height: 8),
                                Text(s.tr('தேங்காய் மட்டை, சிரட்டை அல்லது உமி படத்தை பதிவேற்றவும்', 'Capture or upload agricultural waste photo')),
                              ],
                            ),
                          ),
                        const SizedBox(height: 16),
                        Wrap(
                          spacing: 10,
                          runSpacing: 10,
                          alignment: WrapAlignment.center,
                          children: [
                            OutlinedButton.icon(
                              onPressed: () => _pickImage(ImageSource.camera),
                              icon: const Icon(Icons.camera_alt),
                              label: Text(s.tr('புகைப்படம் எடு', 'Capture Photo')),
                            ),
                            OutlinedButton.icon(
                              onPressed: () => _pickImage(ImageSource.gallery),
                              icon: const Icon(Icons.photo_library),
                              label: Text(s.tr('கேலரி', 'Upload Gallery')),
                            ),
                            if (_imageBytes != null)
                              TextButton.icon(
                                onPressed: () => setState(() {
                                  _imageBytes = null;
                                  _scanResult = null;
                                }),
                                icon: const Icon(Icons.delete_outline),
                                label: Text(s.tr('நீக்கு', 'Remove')),
                              ),
                          ],
                        ),
                        const SizedBox(height: 16),
                        SizedBox(
                          width: double.infinity,
                          child: ElevatedButton.icon(
                            onPressed: _imageBytes == null || _scanning ? null : _runScan,
                            icon: _scanning
                                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                                : const Icon(Icons.auto_awesome),
                            label: Text(_scanning ? 'Scanning...' : s.tr('பொருளை ஸ்கேன் செய்', 'Scan Material')),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Text(_error!, style: const TextStyle(color: Colors.red)),
                ],
                if (_scanResult != null) ...[
                  const SizedBox(height: 16),
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  '${_scanResult!['name_ta']} (${_scanResult!['name_en']})',
                                  style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                                ),
                              ),
                              Chip(
                                label: Text('${_scanResult!['confidence']}%'),
                                backgroundColor: AppColors.freshMint,
                              ),
                            ],
                          ),
                          if (_scanResult!['is_demo_fallback'] == true)
                            Padding(
                              padding: const EdgeInsets.only(top: 6),
                              child: Text(
                                _scanResult!['fallback_reason']?.toString() ?? 'Demo fallback active',
                                style: TextStyle(color: Colors.orange.shade800, fontSize: 12),
                              ),
                            ),
                          const SizedBox(height: 12),
                          Text(
                            'Estimated Price: ₹${_scanResult!['estimated_min_price_per_kg']} – ₹${_scanResult!['estimated_max_price_per_kg']} / kg',
                            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16, color: AppColors.forestGreen),
                          ),
                          const SizedBox(height: 8),
                          Text('Possible Uses: ${(_scanResult!['possible_uses'] as List).join(', ')}'),
                          const SizedBox(height: 8),
                          Text('Quality Tip: ${_scanResult!['quality_suggestion']}'),
                          const SizedBox(height: 10),
                          Text('Matched Buyers (${(_scanResult!['matched_buyers'] as List).length}):'),
                          ...(_scanResult!['matched_buyers'] as List).map(
                            (b) => ListTile(
                              dense: true,
                              leading: const Icon(Icons.verified, color: AppColors.forestGreen, size: 18),
                              title: Text(b['business_name'].toString()),
                              subtitle: Text(b['district'].toString()),
                            ),
                          ),
                          const Divider(),
                          Text(
                            s.scannerDisclaimer,
                            style: Theme.of(context).textTheme.bodySmall?.copyWith(fontStyle: FontStyle.italic),
                          ),
                          const SizedBox(height: 14),
                          SizedBox(
                            width: double.infinity,
                            child: ElevatedButton.icon(
                              onPressed: _openPrefilledListingDialog,
                              icon: const Icon(Icons.add_business),
                              label: Text(s.tr('விற்பனைப் பட்டியல் உருவாக்கு', 'Create Listing')),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
