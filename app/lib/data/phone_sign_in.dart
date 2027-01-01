import 'dart:async';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/foundation.dart';

import 'app_config.dart';
import 'raaey_service.dart';
import 'recaptcha_badge.dart';

/// Proves that the caregiver owns a mobile number.
abstract class PhoneSignIn {
  /// Texts a code to [phone] ("+201012345678"). Returns the proof straight away
  /// when the phone could prove the number without one, otherwise null.
  Future<String?> sendCode(String phone);

  /// Trades the texted code for the proof the backend checks.
  Future<String> confirm(String code);
}

/// Firebase sends the text and checks the code. It is used only for that:
/// afterwards the app uses the backend's own tokens.
class FirebasePhoneSignIn implements PhoneSignIn {
  Future<FirebaseAuth>? _starting;
  String? _verificationId;
  int? _resendToken;
  ConfirmationResult? _webConfirmation;

  Future<FirebaseAuth> _start() => _starting ??= () async {
        await Firebase.initializeApp(
          options: const FirebaseOptions(
            apiKey: AppConfig.firebaseApiKey,
            appId: AppConfig.firebaseAppId,
            messagingSenderId: AppConfig.firebaseSenderId,
            projectId: AppConfig.firebaseProjectId,
            authDomain: AppConfig.firebaseAuthDomain,
          ),
        );
        return FirebaseAuth.instance;
      }();

  @override
  Future<String?> sendCode(String phone) => _guard(() async {
        if (AppConfig.firebaseApiKey.isEmpty) {
          debugPrint('Sign-in needs the FIREBASE_ settings. See config.example.json.');
          throw const ServiceException(ServiceProblem.failed);
        }
        final auth = await _start();
        if (kIsWeb) {
          hideRecaptchaBadge();
          _webConfirmation = await auth.signInWithPhoneNumber(phone);
          return null;
        }
        final sent = Completer<PhoneAuthCredential?>();
        await auth.verifyPhoneNumber(
          phoneNumber: phone,
          forceResendingToken: _resendToken,
          verificationCompleted: (credential) {
            if (!sent.isCompleted) sent.complete(credential);
          },
          verificationFailed: (error) {
            if (!sent.isCompleted) sent.completeError(error);
          },
          codeSent: (id, resendToken) {
            _verificationId = id;
            _resendToken = resendToken;
            if (!sent.isCompleted) sent.complete(null);
          },
          codeAutoRetrievalTimeout: (id) => _verificationId = id,
        );
        final credential = await sent.future.timeout(const Duration(seconds: 60));
        return credential == null ? null : _proof(auth, await auth.signInWithCredential(credential));
      });

  @override
  Future<String> confirm(String code) => _guard(() async {
        final auth = await _start();
        final result = kIsWeb
            ? await _webConfirmation!.confirm(code)
            : await auth.signInWithCredential(
                PhoneAuthProvider.credential(verificationId: _verificationId!, smsCode: code),
              );
        return _proof(auth, result);
      });

  Future<String> _proof(FirebaseAuth auth, UserCredential result) async {
    final proof = await result.user!.getIdToken();
    await auth.signOut();
    return proof!;
  }

  Future<T> _guard<T>(Future<T> Function() action) async {
    try {
      return await action();
    } on FirebaseAuthException catch (e) {
      // The code only: the message can contain the phone number.
      debugPrint('Firebase sign-in: ${e.code}');
      throw ServiceException(problemFor(e.code));
    } on TimeoutException {
      throw const ServiceException(ServiceProblem.offline);
    }
  }

  static ServiceProblem problemFor(String code) => switch (code) {
        'invalid-verification-code' ||
        'session-expired' ||
        'code-expired' =>
          ServiceProblem.wrongCode,
        'too-many-requests' || 'quota-exceeded' => ServiceProblem.tooManyTries,
        'network-request-failed' => ServiceProblem.offline,
        _ => ServiceProblem.failed,
      };
}
