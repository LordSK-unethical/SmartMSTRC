import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:passenger_app/shared/widgets/motion.dart';
import 'package:passenger_app/core/design_system/app_motion.dart';

void main() {
  testWidgets('Reveal renders child and respects reduced motion', (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: MediaQuery(
        data: MediaQueryData(disableAnimations: true),
        child: Reveal(child: Text('Hello')),
      ),
    ));
    expect(find.text('Hello'), findsOneWidget);
    await tester.pumpAndSettle();
    expect(find.text('Hello'), findsOneWidget);
  });

  testWidgets('StaggeredReveal renders child beyond cap', (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: MediaQuery(
        data: MediaQueryData(disableAnimations: true),
        child: StaggeredReveal(index: 20, child: Text('Item')),
      ),
    ));
    expect(find.text('Item'), findsOneWidget);
  });

  test('AppMotion tokens are sane', () {
    expect(AppMotion.fast, const Duration(milliseconds: 180));
    expect(AppMotion.normal, const Duration(milliseconds: 240));
    expect(AppMotion.stagger, const Duration(milliseconds: 40));
  });
}
