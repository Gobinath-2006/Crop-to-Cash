import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme.dart';
import '../../providers/app_providers.dart';
import '../../widgets/common_widgets.dart';

class LandingScreen extends ConsumerStatefulWidget {
  const LandingScreen({super.key});

  @override
  ConsumerState<LandingScreen> createState() => _LandingScreenState();
}

class _LandingScreenState extends ConsumerState<LandingScreen> {
  Map<String, dynamic> _impact = {
    'waste_recycled_kg': 2000,
    'farmers_connected': 10,
    'products_created': 10,
    'business_partners': 10,
  };

  final _scrollController = ScrollController();
  final _howItWorksKey = GlobalKey();
  final _aboutKey = GlobalKey();

  @override
  void initState() {
    super.initState();
    _fetchImpact();
  }

  Future<void> _fetchImpact() async {
    try {
      final res = await ref.read(apiClientProvider).dio.get('/analytics/impact');
      if (mounted && res.data is Map) {
        setState(() => _impact = Map<String, dynamic>.from(res.data));
      }
    } catch (_) {
      // Keep fallback sample metrics when offline
    }
  }

  void _scrollTo(GlobalKey key) {
    final ctx = key.currentContext;
    if (ctx != null) {
      Scrollable.ensureVisible(ctx, duration: const Duration(milliseconds: 500));
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(stringsProvider);
    final isWide = MediaQuery.of(context).size.width > 880;

    return Scaffold(
      appBar: AppBar(
        titleSpacing: 16,
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: AppColors.deepPaddyGreen,
                borderRadius: BorderRadius.circular(12),
              ),
              child: const Icon(Icons.eco, color: AppColors.turmericGold, size: 22),
            ),
            const SizedBox(width: 10),
            Text(s.appTitle, style: const TextStyle(fontWeight: FontWeight.bold)),
            if (isWide) ...[
              const SizedBox(width: 24),
              TextButton(onPressed: () => _scrollController.animateTo(0, duration: const Duration(milliseconds: 400), curve: Curves.easeOut), child: Text(s.tr('முகப்பு', 'Home'))),
              TextButton(onPressed: () => context.go('/materials'), child: Text(s.rawMaterials)),
              TextButton(onPressed: () => context.go('/products'), child: Text(s.ecoProducts)),
              TextButton(onPressed: () => _scrollTo(_howItWorksKey), child: Text(s.howItWorks)),
              TextButton(onPressed: () => _scrollTo(_aboutKey), child: Text(s.aboutUs)),
            ],
          ],
        ),
        actions: const [BrandHeaderActions()],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => context.go('/scanner'),
        backgroundColor: AppColors.turmericGold,
        foregroundColor: AppColors.deepPaddyGreen,
        icon: const Icon(Icons.qr_code_scanner),
        label: Text(s.tr('AI ஸ்கேன்', 'AI Scan')),
      ),
      body: SingleChildScrollView(
        controller: _scrollController,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Hero Section
            Container(
              padding: EdgeInsets.symmetric(horizontal: isWide ? 64 : 20, vertical: 48),
              decoration: const BoxDecoration(
                gradient: LinearGradient(
                  colors: [AppColors.deepPaddyGreen, AppColors.forestGreen],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    decoration: BoxDecoration(
                      color: AppColors.turmericGold.withValues(alpha: 0.2),
                      borderRadius: BorderRadius.circular(24),
                    ),
                    child: Text(
                      s.tagline,
                      style: const TextStyle(color: AppColors.turmericGold, fontWeight: FontWeight.w600),
                    ),
                  ),
                  const SizedBox(height: 18),
                  Text(
                    s.heroHeading,
                    style: Theme.of(context).textTheme.displaySmall?.copyWith(
                          color: Colors.white,
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    s.heroSubheading,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(color: AppColors.freshMint),
                  ),
                  const SizedBox(height: 28),
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    children: [
                      ElevatedButton.icon(
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppColors.turmericGold,
                          foregroundColor: AppColors.deepPaddyGreen,
                        ),
                        onPressed: () => context.go('/materials'),
                        icon: const Icon(Icons.storefront),
                        label: Text(s.exploreMarketplace),
                      ),
                      OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(
                          foregroundColor: Colors.white,
                          side: const BorderSide(color: Colors.white70),
                        ),
                        onPressed: () => context.go('/auth'),
                        icon: const Icon(Icons.agriculture),
                        label: Text(s.startSelling),
                      ),
                      OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(
                          foregroundColor: AppColors.turmericGold,
                          side: const BorderSide(color: AppColors.turmericGold),
                        ),
                        onPressed: () => context.go('/scanner'),
                        icon: const Icon(Icons.camera_alt),
                        label: Text(s.scanWaste),
                      ),
                    ],
                  ),
                ],
              ),
            ),

            // Animated Impact Counters
            Padding(
              padding: EdgeInsets.symmetric(horizontal: isWide ? 64 : 16, vertical: 28),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    s.tr('தற்போதைய தாக்கம் (மாதிரி தரவு)', 'Live Platform Impact (Includes Sample Data)'),
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 14),
                  GridView.count(
                    crossAxisCount: isWide ? 4 : 2,
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    mainAxisSpacing: 12,
                    crossAxisSpacing: 12,
                    childAspectRatio: isWide ? 1.5 : 1.25,
                    children: [
                      StatMetricCard(
                        title: s.tr('மறுசுழற்சி கழிவு (kg)', 'Waste Recycled (kg)'),
                        value: '${_impact['waste_recycled_kg'] ?? 0}',
                        icon: Icons.recycling,
                      ),
                      StatMetricCard(
                        title: s.tr('விவசாயிகள்', 'Farmers Connected'),
                        value: '${_impact['farmers_connected'] ?? 0}',
                        icon: Icons.people,
                        accent: AppColors.forestGreen,
                      ),
                      StatMetricCard(
                        title: s.tr('பசுமைப் பொருட்கள்', 'Products Created'),
                        value: '${_impact['products_created'] ?? 0}',
                        icon: Icons.inventory_2,
                        accent: AppColors.turmericGold,
                      ),
                      StatMetricCard(
                        title: s.tr('வணிகக் கூட்டாளர்கள்', 'Business Partners'),
                        value: '${_impact['business_partners'] ?? 0}',
                        icon: Icons.business,
                      ),
                    ],
                  ),
                ],
              ),
            ),

            // How It Works + Feature Sections
            Padding(
              key: _howItWorksKey,
              padding: EdgeInsets.symmetric(horizontal: isWide ? 64 : 16, vertical: 16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(s.howItWorks, style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 14),
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    children: [
                      _SectionCard(
                        icon: Icons.camera_enhance,
                        title: s.tr('1. AI கழிவு அடையாளம்', '1. AI Waste Identification'),
                        body: s.tr('தேங்காய் நார், சிரட்டை, நெல் உமி போன்ற 8 வகை கழிவுகளை உடனே கண்டறியுங்கள்.',
                            'Scan coconut husk, shell, rice husk, bagasse & more with Gemini Vision.'),
                        onTap: () => context.go('/scanner'),
                      ),
                      _SectionCard(
                        icon: Icons.handshake,
                        title: s.tr('2. நேரடி விலைப்புள்ளி', '2. Sell & Quote Raw Materials'),
                        body: s.tr('தமிழ்நாடு மாவட்டங்களில் உள்ள வாங்குபவர்களிடம் நேரடி விலை பேசுங்கள்.',
                            'Connect farmers directly with verified raw material buyers across Tamil Nadu.'),
                        onTap: () => context.go('/materials'),
                      ),
                      _SectionCard(
                        icon: Icons.precision_manufacturing,
                        title: s.tr('3. பசுமை உற்பத்தி', '3. Manufacture Eco Products'),
                        body: s.tr('தொகுதி வாரியான உற்பத்தி மற்றும் கையிருப்பு மேலாண்மை.',
                            'Track inventory lots into production batches & finished eco products.'),
                        onTap: () => context.go('/products'),
                      ),
                      _SectionCard(
                        icon: Icons.qr_code_2,
                        title: s.tr('4. QR மூலம் முழுப் பயணம்', '4. Trace Your Product'),
                        body: s.tr('பண்ணை முதல் வாடிக்கையாளர் வரை முழு நம்பகத்தன்மை.',
                            'Scan any batch QR passport to view farm-to-delivery traceability.'),
                        onTap: () => context.go('/trace/BATCH-C2C-2026-0001?type=batch'),
                      ),
                    ],
                  ),
                ],
              ),
            ),

            // Tools & Calculators Banner
            Padding(
              padding: EdgeInsets.symmetric(horizontal: isWide ? 64 : 16, vertical: 16),
              child: Card(
                color: AppColors.freshMint,
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Wrap(
                    alignment: WrapAlignment.spaceBetween,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    spacing: 16,
                    runSpacing: 12,
                    children: [
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            s.tr('ஸ்மார்ட் விலை மற்றும் கிராம தாக்கப் பலகை', 'Smart Price Estimator, Earnings & Village Impact Board'),
                            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 17, color: AppColors.deepPaddyGreen),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            s.tr('மாவட்ட வாரியான பசுமை மறுசுழற்சி அளவைப் பாருங்கள்.', 'Explore district-wise agricultural waste recycling and estimated earnings.'),
                            style: const TextStyle(color: AppColors.textPrimary),
                          ),
                        ],
                      ),
                      ElevatedButton.icon(
                        onPressed: () => context.go('/calculators'),
                        icon: const Icon(Icons.calculate),
                        label: Text(s.tr('கணிப்பான்களைத் திற', 'Open Calculators')),
                      ),
                    ],
                  ),
                ),
              ),
            ),

            // Testimonials (clearly marked sample) & FAQ & Footer
            Padding(
              key: _aboutKey,
              padding: EdgeInsets.symmetric(horizontal: isWide ? 64 : 16, vertical: 20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    s.tr('பயனர் கருத்துகள் (மாதிரி உள்ளடக்கம்)', 'Community Voices (Sample Content)'),
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 10),
                  const Card(
                    child: ListTile(
                      leading: CircleAvatar(child: Icon(Icons.person)),
                      title: Text('Muthukumaravel S., Pollachi (Sample Testimonial)'),
                      subtitle: Text('“Instead of burning coconut husks, I listed 1,800 kg and received verified buyer quotations within a day.”'),
                    ),
                  ),
                  const SizedBox(height: 16),
                  ExpansionTile(
                    title: Text(s.tr('அடிக்கடி கேட்கப்படும் கேள்விகள் (FAQ)', 'Frequently Asked Questions')),
                    children: [
                      ListTile(
                        title: const Text('Are AI scanner prices guaranteed?'),
                        subtitle: Text(s.scannerDisclaimer),
                      ),
                      const ListTile(
                        title: Text('How does QR Product Traceability protect farmer privacy?'),
                        subtitle: Text('Public traceability pages only show district/village and batch chain — never phone numbers or private addresses.'),
                      ),
                    ],
                  ),
                ],
              ),
            ),

            Container(
              color: AppColors.deepPaddyGreen,
              padding: const EdgeInsets.all(24),
              child: Column(
                children: [
                  Text(
                    'Crop to Cash • Tamil Nadu Circular Economy Marketplace',
                    style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    s.tagline,
                    style: const TextStyle(color: AppColors.turmericGold),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _SectionCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String body;
  final VoidCallback onTap;

  const _SectionCard({
    required this.icon,
    required this.title,
    required this.body,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 280,
      child: Card(
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(icon, color: AppColors.forestGreen, size: 30),
                const SizedBox(height: 10),
                Text(title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                const SizedBox(height: 6),
                Text(body, style: Theme.of(context).textTheme.bodySmall),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
