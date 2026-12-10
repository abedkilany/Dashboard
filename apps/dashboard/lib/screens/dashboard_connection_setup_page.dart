import 'package:flutter/material.dart';

import '../l10n/generated/app_localizations.dart';
import 'product_dashboard_page.dart';

/// Fail-closed setup screen. A runtime sign-in callback enables token entry;
/// without it the legacy unavailable explanation remains visible.
class DashboardConnectionSetupPage extends StatefulWidget {
  const DashboardConnectionSetupPage({
    required this.serverOrigin,
    required this.dashboardId,
    this.onSignIn,
    super.key,
  });

  final String serverOrigin;
  final String dashboardId;
  final Future<void> Function(String origin, String token)? onSignIn;

  @override
  State<DashboardConnectionSetupPage> createState() =>
      _DashboardConnectionSetupPageState();
}

class _DashboardConnectionSetupPageState
    extends State<DashboardConnectionSetupPage> {
  late final TextEditingController _originController =
      TextEditingController(text: widget.serverOrigin);
  final TextEditingController _tokenController = TextEditingController();
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();
  String? _messageKey;
  bool _busy = false;

  @override
  void dispose() {
    _originController.dispose();
    _tokenController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final strings = AppLocalizations.of(context);
    final signIn = widget.onSignIn;
    return Scaffold(
      appBar: AppBar(title: Text(strings.appTitle)),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 720),
            child: Form(
              key: _formKey,
              child: ListView(
                shrinkWrap: true,
                padding: const EdgeInsetsDirectional.all(24),
                children: [
                  Semantics(
                    header: true,
                    child: Text(
                      strings.connectionSetupHeading,
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(strings.connectionSetupBody),
                  const SizedBox(height: 24),
                  TextFormField(
                    controller: _originController,
                    keyboardType: TextInputType.url,
                    autocorrect: false,
                    enableSuggestions: false,
                    textDirection: TextDirection.ltr,
                    decoration: InputDecoration(
                      labelText: strings.connectionServerOrigin,
                      hintText: strings.connectionOriginMissing,
                    ),
                    validator: signIn == null ? null : (value) =>
                        value == null || value.trim().isEmpty
                            ? strings.connectionOriginMissing
                            : null,
                  ),
                  if (signIn != null) ...[
                    const SizedBox(height: 16),
                    TextFormField(
                      controller: _tokenController,
                      obscureText: true,
                      autocorrect: false,
                      enableSuggestions: false,
                      autofillHints: const [AutofillHints.password],
                      decoration: InputDecoration(
                        labelText: strings.sessionTokenLabel,
                        helperText: strings.sessionTokenHint,
                      ),
                      validator: (value) => value == null || value.trim().isEmpty
                          ? strings.sessionTokenHint
                          : null,
                    ),
                    const SizedBox(height: 20),
                    FilledButton.icon(
                      onPressed: _busy ? null : _submit,
                      icon: _busy
                          ? const SizedBox.square(
                              dimension: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.lock_open),
                      label: Text(strings.sessionSignIn),
                    ),
                    if (_messageKey != null) ...[
                      const SizedBox(height: 12),
                      Semantics(liveRegion: true, child: Text(_message(strings))),
                    ],
                  ] else ...[
                    const SizedBox(height: 20),
                    Text(strings.connectionSessionMissing),
                    const SizedBox(height: 12),
                    SelectableText(
                      _originController.text.trim().isEmpty
                          ? strings.connectionOriginMissing
                          : _originController.text.trim(),
                      textDirection: TextDirection.ltr,
                    ),
                    const SizedBox(height: 20),
                    Align(
                      alignment: AlignmentDirectional.centerStart,
                      child: TextButton.icon(
                        onPressed: () {
                          Navigator.of(context).push(MaterialPageRoute<void>(
                            builder: (_) => ProductDashboardPage(
                              gateway: const UnconfiguredDashboardScreenGateway(),
                              dashboardId: widget.dashboardId,
                            ),
                          ));
                        },
                        icon: const Icon(Icons.dashboard_outlined),
                        label: Text(strings.connectionOpenDashboard),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    final signIn = widget.onSignIn;
    if (signIn == null) return;
    setState(() {
      _busy = true;
      _messageKey = null;
    });
    try {
      await signIn(_originController.text.trim(), _tokenController.text);
      _tokenController.clear();
    } on DashboardGatewayException catch (error) {
      _messageKey = error.messageKey;
    } catch (_) {
      _messageKey = 'sessionSignInDenied';
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  String _message(AppLocalizations strings) => switch (_messageKey) {
        'sessionOriginInvalid' => strings.sessionOriginInvalid,
        _ => strings.sessionSignInDenied,
      };
}
