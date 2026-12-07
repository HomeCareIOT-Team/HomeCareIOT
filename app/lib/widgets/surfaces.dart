import 'package:flutter/material.dart';

import '../theme/raaey_colors.dart';
import 'decor.dart';

enum HeroTone { navy, critical }

/// The deep navy (or red, for alerts) card with soft glows and care rings.
class HeroSurface extends StatelessWidget {
  const HeroSurface({
    super.key,
    required this.child,
    this.tone = HeroTone.navy,
    this.padding = const EdgeInsets.all(20),
    this.radius = 30,
    this.ringSize = 320,
    this.ringSpacing = 28,
  });

  final Widget child;
  final HeroTone tone;
  final EdgeInsetsGeometry padding;
  final double radius;
  final double ringSize;
  final double ringSpacing;

  @override
  Widget build(BuildContext context) {
    final navy = tone == HeroTone.navy;
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(radius),
        boxShadow: webShadows(navy ? RaaeyShadows.heroNavy : RaaeyShadows.heroCritical),
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(radius),
        child: DecoratedBox(
          decoration: BoxDecoration(
            gradient: LinearGradient(
              begin: const Alignment(-0.27, -1),
              end: const Alignment(0.27, 1),
              colors: navy
                  ? const [RaaeyColors.navyMid, Color(0xFF11284A), RaaeyColors.navyDeep]
                  : const [
                      RaaeyColors.criticalBright,
                      RaaeyColors.criticalDeep,
                      RaaeyColors.criticalDarkest,
                    ],
              stops: const [0, 0.55, 1],
            ),
          ),
          child: Stack(
            children: [
              Positioned.fill(
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    gradient: RadialGradient(
                      center: const AlignmentDirectional(1, -1),
                      radius: 1.2,
                      colors: navy
                          ? const [Color(0x5C2FBE91), Color(0x002FBE91)]
                          : const [Color(0x52FF8282), Color(0x00FF8282)],
                      stops: const [0, 0.55],
                    ),
                  ),
                ),
              ),
              if (navy)
                const Positioned.fill(
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      gradient: RadialGradient(
                        center: AlignmentDirectional(-1, 1.2),
                        radius: 0.95,
                        colors: [Color(0x733868B2), Color(0x003868B2)],
                        stops: [0, 0.6],
                      ),
                    ),
                  ),
                ),
              PositionedDirectional(
                top: -ringSize * 0.4,
                end: -ringSize * 0.4,
                width: ringSize,
                height: ringSize,
                child: ConcentricRings(maxAlpha: navy ? 24 : 26, spacing: ringSpacing),
              ),
              Padding(padding: padding, child: child),
            ],
          ),
        ),
      ),
    );
  }
}

/// Inset "glass" panel used on navy surfaces.
class GlassPanel extends StatelessWidget {
  const GlassPanel({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
    this.radius = 22,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final double radius;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: padding,
      decoration: BoxDecoration(
        color: const Color(0x12FFFFFF),
        borderRadius: BorderRadius.circular(radius),
        border: Border.all(color: const Color(0x17FFFFFF)),
      ),
      child: child,
    );
  }
}

/// Rounded chip on navy/red surfaces (the hero eyebrow).
class GlassChip extends StatelessWidget {
  const GlassChip({super.key, required this.text, required this.leading, this.textColor});

  final String text;
  final Widget leading;
  final Color? textColor;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: const Color(0x17FFFFFF),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: const Color(0x1FFFFFFF)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          leading,
          const SizedBox(width: 8),
          Flexible(
            child: Text(
              text,
              style: TextStyle(
                fontFamily: 'ReadexPro',
                fontSize: 12.5,
                color: textColor ?? RaaeyColors.inkOnNavy,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Round translucent icon badge on navy/red surfaces.
class GlassIcon extends StatelessWidget {
  const GlassIcon(this.icon, {super.key, this.color = RaaeyColors.mintIcon, this.size = 46});

  final IconData icon;
  final Color color;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: const Color(0x1FFFFFFF),
        shape: BoxShape.circle,
        border: Border.all(color: const Color(0x29FFFFFF)),
      ),
      child: Icon(icon, size: 23, color: color),
    );
  }
}
