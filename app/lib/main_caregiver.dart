import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'app.dart';
import 'models/care_models.dart';

/// The caregiver app: alerts, live view, activity, devices and Mom's routine.
void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  runApp(const RaaeyApp(mode: AppMode.caregiver));
}
