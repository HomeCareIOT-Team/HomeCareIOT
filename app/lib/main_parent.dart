import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'app.dart';
import 'models/care_models.dart';

/// The parent's simple app: clock, medicine reminders, call and "I need help".
void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  runApp(const RaaeyApp(mode: AppMode.parent));
}
