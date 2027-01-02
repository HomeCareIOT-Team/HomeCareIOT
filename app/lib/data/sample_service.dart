import 'dart:convert';
import 'dart:math';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/care_models.dart';
import 'raaey_service.dart';
import 'routine_codec.dart';
import 'sample_data.dart';

/// Stands in for the Raaey backend: starts from [SampleData] and keeps the
/// caregiver's routine changes on the phone between launches.
class SampleRaaeyService implements RaaeyService {
  SampleRaaeyService({this.delay = const Duration(milliseconds: 400), this.problem});

  /// How long loading takes, like a network request would.
  final Duration delay;

  /// When set, loading and saving fail with this problem. Used to see and
  /// test the offline and error screens.
  final ServiceProblem? problem;

  static const _routineKey = 'raaey.routine';

  /// Loads what the app shows when it opens. Throws a [ServiceException] when it can't.
  Future<CareData> load() async {
    if (delay > Duration.zero) await Future<void>.delayed(delay);
    if (problem != null) throw ServiceException(problem!);
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getString(_routineKey);
    List<RoutineItem> routine;
    try {
      routine = saved == null
          ? List.of(SampleData.routine)
          : RoutineCodec.decode(jsonDecode(saved) as List<Object?>);
    } on Object {
      // A routine saved by an older version that no longer reads: start over.
      routine = List.of(SampleData.routine);
    }
    return CareData(routine: routine);
  }

  /// Until the backend sends real texts, every code works except this one,
  /// which shows what a wrong code looks like.
  static const wrongCode = '000000';

  @override
  Future<bool> sendSignInCode(String phone) async {
    await _wait();
    return true;
  }

  @override
  Future<void> verifySignInCode(String phone, String code) async {
    await _wait();
    if (code == wrongCode) throw const ServiceException(ServiceProblem.wrongCode);
  }

  @override
  Future<String> createLinkCode() async {
    await _wait();
    return (100000 + Random().nextInt(900000)).toString();
  }

  @override
  Future<void> linkWithCode(String code) async {
    await _wait();
    if (code == wrongCode) throw const ServiceException(ServiceProblem.wrongCode);
  }

  Future<void> _wait() async {
    if (delay > Duration.zero) await Future<void>.delayed(delay);
    if (problem != null) throw ServiceException(problem!);
  }

  Future<void> saveRoutine(List<RoutineItem> routine) async {
    if (problem != null) throw ServiceException(problem!);
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_routineKey, jsonEncode(RoutineCodec.encode(routine)));
  }
}
