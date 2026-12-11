import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../config/app_config.dart';
import '../../core/theme.dart';
import '../../models/models.dart';
import '../../providers/app_providers.dart';
import '../../widgets/common_widgets.dart';

class RawMarketplaceScreen extends ConsumerStatefulWidget {
  const RawMarketplaceScreen({super.key});

  @override
  ConsumerState<RawMarketplaceScreen> createState() => _RawMarketplaceScreenState();
}

class _RawMarketplaceScreenState extends ConsumerState<RawMarketplaceScreen> {
  final _searchCtrl = TextEditingController();
  String? _selectedCategoryKey;
  String? _selectedDistrict;
  bool _verifiedOnly = false;
  bool _loading = true;
  bool _fromOfflineCache = false;
  List<MaterialCategoryModel> _categories = [];
  List<RawListingModel> _listings = [];

  @override
  void initState() {
    super.initState();
    _loadInitial();
  }

  Future<void> _loadInitial() async {
    try {
      final catRes = await ref.read(apiClientProvider).dio.get('/categories');
      _categories = (catRes.data as List).map((e) => MaterialCategoryModel.fromJson(e)).toList();
    } catch (_) {}
    await _fetchListings();
  }

  Future<void> _fetchListings() async {
    setState(() => _loading = true);
    try {
      final res = await ref.read(apiClientProvider).dio.get('/listings', queryParameters: {
        if (_searchCtrl.text.trim().isNotEmpty) 'search': _searchCtrl.text.trim(),
        if (_selectedCategoryKey != null) 'category_key': _selectedCategoryKey,
        if (_selectedDistrict != null) 'district': _selectedDistrict,
        if (_verifiedOnly) 'verified_only': true,
      });
      final items = (res.data['items'] as List).map((e) => Map<String, dynamic>.from(e)).toList();
      await ref.read(offlineCacheProvider).cacheListings(items);
      if (mounted) {
        setState(() {
          _listings = items.map(RawListingModel.fromJson).toList();
          _fromOfflineCache = false;
        });
      }
    } catch (_) {
      final cached = ref.read(offlineCacheProvider).getCachedListings();
      if (mounted) {
        setState(() {
          _listings = cached.map(RawListingModel.fromJson).toList();
          _fromOfflineCache = true;
        });
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _openQuotationSheet(RawListingModel listing) {
    final qtyCtrl = TextEditingController(text: '100');
    final priceCtrl = TextEditingController(text: listing.expectedPrice.toString());
    final notesCtrl = TextEditingController();

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.fromLTRB(20, 20, 20, MediaQuery.of(ctx).viewInsets.bottom + 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('Request Quotation: ${listing.title}', style: Theme.of(ctx).textTheme.titleMedium),
            const SizedBox(height: 10),
            TextField(controller: qtyCtrl, keyboardType: TextInputType.number, decoration: InputDecoration(labelText: 'Quantity (${listing.unit})')),
            const SizedBox(height: 10),
            TextField(controller: priceCtrl, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Proposed Price (INR/kg)')),
            const SizedBox(height: 10),
            TextField(controller: notesCtrl, decoration: const InputDecoration(labelText: 'Notes')),
            const SizedBox(height: 14),
            ElevatedButton(
              onPressed: () async {
                try {
                  await ref.read(apiClientProvider).dio.post('/quotations', data: {
                    'listing_id': listing.id,
                    'quantity': double.tryParse(qtyCtrl.text) ?? 100,
                    'proposed_price': double.tryParse(priceCtrl.text) ?? listing.expectedPrice,
                    'notes': notesCtrl.text.trim(),
                  });
                  if (ctx.mounted) Navigator.pop(ctx);
                  if (mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Quotation sent to farmer!')));
                  }
                } catch (e) {
                  if (mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Login as Buyer/Manufacturer to quote: $e')));
                  }
                }
              },
              child: const Text('Send Quotation'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(stringsProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(s.rawMaterials),
        leading: IconButton(icon: const Icon(Icons.arrow_back), onPressed: () => context.go('/')),
        actions: const [BrandHeaderActions()],
      ),
      body: Column(
        children: [
          if (_fromOfflineCache)
            Container(
              width: double.infinity,
              color: AppColors.turmericGold.withValues(alpha: 0.25),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              child: Text(s.offlineBanner),
            ),
          Padding(
            padding: const EdgeInsets.all(12),
            child: Wrap(
              spacing: 10,
              runSpacing: 10,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                SizedBox(
                  width: 260,
                  child: TextField(
                    controller: _searchCtrl,
                    decoration: InputDecoration(
                      hintText: s.tr('தேடுங்கள்...', 'Search material, district, farmer...'),
                      prefixIcon: const Icon(Icons.search),
                    ),
                    onSubmitted: (_) => _fetchListings(),
                  ),
                ),
                DropdownButton<String?>(
                  value: _selectedCategoryKey,
                  hint: Text(s.tr('வகை', 'Category')),
                  items: [
                    const DropdownMenuItem(value: null, child: Text('All Categories')),
                    ..._categories.map((c) => DropdownMenuItem(
                          value: c.categoryKey,
                          child: Text(s.isTamil ? c.nameTa : c.nameEn),
                        )),
                  ],
                  onChanged: (v) {
                    setState(() => _selectedCategoryKey = v);
                    _fetchListings();
                  },
                ),
                DropdownButton<String?>(
                  value: _selectedDistrict,
                  hint: Text(s.tr('மாவட்டம்', 'District')),
                  items: [
                    const DropdownMenuItem(value: null, child: Text('All Districts')),
                    ...AppConfig.tamilNaduDistricts.map((d) => DropdownMenuItem(value: d, child: Text(d))),
                  ],
                  onChanged: (v) {
                    setState(() => _selectedDistrict = v);
                    _fetchListings();
                  },
                ),
                FilterChip(
                  label: Text(s.tr('சரிபார்க்கப்பட்டவர்', 'Verified Only')),
                  selected: _verifiedOnly,
                  onSelected: (v) {
                    setState(() => _verifiedOnly = v);
                    _fetchListings();
                  },
                ),
                ElevatedButton.icon(
                  onPressed: _fetchListings,
                  icon: const Icon(Icons.filter_alt),
                  label: Text(s.tr('வடிகட்டு', 'Apply')),
                ),
              ],
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _listings.isEmpty
                    ? Center(child: Text(s.tr('பொருட்கள் இல்லை', 'No raw material listings match your filters.')))
                    : ListView.builder(
                        padding: const EdgeInsets.all(12),
                        itemCount: _listings.length,
                        itemBuilder: (context, idx) {
                          final item = _listings[idx];
                          return Card(
                            margin: const EdgeInsets.only(bottom: 12),
                            child: Padding(
                              padding: const EdgeInsets.all(16),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Expanded(
                                        child: Text(
                                          item.title,
                                          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                                        ),
                                      ),
                                      VerifiedBadge(verified: item.farmerVerified),
                                    ],
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    '${item.categoryNameTa ?? ''} • ${item.categoryNameEn ?? ''}',
                                    style: const TextStyle(color: AppColors.forestGreen, fontWeight: FontWeight.w600),
                                  ),
                                  const SizedBox(height: 6),
                                  Text('${item.availableQuantity} ${item.unit} available • ₹${item.expectedPrice}/${item.unit} • ${item.quality}'),
                                  Text('${item.village}, ${item.district} • Farmer: ${item.farmerName ?? 'Farmer'}'),
                                  const SizedBox(height: 12),
                                  Wrap(
                                    spacing: 8,
                                    children: [
                                      ElevatedButton.icon(
                                        onPressed: () => _openQuotationSheet(item),
                                        icon: const Icon(Icons.request_quote, size: 18),
                                        label: Text(s.tr('விலைப்புள்ளி கேட்க', 'Request Quotation')),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }
}
