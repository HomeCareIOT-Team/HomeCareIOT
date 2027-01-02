import 'package:flutter/widgets.dart';

enum Gender { female, male }

/// The person being cared for. Every text in both apps uses this name and
/// the right words for a woman or a man.
@immutable
class CaredFor {
  const CaredFor({this.name, this.gender, this.phone}) : isSample = false;

  const CaredFor._sample()
      : name = null,
        gender = Gender.female,
        phone = null,
        isSample = true;

  /// The sample data is about "Mom" / "ماما".
  static const sample = CaredFor._sample();

  /// Nobody has filled it in yet.
  static const unknown = CaredFor();

  /// What the family calls them: "Mom", "بابا", "Souad"…
  final String? name;
  final Gender? gender;

  /// With country code. Only the caregiver app gets it.
  final String? phone;
  final bool isSample;

  bool get isKnown => isSample || name != null && gender != null;

  @override
  bool operator ==(Object other) =>
      other is CaredFor &&
      other.name == name &&
      other.gender == gender &&
      other.phone == phone &&
      other.isSample == isSample;

  @override
  int get hashCode => Object.hash(name, gender, phone, isSample);
}

/// Gives the texts below it the person they are about. Separate from the app
/// state, so texts are only rebuilt when the person really changes.
class CaredForScope extends InheritedWidget {
  const CaredForScope({super.key, required this.person, required super.child});

  final CaredFor person;

  static CaredFor of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<CaredForScope>()?.person ?? CaredFor.sample;

  @override
  bool updateShouldNotify(CaredForScope oldWidget) => person != oldWidget.person;
}
