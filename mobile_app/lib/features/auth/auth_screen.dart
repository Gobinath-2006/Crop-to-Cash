import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme.dart';
import '../../providers/app_providers.dart';

class AuthScreen extends ConsumerStatefulWidget {
  const AuthScreen({super.key});

  @override
  ConsumerState<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends ConsumerState<AuthScreen> {
  final _phoneCtrl = TextEditingController(text: '+919840000101');
  final _otpCtrl = TextEditingController();
  String _selectedRole = 'farmer';
  bool _otpSent = false;
  String? _devOtpHint;
  String? _statusMsg;

  static const _roles = [
    ('farmer', 'Farmer', 'விவசாயி', Icons.agriculture, true),
    ('raw_material_buyer', 'Raw Material Buyer', 'மூலப்பொருள் வாங்குபவர்', Icons.local_shipping, true),
    ('manufacturer', 'Manufacturer', 'உற்பத்தியாளர்', Icons.precision_manufacturing, true),
    ('seller', 'Finished Product Seller', 'விற்பனையாளர்', Icons.storefront, true),
    ('customer', 'Customer', 'வாடிக்கையாளர்', Icons.shopping_bag, true),
    ('admin', 'Admin (Provisioned Only)', 'நிர்வாகி (அனுமதி மட்டும்)', Icons.admin_panel_settings, false),
  ];

  static const _demoAccounts = [
    ('+919840000101', 'Farmer (Muthukumaravel S.)'),
    ('+919840000201', 'Buyer (Cauvery Agro Fibres)'),
    ('+919840000301', 'Manufacturer (Pollachi Coir Works)'),
    ('+919840000401', 'Seller (Pasumai Eco Store)'),
    ('+919840000501', 'Customer (Priya Dharshini)'),
    ('+919000000001', 'Admin (Dev Demo Only)'),
  ];

  Future<void> _sendOtp() async {
    try {
      final res = await ref.read(authProvider.notifier).requestOtp(_phoneCtrl.text.trim());
      if (mounted && res != null) {
        setState(() {
          _otpSent = true;
          _devOtpHint = res['dev_otp_preview']?.toString();
          _statusMsg = res['message']?.toString();
        });
      }
    } catch (e) {
      setState(() => _statusMsg = 'OTP request failed: $e');
    }
  }

  Future<void> _verifyOtp() async {
    final ok = await ref.read(authProvider.notifier).verifyOtp(
          _phoneCtrl.text.trim(),
          _otpCtrl.text.trim(),
          role: _selectedRole,
        );
    if (ok && mounted) {
      context.go('/dashboard');
    } else if (mounted) {
      setState(() => _statusMsg = ref.read(authProvider).error ?? 'Verification failed');
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(stringsProvider);
    final auth = ref.watch(authProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text('${s.appTitle} - ${s.login}'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.go('/'),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 760),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          s.tr('தொலைபேசி எண் மூலம் உள்நுழையவும்', 'Phone OTP Sign Up & Login'),
                          style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 12),
                        TextField(
                          controller: _phoneCtrl,
                          keyboardType: TextInputType.phone,
                          decoration: const InputDecoration(
                            labelText: 'Phone Number (+91...)',
                            prefixIcon: Icon(Icons.phone),
                          ),
                        ),
                        const SizedBox(height: 12),
                        if (_otpSent) ...[
                          TextField(
                            controller: _otpCtrl,
                            keyboardType: TextInputType.number,
                            decoration: InputDecoration(
                              labelText: 'Enter 6-digit OTP',
                              helperText: _devOtpHint != null
                                  ? 'Dev OTP Simulator Preview: $_devOtpHint'
                                  : null,
                              prefixIcon: const Icon(Icons.lock_outline),
                            ),
                          ),
                          const SizedBox(height: 12),
                        ],
                        if (_statusMsg != null)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 10),
                            child: Text(_statusMsg!, style: const TextStyle(color: AppColors.forestGreen)),
                          ),
                        Row(
                          children: [
                            Expanded(
                              child: ElevatedButton(
                                onPressed: auth.loading ? null : (_otpSent ? _verifyOtp : _sendOtp),
                                child: Text(_otpSent ? s.tr('OTP சரிபார்க்க', 'Verify OTP & Continue') : s.tr('OTP பெறுக', 'Send OTP')),
                              ),
                            ),
                            if (_otpSent) ...[
                              const SizedBox(width: 10),
                              TextButton(onPressed: _sendOtp, child: const Text('Resend')),
                            ],
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 20),
                Text(
                  s.tr('உங்கள் பங்கைத் தேர்ந்தெடுக்கவும்', 'Select Your Role'),
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 10,
                  runSpacing: 10,
                  children: _roles.map((r) {
                    final (key, en, ta, icon, selfRegisterable) = r;
                    final selected = _selectedRole == key;
                    return SizedBox(
                      width: 235,
                      child: Card(
                        color: selected ? AppColors.freshMint : null,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(16),
                          side: BorderSide(
                            color: selected ? AppColors.deepPaddyGreen : Colors.transparent,
                            width: 2,
                          ),
                        ),
                        child: ListTile(
                          enabled: selfRegisterable,
                          leading: Icon(icon, color: AppColors.deepPaddyGreen),
                          title: Text(s.isTamil ? ta : en, style: const TextStyle(fontWeight: FontWeight.w600)),
                          subtitle: selfRegisterable ? null : const Text('Admin accounts are provisioned securely'),
                          onTap: selfRegisterable ? () => setState(() => _selectedRole = key) : null,
                        ),
                      ),
                    );
                  }).toList(),
                ),
                const SizedBox(height: 24),
                Card(
                  color: AppColors.freshMint,
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Development-Only Sample Demo Logins',
                          style: TextStyle(fontWeight: FontWeight.bold, color: AppColors.deepPaddyGreen),
                        ),
                        const SizedBox(height: 6),
                        const Text(
                          'Quick sign-in for seeded sample accounts (disabled in production):',
                          style: TextStyle(fontSize: 12),
                        ),
                        const SizedBox(height: 10),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: _demoAccounts.map((acc) {
                            return ActionChip(
                              avatar: const Icon(Icons.login, size: 16),
                              label: Text(acc.$2),
                              onPressed: () async {
                                final ok = await ref.read(authProvider.notifier).demoLogin(acc.$1);
                                if (ok && mounted) context.go('/dashboard');
                              },
                            );
                          }).toList(),
                        ),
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
