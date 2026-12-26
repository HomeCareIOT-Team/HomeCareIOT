import '../l10n/app_strings.dart';
import '../models/care_models.dart';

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

/// The number to dial, in digits every phone understands.
String emergencyNumber(CallTarget target) => switch (target) {
      CallTarget.ambulance => '123',
      CallTarget.police => '122',
      CallTarget.fire => '180',
      CallTarget.gas => '129',
      _ => throw ArgumentError.value(target),
    };

/// "Today · 10:20 am", or "26/12 · 10:20 am" for another day.
String formatWhen(DateTime time, DateTime now, AppStrings s) {
  final today = time.year == now.year && time.month == now.month && time.day == now.day;
  final day = today ? s.today : localDigits('${time.day}/${time.month}', s);
  return '$day · ${formatTime(time.hour * 60 + time.minute, s)}';
}

/// "just now", "5 min ago", "3 h ago", "2 days ago".
String formatAgo(DateTime time, DateTime now, AppStrings s) {
  final minutes = now.difference(time).inMinutes;
  if (minutes < 2) return s.justNow;
  if (minutes < 60) return s.minutesAgo(minutes);
  if (minutes < 48 * 60) return s.hoursAgo(minutes ~/ 60);
  return s.daysAgo(minutes ~/ (24 * 60));
}

/// "دقيقتين", "٥ دقايق", "٢٠ دقيقة": Arabic counts have their own forms.
String arabicCount(int n, String one, String two, String few) => switch (n) {
      1 => one,
      2 => two,
      <= 10 => '${toArabicDigits('$n')} $few',
      _ => '${toArabicDigits('$n')} $one',
    };
