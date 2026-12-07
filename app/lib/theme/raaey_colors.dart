import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/widgets.dart';

/// Raaey colour tokens.
///
/// Brand colours come from the approved logo package (navy, emerald, ivory).
/// Supporting colours follow the v2 prototype and are tuned for WCAG AA text
/// contrast (e.g. [emeraldText] instead of [emerald] for small green text).
abstract final class RaaeyColors {
  // Brand
  static const navy = Color(0xFF13294B);
  static const navyDeep = Color(0xFF0C1D38);
  static const navyMid = Color(0xFF193761);
  static const navyLift = Color(0xFF1C3B68);
  static const emerald = Color(0xFF1F9E7A);
  static const emeraldText = Color(0xFF177A5D);
  static const emeraldDark = Color(0xFF188463);
  static const emeraldBright = Color(0xFF25B08A);
  static const emeraldBar = Color(0xFF3DBE96);
  static const ivory = Color(0xFFFBF8F2);

  // Mint accents used on navy surfaces
  static const mint = Color(0xFF5FE0B5);
  static const mintSoft = Color(0xFFA6F0D6);
  static const mintIcon = Color(0xFF9FF0D2);
  static const mintLine = Color(0xFF6FE0BC);

  // Surfaces
  static const appBackground = Color(0xFFF4F2ED);
  static const surface = Color(0xFFFFFFFF);
  static const surfaceWarm = Color(0xFFF8F6F1);
  static const surfaceWarmBorder = Color(0xFFEFEBE3);
  static const rowHover = Color(0xFFFAF8F4);
  static const inputFill = Color(0xFFFBFAF7);

  // Text
  static const ink = Color(0xFF172338);
  static const inkSecondary = Color(0xFF5E6676);
  static const inkMuted = Color(0xFF8F97A4);
  static const inkOnNavy = Color(0xFFC6D4DE);
  static const wheelMuted = Color(0xFF7C8595);

  // Lines
  static const hairline = Color(0x0F172338);
  static const divider = Color(0xFFF1EEE8);
  static const timelineLine = Color(0xFFEEEAE2);
  static const warmBorder = Color(0xFFE6E1D7);
  static const dashedBorder = Color(0xFFC4BCAD);
  static const brandDivider = Color(0xFFDCD6CA);
  static const switchOff = Color(0xFFC2C9D3);
  static const handle = Color(0xFFE2DDD3);

  // Tints
  static const navyTint = Color(0xFFEAEFF6);
  static const emeraldTint = Color(0xFFE3F4EC);
  static const emeraldTintBorder = Color(0xFFCBEBDD);
  static const navPill = Color(0xFFDDF1E8);

  // Attention (amber) — for "needs a look", never the brand
  static const amberText = Color(0xFF8F5400);
  static const amberTint = Color(0xFFFFF1D9);
  static const amberChipBorder = Color(0xFFF5DEB3);
  static const amberIconBg = Color(0xFFFCE5BD);
  static const amberBorder = Color(0xFFF1E0C0);
  static const amberSurfaceTop = Color(0xFFFFF9EE);
  static const amberSurfaceBottom = Color(0xFFFFF3DF);
  static const amberSub = Color(0xFF765628);
  static const amberBody = Color(0xFF6E5530);
  static const amberBar = Color(0xFFE4A13E);
  static const amberMeter = Color(0xFFD9922E);

  // Critical (red) — for genuine alerts only
  static const critical = Color(0xFFB42332);
  static const criticalBright = Color(0xFFC42C3C);
  static const criticalDeep = Color(0xFFA31E2D);
  static const criticalDarkest = Color(0xFF8A1724);
  static const criticalTint = Color(0xFFFDECEE);
  static const criticalTintStrong = Color(0xFFFBDDE1);
  static const criticalBorder = Color(0xFFF2C6CC);
  static const criticalSurfaceTop = Color(0xFFFFF8F9);
  static const criticalSurfaceBottom = Color(0xFFFFEEF0);
  static const criticalRing = Color(0xFFFFF6F7);

  // Parent (simple mode) warm accents
  static const parentCardBorder = Color(0xFFF0E8D8);
  static const parentChipBorder = Color(0xFFEFE6D4);
  static const parentButtonBorder = Color(0xFFE8DFCC);

  // Live view
  static const feedTop = Color(0xFF1B3B60);
  static const feedMid = Color(0xFF0E2140);
  static const feedBottom = Color(0xFF071226);
  static const feedTileTop = Color(0xFF1D4068);
  static const feedTileBottom = Color(0xFF0A1830);
  static const liveTileTop = Color(0xFF162E52);
  static const liveTileBottom = Color(0xFF0C1C36);
}

/// Shared shadows.
abstract final class RaaeyShadows {
  static const card = [
    BoxShadow(color: Color(0x0A172338), offset: Offset(0, 1), blurRadius: 2),
    BoxShadow(
      color: Color(0x47172338),
      offset: Offset(0, 12),
      blurRadius: 28,
      spreadRadius: -20,
    ),
  ];

  static const button = [
    BoxShadow(color: Color(0x0F172338), offset: Offset(0, 1), blurRadius: 2),
    BoxShadow(
      color: Color(0x4D172338),
      offset: Offset(0, 8),
      blurRadius: 18,
      spreadRadius: -10,
    ),
  ];

  static const heroNavy = [
    BoxShadow(
      color: Color(0x990C1D38),
      offset: Offset(0, 26),
      blurRadius: 50,
      spreadRadius: -22,
    ),
    BoxShadow(
      color: Color(0x590C1D38),
      offset: Offset(0, 8),
      blurRadius: 16,
      spreadRadius: -10,
    ),
  ];

  static const heroCritical = [
    BoxShadow(
      color: Color(0xA68A1724),
      offset: Offset(0, 26),
      blurRadius: 50,
      spreadRadius: -22,
    ),
  ];

  static const sheet = [
    BoxShadow(
      color: Color(0x73081224),
      offset: Offset(0, -24),
      blurRadius: 60,
      spreadRadius: -24,
    ),
  ];
}

/// Shadows as drawn on screen: unchanged in the installed apps; on the web,
/// each blurred shadow becomes a few stacked sharp-edged layers.
///
/// Measured on an iPhone, the blurred shadows took about 10 ms of every
/// frame in the browser (a frame has 16.7 ms), which made scrolling stutter.
/// Stacked layers keep the soft look and cost a fraction of that. Native
/// builds draw real blurs cheaply on the GPU, so they keep them.
List<BoxShadow>? webShadows(List<BoxShadow>? shadows) {
  if (!kIsWeb || shadows == null) return shadows;
  const layers = 4;
  return [
    for (final s in shadows)
      if (s.blurRadius <= 0)
        s
      else
        for (var i = 0; i < layers; i++)
          BoxShadow(
            color: s.color.withValues(alpha: s.color.a / layers),
            offset: s.offset,
            // From the outer edge of the blur (faintest) inwards.
            spreadRadius: s.spreadRadius + s.blurRadius * (0.5 - (i + 0.5) / layers),
          ),
  ];
}
