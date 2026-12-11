import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../features/auth/auth_screen.dart';
import '../features/auth/landing_screen.dart';
import '../features/cart/cart_checkout_screen.dart';
import '../features/farmer/calculators_screen.dart';
import '../features/farmer/dashboard_hub_screen.dart';
import '../features/marketplace/raw_marketplace_screen.dart';
import '../features/products/products_marketplace_screen.dart';
import '../features/scanner/ai_scanner_screen.dart';
import '../features/traceability/traceability_screen.dart';

final GoRouter appRouter = GoRouter(
  initialLocation: '/',
  routes: [
    GoRoute(path: '/', builder: (_, __) => const LandingScreen()),
    GoRoute(path: '/auth', builder: (_, __) => const AuthScreen()),
    GoRoute(path: '/dashboard', builder: (_, __) => const DashboardHubScreen()),
    GoRoute(path: '/scanner', builder: (_, __) => const AIScannerScreen()),
    GoRoute(path: '/materials', builder: (_, __) => const RawMarketplaceScreen()),
    GoRoute(path: '/products', builder: (_, __) => const ProductsMarketplaceScreen()),
    GoRoute(path: '/cart', builder: (_, __) => const CartCheckoutScreen()),
    GoRoute(path: '/calculators', builder: (_, __) => const CalculatorsScreen()),
    GoRoute(
      path: '/trace/:batchOrProductId',
      builder: (context, state) {
        final id = state.pathParameters['batchOrProductId'] ?? '';
        final byBatch = state.uri.queryParameters['type'] == 'batch';
        return TraceabilityScreen(identifier: id, byBatchNumber: byBatch);
      },
    ),
  ],
  errorBuilder: (context, state) => Scaffold(
    body: Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.eco_outlined, size: 52),
          const SizedBox(height: 12),
          Text('Page not found: ${state.uri}'),
          const SizedBox(height: 12),
          ElevatedButton(onPressed: () => context.go('/'), child: const Text('Go Home')),
        ],
      ),
    ),
  ),
);
