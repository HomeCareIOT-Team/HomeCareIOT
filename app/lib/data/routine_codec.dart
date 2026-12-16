import 'package:flutter/material.dart';

import '../models/care_models.dart';

/// Converts Mom's routine to and from JSON, for saving it on the phone (and
/// later for the backend).
abstract final class RoutineCodec {
  /// Icons a routine item may carry, by a stable name. Icons are stored by
  /// name rather than code point so the app's icon font can stay trimmed.
  static const _icons = <String, IconData>{
    'sun': Icons.wb_sunny_rounded,
  };

  static List<Map<String, Object?>> encode(List<RoutineItem> routine) => [
        for (final item in routine)
          {
            'id': item.id,
            'type': item.type.name,
            'customType': item.customType,
            'icon': _icons.entries
                .where((e) => e.value == item.icon)
                .map((e) => e.key)
                .firstOrNull,
            'sampleName': item.sampleName == null
                ? null
                : {'en': item.sampleName!.en, 'ar': item.sampleName!.ar},
            'name': item.name,
            'minutes': item.minutes,
            'days': (item.days.toList()..sort()),
            'remind': item.remind,
          },
      ];

  static List<RoutineItem> decode(List<Object?> json) => [
        for (final raw in json.cast<Map<String, Object?>>())
          RoutineItem(
            id: raw['id']! as int,
            type: RoutineType.values.byName(raw['type']! as String),
            customType: raw['customType'] as String?,
            icon: _icons[raw['icon']],
            sampleName: switch (raw['sampleName']) {
              {'en': final String en, 'ar': final String ar} => LocalizedText(en, ar),
              _ => null,
            },
            name: raw['name'] as String?,
            minutes: raw['minutes']! as int,
            days: {for (final d in raw['days']! as List<Object?>) d! as int},
            remind: raw['remind']! as bool,
          ),
      ];
}
