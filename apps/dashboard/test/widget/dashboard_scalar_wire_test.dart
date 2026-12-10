import 'package:flutter_test/flutter_test.dart';
import 'package:dashboard/widgets/dashboard_visualizations.dart';

void main() {
  test('tagged scalar decoding preserves each JSON scalar kind', () {
    expect(dashboardScalarFromWire({'\$scalar': 'boolean', 'value': false}), isFalse);
    expect(dashboardScalarFromWire({'\$scalar': 'integer', 'value': 12}), 12);
    expect(dashboardScalarFromWire({'\$scalar': 'float', 'value': 12.5}), 12.5);
    expect(
      dashboardScalarFromWire({'\$scalar': 'decimal', 'value': '12345678901234567890.001'}),
      isA<DashboardDecimalValue>().having((value) => value.text, 'exact text', '12345678901234567890.001'),
    );
    expect(dashboardScalarFromWire({'\$scalar': 'text', 'value': '12.5'}), '12.5');
    expect(dashboardScalarFromWire({'\$scalar': 'date', 'value': '2026-12-06'}), isA<DashboardDateValue>());
    expect(
      dashboardScalarFromWire({'\$scalar': 'datetime', 'value': '2026-12-06T12:30:00Z'}),
      isA<DashboardDateTimeValue>(),
    );
  });

  test('decimal chart projection is finite and does not turn underflow into zero', () {
    expect(DashboardDecimalValue('12.50').chartCoordinate, 12.5);
    expect(DashboardDecimalValue('0').chartCoordinate, 0);
    expect(DashboardDecimalValue('0.000e-10000').chartCoordinate, 0);
    expect(DashboardDecimalValue('1e-10000').chartCoordinate, isNull);
    expect(DashboardDecimalValue('1e10000').chartCoordinate, isNull);
  });

  test('malformed and untagged scalar JSON is rejected', () {
    expect(
      () => dashboardScalarFromWire({'\$scalar': 'decimal', 'value': '12.5', 'tenant': 'x'}),
      throwsArgumentError,
    );
    expect(
      () => dashboardScalarFromWire({'\$scalar': 'integer', 'value': '12'}),
      throwsArgumentError,
    );
    expect(
      () => dashboardScalarFromWire({'\$scalar': 'float', 'value': double.infinity}),
      throwsArgumentError,
    );
    expect(() => DashboardDateValue('2026-02-30'), throwsArgumentError);
    expect(() => dashboardScalarFromWire('12.5'), throwsArgumentError);
  });
}
