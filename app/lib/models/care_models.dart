import 'package:flutter/material.dart';

/// Text that sample data carries in both languages.
class LocalizedText {
  const LocalizedText(this.en, this.ar);

  final String en;
  final String ar;

  String of(bool arabic) => arabic ? ar : en;
}

enum AppMode { caregiver, parent }

/// Caregiver screens. [live], [settings] and [routine] sit under Home.
enum CareScreen { home, live, alerts, activity, devices, settings, routine }

/// Parent (simple mode) screens.
enum ParentScreen { home, prompt, reminder, reminderDone, calling, helpSent }

enum AlertKind { fall, help }

enum ReminderOutcome { took, later }

enum Actor { caregiver, parent, system }

/// People and services that can be called from the app.
enum CallTarget { ahmed, mom, ambulance, police, fire, gas }

const emergencyServices = [
  CallTarget.ambulance,
  CallTarget.police,
  CallTarget.fire,
  CallTarget.gas,
];

enum EventTone { ok, info, critical }

enum RoutineType { med, meal, activity, sleep, custom }

/// Days are indexed from Saturday, as the Egyptian week starts:
/// 0 Sat, 1 Sun, 2 Mon, 3 Tue, 4 Wed, 5 Thu, 6 Fri.
const allDays = <int>{0, 1, 2, 3, 4, 5, 6};

/// What happened to a routine item on one day.
enum ReminderState { pending, sent, snoozed, taken, missed }

/// How a routine item stands today, as the backend sees it.
class RoutineToday {
  const RoutineToday({
    required this.dueAt,
    required this.remindAt,
    this.state = ReminderState.pending,
    this.takenAt,
  });

  factory RoutineToday.fromJson(Map<String, dynamic> json) => RoutineToday(
        dueAt: DateTime.parse(json['due_at'] as String).toLocal(),
        remindAt: DateTime.parse(json['remind_at'] as String).toLocal(),
        state: ReminderState.values.asNameMap()[json['status']] ?? ReminderState.pending,
        takenAt: DateTime.tryParse('${json['taken_at']}')?.toLocal(),
      );

  final DateTime dueAt;

  /// When to ask. Later than [dueAt] after "Remind me later".
  final DateTime remindAt;
  final ReminderState state;
  final DateTime? takenAt;

  bool get taken => state == ReminderState.taken;
}

/// "I took it" or "Later", pressed on the parent's phone.
class RoutineAnswer {
  const RoutineAnswer({
    required this.itemId,
    required this.dueAt,
    required this.at,
    required this.taken,
  });

  factory RoutineAnswer.fromJson(Map<String, dynamic> json) => RoutineAnswer(
        itemId: json['item'] as String,
        dueAt: DateTime.parse(json['due_at'] as String),
        at: DateTime.parse(json['at'] as String),
        taken: json['answer'] == 'taken',
      );

  static const later = Duration(minutes: 30);

  final String itemId;
  final DateTime dueAt;
  final DateTime at;
  final bool taken;

  /// How the item stands once this answer has arrived.
  RoutineToday get result => RoutineToday(
        dueAt: dueAt,
        remindAt: taken ? dueAt : at.add(later),
        state: taken ? ReminderState.taken : ReminderState.snoozed,
        takenAt: taken ? at : null,
      );

  Map<String, dynamic> toJson() => {
        'item': itemId,
        'due_at': dueAt.toUtc().toIso8601String(),
        'at': at.toUtc().toIso8601String(),
        'answer': taken ? 'taken' : 'later',
      };
}

class RoutineItem {
  const RoutineItem({
    required this.id,
    required this.type,
    required this.minutes,
    required this.days,
    required this.remind,
    this.sampleName,
    this.name,
    this.customType,
    this.icon,
    this.today,
  }) : assert(sampleName != null || name != null);

  final String id;
  final RoutineType type;

  /// Name of a user-defined type when [type] is [RoutineType.custom].
  final String? customType;

  /// Optional icon that overrides the type's icon (e.g. a sun for waking up).
  final IconData? icon;

  /// Bilingual name used by sample data.
  final LocalizedText? sampleName;

  /// Name typed by the caregiver.
  final String? name;

  /// Minutes after midnight.
  final int minutes;
  final Set<int> days;
  final bool remind;

  /// Null on sample data, and when it isn't due today.
  final RoutineToday? today;

  String nameFor(bool arabic) => name ?? sampleName!.of(arabic);

  RoutineItem withRemind(bool value) => RoutineItem(
        id: id,
        type: type,
        customType: customType,
        icon: icon,
        sampleName: sampleName,
        name: name,
        minutes: minutes,
        days: days,
        remind: value,
        today: today,
      );
}

/// What the caregiver fills in when adding or editing a routine item.
class RoutineDraft {
  RoutineDraft({
    required this.type,
    required this.minutes,
    required this.days,
    required this.remind,
    this.name = '',
    this.customType = '',
    this.newCustomType = false,
  });

  RoutineType type;
  String customType;
  bool newCustomType;
  String name;
  int minutes;
  Set<int> days;
  bool remind;
}

enum LogKind {
  call,
  reminderSent,
  remindLater,
  medTaken,
  askedHelp,
  saidFine,
  familyNotified,
  falseAlarm,
  routineUpdated,
}

/// Something that happened during this session, shown on the timelines.
class LogEntry {
  const LogEntry(
    this.kind, {
    this.actor = Actor.system,
    this.target,
    this.routineName,
    this.routineMinutes,
  });

  final LogKind kind;
  final Actor actor;
  final CallTarget? target;
  final String? routineName;
  final int? routineMinutes;
}

enum ToastKind {
  calling,
  reminderSent,
  familyNotified,
  routineSaved,
  routineSavedLive,
  reminderWaiting,
  routineDeleted,
  saveFailed,
  callFailed,
  momNumberMissing,
  actionFailed,
}

class ToastMessage {
  const ToastMessage(this.kind, this.id, {this.target, this.detail});

  final ToastKind kind;
  final int id;
  final CallTarget? target;

  /// The number that couldn't be dialled.
  final String? detail;
}
