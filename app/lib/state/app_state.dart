import 'dart:async';

import 'package:flutter/widgets.dart';
import 'package:url_launcher/url_launcher.dart';

import '../data/local_settings.dart';
import '../data/raaey_service.dart';
import '../data/sample_data.dart';
import '../data/sample_service.dart';
import '../l10n/app_strings.dart';
import '../models/care_models.dart';
import '../models/cared_for.dart';
import '../models/home_status.dart';
import '../utils/formatters.dart';

/// Whether the app's data is ready to show.
enum LoadStatus { loading, ready, offline, failed }

/// App-wide state for the caregiver app and the parent's simple mode.
///
/// Mirrors the behaviour of the v2 prototype. Data comes from [service]: the
/// Raaey backend ([isLive]), or sample data when the app was built without one.
class AppState extends ChangeNotifier {
  AppState({
    Locale locale = const Locale('en'),
    AppMode mode = AppMode.caregiver,
    RaaeyService? service,
    bool signedIn = false,
    bool linked = false,
    this.now = DateTime.now,
    Future<bool> Function(Uri)? openUrl,
  })  : _locale = locale,
        _mode = mode,
        _signedIn = signedIn,
        _linked = linked,
        _openUrl = openUrl ?? launchUrl,
        service = service ?? SampleRaaeyService();

  final RaaeyService service;

  /// The current time. Tests set their own.
  final DateTime Function() now;
  final Future<bool> Function(Uri) _openUrl;

  LiveRaaeyService? get _live => service is LiveRaaeyService ? service as LiveRaaeyService : null;

  /// Connected to the backend, rather than showing sample data.
  bool get isLive => service is LiveRaaeyService;

  static const toastDuration = Duration(milliseconds: 2600);

  Locale _locale;
  AppMode _mode;
  CareScreen _screen = CareScreen.home;
  int _screenVisits = 0;
  bool _alertActive = false;
  AlertKind _alertKind = AlertKind.fall;
  bool _cameraOn = true;
  ParentScreen _parentScreen = ParentScreen.home;
  CallTarget _callTarget = CallTarget.ahmed;
  bool _medTaken = false;
  bool _reminderSent = false;
  ReminderOutcome? _reminderOutcome;
  LoadStatus _status = LoadStatus.loading;
  bool _signedIn;
  bool _linked;
  List<RoutineItem> _routine = const [];
  final List<LogEntry> _log = [];
  ToastMessage? _toast;
  Timer? _toastTimer;
  int _toastSeq = 0;
  int _nextRoutineId = 100;
  int _resetGeneration = 0;

  // Only used when [isLive].
  static const _checkEvery = Duration(seconds: 60);
  static const _retryAfter = Duration(seconds: 5);
  StreamSubscription<ServiceUpdate>? _updates;
  Timer? _checkTimer;
  Timer? _retryTimer;
  HomeStatus? _home;
  CaredFor _person = CaredFor.unknown;
  bool _online = false;
  bool _refreshing = false;
  bool _refreshAgain = false;
  bool _disposed = false;
  HelpStatus _help = HelpStatus.none;
  String? _helpAlertId;
  int _deliveries = 0;
  final Set<String> _answeredFalls = {};
  final Set<String> _seenHere = {};

  LoadStatus get status => _status;

  /// Caregiver app: whether the caregiver has signed in on this phone.
  bool get signedIn => _signedIn;

  /// Mom's app: whether this phone has been linked to a caregiver.
  bool get linked => _linked;
  Locale get locale => _locale;
  bool get isArabic => _locale.languageCode == 'ar';
  AppMode get mode => _mode;
  CareScreen get screen => _screen;

  /// Goes up each time a different screen is opened, so screens can replay
  /// their entrance animations.
  int get screenVisits => _screenVisits;
  bool get alertActive => isLive ? currentAlert != null : _alertActive;
  AlertKind get alertKind => currentAlert?.kind ?? _alertKind;
  bool get isFall => alertKind == AlertKind.fall;

  /// What the backend last told us. Null until the first answer.
  HomeStatus? get home => _home;

  /// Who every text in the app is about.
  CaredFor get person => isLive ? _person : CaredFor.sample;

  /// Whether changes reach this phone at once right now.
  bool get online => _online;

  /// The real alert to show first. Null on sample data.
  CareAlert? get currentAlert => _home?.current;

  /// How far Mom's request for help has got (Mom's app).
  HelpStatus get help => _help;

  /// Mom's request once the backend has it, with who has seen it.
  CareAlert? get helpAlert => _helpAlertId == null ? null : _home?.alert(_helpAlertId!);

  /// Mom's phone, once it is linked (caregiver app).
  LinkedDevice? get momPhone => _home?.devices.where((d) => !d.isCamera).firstOrNull;

  /// The person Mom calls first.
  Contact? get firstContact => _home?.caregivers.firstOrNull;
  bool get cameraOn => _cameraOn;
  ParentScreen get parentScreen => _parentScreen;
  CallTarget get callTarget => _callTarget;
  bool get medTaken => _medTaken;
  bool get reminderSent => _reminderSent;
  ReminderOutcome? get reminderOutcome => _reminderOutcome;
  List<LogEntry> get log => List.unmodifiable(_log);
  ToastMessage? get toast => _toast;

  /// Changes whenever the demo is reset, so open sheets can close.
  int get resetGeneration => _resetGeneration;

  /// The bottom-navigation tab that is highlighted for the current screen.
  CareScreen get activeTab => switch (_screen) {
        CareScreen.live || CareScreen.settings || CareScreen.routine => CareScreen.home,
        _ => _screen,
      };

  bool get showMedStrip => !isLive && !_alertActive && !_medTaken;

  int get _nowMinutes => isLive ? now().hour * 60 + now().minute : SampleData.nowMinutes;

  /// Days are counted from Saturday; Dart counts them from Monday as 1.
  int get _todayIndex => isLive ? (now().weekday + 1) % 7 : SampleData.todayIndex;

  List<RoutineItem> get routine =>
      List.of(_routine)..sort((a, b) => a.minutes.compareTo(b.minutes));

  RoutineItem? get nextRoutineItem {
    for (final item in routine) {
      if (item.minutes > _nowMinutes &&
          item.days.contains(_todayIndex)) {
        return item;
      }
    }
    return null;
  }

  RoutineItem? get nextMedicine {
    for (final item in routine) {
      if (item.type == RoutineType.med &&
          item.remind &&
          item.minutes > _nowMinutes &&
          item.days.contains(_todayIndex)) {
        return item;
      }
    }
    return null;
  }

  /// Custom routine types the caregiver has created, in order of first use.
  List<String> get customTypes {
    final seen = <String>[];
    for (final item in _routine) {
      final name = item.customType;
      if (item.type == RoutineType.custom && name != null && !seen.contains(name)) {
        seen.add(name);
      }
    }
    return seen;
  }

  // -------------------------------------------------------------------- data

  /// Loads the app's data, showing the loading screen until it arrives and
  /// the offline or error screen if it can't. Also used by "Try again".
  Future<void> load() async {
    if (isLive) return _loadLive();
    if (_status != LoadStatus.loading) {
      _status = LoadStatus.loading;
      notifyListeners();
    }
    try {
      final data = await service.load();
      _routine = List.of(data.routine);
      _nextRoutineId = _routine.fold(_nextRoutineId, (n, item) => item.id >= n ? item.id + 1 : n);
      _status = LoadStatus.ready;
    } on ServiceException catch (e) {
      _status = e.problem == ServiceProblem.offline ? LoadStatus.offline : LoadStatus.failed;
    }
    notifyListeners();
  }

  // -------------------------------------------------------------------- live

  Future<void> _loadLive() async {
    final live = _live!;
    _status = LoadStatus.loading;
    notifyListeners();
    _updates ??= live.updates.listen(_onUpdate);
    _checkTimer ??= Timer.periodic(_checkEvery, (_) => _refresh());
    _routine = List.of((await live.load()).routine);
    _nextRoutineId = _routine.fold(_nextRoutineId, (n, item) => item.id >= n ? item.id + 1 : n);
    if (_disposed) return;
    if (_mode == AppMode.parent) {
      // Mom can always ask for help and call, even without internet.
      _home ??= await live.remembered();
      if (_disposed) return;
      _person = _home?.person ?? _person;
      _status = LoadStatus.ready;
      notifyListeners();
    }
    await live.connect();
    await _refresh();
  }

  void _onUpdate(ServiceUpdate update) {
    switch (update) {
      case ConnectionChanged(:final online):
        if (online == _online) return;
        _online = online;
      case HomeChanged():
        _refresh();
        return;
      case HelpProgress(:final status, :final alert):
        _onHelpProgress(status, alert);
      case SignedOut():
        _forgetHome();
        if (_mode == AppMode.parent) {
          _linked = false;
          LocalSettings.saveLinked(false);
        } else {
          _signedIn = false;
          LocalSettings.saveSignedIn(false);
        }
    }
    notifyListeners();
  }

  void _onHelpProgress(HelpStatus status, CareAlert? alert) {
    // Also shown when the app opens with a request that is still on its way.
    if (_help == HelpStatus.none && status != HelpStatus.none) {
      _parentScreen = ParentScreen.helpSent;
    }
    _help = status;
    if (alert != null) {
      _deliveries++;
      _helpAlertId = alert.id;
      _home = (_home ?? const HomeStatus()).withAlert(alert);
    }
  }

  /// Gets the current state. Asked again while busy, it runs once more after.
  Future<void> _refresh() async {
    if (_refreshing) {
      _refreshAgain = true;
      return;
    }
    _refreshing = true;
    _retryTimer?.cancel();
    do {
      _refreshAgain = false;
      final deliveries = _deliveries;
      try {
        final home = await _live!.loadStatus();
        if (_disposed || !(_signedIn || _linked)) break;
        if (deliveries != _deliveries) {
          // Read before Mom's request arrived, so it isn't in there.
          _refreshAgain = true;
          continue;
        }
        _applyHome(home);
        _status = LoadStatus.ready;
      } on Object catch (e) {
        if (_disposed) break;
        final problem = e is ServiceException ? e.problem : ServiceProblem.failed;
        if (problem != ServiceProblem.signedOut) {
          _retryTimer = Timer(_retryAfter, _refresh);
          if (_home == null && _status != LoadStatus.ready) {
            _status = problem == ServiceProblem.offline ? LoadStatus.offline : LoadStatus.failed;
          }
        }
      }
      notifyListeners();
    } while (_refreshAgain && !_disposed);
    _refreshing = false;
  }

  void _applyHome(HomeStatus home) {
    final before = _home;
    _home = home;
    _person = home.person;
    if (_mode == AppMode.caregiver) {
      // Opened here, but telling the backend failed at the time.
      for (final alert in home.alerts) {
        if (!alert.seen && !alert.resolved && _seenHere.contains(alert.id)) _tellSeen(alert.id);
      }
      return;
    }
    final helpId = _helpAlertId;
    if (helpId != null && _help == HelpStatus.delivered) {
      final request = home.alert(helpId);
      if (request == null) {
        // Closed by a caregiver.
        _help = HelpStatus.none;
        _helpAlertId = null;
        if (_parentScreen == ParentScreen.helpSent) _parentScreen = ParentScreen.home;
      } else if (request.seen && before?.alert(helpId)?.seen == false) {
        _parentScreen = ParentScreen.helpSent;
      }
    }
    final fall = _openFall;
    if (fall != null && _parentScreen != ParentScreen.helpSent) {
      _parentScreen = ParentScreen.prompt;
    } else if (fall == null && _parentScreen == ParentScreen.prompt) {
      _parentScreen = ParentScreen.home;
    }
  }

  /// A possible fall that Mom hasn't answered on this phone.
  CareAlert? get _openFall => _home?.alerts
      .where((a) => a.kind == AlertKind.fall && !a.resolved && !_answeredFalls.contains(a.id))
      .firstOrNull;

  void _forgetHome() {
    _updates?.cancel();
    _updates = null;
    _checkTimer?.cancel();
    _checkTimer = null;
    _retryTimer?.cancel();
    _home = null;
    _person = CaredFor.unknown;
    _online = false;
    _help = HelpStatus.none;
    _helpAlertId = null;
    _screen = CareScreen.home;
    _parentScreen = ParentScreen.home;
    _status = LoadStatus.loading;
  }

  /// The app is back on screen, possibly after hours.
  void resumed() {
    if (_updates == null) return;
    _live?.resume();
    _refresh();
  }

  /// The caregiver opened an alert, so Mom's phone can say who has seen it.
  void openAlert(String id) {
    final alert = _home?.alert(id);
    if (alert == null || alert.seen || alert.resolved || !_seenHere.add(id)) return;
    _tellSeen(id);
  }

  Future<void> _tellSeen(String id) async {
    try {
      final alert = await _live!.markSeen(id);
      if (_disposed) return;
      _home = _home?.withAlert(alert);
      notifyListeners();
    } on Object {
      // Tried again with the next status.
    }
  }

  /// Closes an alert. Returns whether the backend accepted it.
  Future<bool> resolveAlert(String id, {required bool falseAlarm}) async {
    try {
      final alert = await _live!.resolve(id, falseAlarm: falseAlarm);
      if (_disposed) return true;
      _home = _home?.withAlert(alert);
      notifyListeners();
      return true;
    } on Object {
      if (!_disposed) _showToast(ToastKind.actionFailed);
      return false;
    }
  }

  Future<void> _dial(String number) async {
    var opened = false;
    try {
      opened = await _openUrl(Uri(scheme: 'tel', path: number));
    } on Object {
      // Handled below, like any phone that can't call.
    }
    if (!opened && !_disposed) _showToast(ToastKind.callFailed, detail: number);
  }

  /// Opens WhatsApp with [message] ready; the caregiver picks who gets it.
  Future<void> shareOnWhatsApp(String message) async {
    var opened = false;
    try {
      opened = await _openUrl(Uri.https('wa.me', '/', {'text': message}));
    } on Object {
      // Handled below.
    }
    if (!opened && !_disposed) _showToast(ToastKind.actionFailed);
  }

  /// Stores the routine. The change stays on screen either way; when it
  /// can't be stored, the caregiver is told so they can try again later.
  Future<void> _persistRoutine() async {
    try {
      await service.saveRoutine(_routine);
    } on ServiceException {
      _showToast(ToastKind.saveFailed);
    }
  }

  // ------------------------------------------------------------ account

  /// Asks the backend who this caregiver cares for.
  Future<void> loadPerson() async => _setPerson(await _live!.person());

  /// Throws a [ServiceException] when it can't be saved.
  Future<void> savePerson(CaredFor person) async {
    await _live!.savePerson(person);
    _setPerson(person);
  }

  void _setPerson(CaredFor person) {
    if (_disposed) return;
    _person = person;
    notifyListeners();
  }

  void finishSignIn() {
    _signedIn = true;
    LocalSettings.saveSignedIn(true);
    notifyListeners();
    if (isLive) load();
  }

  void signOut() {
    _signedIn = false;
    if (isLive) {
      _forgetHome();
      unawaited(_live!.signOut());
    }
    _screen = CareScreen.home;
    LocalSettings.saveSignedIn(false);
    notifyListeners();
  }

  void finishLinking() {
    _linked = true;
    LocalSettings.saveLinked(true);
    notifyListeners();
    if (isLive) load();
  }

  // ---------------------------------------------------------------- settings

  void setLocale(Locale locale) {
    if (locale == _locale) return;
    _locale = locale;
    LocalSettings.saveLocale(locale);
    notifyListeners();
  }

  void setMode(AppMode mode) {
    if (mode == _mode) return;
    _mode = mode;
    notifyListeners();
  }

  // -------------------------------------------------------------- navigation

  void go(CareScreen screen) {
    if (screen == _screen) return;
    _screen = screen;
    _screenVisits++;
    notifyListeners();
  }

  /// Whether the system back button should move within the app instead of
  /// leaving it.
  bool get canGoBack => _mode == AppMode.parent
      ? const {ParentScreen.reminderDone, ParentScreen.calling, ParentScreen.helpSent}
          .contains(_parentScreen)
      : _screen != CareScreen.home;

  /// Handles the system back button.
  void handleBack() {
    if (!canGoBack) return;
    if (_mode == AppMode.parent) {
      parentBack();
    } else {
      go(CareScreen.home);
    }
  }

  // ------------------------------------------------------------------ alerts

  /// Demo: the fall detector reports a possible fall.
  void simulateFall() {
    _alertActive = true;
    _alertKind = AlertKind.fall;
    _parentScreen = ParentScreen.prompt;
    _screen = CareScreen.home;
    notifyListeners();
  }

  void resolveAsFalseAlarm() {
    _alertActive = false;
    _parentScreen = ParentScreen.home;
    _addLog(const LogEntry(LogKind.falseAlarm, actor: Actor.caregiver));
  }

  void callMom() {
    if (isLive) {
      final number = person.phone;
      if (number == null) return _showToast(ToastKind.momNumberMissing);
      _dial(number);
      return;
    }
    _showToast(ToastKind.calling, target: CallTarget.mom);
    _addLog(const LogEntry(LogKind.call, actor: Actor.caregiver, target: CallTarget.mom));
  }

  void callService(CallTarget target, Actor by) {
    if (isLive) {
      _dial(emergencyNumber(target));
      return;
    }
    _showToast(ToastKind.calling, target: target);
    if (by == Actor.parent) {
      _parentScreen = ParentScreen.calling;
      _callTarget = target;
    }
    _addLog(LogEntry(LogKind.call, actor: by, target: target));
  }

  void notifyFamily() {
    _showToast(ToastKind.familyNotified);
    _addLog(const LogEntry(LogKind.familyNotified, actor: Actor.caregiver));
  }

  // --------------------------------------------------------------- reminders

  /// Caregiver taps "Remind her" on the home screen.
  void remindMom() {
    if (_reminderSent) return;
    _reminderSent = true;
    _parentScreen = ParentScreen.reminder;
    _reminderOutcome = null;
    _showToast(ToastKind.reminderSent);
    _addLog(const LogEntry(LogKind.reminderSent, actor: Actor.caregiver));
  }

  /// Demo: Raaey sends the scheduled medicine reminder to the parent's phone.
  void sendScheduledReminder() {
    _mode = AppMode.parent;
    _parentScreen = ParentScreen.reminder;
    _reminderOutcome = null;
    _addLog(const LogEntry(LogKind.reminderSent));
  }

  // ------------------------------------------------------------------ camera

  void toggleCamera() {
    _cameraOn = !_cameraOn;
    notifyListeners();
  }

  // ----------------------------------------------------------------- routine

  void toggleRoutineReminder(int id) {
    _routine = [
      for (final item in _routine) item.id == id ? item.withRemind(!item.remind) : item,
    ];
    notifyListeners();
    _persistRoutine();
  }

  /// Adds a routine item, or updates [editingId] when given.
  void saveRoutine(RoutineDraft draft, AppStrings s, {int? editingId}) {
    final customType = draft.type == RoutineType.custom
        ? (draft.customType.trim().isEmpty ? s.typeOther : draft.customType.trim())
        : null;
    final typedName = draft.name.trim();
    final fallbackName = customType ?? typeLabel(draft.type, s);
    final name = typedName.isEmpty ? fallbackName : typedName;

    if (editingId == null) {
      _routine = [
        ..._routine,
        RoutineItem(
          id: _nextRoutineId++,
          type: draft.type,
          customType: customType,
          name: name,
          minutes: draft.minutes,
          days: Set.of(draft.days),
          remind: draft.remind,
        ),
      ];
    } else {
      _routine = [
        for (final item in _routine)
          if (item.id != editingId)
            item
          else
            RoutineItem(
              id: item.id,
              type: draft.type,
              customType: customType,
              icon: draft.type == item.type ? item.icon : null,
              // Keep the bilingual sample name when it was not changed.
              sampleName: name == item.nameFor(s.isArabic) ? item.sampleName : null,
              name: name == item.nameFor(s.isArabic) ? item.name : name,
              minutes: draft.minutes,
              days: Set.of(draft.days),
              remind: draft.remind,
            ),
      ];
    }
    _showToast(isLive ? ToastKind.routineSavedHere : ToastKind.routineSaved);
    _persistRoutine();
    _addLog(LogEntry(
      LogKind.routineUpdated,
      routineName: name,
      routineMinutes: draft.minutes,
    ));
  }

  void deleteRoutine(int id) {
    _routine = _routine.where((item) => item.id != id).toList();
    _showToast(ToastKind.routineDeleted);
    notifyListeners();
    _persistRoutine();
  }

  static String typeLabel(RoutineType type, AppStrings s) => switch (type) {
        RoutineType.med => s.typeMed,
        RoutineType.meal => s.typeMeal,
        RoutineType.activity => s.typeActivity,
        RoutineType.sleep => s.typeSleep,
        RoutineType.custom => s.typeOther,
      };

  // ------------------------------------------------------------- parent mode

  void takeMedicine() {
    if (_medTaken) return;
    _medTaken = true;
    _addLog(const LogEntry(LogKind.medTaken, actor: Actor.parent));
  }

  void parentCallAhmed() {
    if (isLive) {
      final contact = firstContact;
      if (contact == null) return _showToast(ToastKind.actionFailed);
      _dial(contact.phone);
      return;
    }
    _parentScreen = ParentScreen.calling;
    _callTarget = CallTarget.ahmed;
    _addLog(const LogEntry(LogKind.call, actor: Actor.parent, target: CallTarget.ahmed));
  }

  void parentAskForHelp() {
    if (isLive) {
      final fall = _openFall;
      if (fall != null) _answeredFalls.add(fall.id);
      if (_help != HelpStatus.retrying) _help = HelpStatus.sending;
      _parentScreen = ParentScreen.helpSent;
      notifyListeners();
      unawaited(_live!.askForHelp());
      return;
    }
    _parentScreen = ParentScreen.helpSent;
    _alertActive = true;
    _alertKind = AlertKind.help;
    _addLog(const LogEntry(LogKind.askedHelp, actor: Actor.parent));
  }

  void parentIsFine() {
    if (isLive) {
      final fall = _openFall;
      if (fall != null) unawaited(_sayFine(fall.id));
      return;
    }
    _parentScreen = ParentScreen.home;
    _alertActive = false;
    _addLog(const LogEntry(LogKind.saidFine, actor: Actor.parent));
  }

  /// Stays on the question until the backend has the answer, since caregivers
  /// are still worried until then.
  Future<void> _sayFine(String id) async {
    try {
      final alert = await _live!.sayFine(id);
      if (_disposed) return;
      _answeredFalls.add(id);
      _home = _home?.withAlert(alert);
      if (_openFall == null && _parentScreen == ParentScreen.prompt) {
        _parentScreen = ParentScreen.home;
      }
      notifyListeners();
    } on Object {
      if (!_disposed) _showToast(ToastKind.actionFailed);
    }
  }

  void reminderTook() {
    _parentScreen = ParentScreen.reminderDone;
    _reminderOutcome = ReminderOutcome.took;
    _medTaken = true;
    _addLog(const LogEntry(LogKind.medTaken, actor: Actor.parent));
  }

  void reminderLater() {
    _parentScreen = ParentScreen.reminderDone;
    _reminderOutcome = ReminderOutcome.later;
    _reminderSent = false;
    _addLog(const LogEntry(LogKind.remindLater, actor: Actor.parent));
  }

  void parentBack() {
    _parentScreen = ParentScreen.home;
    notifyListeners();
  }

  // -------------------------------------------------------------------- demo

  void reset() {
    _routine = List.of(SampleData.routine);
    _alertActive = false;
    _parentScreen = ParentScreen.home;
    _medTaken = false;
    _reminderOutcome = null;
    _reminderSent = false;
    _log.clear();
    _cameraOn = true;
    _toastTimer?.cancel();
    _toast = null;
    _screen = CareScreen.home;
    _resetGeneration++;
    notifyListeners();
  }

  // ----------------------------------------------------------------- helpers

  void _addLog(LogEntry entry) {
    _log.insert(0, entry);
    notifyListeners();
  }

  void _showToast(ToastKind kind, {CallTarget? target, String? detail}) {
    _toastTimer?.cancel();
    _toast = ToastMessage(kind, ++_toastSeq, target: target, detail: detail);
    _toastTimer = Timer(toastDuration, () {
      _toast = null;
      notifyListeners();
    });
    notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _toastTimer?.cancel();
    _checkTimer?.cancel();
    _retryTimer?.cancel();
    _updates?.cancel();
    _live?.dispose();
    super.dispose();
  }
}

/// Makes [AppState] available to the widget tree.
class AppScope extends InheritedNotifier<Listenable> {
  const AppScope({super.key, required this.state, Listenable? changes, required super.child})
      : super(notifier: changes ?? state);

  final AppState state;

  /// Reads the state and rebuilds the caller when it changes.
  static AppState of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<AppScope>()!.state;

  /// Reads the state without listening (for event handlers).
  static AppState read(BuildContext context) =>
      context.getInheritedWidgetOfExactType<AppScope>()!.state;
}

/// Lets a page that stays built while hidden skip every change until it is
/// shown again. Otherwise each tap would rebuild all the pages, not just the
/// one being looked at.
class PageScope extends StatefulWidget {
  const PageScope({super.key, required this.isShown, required this.child});

  final bool Function(AppState state) isShown;
  final Widget child;

  @override
  State<PageScope> createState() => _PageScopeState();
}

class _PageScopeState extends State<PageScope> {
  late final AppState _state = AppScope.read(context);
  final _changes = _PageChanges();

  @override
  void initState() {
    super.initState();
    _state.addListener(_onChange);
  }

  /// Opening a page is itself a change, so it always catches up when shown.
  void _onChange() {
    if (widget.isShown(_state)) _changes.ping();
  }

  @override
  void dispose() {
    _state.removeListener(_onChange);
    _changes.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) =>
      AppScope(state: _state, changes: _changes, child: widget.child);
}

class _PageChanges extends ChangeNotifier {
  void ping() => notifyListeners();
}
