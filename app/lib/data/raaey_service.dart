import '../models/care_models.dart';
import '../models/cared_for.dart';
import '../models/home_status.dart';

/// Everything the two apps need from the Raaey backend.
///
/// Screens never talk to the backend directly: [AppState] calls this.
/// [ApiRaaeyService] is the real one. Without a backend address the apps run on
/// [SampleRaaeyService] instead.
abstract class RaaeyService {
  /// Texts a sign-in code to the caregiver's mobile number (10 digits, without
  /// the leading 0).
  ///
  /// Returns false when the phone proved the number by itself, as some Android
  /// phones can: then no text is sent and the caregiver is already signed in.
  Future<bool> sendSignInCode(String phone);

  /// Checks the code texted to [phone]. Throws a [ServiceException] with
  /// [ServiceProblem.wrongCode] when it doesn't match.
  Future<void> verifySignInCode(String phone, String code);

  /// A one-time code the caregiver shows so Mom's phone can be linked.
  Future<String> createLinkCode();

  /// Links Mom's phone to the caregiver who showed [code]. Throws a
  /// [ServiceException] with [ServiceProblem.wrongCode] when it doesn't match.
  Future<void> linkWithCode(String code);
}

/// A service connected to the real backend, where the two apps affect each other.
abstract class LiveRaaeyService implements RaaeyService {
  /// Everything that happens without being asked for.
  Stream<ServiceUpdate> get updates;

  /// Whether this phone still has what it needs to sign in by itself.
  Future<bool> restore();

  /// Keeps a connection open, so changes arrive at once. Also carries on with
  /// a request for help that wasn't delivered before the app was closed.
  Future<void> connect();

  /// The app is back on screen: check the connection instead of waiting.
  void resume();

  /// The people to call, remembered from last time. Works without internet.
  Future<HomeStatus?> remembered();

  Future<HomeStatus> loadStatus();

  /// Saves the request on the phone and sends it until the backend has it.
  /// Progress arrives as [HelpProgress].
  Future<void> askForHelp();

  Future<CareAlert> sayFine(String alertId);
  Future<CareAlert> markSeen(String alertId);
  Future<CareAlert> resolve(String alertId, {required bool falseAlarm});
  Future<String?> myName();

  /// Mom's phone as the backend knows it now. Null when none is linked.
  Future<LinkedDevice?> momPhone();
  Future<void> saveMyName(String name);

  /// Who this caregiver cares for.
  Future<CaredFor> person();
  Future<void> savePerson(CaredFor person);

  /// Adds [item], or changes the one with the same ID.
  Future<RoutineItem> saveItem(RoutineItem item);
  Future<void> removeItem(String id);

  /// Asks again on the parent's phone about something that wasn't confirmed.
  Future<RoutineItem> remindNow(String id);

  /// Keeps the answer on the phone and sends it until the backend has it.
  void answerReminder(RoutineAnswer answer);

  /// Answers that may not have arrived yet.
  List<RoutineAnswer> get pendingAnswers;
  Future<void> signOut();
  void dispose();
}

sealed class ServiceUpdate {
  const ServiceUpdate();
}

class ConnectionChanged extends ServiceUpdate {
  const ConnectionChanged({required this.online});

  final bool online;
}

/// Something about the home changed: load the status again.
class HomeChanged extends ServiceUpdate {
  const HomeChanged();
}

class HelpProgress extends ServiceUpdate {
  const HelpProgress(this.status, {this.alert});

  final HelpStatus status;

  /// Set once delivered.
  final CareAlert? alert;
}

/// This phone was signed out or unlinked.
class SignedOut extends ServiceUpdate {
  const SignedOut();
}

/// What the apps load when they open on sample data.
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

  /// A sign-in or linking code didn't match.
  wrongCode,

  /// Too many attempts. Waiting helps.
  tooManyTries,

  /// The backend understood and said no. Sending it again won't help.
  refused,

  /// This phone isn't signed in or linked any more.
  signedOut,
}

class ServiceException implements Exception {
  const ServiceException(this.problem);

  final ServiceProblem problem;

  @override
  String toString() => 'ServiceException(${problem.name})';
}
