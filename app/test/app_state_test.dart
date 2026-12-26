import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:raaey/data/raaey_service.dart';
import 'package:raaey/data/sample_service.dart';
import 'package:raaey/l10n/app_strings.dart';
import 'package:raaey/models/care_models.dart';
import 'package:raaey/state/app_state.dart';
import 'package:raaey/utils/formatters.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  const ar = AppStringsAr();
  const en = AppStringsEn();

  group('formatters', () {
    test('formats times in both languages', () {
      expect(formatTime(14 * 60, en), '2:00 pm');
      expect(formatTime(9 * 60 + 5, en), '9:05 am');
      expect(formatTime(0, en), '12:00 am');
      expect(formatTime(14 * 60, ar), '٢:٠٠ م');
    });

    test('formats day sets', () {
      expect(formatDays(allDays, en), 'Every day');
      expect(formatDays({4, 0, 2}, en), 'Sat, Mon, Wed');
      expect(formatDays({0, 2, 4}, ar), 'سبت، اتنين، أربع');
    });
  });

  group('AppState', () {
    late AppState state;

    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      state = AppState(
        locale: const Locale('en'),
        service: SampleRaaeyService(delay: Duration.zero),
      );
      await state.load();
    });
    tearDown(() => state.dispose());

    test('finds the next routine item and next medicine', () {
      expect(state.nextRoutineItem?.nameFor(false), 'Lunch');
      expect(state.nextMedicine?.nameFor(false), 'Concor 5 mg');
    });

    test('a simulated fall raises an alert and asks Mom', () {
      state.simulateFall();
      expect(state.alertActive, isTrue);
      expect(state.isFall, isTrue);
      expect(state.parentScreen, ParentScreen.prompt);
      expect(state.showMedStrip, isFalse);

      state.parentIsFine();
      expect(state.alertActive, isFalse);
      expect(state.log.first.kind, LogKind.saidFine);
    });

    test('asking for help raises a help alert', () {
      state.parentAskForHelp();
      expect(state.alertActive, isTrue);
      expect(state.alertKind, AlertKind.help);
      expect(state.parentScreen, ParentScreen.helpSent);
    });

    test('reminders can only be sent once until Mom answers', () {
      state.remindMom();
      expect(state.reminderSent, isTrue);
      expect(state.log.length, 1);
      state.remindMom();
      expect(state.log.length, 1);

      state.reminderLater();
      expect(state.reminderSent, isFalse);
      expect(state.reminderOutcome, ReminderOutcome.later);
    });

    test('adds, edits and removes routine items', () {
      final before = state.routine.length;
      state.saveRoutine(
        RoutineDraft(
          type: RoutineType.custom,
          customType: 'Physio',
          name: '',
          minutes: 16 * 60,
          days: {1, 3},
          remind: true,
        ),
        en,
      );
      expect(state.routine.length, before + 1);
      final added = state.routine.firstWhere((r) => r.minutes == 16 * 60);
      expect(added.nameFor(false), 'Physio');
      expect(state.customTypes, ['Physio']);

      state.toggleRoutineReminder(added.id);
      expect(state.routine.firstWhere((r) => r.id == added.id).remind, isFalse);

      state.deleteRoutine(added.id);
      expect(state.routine.length, before);
    });

    test('editing keeps the bilingual sample name when unchanged', () {
      final lunch = state.routine.firstWhere((r) => r.nameFor(false) == 'Lunch');
      state.saveRoutine(
        RoutineDraft(
          type: lunch.type,
          name: 'Lunch',
          minutes: 13 * 60,
          days: lunch.days,
          remind: lunch.remind,
        ),
        en,
        editingId: lunch.id,
      );
      final edited = state.routine.firstWhere((r) => r.id == lunch.id);
      expect(edited.nameFor(true), 'الغدا');
      expect(edited.minutes, 13 * 60);
    });

    test('back navigation returns to home', () {
      state.go(CareScreen.live);
      expect(state.canGoBack, isTrue);
      expect(state.activeTab, CareScreen.home);
      state.handleBack();
      expect(state.screen, CareScreen.home);
      expect(state.canGoBack, isFalse);
    });

    test('reset restores the sample data', () {
      state.simulateFall();
      state.takeMedicine();
      state.reset();
      expect(state.alertActive, isFalse);
      expect(state.medTaken, isFalse);
      expect(state.log, isEmpty);
    });
  });

  test('Arabic and English have matching day lists', () {
    expect(ar.dayShort.length, 7);
    expect(en.dayShort.length, 7);
    expect(ar.dayNames.length, 7);
    expect(en.dayNames.length, 7);
  });

  group('loading and saving', () {
    setUp(() => SharedPreferences.setMockInitialValues({}));

    test('starts loading and becomes ready with the routine', () async {
      final state = AppState(service: SampleRaaeyService(delay: Duration.zero));
      addTearDown(state.dispose);
      expect(state.status, LoadStatus.loading);
      await state.load();
      expect(state.status, LoadStatus.ready);
      expect(state.routine, isNotEmpty);
    });

    test('reports offline and failed loads', () async {
      for (final (problem, status) in [
        (ServiceProblem.offline, LoadStatus.offline),
        (ServiceProblem.failed, LoadStatus.failed),
      ]) {
        final state = AppState(service: SampleRaaeyService(delay: Duration.zero, problem: problem));
        await state.load();
        expect(state.status, status);
        state.dispose();
      }
    });

    test('routine changes are kept between launches', () async {
      final first = AppState(service: SampleRaaeyService(delay: Duration.zero));
      await first.load();
      final before = first.routine.length;
      first.saveRoutine(
        RoutineDraft(
          type: RoutineType.med,
          name: 'Vitamin D',
          minutes: 8 * 60,
          days: allDays,
          remind: true,
        ),
        const AppStringsEn(),
      );
      first.deleteRoutine(first.routine.first.id);
      await Future<void>.delayed(Duration.zero);
      first.dispose();

      final second = AppState(service: SampleRaaeyService(delay: Duration.zero));
      addTearDown(second.dispose);
      await second.load();
      expect(second.routine.length, before);
      expect(second.routine.map((i) => i.nameFor(false)), contains('Vitamin D'));
    });

    test('a failed save keeps the change and says so', () async {
      final state = AppState(service: _SaveFails());
      addTearDown(state.dispose);
      await state.load();
      state.deleteRoutine(state.routine.first.id);
      await Future<void>.delayed(Duration.zero);
      expect(state.toast?.kind, ToastKind.saveFailed);
    });
  });
}

/// Loads normally but can't save, like a phone that lost its connection.
class _SaveFails extends SampleRaaeyService {
  _SaveFails() : super(delay: Duration.zero);

  @override
  Future<void> saveRoutine(List<RoutineItem> routine) async =>
      throw const ServiceException(ServiceProblem.offline);
}
