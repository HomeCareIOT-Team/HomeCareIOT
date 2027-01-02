import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:raaey/app.dart';
import 'package:raaey/data/answer_sender.dart';
import 'package:raaey/data/api_client.dart';
import 'package:raaey/data/app_config.dart';
import 'package:raaey/data/help_sender.dart';
import 'package:raaey/data/live_connection.dart';
import 'package:raaey/data/raaey_service.dart';
import 'package:raaey/data/secret_store.dart';
import 'package:raaey/features/onboarding/caregiver_onboarding.dart';
import 'package:raaey/l10n/app_strings.dart';
import 'package:raaey/models/care_models.dart';
import 'package:raaey/models/cared_for.dart';
import 'package:raaey/models/home_status.dart';
import 'package:raaey/state/app_state.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _mom = CaredFor(name: 'Mom', gender: Gender.female, phone: '+201112345678');
const _dad = CaredFor(name: 'Mahmoud', gender: Gender.male, phone: '+201112345678');

final _noon = DateTime(2026, 12, 26, 13, 5);

CareAlert _alert(String id, AlertKind kind,
        {bool seen = false, String? by, bool resolved = false, int minutesAgo = 1}) =>
    CareAlert(
      id: id,
      kind: kind,
      occurredAt: _noon.subtract(Duration(minutes: minutesAgo)),
      seen: seen,
      seenBy: by,
      resolved: resolved,
    );

RoutineItem _med(
  String id, {
  required DateTime due,
  RoutineType type = RoutineType.med,
  ReminderState state = ReminderState.pending,
  DateTime? remindAt,
}) =>
    RoutineItem(
      id: id,
      type: type,
      name: 'Pill $id',
      minutes: due.hour * 60 + due.minute,
      days: allDays,
      remind: true,
      today: RoutineToday(
        dueAt: due,
        remindAt: remindAt ?? due,
        state: state,
        takenAt: state == ReminderState.taken ? due : null,
      ),
    );

/// A backend whose answers the test decides.
class _FakeBackend implements LiveRaaeyService {
  final _updates = StreamController<ServiceUpdate>.broadcast(sync: true);
  HomeStatus status = const HomeStatus(caregivers: [Contact(name: 'Ahmed', phone: '+201012345678')]);
  bool fails = false;
  String? name;
  CaredFor cared = _mom;
  DateTime loadedAt = _noon;
  List<RoutineAnswer> pending = [];
  final calls = <String>[];

  void push(ServiceUpdate update) => _updates.add(update);

  T _answer<T>(String call, T value) {
    calls.add(call);
    if (fails) throw const ServiceException(ServiceProblem.offline);
    return value;
  }

  @override
  Stream<ServiceUpdate> get updates => _updates.stream;
  @override
  Future<bool> restore() async => true;
  @override
  Future<void> connect() async {}
  @override
  void resume() {}
  @override
  Future<HomeStatus?> remembered() async =>
      HomeStatus(
        caregivers: status.caregivers,
        person: cared,
        routine: status.routine,
        loadedAt: loadedAt,
      );
  @override
  Future<HomeStatus> loadStatus() async => _answer(
        'status',
        HomeStatus(
          alerts: status.alerts,
          events: status.events,
          devices: status.devices,
          caregivers: status.caregivers,
          person: cared,
          routine: status.routine,
          loadedAt: loadedAt,
        ),
      );
  @override
  Future<void> askForHelp() async => calls.add('help');
  @override
  Future<CareAlert> sayFine(String id) async =>
      _answer('fine $id', _alert(id, AlertKind.fall, resolved: true));
  @override
  Future<CareAlert> markSeen(String id) async =>
      _answer('seen $id', _alert(id, AlertKind.help, seen: true));
  @override
  Future<CareAlert> resolve(String id, {required bool falseAlarm}) async =>
      _answer('resolve $id $falseAlarm', _alert(id, AlertKind.help, seen: true, resolved: true));
  @override
  Future<String?> myName() async => name;
  LinkedDevice? phone;
  @override
  Future<LinkedDevice?> momPhone() async => _answer('momPhone', phone);
  @override
  Future<void> saveMyName(String value) async => name = _answer('name', value);
  @override
  Future<CaredFor> person() async => _answer('person', cared);
  @override
  Future<void> savePerson(CaredFor person) async => cared = _answer('savePerson', person);
  @override
  Future<void> signOut() async => calls.add('signOut');
  @override
  Future<RoutineItem> saveItem(RoutineItem item) async {
    _answer('save ${item.name} ${item.minutes} ${item.remind}', null);
    status = status.withItem(item);
    return item;
  }

  @override
  Future<void> removeItem(String id) async {
    _answer('remove $id', null);
    status = status.withoutItem(id);
  }

  @override
  Future<RoutineItem> remindNow(String id) async {
    final old = status.routine.firstWhere((item) => item.id == id);
    final item = _med(id, due: old.today!.dueAt, state: ReminderState.sent, remindAt: _noon);
    status = _answer('remind $id', status.withItem(item));
    return item;
  }

  @override
  void answerReminder(RoutineAnswer answer) {
    calls.add('${answer.taken ? 'took' : 'later'} ${answer.itemId}');
    pending = [...pending, answer];
  }

  @override
  List<RoutineAnswer> get pendingAnswers => pending;
  @override
  Future<bool> sendSignInCode(String phone) async => true;
  @override
  Future<void> verifySignInCode(String phone, String code) async {}
  @override
  Future<String> createLinkCode() async => '123456';
  @override
  Future<void> linkWithCode(String code) async {}
  @override
  void dispose() => _updates.close();
}

class _MemoryStore implements SecretStore {
  final values = <String, String>{};

  @override
  Future<String?> read(String key) async => values[key];
  @override
  Future<void> write(String key, String value) async => values[key] = value;
  @override
  Future<void> delete(String key) async => values.remove(key);
}

void main() {
  test('no text about a man says Mom or speaks to a woman', () {
    for (final s in const <AppStrings>[AppStringsAr(_dad), AppStringsEn(_dad)]) {
      final texts = [
        s.brandTag, s.heroOk, s.helpTitle, s.helpSub, s.whyHelp, s.callMom, s.falseAlarm, //
        s.remind, s.medStripSub, s.routineSub, s.routineRemind, s.linkBody, s.momConnectedBody,
        s.parentPromptTitle, s.parentPromptBody, s.livePromptBody, s.parentHelp, s.parentFine,
        s.eveningGreeting, s.parentGreeting, s.helpRetryBody, s.urgentCall, s.fallUnconfirmed,
        s.handled, s.sheMayBeFine, s.logFine, s.logHelp, s.logLater, s.logMedTaken, s.insightBody,
        s.stabilitySub, s.voicePrompt, s.voiceDoneTook, s.toastMomNumber, s.routineLiveNote,
        s.routineRemindLive, s.toastReminderWaiting, s.notConfirmedSub, s.reminderSentLive,
        s.tookItem('x'), s.timeFor('x'), s.reminderDone('Ali'), s.notConfirmedAt('x', '1'),
        s.connectedTo('Ali'), s.callPerson('Ali'), s.helpSeenBy('Ali'), s.fallMessage('1'),
        s.helpMessage('1'), s.voicePromptFor('x'), s.liveScoreSub, s.past1d, s.sitting,
      ];
      final wrong = RegExp(
        r'Mom|\b(she|her|hers)\b|ماما|موبايلها|عليها|إنها|كويسة|محتاجة|طلبت|قالت|إنتِ|كلّمي|اتصلي|'
        'أخدتيه|يديكي|قاعدة|متصلة',
        caseSensitive: false,
      );
      for (final text in texts) {
        expect(text, isNot(matches(wrong)));
      }
    }
  });

  setUp(() => SharedPreferences.setMockInitialValues({}));

  group('the two apps', () {
    late _FakeBackend backend;
    late List<Uri> opened;

    setUp(() {
      backend = _FakeBackend();
      opened = [];
    });

    Future<AppState> pump(WidgetTester tester, AppMode mode, {bool known = true}) async {
      tester.view.physicalSize = const Size(1170, 2532);
      tester.view.devicePixelRatio = 3;
      tester.platformDispatcher.accessibilityFeaturesTestValue =
          const FakeAccessibilityFeatures(disableAnimations: true);
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
      final state = AppState(
        locale: const Locale('en'),
        mode: mode,
        service: backend,
        signedIn: known,
        linked: known,
        now: () => _noon,
        openUrl: (uri) async {
          opened.add(uri);
          return true;
        },
      );
      await tester.pumpWidget(RaaeyApp(mode: mode, state: state));
      await tester.pumpAndSettle();
      addTearDown(state.dispose);
      return state;
    }

    Future<void> online(WidgetTester tester) async {
      backend.push(const ConnectionChanged(online: true));
      await tester.pumpAndSettle();
    }

    Future<void> change(WidgetTester tester, List<CareAlert> alerts) async {
      backend.status = HomeStatus(caregivers: backend.status.caregivers, alerts: alerts);
      backend.push(const HomeChanged());
      await tester.pumpAndSettle();
    }

    /// Ends the timers before the test does.
    Future<void> close(WidgetTester tester) => tester.pumpWidget(const SizedBox());

    testWidgets('Mom is told only what really happened to her request', (tester) async {
      await pump(tester, AppMode.parent);
      await online(tester);
      expect(find.text('Connected to Ahmed'), findsOneWidget);

      await tester.tap(find.text('I need help'));
      await tester.pump(const Duration(seconds: 1));
      expect(backend.calls, contains('help'));
      expect(find.text('Sending your request…'), findsOneWidget);

      backend.push(const HelpProgress(HelpStatus.retrying));
      await tester.pump(const Duration(seconds: 1));
      expect(find.text('Not sent yet'), findsOneWidget);

      final request = _alert('h', AlertKind.help);
      backend.push(HelpProgress(HelpStatus.delivered, alert: request));
      await tester.pumpAndSettle();
      expect(find.text('Your request was sent'), findsOneWidget);
      expect(find.textContaining('knows'), findsNothing);

      await change(tester, [_alert('h', AlertKind.help, seen: true, by: 'Ahmed')]);
      expect(find.text('Ahmed knows you need help.'), findsOneWidget);

      await change(tester, []);
      expect(find.text('I need help'), findsOneWidget);
      await close(tester);
    });

    testWidgets('without internet Mom can still ask for help and call', (tester) async {
      backend.fails = true;
      await pump(tester, AppMode.parent);
      expect(find.text('No connection'), findsOneWidget);
      expect(find.text('I need help'), findsOneWidget);
      await tester.tap(find.text('123'));
      await tester.tap(find.text('Call Ahmed'));
      await tester.pumpAndSettle();
      expect(opened.map((u) => u.toString()), ['tel:123', 'tel:+201012345678']);
      expect(find.text('Calling'), findsNothing);
      await close(tester);
    });

    testWidgets('no made-up medicine on Mom\'s phone', (tester) async {
      await pump(tester, AppMode.parent);
      expect(find.textContaining('Concor'), findsNothing);
      expect(find.text('I took it'), findsNothing);
      expect(find.text('Good evening, Mom'), findsOneWidget);
      expect(find.text('1:05'), findsOneWidget);
      await close(tester);
    });

    Future<void> routine(WidgetTester tester, List<RoutineItem> items) async {
      backend.status = HomeStatus(
        caregivers: backend.status.caregivers,
        devices: backend.status.devices,
        alerts: backend.status.alerts,
        routine: items,
      );
      backend.push(const HomeChanged());
      await tester.pumpAndSettle();
    }

    testWidgets('a reminder opens by itself and the answer stays, sent or not', (tester) async {
      final state = await pump(tester, AppMode.parent);
      await routine(tester, [_med('a', due: _noon), _med('b', due: _noon)]);
      expect(find.textContaining('Pill a'), findsOneWidget);
      expect(find.text('Raaey is speaking…'), findsNothing);
      await tester.tap(find.text('I took my medicine'));
      await tester.pumpAndSettle();
      expect(find.textContaining("I'll let Ahmed know"), findsOneWidget);

      // The backend hasn't got it yet: she must not be asked twice.
      backend.push(const HomeChanged());
      await tester.pumpAndSettle();
      // She doesn't have to close the thank-you to be asked about the next one.
      await tester.pump(const Duration(seconds: 10));
      await tester.pumpAndSettle();
      expect(find.textContaining('Pill b'), findsOneWidget);
      await tester.tap(find.text('Remind me later'));
      await tester.pumpAndSettle();
      expect(backend.calls, containsAllInOrder(['took a', 'later b']));
      await tester.tap(find.text('Back'));
      await tester.pumpAndSettle();
      expect(state.parentScreen, ParentScreen.home);

      // Everything arrived, and then Ahmed asks again about the second one.
      backend.pending = [];
      await routine(tester, [
        _med('a', due: _noon, state: ReminderState.taken),
        _med('b', due: _noon, state: ReminderState.sent),
      ]);
      await tester.pumpAndSettle();
      backend.push(const HomeChanged());
      await tester.pumpAndSettle();
      expect(find.textContaining('Pill b'), findsOneWidget);
      // Removing it closes the question.
      await routine(tester, []);
      expect(state.parentScreen, ParentScreen.home);
      await close(tester);
    });

    testWidgets('a missed medicine is not asked about hours later', (tester) async {
      final state = await pump(tester, AppMode.parent);
      await routine(tester, [
        _med('old', due: _noon.subtract(const Duration(hours: 2))),
        _med('soon', due: _noon.add(const Duration(minutes: 50))),
      ]);
      expect(state.parentScreen, ParentScreen.home);
      expect(find.text('Pill soon · 1:55 pm'), findsOneWidget);
      expect(find.text('I took it'), findsOneWidget);
      await routine(tester, [_med('far', due: _noon.add(const Duration(hours: 3)))]);
      expect(find.text('I took it'), findsNothing);
      await close(tester);
    });

    testWidgets('without internet since yesterday the phone still reminds', (tester) async {
      final yesterday = _noon.subtract(const Duration(days: 1));
      backend
        ..fails = true
        ..loadedAt = yesterday
        ..status = HomeStatus(routine: [_med('a', due: yesterday, state: ReminderState.taken)]);
      await pump(tester, AppMode.parent);
      expect(find.textContaining('Pill a'), findsOneWidget);
      expect(find.text('I took my medicine'), findsOneWidget);
      await close(tester);
    });

    testWidgets('a meal is not called medicine', (tester) async {
      await pump(tester, AppMode.parent);
      await routine(tester, [_med('a', due: _noon, type: RoutineType.meal)]);
      expect(find.text("It's time: Pill a"), findsOneWidget);
      expect(find.text('I took my medicine'), findsNothing);
      await tester.tap(find.text('Done'));
      await tester.pumpAndSettle();
      expect(backend.calls, contains('took a'));
      await close(tester);
    });

    testWidgets('the caregiver adds, changes and removes for both phones', (tester) async {
      final state = await pump(tester, AppMode.caregiver);
      RoutineDraft draft(String name) => RoutineDraft(
            type: RoutineType.med,
            name: name,
            minutes: 840,
            days: {...allDays},
            remind: true,
          );
      const s = AppStringsEn(_mom);
      state.saveRoutine(draft('Concor'), s);
      expect(state.routine.single.name, 'Concor');
      await tester.pumpAndSettle();
      expect(find.text('Routine saved'), findsOneWidget);
      final id = state.routine.single.id;
      // Two quick changes arrive in order.
      state
        ..toggleRoutineReminder(id)
        ..toggleRoutineReminder(id);
      await tester.pumpAndSettle();
      expect(backend.calls.where((c) => c.startsWith('save')), [
        'save Concor 840 true',
        'save Concor 840 false',
        'save Concor 840 true',
      ]);
      expect(state.routine.single.remind, isTrue);

      backend.fails = true;
      state.saveRoutine(draft('Aspirin'), s, editingId: id);
      await tester.pump(const Duration(milliseconds: 300));
      expect(find.textContaining("Couldn't save"), findsOneWidget);
      expect(state.routine.single.name, 'Concor');
      state.deleteRoutine(id);
      await tester.pump(const Duration(milliseconds: 300));
      expect(state.routine, hasLength(1));
      backend.fails = false;
      state.deleteRoutine(id);
      await tester.pumpAndSettle();
      expect(state.routine, isEmpty);
      await tester.pump(const Duration(seconds: 3));
      await close(tester);
    });

    testWidgets('the caregiver sees what was not confirmed and asks again', (tester) async {
      await pump(tester, AppMode.caregiver);
      await routine(tester, [
        _med('a', due: _noon.subtract(const Duration(minutes: 30))),
        _med('b', due: _noon.subtract(const Duration(minutes: 30)), state: ReminderState.taken),
        _med('c', due: _noon.subtract(const Duration(minutes: 5))),
      ]);
      expect(find.text('Pill a · 12:35 pm'), findsOneWidget);
      expect(find.text('Pill b · 12:35 pm'), findsNothing);
      expect(find.text('Pill c · 1:00 pm'), findsNothing);
      await tester.tap(find.text('Remind her'));
      await tester.pumpAndSettle();
      expect(backend.calls, contains('remind a'));
      expect(find.text('You asked her again'), findsOneWidget);
      // Her phone isn't connected, so nothing claims that it arrived.
      expect(find.text("It will show when Raaey is open on Mom's phone"), findsOneWidget);
      await tester.pump(const Duration(seconds: 3));
      await close(tester);
    });

    testWidgets('a possible fall asks Mom, and her answer must arrive', (tester) async {
      await pump(tester, AppMode.parent);
      await change(tester, [_alert('f', AlertKind.fall)]);
      expect(find.text('Are you okay, Mom?'), findsOneWidget);

      backend.fails = true;
      await tester.tap(find.text("Yes, I'm fine"));
      await tester.pump(const Duration(milliseconds: 500));
      expect(find.text('Are you okay, Mom?'), findsOneWidget);

      backend.fails = false;
      await tester.tap(find.text("Yes, I'm fine"));
      await tester.pumpAndSettle(const Duration(seconds: 1));
      expect(find.text('Are you okay, Mom?'), findsNothing);
      await close(tester);
    });

    testWidgets('the caregiver never sees made-up reassurance', (tester) async {
      await pump(tester, AppMode.caregiver);
      expect(find.text('No connection'), findsWidgets);
      await online(tester);
      expect(find.text('All quiet'), findsWidgets);
      for (final made in ['Mom is doing well', 'Moved 3 minutes', '92%', '2:00 pm medicine']) {
        expect(find.textContaining(made, skipOffstage: false), findsNothing, reason: made);
      }
      await close(tester);
    });

    testWidgets('opening an alert tells Mom, and it stays the one being answered', (tester) async {
      final state = await pump(tester, AppMode.caregiver);
      await online(tester);
      await change(tester, [_alert('a', AlertKind.help)]);
      expect(find.text('Mom asked for help'), findsWidgets);
      await tester.tap(find.text('Check now'));
      await tester.pumpAndSettle();
      expect(backend.calls, contains('seen a'));

      await change(tester, [
        _alert('b', AlertKind.fall, minutesAgo: 0),
        _alert('a', AlertKind.help, seen: true),
      ]);
      expect(state.currentAlert?.id, 'b');
      await tester.ensureVisible(find.text("She's been taken care of"));
      await tester.tap(find.text("She's been taken care of"));
      await tester.pumpAndSettle();
      expect(backend.calls, contains('resolve a false'));
      expect(find.text('Marked as resolved'), findsOneWidget);
      await close(tester);
    });

    testWidgets('an alert is not shown as closed when that failed', (tester) async {
      await pump(tester, AppMode.caregiver);
      await change(tester, [_alert('a', AlertKind.fall)]);
      await tester.tap(find.text('Check now'));
      await tester.pumpAndSettle();
      backend.fails = true;
      await tester.ensureVisible(find.text("False alarm, she's fine"));
      await tester.tap(find.text("False alarm, she's fine"));
      await tester.pump(const Duration(milliseconds: 500));
      expect(find.text('Marked as resolved'), findsNothing);
      expect(find.text('Something went wrong. Try again.'), findsOneWidget);
      await tester.pump(const Duration(seconds: 3));
      await close(tester);
    });

    testWidgets('a new caregiver gives both names before linking', (tester) async {
      backend.cared = CaredFor.unknown;
      final state = await pump(tester, AppMode.caregiver, known: false);
      expect(backend.calls, isEmpty);
      await tester.tap(find.text('Get started'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), '010 1234 5678');
      await tester.tap(find.text('Send code'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), '482913');
      await tester.pumpAndSettle();
      expect(find.text("What's your name?"), findsOneWidget);
      await tester.enterText(find.byType(TextField), 'Ahmed');
      await tester.tap(find.text('Confirm'));
      await tester.pump(const Duration(milliseconds: 500));
      await tester.pumpAndSettle();
      expect(backend.name, 'Ahmed');

      expect(find.text('Who are you caring for?'), findsOneWidget);
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(find.text('Enter a name.'), findsOneWidget);
      expect(find.text('Choose woman or man.'), findsOneWidget);
      await tester.enterText(find.byType(TextField).first, 'Mahmoud');
      await tester.tap(find.text('Man'));
      await tester.enterText(find.byType(TextField).last, '12');
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(backend.cared, CaredFor.unknown);
      await tester.enterText(find.byType(TextField).last, '011 1234 5678');
      await tester.tap(find.text('Save'));
      await tester.pump(const Duration(milliseconds: 500));
      expect(backend.cared, _dad);

      // Pressing Done does nothing until the phone has really connected.
      await tester.pump(const Duration(seconds: 3));
      expect(find.text("Waiting for Mahmoud's phone to connect…"), findsOneWidget);
      await tester.tap(find.text('Done'));
      await tester.pump();
      expect(state.signedIn, isFalse);

      // The code was accepted, but the phone hasn't been heard from yet.
      backend.phone = const LinkedDevice(id: 'new', isCamera: false, name: 'Mom');
      await tester.pump(const Duration(seconds: 3));
      await tester.pump();
      expect(find.text("Mahmoud's phone is connected"), findsNothing);

      backend.phone = LinkedDevice(id: 'new', isCamera: false, name: 'Mom', lastSeen: _noon);
      await tester.pump(const Duration(seconds: 3));
      await tester.pumpAndSettle();
      expect(find.text("Mahmoud's phone is connected"), findsOneWidget);
      expect(find.text("I'll do it later"), findsNothing);
      await tester.tap(find.text('Done'));
      await tester.pumpAndSettle();
      expect(state.status, LoadStatus.ready);
      await tester.pump(const Duration(seconds: 31));
      await close(tester);
    });

    testWidgets('an alert about a man uses his name and calls his number', (tester) async {
      backend.cared = _dad;
      await pump(tester, AppMode.caregiver);
      await online(tester);
      await change(tester, [_alert('a', AlertKind.help)]);
      expect(find.text('Mahmoud asked for help'), findsWidgets);
      await tester.tap(find.text('Check now'));
      await tester.pumpAndSettle();
      expect(find.text("He's been taken care of", skipOffstage: false), findsOneWidget);
      await tester.ensureVisible(find.text('Call Mahmoud now'));
      await tester.tap(find.text('Call Mahmoud now'));
      await tester.pumpAndSettle();
      expect(opened, [Uri.parse('tel:+201112345678')]);
      await close(tester);
    });

    testWidgets('his own phone speaks to him by name, also without internet', (tester) async {
      backend
        ..cared = _dad
        ..fails = true;
      await pump(tester, AppMode.parent);
      expect(find.text('Good evening, Mahmoud'), findsOneWidget);
      await close(tester);
    });

    testWidgets('an older account is asked who it is for', (tester) async {
      backend.cared = CaredFor.unknown;
      await pump(tester, AppMode.caregiver);
      await online(tester);
      await tester.tap(find.text('Who are you caring for?'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).first, 'Mahmoud');
      await tester.tap(find.text('Man'));
      backend.fails = true;
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(find.text('Save'), findsOneWidget);
      backend.fails = false;
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(backend.cared, const CaredFor(name: 'Mahmoud', gender: Gender.male));
      expect(find.text('Who are you caring for?'), findsNothing);
      expect(find.text('Mahmoud'), findsWidgets);
      await close(tester);
    });

    testWidgets('linking again waits for the new phone, not the old one', (tester) async {
      backend.phone = LinkedDevice(id: 'old', isCamera: false, name: 'Mom', lastSeen: _noon);
      await pump(tester, AppMode.caregiver);
      await tester.pumpWidget(const SizedBox());
      final state = AppState(locale: const Locale('en'), service: backend, signedIn: true);
      addTearDown(state.dispose);
      await tester.pumpWidget(AppScope(
        state: state,
        child: MaterialApp(home: LinkMomPage(onDone: () {}, onBack: () {})),
      ));
      await tester.pump(const Duration(seconds: 5));
      await tester.pump();
      expect(find.text("Mom's phone is connected"), findsNothing);

      backend.fails = true;
      await tester.pump(const Duration(seconds: 3));
      backend.fails = false;
      backend.phone = LinkedDevice(id: 'new', isCamera: false, name: 'Mom', lastSeen: _noon);
      await tester.pump(const Duration(seconds: 3));
      await tester.pumpAndSettle();
      expect(find.text("Mom's phone is connected"), findsOneWidget);
      await close(tester);
    });

    testWidgets('a code that ran out is replaced, not waited on forever', (tester) async {
      final state = AppState(locale: const Locale('en'), service: backend, signedIn: true);
      addTearDown(state.dispose);
      await tester.pumpWidget(AppScope(
        state: state,
        child: MaterialApp(home: LinkMomPage(onDone: () {}, onBack: () {})),
      ));
      await tester.pump();
      await tester.pump(const Duration(minutes: 31));
      expect(find.text('This code has expired.'), findsOneWidget);
      await tester.tap(find.text('Get a new code'));
      await tester.pump(const Duration(milliseconds: 200));
      await tester.pump();
      expect(find.text("Waiting for Mom's phone to connect…"), findsOneWidget);
      await close(tester);
    });

    testWidgets('an unlinked phone goes back to the linking screen', (tester) async {
      final state = await pump(tester, AppMode.parent);
      backend.push(const SignedOut());
      await tester.pumpAndSettle();
      expect(state.linked, isFalse);
      expect(find.text('Welcome to Raaey'), findsOneWidget);
      await close(tester);
    });
  });

  group('requests', () {
    late _MemoryStore store;
    var refreshes = 0;
    var signedOut = 0;

    ApiClient client(Future<http.Response> Function(http.Request) answer) =>
        ApiClient(Uri.parse('http://localhost'), store, client: MockClient(answer))
          ..onSignedOut = (() => signedOut++);

    setUp(() {
      store = _MemoryStore()..values['raaey.refreshToken'] = 'r0';
      refreshes = signedOut = 0;
    });

    http.Response json(int status, Object body) => http.Response(jsonEncode(body), status);

    test('share one refresh and save the new token', () async {
      final api = client((request) async {
        if (request.url.path == '/auth/refresh') {
          await Future<void>.delayed(const Duration(milliseconds: 20));
          expect(jsonDecode(request.body), {'refresh_token': 'r$refreshes'});
          refreshes++;
          return json(200, {'access_token': 'a$refreshes', 'refresh_token': 'r$refreshes'});
        }
        // a1 has expired by now.
        return request.headers['Authorization'] == 'Bearer a2' ? json(200, {}) : json(401, {});
      });
      await api.restore();
      await Future.wait([for (var i = 0; i < 5; i++) api.get('/me')]);
      expect(refreshes, 2);
      expect(store.values['raaey.refreshToken'], 'r2');
      expect(signedOut, 0);
    });

    test('a lost connection never signs anyone out', () async {
      final api = client((_) async => throw http.ClientException('no internet'));
      await api.restore();
      await expectLater(api.get('/me'), throwsA(isA<ServiceException>()));
      expect(store.values, isNotEmpty);
      expect(signedOut, 0);
    });

    test('a refused refresh signs out once', () async {
      final api = client((_) async => json(401, {}));
      await api.restore();
      for (var i = 0; i < 2; i++) {
        await expectLater(api.get('/me'), throwsA(isA<ServiceException>()));
      }
      expect(store.values, isEmpty);
      expect(signedOut, 1);
    });

    test('errors say what the person can do', () async {
      for (final (status, body, problem) in [
        (400, '{"error": {"code": "wrong_code"}}', ServiceProblem.wrongCode),
        (429, '{"error": {"code": "too_many_tries"}}', ServiceProblem.tooManyTries),
        (200, '<html>Hotel Wi-Fi</html>', ServiceProblem.failed),
        (502, 'Bad gateway', ServiceProblem.failed),
      ]) {
        final api = client((_) async => http.Response(body, status));
        await expectLater(
          api.postOpen('/device/link', {}),
          throwsA(isA<ServiceException>().having((e) => e.problem, 'problem', problem)),
        );
      }
    });

    test('a release build needs https', () {
      expect(() => AppConfig.checkAddress('http://raaey.app', release: true), throwsArgumentError);
      expect(() => AppConfig.checkAddress('raaey', release: false), throwsArgumentError);
      expect(AppConfig.checkAddress('https://raaey.app', release: true).host, 'raaey.app');
    });
  });

  group('answers about medicine', () {
    RoutineAnswer answer(String id) =>
        RoutineAnswer(itemId: id, dueAt: _noon, at: _noon, taken: true);

    test('arrive in order after a restart without internet', () async {
      final sent = <String>[];
      AnswerSender sender({required bool offline}) => AnswerSender(
            delays: const [0],
            send: (a) async {
              if (offline) throw const ServiceException(ServiceProblem.offline);
              sent.add(a.itemId);
            },
            onSent: () {},
          );
      final first = sender(offline: true);
      await first.add(answer('a'));
      await first.add(answer('b'));
      await Future<void>.delayed(const Duration(milliseconds: 20));
      first.dispose();

      final second = sender(offline: false);
      unawaited(second.add(answer('c')));
      await second.resume();
      await Future<void>.delayed(const Duration(milliseconds: 20));
      expect(sent, ['a', 'b', 'c']);
      expect(second.pending, isEmpty);
      final third = sender(offline: false);
      await third.resume();
      expect(third.pending, isEmpty);
    });

    test('a refused one does not hold up the rest', () async {
      final sent = <String>[];
      final sender = AnswerSender(
        send: (a) async {
          if (a.itemId == 'a') throw const ServiceException(ServiceProblem.refused);
          sent.add(a.itemId);
        },
        onSent: () {},
      );
      await sender.add(answer('a'));
      await sender.add(answer('b'));
      await Future<void>.delayed(const Duration(milliseconds: 20));
      expect(sent, ['b']);
    });
  });

  group('asking for help', () {
    test('keeps trying with the same ID, and remembers over a restart', () async {
      final ids = <String>[];
      final progress = <HelpStatus>[];
      HelpSender sender({required int failures}) => HelpSender(
            delays: const [0],
            send: (id, at) async {
              ids.add(id);
              if (ids.length <= failures) throw const ServiceException(ServiceProblem.offline);
              return _alert('h', AlertKind.help);
            },
            onProgress: (status, _) => progress.add(status),
          );

      final first = sender(failures: 1000);
      await first.ask();
      await first.ask();
      await Future<void>.delayed(const Duration(milliseconds: 30));
      first.dispose();
      expect(progress, contains(HelpStatus.retrying));
      expect(ids.length, greaterThan(1));

      final second = sender(failures: ids.length + 2);
      await second.resume();
      await Future<void>.delayed(const Duration(milliseconds: 50));
      expect(progress.last, HelpStatus.delivered);
      expect(ids.toSet(), hasLength(1));

      final sent = ids.length;
      await sender(failures: 0).resume();
      await Future<void>.delayed(const Duration(milliseconds: 10));
      expect(ids, hasLength(sent));
    });

    test('a press just as the last one is delivered is also sent', () async {
      late HelpSender sender;
      final ids = <String>[];
      sender = HelpSender(
        send: (id, at) async {
          ids.add(id);
          return _alert('h', AlertKind.help);
        },
        onProgress: (status, _) {
          if (status == HelpStatus.delivered && ids.length == 1) unawaited(sender.ask());
        },
      );
      await sender.ask();
      await Future<void>.delayed(const Duration(milliseconds: 30));
      expect(ids.toSet(), hasLength(2));
    });
  });

  test('the live connection comes back by itself, with the token in a message', () async {
    final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    addTearDown(() => server.close(force: true));
    final hellos = <Object?>[];
    final paths = <String>[];
    server.transform(WebSocketTransformer()).listen((socket) {
      socket.listen((hello) {
        hellos.add(jsonDecode(hello as String));
        // The first token is refused, the second connection drops.
        if (hellos.length == 1) {
          socket.close(4401);
          return;
        }
        socket.add('{"type": "ready"}');
        if (hellos.length == 2) socket.close();
      });
    });
    var rejected = 0;
    final states = <bool>[];
    final live = LiveConnection(
      uri: Uri.parse('ws://127.0.0.1:${server.port}/live'),
      token: () async => 'token$rejected',
      onRejected: () async => rejected++,
      onChanged: () => paths.add('changed'),
      onOnline: states.add,
      delays: const [0],
    )..start();
    await Future<void>.delayed(const Duration(milliseconds: 400));
    live.stop();
    expect(hellos, [
      {'token': 'token0'},
      {'token': 'token1'},
      {'token': 'token1'},
    ]);
    expect(rejected, 1);
    expect(states, [false, true, false, true]);
    expect(paths, hasLength(2));
  });
}
