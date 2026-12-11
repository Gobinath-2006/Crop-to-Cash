import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme.dart';
import '../../models/models.dart';
import '../../providers/app_providers.dart';
import '../../widgets/common_widgets.dart';

class ProductsMarketplaceScreen extends ConsumerStatefulWidget {
  const ProductsMarketplaceScreen({super.key});

  @override
  ConsumerState<ProductsMarketplaceScreen> createState() => _ProductsMarketplaceScreenState();
}

class _ProductsMarketplaceScreenState extends ConsumerState<ProductsMarketplaceScreen> {
  final _searchCtrl = TextEditingController();
  String _sortBy = 'popular';
  bool _loading = true;
  List<FinishedProductModel> _products = [];

  @override
  void initState() {
    super.initState();
    _fetchProducts();
  }

  Future<void> _fetchProducts() async {
    setState(() => _loading = true);
    try {
      final res = await ref.read(apiClientProvider).dio.get('/products', queryParameters: {
        if (_searchCtrl.text.trim().isNotEmpty) 'search': _searchCtrl.text.trim(),
        'sort_by': _sortBy,
      });
      final items = (res.data['items'] as List).map((e) => Map<String, dynamic>.from(e)).toList();
      await ref.read(offlineCacheProvider).cacheProducts(items);
      if (mounted) setState(() => _products = items.map(FinishedProductModel.fromJson).toList());
    } catch (_) {
      final cached = ref.read(offlineCacheProvider).getCachedProducts();
      if (mounted) setState(() => _products = cached.map(FinishedProductModel.fromJson).toList());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _addToCart(FinishedProductModel p) async {
    try {
      await ref.read(apiClientProvider).dio.post('/cart/items', data: {'product_id': p.id, 'quantity': 1});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Added ${p.name} to cart')));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Please login to add to cart: $e')));
      }
    }
  }

  Future<void> _toggleWishlist(FinishedProductModel p) async {
    try {
      final res = await ref.read(apiClientProvider).dio.post('/wishlist/${p.id}');
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(res.data['message'].toString())));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Login to save wishlist: $e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(stringsProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(s.ecoProducts),
        leading: IconButton(icon: const Icon(Icons.arrow_back), onPressed: () => context.go('/')),
        actions: [
          IconButton(icon: const Icon(Icons.shopping_cart), onPressed: () => context.go('/cart')),
          const BrandHeaderActions(),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(12),
            child: Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                SizedBox(
                  width: 260,
                  child: TextField(
                    controller: _searchCtrl,
                    decoration: InputDecoration(
                      hintText: s.tr('பசுமைப் பொருட்களைத் தேடு...', 'Search eco products...'),
                      prefixIcon: const Icon(Icons.search),
                    ),
                    onSubmitted: (_) => _fetchProducts(),
                  ),
                ),
                DropdownButton<String>(
                  value: _sortBy,
                  items: const [
                    DropdownMenuItem(value: 'popular', child: Text('Popular')),
                    DropdownMenuItem(value: 'price_asc', child: Text('Price: Low to High')),
                    DropdownMenuItem(value: 'price_desc', child: Text('Price: High to Low')),
                    DropdownMenuItem(value: 'newest', child: Text('Newest')),
                  ],
                  onChanged: (v) {
                    setState(() => _sortBy = v ?? 'popular');
                    _fetchProducts();
                  },
                ),
                ElevatedButton(onPressed: _fetchProducts, child: Text(s.tr('தேடு', 'Search'))),
              ],
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : ListView.builder(
                    padding: const EdgeInsets.all(12),
                    itemCount: _products.length,
                    itemBuilder: (context, idx) {
                      final p = _products[idx];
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
                                      s.isTamil && p.nameTa.isNotEmpty ? p.nameTa : p.name,
                                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                                    ),
                                  ),
                                  IconButton(
                                    icon: const Icon(Icons.favorite_border),
                                    onPressed: () => _toggleWishlist(p),
                                  ),
                                ],
                              ),
                              Text('${p.category} • Eco Score ${p.ecoImpactScore}/100 • Stock: ${p.stock}'),
                              const SizedBox(height: 6),
                              Text('₹${p.price}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: AppColors.deepPaddyGreen)),
                              const SizedBox(height: 10),
                              Wrap(
                                spacing: 8,
                                runSpacing: 8,
                                children: [
                                  ElevatedButton.icon(
                                    onPressed: p.stock > 0 ? () => _addToCart(p) : null,
                                    icon: const Icon(Icons.add_shopping_cart, size: 18),
                                    label: Text(s.tr('கூடையில் சேர்', 'Add to Cart')),
                                  ),
                                  OutlinedButton.icon(
                                    onPressed: () => context.go('/trace/${p.id}'),
                                    icon: const Icon(Icons.qr_code_2, size: 18),
                                    label: Text(s.tr('பயணத்தைப் பார்', 'View Traceability')),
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
