import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'app.dart';
import 'data/local_settings.dart';
import 'data/start.dart';
import 'models/care_models.dart';
import 'state/app_state.dart';

/// The caregiver app: alerts, live view, activity, devices and Mom's routine.
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  final locale = await LocalSettings.loadLocale();
  final (service, signedIn) = await startService(AppMode.caregiver);
  runApp(RaaeyApp(mode: AppMode.caregiver, state: AppState(mode: AppMode.caregiver, locale: locale ?? const Locale('en'), service: service, signedIn: signedIn)));
}
