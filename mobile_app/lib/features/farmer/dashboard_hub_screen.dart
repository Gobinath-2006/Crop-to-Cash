import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme.dart';
import '../../providers/app_providers.dart';
import '../../widgets/common_widgets.dart';

class DashboardHubScreen extends ConsumerStatefulWidget {
  const DashboardHubScreen({super.key});

  @override
  ConsumerState<DashboardHubScreen> createState() => _DashboardHubScreenState();
}

class _DashboardHubScreenState extends ConsumerState<DashboardHubScreen> {
  Map<String, dynamic> _summary = {};
  List<dynamic> _quotations = [];
  List<dynamic> _rawOrders = [];
  List<dynamic> _inventory = [];
  List<dynamic> _batches = [];
  List<dynamic> _pendingVerifications = [];
  List<dynamic> _customerOrders = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _loadDashboard();
  }

  Future<void> _loadDashboard() async {
    final user = ref.read(authProvider).user;
    if (user == null) {
      setState(() => _loading = false);
      return;
    }
    setState(() => _loading = true);
    final dio = ref.read(apiClientProvider).dio;
    try {
      final sumRes = await dio.get('/analytics/dashboard');
      _summary = Map<String, dynamic>.from(sumRes.data);

      if (user.role == 'farmer' || user.role == 'raw_material_buyer' || user.role == 'manufacturer') {
        _quotations = (await dio.get('/quotations')).data as List;
        _rawOrders = (await dio.get('/raw-orders')).data as List;
      }
      if (user.role == 'manufacturer') {
        _inventory = (await dio.get('/inventory')).data as List;
        _batches = (await dio.get('/batches')).data as List;
      }
      if (user.role == 'admin') {
        _pendingVerifications = (await dio.get('/verifications/pending')).data as List;
      }
      if (user.role == 'customer' || user.role == 'seller') {
        _customerOrders = (await dio.get('/checkout/orders')).data as List;
      }
    } catch (_) {}
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _acceptQuotation(String id) async {
    await ref.read(apiClientProvider).dio.post('/quotations/$id/accept');
    await _loadDashboard();
  }

  Future<void> _markOrderDelivered(String id) async {
    await ref.read(apiClientProvider).dio.patch('/raw-orders/$id/status', data: {'order_status': 'delivered'});
    await _loadDashboard();
  }

  Future<void> _reviewUser(String userId, String decision) async {
    await ref.read(apiClientProvider).dio.post('/verifications/$userId/review', data: {'decision': decision});
    await _loadDashboard();
  }

  Future<void> _createQuickBatch() async {
    if (_inventory.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('No inventory lots available.')));
      return;
    }
    final lot = _inventory.first;
    final avail = double.tryParse(lot['available_quantity'].toString()) ?? 0;
    if (avail <= 0) return;

    final consume = avail >= 10 ? 10.0 : avail;
    await ref.read(apiClientProvider).dio.post('/batches', data: {
      'production_date': DateTime.now().toIso8601String().split('T').first,
      'output_description': 'Manufactured Eco Coir Product Batch',
      'output_quantity': 25,
      'waste_quantity': 2,
      'consumptions': [
        {'inventory_lot_id': lot['id'], 'consumed_quantity': consume}
      ],
    });
    await _loadDashboard();
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(stringsProvider);
    final auth = ref.watch(authProvider);
    final user = auth.user;

    if (user == null) {
      return Scaffold(
        appBar: AppBar(title: Text(s.dashboard)),
        body: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text('Sign in to access your role dashboard.'),
              const SizedBox(height: 12),
              ElevatedButton(onPressed: () => context.go('/auth'), child: Text(s.login)),
            ],
          ),
        ),
      );
    }

    final isWide = MediaQuery.of(context).size.width > 900;

    return Scaffold(
      appBar: AppBar(
        title: Text('${s.dashboard} • ${user.role.toUpperCase()}'),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _loadDashboard),
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () async {
              await ref.read(authProvider.notifier).logout();
              if (context.mounted) context.go('/');
            },
          ),
        ],
      ),
      body: Row(
        children: [
          if (isWide)
            NavigationRail(
              selectedIndex: 0,
              extended: true,
              destinations: [
                NavigationRailDestination(icon: const Icon(Icons.dashboard), label: Text(s.dashboard)),
                NavigationRailDestination(icon: const Icon(Icons.qr_code_scanner), label: Text(s.scanWaste)),
                NavigationRailDestination(icon: const Icon(Icons.grass), label: Text(s.rawMaterials)),
                NavigationRailDestination(icon: const Icon(Icons.shopping_bag), label: Text(s.ecoProducts)),
                NavigationRailDestination(icon: const Icon(Icons.calculate), label: Text(s.tr('கணிப்பான்கள்', 'Calculators'))),
              ],
              onDestinationSelected: (idx) {
                if (idx == 1) context.go('/scanner');
                if (idx == 2) context.go('/materials');
                if (idx == 3) context.go('/products');
                if (idx == 4) context.go('/calculators');
              },
            ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : SingleChildScrollView(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Card(
                          child: ListTile(
                            leading: const CircleAvatar(backgroundColor: AppColors.freshMint, child: Icon(Icons.person, color: AppColors.deepPaddyGreen)),
                            title: Text(user.profile?.fullName.isNotEmpty == true ? user.profile!.fullName : user.phone),
                            subtitle: Text('${user.role} • ${user.profile?.district ?? 'Tamil Nadu'}'),
                            trailing: VerifiedBadge(
                              verified: user.isVerified,
                              status: user.profile?.verificationStatus ?? 'unsubmitted',
                            ),
                          ),
                        ),
                        const SizedBox(height: 16),
                        Wrap(
                          spacing: 12,
                          runSpacing: 12,
                          children: _summary.entries
                              .where((e) => e.key != 'role')
                              .map((e) => SizedBox(
                                    width: 210,
                                    child: StatMetricCard(
                                      title: e.key.replaceAll('_', ' ').toUpperCase(),
                                      value: e.value.toString(),
                                      icon: Icons.analytics,
                                    ),
                                  ))
                              .toList(),
                        ),
                        const SizedBox(height: 20),
                        Wrap(
                          spacing: 10,
                          runSpacing: 10,
                          children: [
                            ElevatedButton.icon(
                              onPressed: () => context.go('/scanner'),
                              icon: const Icon(Icons.camera_alt),
                              label: Text(s.scanWaste),
                            ),
                            OutlinedButton.icon(
                              onPressed: () => context.go('/materials'),
                              icon: const Icon(Icons.storefront),
                              label: Text(s.rawMaterials),
                            ),
                            OutlinedButton.icon(
                              onPressed: () => context.go('/products'),
                              icon: const Icon(Icons.shopping_bag),
                              label: Text(s.ecoProducts),
                            ),
                            OutlinedButton.icon(
                              onPressed: () => context.go('/calculators'),
                              icon: const Icon(Icons.calculate),
                              label: Text(s.tr('கணிப்பான்கள்', 'Calculators')),
                            ),
                          ],
                        ),
                        if (_quotations.isNotEmpty) ...[
                          const SizedBox(height: 24),
                          Text('Quotations (${_quotations.length})', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                          ..._quotations.map((q) => Card(
                                child: ListTile(
                                  title: Text('${q['listing_title']} • ${q['quantity']} kg @ ₹${q['proposed_price']}'),
                                  subtitle: Text('Status: ${q['status']} • Buyer: ${q['buyer_name']}'),
                                  trailing: (user.role == 'farmer' && q['status'] == 'pending')
                                      ? ElevatedButton(onPressed: () => _acceptQuotation(q['id']), child: const Text('Accept'))
                                      : null,
                                ),
                              )),
                        ],
                        if (_rawOrders.isNotEmpty) ...[
                          const SizedBox(height: 20),
                          Text('Raw Material Orders (${_rawOrders.length})', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                          ..._rawOrders.map((o) => Card(
                                child: ListTile(
                                  title: Text('${o['listing_title']} • ₹${o['total_amount']}'),
                                  subtitle: Text('Status: ${o['order_status']} • Qty: ${o['quantity']} kg'),
                                  trailing: (o['order_status'] != 'delivered' && o['order_status'] != 'cancelled')
                                      ? OutlinedButton(onPressed: () => _markOrderDelivered(o['id']), child: const Text('Mark Delivered'))
                                      : null,
                                ),
                              )),
                        ],
                        if (user.role == 'manufacturer') ...[
                          const SizedBox(height: 20),
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text('Inventory Lots (${_inventory.length})', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                              ElevatedButton.icon(
                                onPressed: _createQuickBatch,
                                icon: const Icon(Icons.add),
                                label: const Text('Create Batch from First Lot'),
                              ),
                            ],
                          ),
                          ..._inventory.map((lot) => Card(
                                child: ListTile(
                                  title: Text('${lot['lot_code']} • ${lot['category_name_en']}'),
                                  subtitle: Text('Available: ${lot['available_quantity']} / ${lot['initial_quantity']} ${lot['unit']}'),
                                ),
                              )),
                          const SizedBox(height: 12),
                          Text('Production Batches (${_batches.length})', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                          ..._batches.map((b) => Card(
                                child: ListTile(
                                  title: Text(b['batch_number'].toString()),
                                  subtitle: Text(b['output_description'].toString()),
                                  trailing: TextButton(
                                    onPressed: () => context.go('/trace/${b['batch_number']}?type=batch'),
                                    child: const Text('QR Trace'),
                                  ),
                                ),
                              )),
                        ],
                        if (user.role == 'admin' && _pendingVerifications.isNotEmpty) ...[
                          const SizedBox(height: 20),
                          Text('Pending Verifications (${_pendingVerifications.length})', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                          ..._pendingVerifications.map((u) => Card(
                                child: ListTile(
                                  title: Text(u['profile']?['full_name'] ?? u['phone']),
                                  subtitle: Text('${u['role']} • ${u['profile']?['district'] ?? ''}'),
                                  trailing: Wrap(
                                    spacing: 8,
                                    children: [
                                      ElevatedButton(onPressed: () => _reviewUser(u['id'], 'verified'), child: const Text('Approve')),
                                      OutlinedButton(onPressed: () => _reviewUser(u['id'], 'rejected'), child: const Text('Reject')),
                                    ],
                                  ),
                                ),
                              )),
                        ],
                        if (_customerOrders.isNotEmpty) ...[
                          const SizedBox(height: 20),
                          Text('Orders (${_customerOrders.length})', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
                          ..._customerOrders.map((o) => Card(
                                child: ListTile(
                                  title: Text('${o['order_number']} • ₹${o['total_amount']}'),
                                  subtitle: Text('Payment: ${o['payment_status']} • Order: ${o['order_status']}'),
                                ),
                              )),
                        ],
                      ],
                    ),
                  ),
          ),
        ],
      ),
    );
  }
}
