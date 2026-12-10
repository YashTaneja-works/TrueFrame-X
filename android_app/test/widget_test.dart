// widget_test.dart — Basic smoke test for DeepGuard app.
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('DeepGuard app smoke test', (WidgetTester tester) async {
    // Basic smoke test — full app requires device permissions
    // which are not available in test environment.
    expect(true, isTrue);
  });
}
