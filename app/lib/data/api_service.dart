import 'dart:async';
import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/care_models.dart';
import '../models/cared_for.dart';
import '../models/home_status.dart';
import 'answer_sender.dart';
import 'api_client.dart';
import 'help_sender.dart';
import 'live_connection.dart';
import 'phone_sign_in.dart';
import 'raaey_service.dart';

/// The Raaey backend (`backend/` in this repository).
class ApiRaaeyService implements LiveRaaeyService {
  ApiRaaeyService({required this.mode, required this.api, required this.phoneSignIn}) {
    api.onSignedOut = () {
      _live.stop();
      _add(const SignedOut());
    };
  }

  final AppMode mode;
  final ApiClient api;
  final PhoneSignIn phoneSignIn;

  final _updates = StreamController<ServiceUpdate>.broadcast();
  String? _homeId;

  static const _contactsKey = 'raaey.contacts';
  static const _personKey = 'raaey.person';
  static const _routineKey = 'raaey.parent.routine';

  late final _live = LiveConnection(
    uri: api.base.replace(scheme: api.base.scheme == 'https' ? 'wss' : 'ws', path: '/live'),
    token: api.token,
    onRejected: () async =>
        mode == AppMode.parent ? await api.get('/device/me') : await api.refresh(),
    onChanged: () => _add(const HomeChanged()),
    onOnline: (online) => _add(ConnectionChanged(online: online)),
  );

  late final _help = HelpSender(
    send: (id, at) async => _alert(await api.post('/device/alerts', {
      'event_id': id,
      'kind': 'help',
      'occurred_at': at.toIso8601String(),
    })),
    onProgress: (status, alert) => _add(HelpProgress(status, alert: alert)),
  );

  late final _answers = AnswerSender(
    send: (answer) => api.post(
      '/device/routine/${answer.itemId}/answer',
      answer.toJson()..remove('item'),
    ),
    onSent: () => _add(const HomeChanged()),
  );

  void _add(ServiceUpdate update) {
    if (!_updates.isClosed) _updates.add(update);
  }

  @override
  Stream<ServiceUpdate> get updates => _updates.stream;

  @override
  Future<bool> restore() => api.restore();

  @override
  Future<void> connect() async {
    _live.start();
    if (mode == AppMode.parent) await Future.wait([_help.resume(), _answers.resume()]);
  }

  @override
  void resume() => unawaited(connect());

  // ------------------------------------------------------- sign-in and linking

  @override
  Future<bool> sendSignInCode(String phone) async {
    final proof = await phoneSignIn.sendCode('+20$phone');
    if (proof == null) return true;
    await _signIn(proof);
    return false;
  }

  @override
  Future<void> verifySignInCode(String phone, String code) async =>
      _signIn(await phoneSignIn.confirm(code));

  Future<void> _signIn(String proof) async {
    final tokens = await api.postOpen('/auth/sign-in', {'firebase_token': proof});
    _homeId = null;
    await api.useTokens(tokens as Map<String, dynamic>);
  }

  @override
  Future<void> signOut() async {
    _live.stop();
    try {
      await api.post('/auth/sign-out');
    } on ServiceException {
      // Signing out always works on this phone, even without internet.
    }
    _homeId = null;
    await api.forget();
  }

  Future<Map<String, dynamic>> _me() async {
    final me = await api.get('/me') as Map<String, dynamic>;
    final homes = me['homes'] as List<dynamic>;
    if (homes.isEmpty) throw const ServiceException(ServiceProblem.failed);
    _homeId = (homes.first as Map<String, dynamic>)['id'] as String;
    return me;
  }

  Future<String> _home() async {
    if (_homeId == null) await _me();
    return '/homes/$_homeId';
  }

  @override
  Future<String?> myName() async => (await _me())['name'] as String?;

  @override
  Future<void> saveMyName(String name) => api.patch('/me', {'name': name});

  @override
  Future<CaredFor> person() async => _personIn(await _me());

  @override
  Future<void> savePerson(CaredFor person) async => api.patch(await _home(), {
        'parent_name': person.name,
        'parent_gender': person.gender?.name,
        'parent_phone': person.phone,
      });

  static CaredFor _personIn(Map<String, dynamic> me) =>
      _person((me['homes'] as List<dynamic>).first as Map<String, dynamic>);

  static CaredFor _person(Map<String, dynamic> json) => CaredFor(
        name: json['parent_name'] as String?,
        gender: Gender.values.asNameMap()[json['parent_gender']],
        phone: json['parent_phone'] as String?,
      );

  @override
  Future<String> createLinkCode() async {
    final answer = await api.post('${await _home()}/link-codes', {'kind': 'parent_phone'});
    return (answer as Map<String, dynamic>)['code'] as String;
  }

  @override
  Future<void> linkWithCode(String code) async {
    final linked = await api.postOpen(
      '/device/link',
      {'code': code, 'kind': 'parent_phone', 'name': 'Parent phone'},
    );
    await api.useDeviceKey((linked as Map<String, dynamic>)['device_key'] as String);
    try {
      // Using the key once is what tells the caregiver that this phone is connected.
      await api.get('/device/me');
    } on ServiceException {
      // The app does it again when it opens.
    }
  }

  // -------------------------------------------------------------------- status

  @override
  Future<HomeStatus> loadStatus() => mode == AppMode.parent ? _parentStatus() : _careStatus();

  Future<HomeStatus> _careStatus() async {
    final me = await _me();
    final home = '/homes/$_homeId';
    final [alerts, events, devices, routine] = await Future.wait([
      api.get('$home/alerts'),
      api.get('$home/events'),
      api.get('$home/devices'),
      api.get('$home/routine'),
    ]);
    return HomeStatus(
      myName: me['name'] as String?,
      person: _personIn(me),
      alerts: [for (final json in alerts as List<dynamic>) _alert(json)],
      events: [for (final json in events as List<dynamic>) ?_event(json as Map<String, dynamic>)],
      devices: [
        for (final json in devices as List<dynamic>) _device(json as Map<String, dynamic>),
      ],
      routine: _routine(routine),
      loadedAt: DateTime.now(),
    );
  }

  static LinkedDevice _device(Map<String, dynamic> json) => LinkedDevice(
        id: json['id'] as String,
        isCamera: json['kind'] == 'camera',
        name: json['name'] as String,
        room: json['room'] as String?,
        lastSeen: _time(json['last_seen_at']),
      );

  @override
  Future<LinkedDevice?> momPhone() async {
    final devices = await api.get('${await _home()}/devices') as List<dynamic>;
    return devices
        .map((json) => _device(json as Map<String, dynamic>))
        .where((device) => !device.isCamera)
        .firstOrNull;
  }

  Future<HomeStatus> _parentStatus() async {
    final [me, alerts, routine] = await Future.wait([
      api.get('/device/me'),
      api.get('/device/alerts'),
      api.get('/device/routine'),
    ]);
    final now = DateTime.now();
    final contacts = (me as Map<String, dynamic>)['caregivers'] as List<dynamic>;
    unawaited(_remember(contacts, me, routine as List<dynamic>, now));
    return HomeStatus(
      person: _person(me),
      caregivers: _contacts(contacts),
      alerts: [for (final json in alerts as List<dynamic>) _alert(json)],
      routine: _routine(routine),
      loadedAt: now,
    );
  }

  Future<void> _remember(
    List<dynamic> contacts,
    Map<String, dynamic> me,
    List<dynamic> routine,
    DateTime now,
  ) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_contactsKey, jsonEncode(contacts));
      await prefs.setString(
        _personKey,
        jsonEncode({for (final key in const ['parent_name', 'parent_gender']) key: me[key]}),
      );
      await prefs.setString(
        _routineKey,
        jsonEncode({'at': now.toUtc().toIso8601String(), 'items': routine}),
      );
    } on Object {
      // Then calling and reminders only work with internet.
    }
  }

  @override
  Future<HomeStatus?> remembered() async {
    await _answers.restore();
    try {
      final prefs = await SharedPreferences.getInstance();
      final saved = prefs.getString(_contactsKey);
      final routine =
          jsonDecode(prefs.getString(_routineKey) ?? '{}') as Map<String, dynamic>;
      final person = prefs.getString(_personKey);
      return saved == null
          ? null
          : HomeStatus(
              caregivers: _contacts(jsonDecode(saved) as List<dynamic>),
              person: person == null
                  ? CaredFor.unknown
                  : _person(jsonDecode(person) as Map<String, dynamic>),
              routine: _routine(routine['items'] ?? const <dynamic>[]),
              loadedAt: _time(routine['at']),
            );
    } on Object {
      return null;
    }
  }

  static List<Contact> _contacts(List<dynamic> json) => [
        for (final contact in json.cast<Map<String, dynamic>>())
          Contact(name: contact['name'] as String?, phone: contact['phone'] as String),
      ];

  static DateTime? _time(Object? json) =>
      json == null ? null : DateTime.parse(json as String).toLocal();

  static CareAlert _alert(Object? answer) {
    final json = answer! as Map<String, dynamic>;
    return CareAlert(
      id: json['id'] as String,
      kind: json['kind'] == 'help' ? AlertKind.help : AlertKind.fall,
      occurredAt: _time(json['occurred_at'])!,
      room: json['room'] as String?,
      seen: json['acknowledged_at'] != null,
      seenBy: json['acknowledged_by'] as String?,
      resolved: json['status'] == 'resolved',
      resolution: switch (json['resolution']) {
        'handled' => AlertResolution.handled,
        'false_alarm' => AlertResolution.falseAlarm,
        'parent_fine' => AlertResolution.parentFine,
        _ => null,
      },
    );
  }

  static const _eventKinds = {
    'call': LogKind.call,
    'reminder_sent': LogKind.reminderSent,
    'remind_later': LogKind.remindLater,
    'med_taken': LogKind.medTaken,
    'asked_help': LogKind.askedHelp,
    'said_fine': LogKind.saidFine,
    'family_notified': LogKind.familyNotified,
    'false_alarm': LogKind.falseAlarm,
    'routine_updated': LogKind.routineUpdated,
  };

  /// Null for a kind that this version of the app doesn't know.
  static CareEvent? _event(Map<String, dynamic> json) {
    final kind = _eventKinds[json['kind']];
    if (kind == null) return null;
    return CareEvent(
      kind: kind,
      at: _time(json['created_at'])!,
      caregiver: json['by_caregiver'] as String?,
      byParent: json['by_parent'] as bool,
      detail: json['detail'] as String?,
    );
  }

  // -------------------------------------------------------------------- alerts

  @override
  Future<void> askForHelp() => _help.ask();

  @override
  Future<CareAlert> sayFine(String alertId) async =>
      _alert(await api.post('/device/alerts/$alertId/fine'));

  @override
  Future<CareAlert> markSeen(String alertId) async =>
      _alert(await api.post('${await _home()}/alerts/$alertId/acknowledge'));

  @override
  Future<CareAlert> resolve(String alertId, {required bool falseAlarm}) async =>
      _alert(await api.post(
        '${await _home()}/alerts/$alertId/resolve',
        {'resolution': falseAlarm ? 'false_alarm' : 'handled'},
      ));

  // ------------------------------------------------------------------- routine

  @override
  Future<RoutineItem> saveItem(RoutineItem item) async => _item(await api.put(
        '${await _home()}/routine/${item.id}',
        {
          'type': item.type.name,
          'custom_type': item.customType,
          'name': item.name,
          'minute_of_day': item.minutes,
          'days': item.days.toList()..sort(),
          'remind': item.remind,
        },
      ));

  @override
  Future<void> removeItem(String id) async => api.delete('${await _home()}/routine/$id');

  @override
  Future<RoutineItem> remindNow(String id) async =>
      _item(await api.post('${await _home()}/routine/$id/remind'));

  @override
  void answerReminder(RoutineAnswer answer) => unawaited(_answers.add(answer));

  @override
  List<RoutineAnswer> get pendingAnswers => _answers.pending;

  static List<RoutineItem> _routine(Object? json) =>
      [for (final item in json! as List<dynamic>) _item(item)];

  static RoutineItem _item(Object? answer) {
    final json = answer! as Map<String, dynamic>;
    final type = RoutineType.values.asNameMap()[json['type']] ?? RoutineType.custom;
    return RoutineItem(
      id: json['id'] as String,
      type: type,
      customType: json['custom_type'] as String?,
      name: json['name'] as String,
      minutes: json['minute_of_day'] as int,
      days: {for (final day in json['days'] as List<dynamic>) day as int},
      remind: json['remind'] as bool,
      today: json['today'] == null
          ? null
          : RoutineToday.fromJson(json['today'] as Map<String, dynamic>),
    );
  }

  @override
  void dispose() {
    _live.stop();
    _help.dispose();
    _answers.dispose();
    api.close();
    unawaited(_updates.close());
  }
}
