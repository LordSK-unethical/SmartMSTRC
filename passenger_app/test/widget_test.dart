import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:passenger_app/shared/widgets/common_widgets.dart';

void main() {
  testWidgets('ErrorView renders and retry works', (tester) async {
    var retried = false;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: ErrorView(message: 'Boom', onRetry: () => retried = true))));
    expect(find.text('Boom'), findsOneWidget);
    await tester.tap(find.text('Retry'));
    expect(retried, isTrue);
  });

  testWidgets('EmptyView renders', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: EmptyView(title: 'Nothing', message: 'Empty here'))));
    expect(find.text('Nothing'), findsOneWidget);
    expect(find.text('Empty here'), findsOneWidget);
  });
}
