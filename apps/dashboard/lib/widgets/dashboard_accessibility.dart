import 'package:flutter/material.dart';
import 'package:intl/intl.dart' as intl;

/// A keyboard-traversable, semantically grouped dashboard visualization.
///
/// The parent node exposes a localized title and concise value/status while
/// child nodes remain available for assistive-technology exploration.
class DashboardAccessibilityRegion extends StatefulWidget {
  const DashboardAccessibilityRegion({
    required this.label,
    required this.value,
    required this.child,
    this.hint,
    this.liveRegion = false,
    super.key,
  });

  final String label;
  final String value;
  final String? hint;
  final Widget child;
  final bool liveRegion;

  @override
  State<DashboardAccessibilityRegion> createState() =>
      _DashboardAccessibilityRegionState();
}

class _DashboardAccessibilityRegionState
    extends State<DashboardAccessibilityRegion> {
  late final FocusNode _focusNode = FocusNode(
    debugLabel: 'dashboard-accessibility-region',
  );
  bool _showFocusHighlight = false;

  @override
  void dispose() {
    _focusNode.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final focusColor = Theme.of(context).colorScheme.primary;
    return FocusableActionDetector(
      focusNode: _focusNode,
      onShowFocusHighlight: (show) {
        if (_showFocusHighlight != show) {
          setState(() => _showFocusHighlight = show);
        }
      },
      child: Semantics(
        container: true,
        explicitChildNodes: true,
        focusable: true,
        focused: _focusNode.hasFocus,
        label: widget.label,
        value: widget.value,
        hint: widget.hint,
        liveRegion: widget.liveRegion,
        child: DecoratedBox(
          decoration: BoxDecoration(
            border: Border.all(
              color: _showFocusHighlight ? focusColor : Colors.transparent,
              width: 2,
            ),
            borderRadius: BorderRadius.circular(12),
          ),
          child: widget.child,
        ),
      ),
    );
  }
}

/// Formatting helpers that receive the active locale instead of relying on a
/// process-wide default or embedding locale-specific presentation strings.
class DashboardLocaleFormatters {
  DashboardLocaleFormatters(Locale locale)
    : _localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String _localeName;

  String number(num value) =>
      intl.NumberFormat.decimalPattern(_localeName).format(value);

  String currency(num value, {required String currencyCode}) =>
      intl.NumberFormat.currency(
        locale: _localeName,
        name: currencyCode,
      ).format(value);

  String date(DateTime value) =>
      intl.DateFormat.yMMMd(_localeName).format(value);

  String dateTime(DateTime value) =>
      intl.DateFormat.yMMMd(_localeName).add_jm().format(value);
}
