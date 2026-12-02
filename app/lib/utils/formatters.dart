import '../l10n/app_strings.dart';

const _arabicDigits = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];

/// Replaces Western digits with Arabic-Indic digits.
String toArabicDigits(String input) => input.replaceAllMapped(
      RegExp(r'\d'),
      (m) => _arabicDigits[int.parse(m[0]!)],
    );

/// Localises digits for the current language.
String localDigits(String input, AppStrings s) =>
    s.isArabic ? toArabicDigits(input) : input;

/// Formats minutes-after-midnight as a 12-hour time: "2:00 pm" / "٢:٠٠ م".
String formatTime(int minutes, AppStrings s) {
  final h = minutes ~/ 60;
  final m = minutes % 60;
  final hour12 = h % 12 == 0 ? 12 : h % 12;
  final clock = '$hour12:${m.toString().padLeft(2, '0')}';
  return '${localDigits(clock, s)} ${h < 12 ? s.am : s.pm}';
}

/// "Every day" or a short list of days, Saturday first.
String formatDays(Set<int> days, AppStrings s) {
  if (days.length == 7) return s.routineDaily;
  final sorted = days.toList()..sort();
  return sorted.map((d) => s.dayShort[d]).join(s.listSeparator);
}
