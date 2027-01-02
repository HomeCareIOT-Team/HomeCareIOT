import 'care_models.dart';
import 'cared_for.dart';

/// What the backend knows about Mom's home right now.
class HomeStatus {
  const HomeStatus({
    this.alerts = const [],
    this.events = const [],
    this.devices = const [],
    this.caregivers = const [],
    this.myName,
    this.person = CaredFor.unknown,
    this.routine = const [],
    this.loadedAt,
  });

  /// Newest first. Mom's phone only gets the ones that are still active.
  final List<CareAlert> alerts;

  /// The timeline, newest first (caregiver app only).
  final List<CareEvent> events;

  /// Caregiver app only.
  final List<LinkedDevice> devices;

  /// Who to call, in order (Mom's app only).
  final List<Contact> caregivers;

  /// The signed-in caregiver's name, if they have given one.
  final String? myName;

  /// Who is being cared for.
  final CaredFor person;

  /// Medicines, meals and everything else, each with how it stands today.
  final List<RoutineItem> routine;

  /// When the backend said all this.
  final DateTime? loadedAt;

  /// The alert to show first: the newest one nobody has seen yet, and a request
  /// for help before a possible fall.
  CareAlert? get current {
    CareAlert? best;
    int rank(CareAlert a) => (a.seen ? 0 : 2) + (a.kind == AlertKind.help ? 1 : 0);
    for (final alert in alerts) {
      if (!alert.resolved && (best == null || rank(alert) > rank(best))) best = alert;
    }
    return best;
  }

  CareAlert? alert(String id) {
    for (final alert in alerts) {
      if (alert.id == id) return alert;
    }
    return null;
  }

  /// The same status with [changed] in place of its older version.
  HomeStatus withAlert(CareAlert changed) => HomeStatus(
        alerts: [changed, ...alerts.where((a) => a.id != changed.id)]
          ..sort((a, b) => b.occurredAt.compareTo(a.occurredAt)),
        events: events,
        devices: devices,
        caregivers: caregivers,
        myName: myName,
        person: person,
        routine: routine,
        loadedAt: loadedAt,
      );

  /// The same status with [changed] added, or in place of its older version.
  HomeStatus withItem(RoutineItem changed) =>
      _withRoutine([...routine.where((item) => item.id != changed.id), changed]);

  HomeStatus withoutItem(String id) =>
      _withRoutine([...routine.where((item) => item.id != id)]);

  HomeStatus _withRoutine(List<RoutineItem> routine) => HomeStatus(
        alerts: alerts,
        events: events,
        devices: devices,
        caregivers: caregivers,
        myName: myName,
        person: person,
        routine: routine,
        loadedAt: loadedAt,
      );
}

enum AlertResolution { handled, falseAlarm, parentFine }

class CareAlert {
  const CareAlert({
    required this.id,
    required this.kind,
    required this.occurredAt,
    this.room,
    this.seen = false,
    this.seenBy,
    this.resolved = false,
    this.resolution,
  });

  final String id;
  final AlertKind kind;
  final DateTime occurredAt;
  final String? room;

  /// Whether a caregiver has opened it, and who, if they gave a name.
  final bool seen;
  final String? seenBy;
  final bool resolved;
  final AlertResolution? resolution;
}

class CareEvent {
  const CareEvent({
    required this.kind,
    required this.at,
    this.caregiver,
    this.byParent = false,
    this.detail,
  });

  final LogKind kind;
  final DateTime at;
  final String? caregiver;
  final bool byParent;

  /// The medicine or routine item it is about.
  final String? detail;
}

class LinkedDevice {
  const LinkedDevice({this.id = '', required this.isCamera, required this.name, this.room, this.lastSeen});

  final String id;
  final bool isCamera;
  final String name;
  final String? room;
  final DateTime? lastSeen;

  /// A connected device reports about three times a minute.
  bool isOnline(DateTime now) =>
      lastSeen != null && now.difference(lastSeen!) < const Duration(minutes: 3);
}

class Contact {
  const Contact({this.name, required this.phone});

  final String? name;
  final String phone;
}

/// How far Mom's request for help has got.
enum HelpStatus {
  none,
  sending,

  /// It didn't get through yet. The app keeps trying.
  retrying,

  /// The backend has it. Not yet seen by anyone.
  delivered,
}
