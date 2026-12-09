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
  void initState() {
    super.initState();
    _focusNode.addListener(_handleFocusChanged);
  }

  @override
  void dispose() {
    _focusNode.removeListener(_handleFocusChanged);
    _focusNode.dispose();
    super.dispose();
  }

  void _handleFocusChanged() {
    if (mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final focusColor = Theme.of(context).colorScheme.primary;
    return Semantics(
      container: true,
      explicitChildNodes: true,
      focusable: true,
      focused: _focusNode.hasFocus,
      label: widget.label,
      value: widget.value,
      hint: widget.hint,
      liveRegion: widget.liveRegion,
      child: FocusableActionDetector(
        focusNode: _focusNode,
        onShowFocusHighlight: (show) {
          if (_showFocusHighlight != show) {
            setState(() => _showFocusHighlight = show);
          }
        },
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
    : _localeName = _resolveLocaleName(locale);

  final String _localeName;

  static String _resolveLocaleName(Locale locale) {
    final languageTag = intl.Intl.canonicalizedLocale(locale.toString());
    // The pinned intl data ships Arabic number and date symbols for ar_EG,
    // but not the language-only `ar` tag. Keep Arabic formatting localized
    // instead of silently falling back to English symbols.
    if (locale.languageCode == 'ar' && (locale.countryCode?.isEmpty ?? true)) {
      return 'ar_EG';
    }
    return languageTag;
  }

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
