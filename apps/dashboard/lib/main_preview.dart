// Explicit synthetic preview target. Never selected as a production fallback.
import 'package:flutter/material.dart';

import 'dashboard_app.dart';

void main() {
  runApp(const DashboardApp.synthetic(locale: Locale('en')));
}
