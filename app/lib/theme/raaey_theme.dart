import 'package:flutter/material.dart';

import 'raaey_colors.dart';

const String kRaaeyFont = 'ReadexPro';

/// Builds a Readex Pro text style. All app text goes through this so sizes,
/// weights and colours stay consistent with the prototype.
TextStyle rx(
  double size, {
  FontWeight weight = FontWeight.w400,
  Color color = RaaeyColors.ink,
  double? height,
  double? letterSpacing,
}) {
  return TextStyle(
    fontFamily: kRaaeyFont,
    fontSize: size,
    fontWeight: weight,
    color: color,
    height: height,
    letterSpacing: letterSpacing,
  );
}

abstract final class RaaeyTheme {
  static ThemeData light() {
    final scheme = ColorScheme.fromSeed(
      seedColor: RaaeyColors.navy,
      primary: RaaeyColors.navy,
      secondary: RaaeyColors.emerald,
      error: RaaeyColors.critical,
      surface: RaaeyColors.surface,
    );
    return ThemeData(
      colorScheme: scheme,
      fontFamily: kRaaeyFont,
      scaffoldBackgroundColor: RaaeyColors.appBackground,
      textSelectionTheme: const TextSelectionThemeData(
        cursorColor: RaaeyColors.emerald,
        selectionHandleColor: RaaeyColors.emerald,
      ),
    );
  }
}
