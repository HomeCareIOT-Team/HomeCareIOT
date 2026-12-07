import '../models/care_models.dart';

/// Everything the two apps need from the Raaey backend.
///
/// Screens never talk to the backend directly: [AppState] calls this, so
/// connecting the real backend means writing one class that implements it.
/// Until then [SampleRaaeyService] answers with sample data.
abstract class RaaeyService {
  /// Loads what the app shows when it opens.
  ///
  /// Throws a [ServiceException] when it can't.
  Future<CareData> load();

  /// Stores Mom's routine after the caregiver changes it.
  ///
  /// Throws a [ServiceException] when it can't.
  Future<void> saveRoutine(List<RoutineItem> routine);
}

/// What the apps load when they open.
class CareData {
  const CareData({required this.routine});

  final List<RoutineItem> routine;
}

/// Why loading or saving didn't work.
enum ServiceProblem {
  /// The phone has no internet connection.
  offline,

  /// The backend couldn't be reached or answered with an error.
  failed,
}

class ServiceException implements Exception {
  const ServiceException(this.problem);

  final ServiceProblem problem;

  @override
  String toString() => 'ServiceException(${problem.name})';
}
