import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:crop_to_cash/core/theme.dart';
import 'package:crop_to_cash/localization/strings.dart';
import 'package:crop_to_cash/providers/app_providers.dart';

void main() {
  test('AppStrings defaults to Tamil and switches to English cleanly', () {
    const ta = AppStrings('ta');
    expect(ta.isTamil, true);
    expect(ta.tagline, 'ஒவ்வொரு பயிர் கழிவிலும் ஒரு புதிய வருமானம்.');

    const en = AppStrings('en');
    expect(en.isTamil, false);
    expect(en.tagline, 'Turn Every Crop into an Opportunity.');
  });

  testWidgets('ThemeModeNotifier toggles light and dark themes', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        child: Consumer(
          builder: (context, ref, _) {
            final mode = ref.watch(themeModeProvider);
            return MaterialApp(
              theme: AppTheme.light(),
              darkTheme: AppTheme.dark(),
              themeMode: mode,
              home: Scaffold(
                body: Center(
                  child: ElevatedButton(
                    onPressed: () => ref.read(themeModeProvider.notifier).toggle(),
                    child: Text(mode == ThemeMode.light ? 'Light' : 'Dark'),
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );

    expect(find.text('Light'), findsOneWidget);
    await tester.tap(find.text('Light'));
    await tester.pumpAndSettle();
    expect(find.text('Dark'), findsOneWidget);
  });
}
