import 'dart:convert';
import 'package:crypto/crypto.dart' as crypto;
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../providers/app_providers.dart';

class CartCheckoutScreen extends ConsumerStatefulWidget {
  const CartCheckoutScreen({super.key});

  @override
  ConsumerState<CartCheckoutScreen> createState() => _CartCheckoutScreenState();
}

class _CartCheckoutScreenState extends ConsumerState<CartCheckoutScreen> {
  Map<String, dynamic>? _cart;
  bool _loading = true;
  final _nameCtrl = TextEditingController(text: 'Priya Dharshini');
  final _phoneCtrl = TextEditingController(text: '+919840000501');
  final _addrCtrl = TextEditingController(text: '12 DB Road, RS Puram');
  final _cityCtrl = TextEditingController(text: 'Coimbatore');
  final _pinCtrl = TextEditingController(text: '641002');

  @override
  void initState() {
    super.initState();
    _loadCart();
  }

  Future<void> _loadCart() async {
    setState(() => _loading = true);
    try {
      final res = await ref.read(apiClientProvider).dio.get('/cart');
      if (mounted) setState(() => _cart = Map<String, dynamic>.from(res.data));
    } catch (_) {
      if (mounted) setState(() => _cart = null);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _checkout() async {
    final dio = ref.read(apiClientProvider).dio;
    try {
      final orderRes = await dio.post('/checkout', data: {
        'full_name': _nameCtrl.text.trim(),
        'phone': _phoneCtrl.text.trim(),
        'address_line': _addrCtrl.text.trim(),
        'city': _cityCtrl.text.trim(),
        'district': _cityCtrl.text.trim(),
        'pincode': _pinCtrl.text.trim(),
      });
      final orderData = Map<String, dynamic>.from(orderRes.data);
      final rzpOrderId = orderData['razorpay_order_id'].toString();
      const paymentId = 'pay_demo_flutter_001';

      // Note: Real production Razorpay returns razorpay_signature from Razorpay SDK.
      // In clearly-labelled dev demo mode, compute demo HMAC for server-side verification test.
      final key = utf8.encode('dev_demo_razorpay_secret');
      final bytes = utf8.encode('$rzpOrderId|$paymentId');
      final sig = crypto.Hmac(crypto.sha256, key).convert(bytes).toString();

      final verifyRes = await dio.post('/payments/verify', data: {
        'order_id': orderData['order_id'],
        'razorpay_order_id': rzpOrderId,
        'razorpay_payment_id': paymentId,
        'razorpay_signature': sig,
      });

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Order ${verifyRes.data['order_number']}: ${verifyRes.data['message']}')),
        );
        await _loadCart();
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Checkout error: $e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(stringsProvider);
    final items = (_cart?['items'] as List?) ?? [];

    return Scaffold(
      appBar: AppBar(
        title: Text(s.cart),
        leading: IconButton(icon: const Icon(Icons.arrow_back), onPressed: () => context.go('/products')),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _cart == null
              ? Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Text('Please login to view your cart & checkout.'),
                      const SizedBox(height: 10),
                      ElevatedButton(onPressed: () => context.go('/auth'), child: Text(s.login)),
                    ],
                  ),
                )
              : SingleChildScrollView(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      if (items.isEmpty)
                        const Card(child: Padding(padding: EdgeInsets.all(24), child: Text('Your cart is empty.')))
                      else ...[
                        ...items.map((it) => Card(
                              child: ListTile(
                                title: Text(it['product_name'].toString()),
                                subtitle: Text('Qty: ${it['quantity']} × ₹${it['unit_price']}'),
                                trailing: Text('₹${it['line_total']}', style: const TextStyle(fontWeight: FontWeight.bold)),
                              ),
                            )),
                        const SizedBox(height: 12),
                        Card(
                          child: Padding(
                            padding: const EdgeInsets.all(16),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                Text('Subtotal: ₹${_cart!['subtotal']}'),
                                Text('Shipping: ₹${_cart!['shipping_estimate']}'),
                                Text('Total: ₹${_cart!['total']}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                                const SizedBox(height: 12),
                                TextField(controller: _nameCtrl, decoration: const InputDecoration(labelText: 'Full Name')),
                                const SizedBox(height: 8),
                                TextField(controller: _phoneCtrl, decoration: const InputDecoration(labelText: 'Phone')),
                                const SizedBox(height: 8),
                                TextField(controller: _addrCtrl, decoration: const InputDecoration(labelText: 'Address')),
                                const SizedBox(height: 8),
                                Row(
                                  children: [
                                    Expanded(child: TextField(controller: _cityCtrl, decoration: const InputDecoration(labelText: 'City/District'))),
                                    const SizedBox(width: 8),
                                    Expanded(child: TextField(controller: _pinCtrl, decoration: const InputDecoration(labelText: 'Pincode'))),
                                  ],
                                ),
                                const SizedBox(height: 14),
                                ElevatedButton.icon(
                                  onPressed: _checkout,
                                  icon: const Icon(Icons.verified_user),
                                  label: const Text('Pay via Razorpay Test / Verify'),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
    );
  }
}
