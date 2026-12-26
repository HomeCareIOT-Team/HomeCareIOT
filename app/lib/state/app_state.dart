import 'dart:async';

import 'package:flutter/widgets.dart';

import '../data/local_settings.dart';
import '../data/raaey_service.dart';
import '../data/sample_data.dart';
import '../data/sample_service.dart';
import '../l10n/app_strings.dart';
import '../models/care_models.dart';

/// Whether the app's data is ready to show.
enum LoadStatus { loading, ready, offline, failed }

/// App-wide state for the caregiver app and the parent's simple mode.
///
/// Mirrors the behaviour of the v2 prototype. Data comes from [service],
/// which answers with sample data until the Raaey backend is connected.
class AppState extends ChangeNotifier {
  AppState({
    Locale locale = const Locale('ar'),
    AppMode mode = AppMode.caregiver,
    RaaeyService? service,
    bool signedIn = false,
    bool linked = false,
  })  : _locale = locale,
        _mode = mode,
        _signedIn = signedIn,
        _linked = linked,
        service = service ?? SampleRaaeyService();

  final RaaeyService service;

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
  bool get alertActive => _alertActive;
  AlertKind get alertKind => _alertKind;
  bool get isFall => _alertKind == AlertKind.fall;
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

  bool get showMedStrip => !_alertActive && !_medTaken;

  List<RoutineItem> get routine =>
      List.of(_routine)..sort((a, b) => a.minutes.compareTo(b.minutes));

  RoutineItem? get nextRoutineItem {
    for (final item in routine) {
      if (item.minutes > SampleData.nowMinutes &&
          item.days.contains(SampleData.todayIndex)) {
        return item;
      }
    }
    return null;
  }

  RoutineItem? get nextMedicine {
    for (final item in routine) {
      if (item.type == RoutineType.med &&
          item.remind &&
          item.minutes > SampleData.nowMinutes &&
          item.days.contains(SampleData.todayIndex)) {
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

  void finishSignIn() {
    _signedIn = true;
    LocalSettings.saveSignedIn(true);
    notifyListeners();
  }

  void signOut() {
    _signedIn = false;
    _screen = CareScreen.home;
    LocalSettings.saveSignedIn(false);
    notifyListeners();
  }

  void finishLinking() {
    _linked = true;
    LocalSettings.saveLinked(true);
    notifyListeners();
  }

  // ---------------------------------------------------------------- settings

  void setLocale(Locale locale) {
    if (locale == _locale) return;
    _locale = locale;
    LocalSettings.saveLocale(locale);
    notifyListeners();
  }

  void toggleLanguage() =>
      setLocale(isArabic ? const Locale('en') : const Locale('ar'));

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
    _showToast(ToastKind.calling, target: CallTarget.mom);
    _addLog(const LogEntry(LogKind.call, actor: Actor.caregiver, target: CallTarget.mom));
  }

  void callService(CallTarget target, Actor by) {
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
    _showToast(ToastKind.routineSaved);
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
    _parentScreen = ParentScreen.calling;
    _callTarget = CallTarget.ahmed;
    _addLog(const LogEntry(LogKind.call, actor: Actor.parent, target: CallTarget.ahmed));
  }

  void parentAskForHelp() {
    _parentScreen = ParentScreen.helpSent;
    _alertActive = true;
    _alertKind = AlertKind.help;
    _addLog(const LogEntry(LogKind.askedHelp, actor: Actor.parent));
  }

  void parentIsFine() {
    _parentScreen = ParentScreen.home;
    _alertActive = false;
    _addLog(const LogEntry(LogKind.saidFine, actor: Actor.parent));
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

  void _showToast(ToastKind kind, {CallTarget? target}) {
    _toastTimer?.cancel();
    _toast = ToastMessage(kind, ++_toastSeq, target: target);
    _toastTimer = Timer(toastDuration, () {
      _toast = null;
      notifyListeners();
    });
    notifyListeners();
  }

  @override
  void dispose() {
    _toastTimer?.cancel();
    super.dispose();
  }
}

/// Makes [AppState] available to the widget tree.
class AppScope extends InheritedNotifier<AppState> {
  const AppScope({super.key, required AppState state, required super.child})
      : super(notifier: state);

  /// Reads the state and rebuilds the caller when it changes.
  static AppState of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<AppScope>()!.notifier!;

  /// Reads the state without listening (for event handlers).
  static AppState read(BuildContext context) =>
      context.getInheritedWidgetOfExactType<AppScope>()!.notifier!;
}
