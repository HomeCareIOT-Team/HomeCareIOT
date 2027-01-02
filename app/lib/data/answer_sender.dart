import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/care_models.dart';
import 'raaey_service.dart';

/// Gets "I took it" and "Later" to the backend, in order, also when they were
/// pressed without internet or just before the app was closed.
class AnswerSender {
  AnswerSender({required this.send, required this.onSent, this.delays = const [2, 5, 15, 30]});

  final Future<void> Function(RoutineAnswer answer) send;
  final void Function() onSent;

  /// Seconds to wait before each new attempt; the last one repeats.
  final List<int> delays;

  static const _key = 'raaey.pendingAnswers';

  final List<RoutineAnswer> _pending = [];
  Future<void>? _restored;
  bool _sending = false;
  bool _stopped = false;
  Completer<void>? _waiting;

  /// Pressed here, but not known to have arrived.
  List<RoutineAnswer> get pending => List.unmodifiable(_pending);

  Future<void> add(RoutineAnswer answer) async {
    _pending.add(answer);
    await restore();
    await _save();
    _start();
  }

  Future<void> resume() async {
    await restore();
    _start();
  }

  /// Reads what was left from before the app closed.
  Future<void> restore() => _restored ??= _restore();

  Future<void> _restore() async {
    try {
      final saved = (await SharedPreferences.getInstance()).getString(_key);
      if (saved == null) return;
      _pending.insertAll(0, [
        for (final json in jsonDecode(saved) as List<dynamic>)
          RoutineAnswer.fromJson(json as Map<String, dynamic>),
      ]);
    } on Object {
      // Nothing readable to carry on with.
    }
  }

  void _start() {
    if (_waiting?.isCompleted == false) _waiting!.complete();
    if (!_sending) unawaited(_loop());
  }

  Future<void> _loop() async {
    _sending = true;
    var failures = 0;
    while (_pending.isNotEmpty && !_stopped) {
      final answer = _pending.first;
      try {
        await send(answer);
      } on Object catch (e) {
        if (_stopped) break;
        final problem = e is ServiceException ? e.problem : ServiceProblem.failed;
        if (problem == ServiceProblem.signedOut) {
          _pending.clear();
          await _save();
          break;
        }
        // Refused for good, so sending it again would never help.
        if (problem != ServiceProblem.refused) {
          final waiting = _waiting = Completer<void>();
          final delay = Duration(seconds: delays[min(failures++, delays.length - 1)]);
          final timer = Timer(delay, () {
            if (!waiting.isCompleted) waiting.complete();
          });
          await waiting.future;
          timer.cancel();
          continue;
        }
      }
      _pending.remove(answer);
      await _save();
      failures = 0;
      if (!_stopped) onSent();
    }
    _sending = false;
  }

  Future<void> _save() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      if (_pending.isEmpty) {
        await prefs.remove(_key);
      } else {
        await prefs.setString(_key, jsonEncode([for (final a in _pending) a.toJson()]));
      }
    } on Object {
      // Sending matters more than remembering.
    }
  }

  void dispose() {
    _stopped = true;
    if (_waiting?.isCompleted == false) _waiting!.complete();
  }
}
