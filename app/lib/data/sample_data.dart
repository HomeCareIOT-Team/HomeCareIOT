import 'package:flutter/material.dart';

import '../models/care_models.dart';

/// Sample data used until the app is connected to the Raaey backend
/// (sensors, fall detection and the routine/alerts models in this repo).
abstract final class SampleData {
  /// The prototype's "now": Monday 10:24.
  static const nowMinutes = 10 * 60 + 24;
  static const todayIndex = 2; // Monday (week starts Saturday)

  static const routine = <RoutineItem>[
    RoutineItem(
      id: '1',
      type: RoutineType.sleep,
      icon: Icons.wb_sunny_rounded,
      sampleName: LocalizedText('Wake up', 'الصحيان'),
      minutes: 7 * 60,
      days: allDays,
      remind: false,
    ),
    RoutineItem(
      id: '2',
      type: RoutineType.med,
      sampleName: LocalizedText('Aspirin 81 mg', 'أسبرين ٨١ مجم'),
      minutes: 9 * 60,
      days: allDays,
      remind: true,
    ),
    RoutineItem(
      id: '3',
      type: RoutineType.meal,
      sampleName: LocalizedText('Breakfast', 'الفطار'),
      minutes: 9 * 60 + 15,
      days: allDays,
      remind: false,
    ),
    RoutineItem(
      id: '4',
      type: RoutineType.meal,
      sampleName: LocalizedText('Lunch', 'الغدا'),
      minutes: 13 * 60 + 30,
      days: allDays,
      remind: true,
    ),
    RoutineItem(
      id: '5',
      type: RoutineType.med,
      sampleName: LocalizedText('Concor 5 mg', 'كونكور ٥ مجم'),
      minutes: 14 * 60,
      days: allDays,
      remind: true,
    ),
    RoutineItem(
      id: '6',
      type: RoutineType.activity,
      sampleName: LocalizedText('Short walk', 'تمشية خفيفة'),
      minutes: 17 * 60,
      days: {0, 2, 4},
      remind: true,
    ),
    RoutineItem(
      id: '7',
      type: RoutineType.sleep,
      sampleName: LocalizedText('Bedtime', 'ميعاد النوم'),
      minutes: 22 * 60 + 30,
      days: allDays,
      remind: false,
    ),
  ];

  /// Hours slept on each of the last 7 nights (Sat → Fri).
  static const sleepHours = <double>[7.1, 7.3, 7.0, 7.2, 6.4, 6.2, 6.3];

  /// Nights from this index onwards were later than usual.
  static const lateNightsFrom = 4;
}
