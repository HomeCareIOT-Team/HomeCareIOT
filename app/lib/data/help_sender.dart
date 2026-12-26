import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';

import '../models/home_status.dart';
import 'raaey_service.dart';

/// Gets Mom's request for help to the backend, however long it takes.
///
/// The request is written to the phone before it is sent, so closing the app or
/// a dead battery doesn't lose it. Every attempt carries the same ID, so the
/// backend counts it once.
class HelpSender {
  HelpSender({required this.send, required this.onProgress, this.delays = const [1, 2, 4, 8, 15]});

  final Future<CareAlert> Function(String eventId, DateTime occurredAt) send;
  final void Function(HelpStatus status, CareAlert? alert) onProgress;

  /// Seconds to wait before each new attempt; the last one repeats.
  final List<int> delays;

  static const _key = 'raaey.pendingHelp';

  ({String id, DateTime at})? _pending;
  bool _sending = false;
  bool _stopped = false;
  Completer<void>? _waiting;

  Future<void> ask() async {
    if (_pending == null) {
      _pending = (id: const Uuid().v4(), at: DateTime.now().toUtc());
      onProgress(HelpStatus.sending, null);
      await _save();
    }
    _start();
  }

  /// Carries on with a request that wasn't delivered before the app closed.
  Future<void> resume() async {
    if (_pending == null) {
      try {
        final saved = (await SharedPreferences.getInstance()).getString(_key);
        if (saved == null || _pending != null) return;
        final json = jsonDecode(saved) as Map<String, dynamic>;
        _pending = (id: json['id'] as String, at: DateTime.parse(json['at'] as String));
        onProgress(HelpStatus.sending, null);
      } on Object {
        return;
      }
    }
    _start();
  }

  void _start() {
    _wake();
    if (!_sending) unawaited(_loop());
  }

  void _wake() {
    if (_waiting?.isCompleted == false) _waiting!.complete();
  }

  Future<void> _loop() async {
    _sending = true;
    var failures = 0;
    while (_pending != null && !_stopped) {
      final request = _pending!;
      try {
        final alert = await send(request.id, request.at);
        _pending = null;
        await _save();
        if (!_stopped) onProgress(HelpStatus.delivered, alert);
        failures = 0;
        continue; // She may have asked again in the meantime.
      } on Object catch (e) {
        if (_stopped) break;
        if (e is ServiceException && e.problem == ServiceProblem.signedOut) {
          await clear();
          break;
        }
        onProgress(HelpStatus.retrying, null);
      }
      final waiting = _waiting = Completer<void>();
      final timer = Timer(Duration(seconds: delays[min(failures++, delays.length - 1)]), _wake);
      await waiting.future;
      timer.cancel();
    }
    _sending = false;
  }

  Future<void> clear() async {
    _pending = null;
    await _save();
    onProgress(HelpStatus.none, null);
  }

  Future<void> _save() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final request = _pending;
      if (request == null) {
        await prefs.remove(_key);
      } else {
        await prefs.setString(
          _key,
          jsonEncode({'id': request.id, 'at': request.at.toIso8601String()}),
        );
      }
    } on Object {
      // Sending matters more than remembering.
    }
  }

  void dispose() {
    _stopped = true;
    _wake();
  }
}
