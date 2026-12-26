import 'package:flutter/material.dart';

import '../l10n/app_strings.dart';
import '../models/care_models.dart';
import '../utils/formatters.dart';
import 'app_state.dart';

/// One row on the activity timeline.
class TimelineItem {
  const TimelineItem(this.icon, this.title, this.detail, this.tone);

  final IconData icon;
  final String title;
  final String detail;
  final EventTone tone;
}

/// The day's timeline: this session's events first, then the sample morning.
List<TimelineItem> buildTimeline(AppState state, AppStrings s) => [
      for (final entry in state.log) _fromLog(entry, s),
      TimelineItem(Icons.weekend_rounded, s.ev4, s.ev4d, EventTone.info),
      TimelineItem(Icons.restaurant_rounded, s.ev3, s.ev3d, EventTone.info),
      TimelineItem(Icons.medication_rounded, s.ev2, s.ev2d, EventTone.ok),
      TimelineItem(Icons.wb_sunny_rounded, s.ev1, s.ev1d, EventTone.info),
    ];

String targetName(CallTarget target, AppStrings s) => switch (target) {
      CallTarget.ahmed => s.ahmed,
      CallTarget.mom => s.mom,
      CallTarget.ambulance => '${s.ambulance} ${s.numAmbulance}',
      CallTarget.police => '${s.police} ${s.numPolice}',
      CallTarget.fire => '${s.fire} ${s.numFire}',
      CallTarget.gas => '${s.gas} ${s.numGas}',
    };

String serviceLabel(CallTarget target, AppStrings s) => switch (target) {
      CallTarget.ambulance => s.ambulance,
      CallTarget.police => s.police,
      CallTarget.fire => s.fire,
      CallTarget.gas => s.gas,
      CallTarget.ahmed => s.ahmed,
      CallTarget.mom => s.mom,
    };

String serviceNumber(CallTarget target, AppStrings s) => switch (target) {
      CallTarget.ambulance => s.numAmbulance,
      CallTarget.police => s.numPolice,
      CallTarget.fire => s.numFire,
      CallTarget.gas => s.numGas,
      _ => '',
    };

IconData serviceIcon(CallTarget target) => switch (target) {
      CallTarget.ambulance => Icons.emergency_rounded,
      CallTarget.police => Icons.local_police_rounded,
      CallTarget.fire => Icons.local_fire_department_rounded,
      CallTarget.gas => Icons.gas_meter_rounded,
      _ => Icons.call_rounded,
    };

TimelineItem _fromLog(LogEntry e, AppStrings s) {
  final by = switch (e.actor) {
    Actor.caregiver => '${s.logByCaregiver} · ${s.justNow}',
    Actor.parent => '${s.logByParent} · ${s.justNow}',
    Actor.system => s.justNow,
  };
  return switch (e.kind) {
    LogKind.call => TimelineItem(
        Icons.call_rounded,
        s.logCallTo(targetName(e.target!, s)),
        by,
        emergencyServices.contains(e.target) ? EventTone.critical : EventTone.info,
      ),
    LogKind.reminderSent =>
      TimelineItem(Icons.notifications_active_rounded, s.logReminder, by, EventTone.info),
    LogKind.remindLater => TimelineItem(Icons.schedule_rounded, s.logLater, by, EventTone.info),
    LogKind.medTaken => TimelineItem(Icons.medication_rounded, s.logMedTaken, by, EventTone.ok),
    LogKind.askedHelp => TimelineItem(Icons.sos_rounded, s.logHelp, by, EventTone.critical),
    LogKind.saidFine => TimelineItem(Icons.check_rounded, s.logFine, by, EventTone.ok),
    LogKind.familyNotified => TimelineItem(Icons.forum_rounded, s.logFamily, by, EventTone.info),
    LogKind.falseAlarm => TimelineItem(Icons.check_rounded, s.logFalseAlarm, by, EventTone.ok),
    LogKind.routineUpdated => TimelineItem(
        Icons.event_repeat_rounded,
        s.logRoutine,
        '${e.routineName} · ${formatTime(e.routineMinutes ?? 0, s)}',
        EventTone.info,
      ),
  };
}

/// Text and icon for a toast.
(String, IconData) toastContent(ToastMessage toast, AppStrings s) =>
    switch (toast.kind) {
      ToastKind.calling => (s.callingName(targetName(toast.target!, s)), Icons.call_rounded),
      ToastKind.reminderSent => (s.toastReminderSent, Icons.notifications_active_rounded),
      ToastKind.familyNotified => (s.logFamily, Icons.forum_rounded),
      ToastKind.routineSaved => (s.toastRoutineSaved, Icons.event_repeat_rounded),
      ToastKind.routineDeleted => (s.toastRoutineDeleted, Icons.delete_rounded),
      ToastKind.saveFailed => (s.toastSaveFailed, Icons.cloud_off_rounded),
    };

/// Icon and tint colours for a routine type.
IconData routineIcon(RoutineItem item) => item.icon ?? routineTypeIcon(item.type);

IconData routineTypeIcon(RoutineType type) => switch (type) {
      RoutineType.med => Icons.medication_rounded,
      RoutineType.meal => Icons.restaurant_rounded,
      RoutineType.activity => Icons.directions_walk_rounded,
      RoutineType.sleep => Icons.bedtime_rounded,
      RoutineType.custom => Icons.category_rounded,
    };
