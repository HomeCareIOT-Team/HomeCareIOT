import 'package:flutter/foundation.dart';

import '../models/care_models.dart';
import 'api_client.dart';
import 'api_service.dart';
import 'app_config.dart';
import 'local_settings.dart';
import 'phone_sign_in.dart';
import 'raaey_service.dart';
import 'sample_service.dart';
import 'secret_store.dart';

/// The service this build was made for, and whether this phone can go straight
/// to its home screen.
Future<(RaaeyService, bool ready)> startService(AppMode mode) async {
  final before = mode == AppMode.parent
      ? await LocalSettings.loadLinked()
      : await LocalSettings.loadSignedIn();
  final backend = AppConfig.backend;
  if (backend == null) {
    debugPrint('Raaey is running on sample data: no RAAEY_API_URL was given.');
    return (SampleRaaeyService(), before);
  }
  final service = ApiRaaeyService(
    mode: mode,
    api: ApiClient(backend, PhoneSecretStore()),
    phoneSignIn: FirebasePhoneSignIn(),
  );
  var known = false;
  try {
    known = await service.restore();
  } on Object {
    // The phone lost its keys, e.g. after a restore from a backup.
  }
  return (service, before && known);
}
