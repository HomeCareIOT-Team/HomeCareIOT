import 'dart:math' as math;

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';

import '../theme/raaey_colors.dart';

/// Whether looping decorations (pulses, ripples, breathing) hold still.
///
/// Always on the web: there every animation frame redraws the whole screen,
/// so a pulse that never stops keeps the phone's GPU busy and makes
/// scrolling and taps stutter. The installed apps keep the animations.
bool _reduceMotion(BuildContext context) =>
    kIsWeb || (MediaQuery.maybeDisableAnimationsOf(context) ?? false);

/// Faint concentric rings — Raaey's "watching over" motif.
class ConcentricRings extends StatelessWidget {
  const ConcentricRings({
    super.key,
    this.rgb = 0xFFFFFF,
    this.maxAlpha = 20,
    this.spacing = 28,
  });

  /// Ring colour as 0xRRGGBB.
  final int rgb;

  /// Alpha (0–255) of the innermost ring; rings fade outwards.
  final int maxAlpha;
  final double spacing;

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: CustomPaint(
        painter: _RingsPainter(rgb: rgb, maxAlpha: maxAlpha, spacing: spacing),
        size: Size.infinite,
      ),
    );
  }
}

class _RingsPainter extends CustomPainter {
  const _RingsPainter({required this.rgb, required this.maxAlpha, required this.spacing});

  final int rgb;
  final int maxAlpha;
  final double spacing;

  @override
  void paint(Canvas canvas, Size size) {
    final center = size.center(Offset.zero);
    final maxRadius = size.shortestSide / 2;
    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1;
    for (var r = spacing; r <= maxRadius; r += spacing) {
      final fade = 1 - (r / maxRadius);
      final alpha = (maxAlpha * fade).round().clamp(0, 255);
      paint.color = Color((alpha << 24) | rgb);
      canvas.drawCircle(center, r, paint);
    }
  }

  @override
  bool shouldRepaint(_RingsPainter old) =>
      old.rgb != rgb || old.maxAlpha != maxAlpha || old.spacing != spacing;
}

/// Circular progress ring with rounded ends; [child] sits in the middle.
class ProgressRing extends StatelessWidget {
  const ProgressRing({
    super.key,
    required this.size,
    required this.progress,
    required this.strokeWidth,
    this.color = RaaeyColors.mint,
    this.trackColor = const Color(0x24FFFFFF),
    this.child,
  });

  final double size;
  final double progress;
  final double strokeWidth;
  final Color color;
  final Color trackColor;
  final Widget? child;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: size,
      height: size,
      child: CustomPaint(
        painter: _RingPainter(progress, strokeWidth, color, trackColor),
        child: Center(child: child),
      ),
    );
  }
}

class _RingPainter extends CustomPainter {
  const _RingPainter(this.progress, this.strokeWidth, this.color, this.trackColor);

  final double progress;
  final double strokeWidth;
  final Color color;
  final Color trackColor;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    final ring = rect.deflate(strokeWidth / 2);
    final track = Paint()
      ..color = trackColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth;
    final arc = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth
      ..strokeCap = StrokeCap.round;
    canvas.drawOval(ring, track);
    canvas.drawArc(ring, -math.pi / 2, 2 * math.pi * progress, false, arc);
  }

  @override
  bool shouldRepaint(_RingPainter old) =>
      old.progress != progress || old.color != color || old.trackColor != trackColor;
}

/// Small status dot with a soft pulsing halo ("live").
class LiveDot extends StatefulWidget {
  const LiveDot({super.key, this.color = RaaeyColors.mint, this.size = 7, this.animate = true});

  final Color color;
  final double size;
  final bool animate;

  @override
  State<LiveDot> createState() => _LiveDotState();
}

class _LiveDotState extends State<LiveDot> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(milliseconds: 2200));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (widget.animate && !_reduceMotion(context)) {
      if (!_c.isAnimating) _c.repeat();
    } else {
      _c.stop();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final dot = Container(
      width: widget.size,
      height: widget.size,
      decoration: BoxDecoration(color: widget.color, shape: BoxShape.circle),
    );
    return RepaintBoundary(child: SizedBox(
      width: widget.size,
      height: widget.size,
      child: Stack(
        clipBehavior: Clip.none,
        alignment: Alignment.center,
        children: [
          AnimatedBuilder(
            animation: _c,
            builder: (context, _) {
              final t = (_c.value / 0.7).clamp(0.0, 1.0);
              return Opacity(
                opacity: _c.isAnimating ? 0.6 * (1 - t) : 0,
                child: Transform.scale(scale: 1 + 2 * t, child: dot),
              );
            },
          ),
          dot,
        ],
      ),
    ));
  }
}

/// Two rings that keep expanding outwards from the centre.
class RippleRings extends StatefulWidget {
  const RippleRings({super.key, required this.color, required this.inset});

  final Color color;

  /// Distance between the widget's edge and the rings at rest.
  final double inset;

  @override
  State<RippleRings> createState() => _RippleRingsState();
}

class _RippleRingsState extends State<RippleRings> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(milliseconds: 2800));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_reduceMotion(context)) {
      _c.stop();
    } else if (!_c.isAnimating) {
      _c.repeat();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  Widget _ring(double phase) {
    return AnimatedBuilder(
      animation: _c,
      builder: (context, _) {
        final t = Curves.easeOutCubic.transform((_c.value + phase) % 1.0);
        return Opacity(
          opacity: _c.isAnimating ? 0.8 * (1 - t) : 0,
          child: Transform.scale(
            scale: 0.82 + 0.63 * t,
            child: Container(
              margin: EdgeInsets.all(widget.inset),
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: widget.color, width: 2),
              ),
            ),
          ),
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return RepaintBoundary(child: IgnorePointer(
      child: Stack(
        fit: StackFit.expand,
        children: [_ring(0), _ring(0.5)],
      ),
    ));
  }
}

/// Gently scales its child up and down.
class Breathe extends StatefulWidget {
  const Breathe({super.key, required this.child});

  final Widget child;

  @override
  State<Breathe> createState() => _BreatheState();
}

class _BreatheState extends State<Breathe> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(milliseconds: 3400));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_reduceMotion(context)) {
      _c.stop();
    } else if (!_c.isAnimating) {
      _c.repeat();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return RepaintBoundary(child: AnimatedBuilder(
      animation: _c,
      builder: (context, child) => Transform.scale(
        scale: 1 + 0.05 * math.sin(_c.value * math.pi),
        child: child,
      ),
      child: widget.child,
    ));
  }
}

/// Voice waveform shown while Raaey speaks to the parent.
class VoiceWaveform extends StatefulWidget {
  const VoiceWaveform({super.key});

  @override
  State<VoiceWaveform> createState() => _VoiceWaveformState();
}

class _VoiceWaveformState extends State<VoiceWaveform> with SingleTickerProviderStateMixin {
  static const _heights = <double>[18, 34, 52, 28, 44, 22, 38, 50, 26];

  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(minutes: 10));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_reduceMotion(context)) {
      _c.stop();
    } else if (!_c.isAnimating) {
      _c.repeat();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return RepaintBoundary(child: ExcludeSemantics(
      child: SizedBox(
        height: 56,
        child: AnimatedBuilder(
          animation: _c,
          builder: (context, _) {
            final seconds = _c.value * 600;
            return Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                for (var i = 0; i < _heights.length; i++) ...[
                  if (i > 0) const SizedBox(width: 5),
                  _bar(i, seconds),
                ],
              ],
            );
          },
        ),
      ),
    ));
  }

  Widget _bar(int i, double seconds) {
    final period = 0.9 + (i % 3) * 0.2;
    final phase = (seconds - i * 0.08) / period;
    final wave = 0.5 - 0.5 * math.cos(2 * math.pi * phase);
    final scale = _c.isAnimating ? 0.35 + 0.65 * wave : 1.0;
    return Container(
      width: 6,
      height: _heights[i] * scale,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(3),
        gradient: const LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [RaaeyColors.emeraldBar, RaaeyColors.emeraldDark],
        ),
      ),
    );
  }
}

/// The body-outline figure the privacy camera shows (keypoints only).
class SkeletonFigure extends StatelessWidget {
  const SkeletonFigure({
    super.key,
    required this.width,
    required this.height,
    this.strokeWidth = 5,
    this.detailed = true,
  });

  final double width;
  final double height;
  final double strokeWidth;

  /// Draws joints and the seat line; off for the small preview tile.
  final bool detailed;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: width,
      height: height,
      child: CustomPaint(painter: _SkeletonPainter(strokeWidth, detailed)),
    );
  }
}

class _SkeletonPainter extends CustomPainter {
  const _SkeletonPainter(this.strokeWidth, this.detailed);

  final double strokeWidth;
  final bool detailed;

  static const _limbs = <List<Offset>>[
    [Offset(100, 70), Offset(96, 128)],
    [Offset(98, 84), Offset(72, 108), Offset(80, 128)],
    [Offset(98, 84), Offset(124, 106), Offset(118, 126)],
    [Offset(96, 128), Offset(140, 132), Offset(142, 182)],
    [Offset(96, 128), Offset(132, 140), Offset(128, 186)],
  ];

  static const _joints = <Offset>[
    Offset(98, 84),
    Offset(72, 108),
    Offset(124, 106),
    Offset(96, 128),
    Offset(140, 132),
    Offset(142, 182),
  ];

  @override
  void paint(Canvas canvas, Size size) {
    canvas.save();
    canvas.scale(size.width / 200, size.height / 220);

    final limbs = Path();
    for (final limb in _limbs) {
      limbs.moveTo(limb.first.dx, limb.first.dy);
      for (final p in limb.skip(1)) {
        limbs.lineTo(p.dx, p.dy);
      }
    }
    final head = Path()
      ..addOval(Rect.fromCircle(center: Offset(102, detailed ? 50 : 48), radius: detailed ? 15 : 16));

    final glow = Paint()
      ..color = const Color(0x8C5FE0B5)
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth + 2
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 6);
    final line = Paint()
      ..color = RaaeyColors.mintLine
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    if (detailed) {
      canvas.drawLine(
        const Offset(40, 134),
        const Offset(160, 134),
        Paint()
          ..color = const Color(0x33FFFFFF)
          ..strokeWidth = 3
          ..strokeCap = StrokeCap.round,
      );
    }
    canvas.drawPath(limbs, glow);
    canvas.drawPath(head, glow);
    canvas.drawPath(limbs, line);
    canvas.drawPath(head, line);

    if (detailed) {
      final joint = Paint()..color = Colors.white;
      for (final j in _joints) {
        canvas.drawCircle(j, 3.5, joint);
      }
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(_SkeletonPainter old) =>
      old.strokeWidth != strokeWidth || old.detailed != detailed;
}

/// Square grid lines, used for the camera feed backgrounds.
class GridLines extends StatelessWidget {
  const GridLines({super.key, required this.spacing, required this.color, this.fadeTop = false});

  final double spacing;
  final Color color;

  /// Lets the lines disappear towards the top.
  final bool fadeTop;

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: CustomPaint(
        painter: _GridPainter(spacing, color, fadeTop),
        size: Size.infinite,
      ),
    );
  }
}

class _GridPainter extends CustomPainter {
  const _GridPainter(this.spacing, this.color, this.fadeTop);

  final double spacing;
  final Color color;
  final bool fadeTop;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..strokeWidth = 1;
    if (fadeTop) {
      // The fade carries the transparency; the paint's own would be added on top.
      paint.color = const Color(0xFF000000);
      paint.shader = LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [color.withValues(alpha: 0), color],
        stops: const [0, 0.7],
      ).createShader(Offset.zero & size);
    }
    for (var x = 0.0; x <= size.width; x += spacing) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), paint);
    }
    for (var y = 0.0; y <= size.height; y += spacing) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), paint);
    }
  }

  @override
  bool shouldRepaint(_GridPainter old) => old.spacing != spacing || old.color != color || old.fadeTop != fadeTop;
}

/// A soft band that sweeps down the camera feed while it is live.
class ScanLine extends StatefulWidget {
  const ScanLine({super.key, required this.travel});

  /// How far (in px) the band travels from top to bottom.
  final double travel;

  @override
  State<ScanLine> createState() => _ScanLineState();
}

class _ScanLineState extends State<ScanLine> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(milliseconds: 4400));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_reduceMotion(context)) {
      _c.stop();
    } else if (!_c.isAnimating) {
      _c.repeat();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_c.isAnimating) return const SizedBox.shrink();
    return RepaintBoundary(child: IgnorePointer(
      child: AnimatedBuilder(
        animation: _c,
        builder: (context, child) {
          final t = Curves.easeInOut.transform(_c.value);
          return Transform.translate(
            offset: Offset(0, -90 + (widget.travel + 90) * t),
            child: child,
          );
        },
        child: Container(
          height: 90,
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: [Color(0x006FE0BC), Color(0x176FE0BC), Color(0x526FE0BC)],
              stops: [0, 0.8, 1],
            ),
            border: Border(bottom: BorderSide(color: Color(0x736FE0BC))),
          ),
        ),
      ),
    ));
  }
}
