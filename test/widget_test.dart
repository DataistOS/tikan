// test/widget_test.dart
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tikan/main.dart';
import 'package:tikan/models/tikan_card.dart';
import 'package:tikan/screens/card_home_screen.dart';

void main() {
  testWidgets('renders customer card and balance', (WidgetTester tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: CardHomeScreen(fallbackCards: TikanCard.sampleCards),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text('Tikan Standard'), findsOneWidget);
    expect(find.text('1,250,000 IRR'), findsOneWidget);
    expect(TikanApp, isNotNull);
  });
}
