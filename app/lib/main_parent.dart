import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'app.dart';
import 'data/local_settings.dart';
import 'data/start.dart';
import 'models/care_models.dart';
import 'state/app_state.dart';

/// The parent's simple app: clock, medicine reminders, call and "I need help".
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  final locale = await LocalSettings.loadLocale();
  final (service, linked) = await startService(AppMode.parent);
  runApp(RaaeyApp(mode: AppMode.parent, state: AppState(mode: AppMode.parent, locale: locale ?? const Locale('ar'), service: service, linked: linked)));
}
