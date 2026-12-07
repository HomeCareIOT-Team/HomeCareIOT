import 'dart:ui' show ImageFilter;

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';

import '../models/care_models.dart';
import '../theme/raaey_colors.dart';
import '../theme/raaey_theme.dart';

/// A tappable area that shrinks slightly while pressed and reports itself to
/// screen readers as a button (or a switch when [toggled] is set).
class Pressable extends StatefulWidget {
  const Pressable({
    super.key,
    required this.child,
    this.onTap,
    this.semanticLabel,
    this.toggled,
    this.pressedScale = 0.97,
  });

  final Widget child;
  final VoidCallback? onTap;
  final String? semanticLabel;
  final bool? toggled;
  final double pressedScale;

  @override
  State<Pressable> createState() => _PressableState();
}

class _PressableState extends State<Pressable> {
  bool _down = false;
  DateTime _downAt = DateTime(0);

  void _setDown(bool value) {
    if (_down != value && mounted) setState(() => _down = value);
  }

  /// Shows the pressed look the moment a finger lands. The tap itself is only
  /// confirmed once Flutter knows it isn't a scroll, which is too late for
  /// feedback and made buttons feel slow.
  void _press() {
    _downAt = DateTime.now();
    _setDown(true);
  }

  /// Keeps a quick tap's pressed look on screen long enough to be seen.
  void _release() {
    final held = DateTime.now().difference(_downAt);
    const minimum = Duration(milliseconds: 90);
    if (held >= minimum) return _setDown(false);
    Future.delayed(minimum - held, () => _setDown(false));
  }

  @override
  Widget build(BuildContext context) {
    final enabled = widget.onTap != null;
    final reduceMotion = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    return Semantics(
      container: true,
      button: widget.toggled == null,
      toggled: widget.toggled,
      enabled: enabled,
      label: widget.semanticLabel,
      child: MouseRegion(
        cursor: enabled ? SystemMouseCursors.click : MouseCursor.defer,
        child: Listener(
          onPointerDown: enabled ? (_) => _press() : null,
          onPointerUp: enabled ? (_) => _release() : null,
          onPointerCancel: enabled ? (_) => _setDown(false) : null,
          child: GestureDetector(
            behavior: HitTestBehavior.opaque,
            // The page started scrolling instead: drop the pressed look.
            onTapCancel: enabled ? () => _setDown(false) : null,
            onTap: widget.onTap,
            child: AnimatedScale(
              scale: _down && !reduceMotion ? widget.pressedScale : 1.0,
              duration: const Duration(milliseconds: 110),
              curve: Curves.easeOut,
              child: widget.child,
            ),
          ),
        ),
      ),
    );
  }
}

/// White rounded card with the hairline border and soft shadow.
class RaaeyCard extends StatelessWidget {
  const RaaeyCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(14),
    this.radius = 22,
    this.color = RaaeyColors.surface,
    this.gradient,
    this.border,
    this.shadows = RaaeyShadows.card,
    this.onTap,
    this.semanticLabel,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final double radius;
  final Color color;
  final Gradient? gradient;
  final BoxBorder? border;
  final List<BoxShadow>? shadows;
  final VoidCallback? onTap;
  final String? semanticLabel;

  @override
  Widget build(BuildContext context) {
    final box = Container(
      width: double.infinity,
      padding: padding,
      decoration: BoxDecoration(
        color: gradient == null ? color : null,
        gradient: gradient,
        borderRadius: BorderRadius.circular(radius),
        border: border ?? Border.all(color: RaaeyColors.hairline),
        boxShadow: webShadows(shadows),
      ),
      child: child,
    );
    if (onTap == null) return box;
    return Pressable(onTap: onTap, semanticLabel: semanticLabel, child: box);
  }
}

/// A tinted square (or circle) holding an icon.
class IconTile extends StatelessWidget {
  const IconTile(
    this.icon, {
    super.key,
    this.size = 44,
    this.radius = 14,
    this.iconSize = 22,
    this.background = RaaeyColors.navyTint,
    this.foreground = RaaeyColors.navy,
    this.circle = false,
    this.border,
    this.shadows,
  });

  final IconData icon;
  final double size;
  final double radius;
  final double iconSize;
  final Color background;
  final Color foreground;
  final bool circle;
  final BoxBorder? border;
  final List<BoxShadow>? shadows;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: background,
        shape: circle ? BoxShape.circle : BoxShape.rectangle,
        borderRadius: circle ? null : BorderRadius.circular(radius),
        border: border,
        boxShadow: webShadows(shadows),
      ),
      child: Icon(icon, size: iconSize, color: foreground),
    );
  }
}

/// Colours for a timeline tone.
(Color background, Color foreground) toneColors(EventTone tone) => switch (tone) {
      EventTone.ok => (RaaeyColors.emeraldTint, RaaeyColors.emeraldText),
      EventTone.info => (RaaeyColors.navyTint, RaaeyColors.navy),
      EventTone.critical => (RaaeyColors.criticalTint, RaaeyColors.critical),
    };

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key, this.trailing});

  final String text;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 4),
      child: Row(
        children: [
          Expanded(
            child: Semantics(
              header: true,
              child: Text(text, style: rx(17, weight: FontWeight.w600)),
            ),
          ),
          if (trailing != null) trailing!,
        ],
      ),
    );
  }
}

/// Large screen title with a subtitle (Alerts, Activity, Devices).
class PageTitle extends StatelessWidget {
  const PageTitle({super.key, required this.title, required this.subtitle, this.subtitleLeading});

  final String title;
  final String subtitle;
  final Widget? subtitleLeading;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsetsDirectional.fromSTEB(4, 4, 4, 0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Semantics(
            header: true,
            child: Text(title, style: rx(30, weight: FontWeight.w600, height: 1.2)),
          ),
          const SizedBox(height: 6),
          Row(
            children: [
              if (subtitleLeading != null) ...[subtitleLeading!, const SizedBox(width: 7)],
              Flexible(
                child: Text(subtitle, style: rx(14, color: RaaeyColors.inkSecondary)),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// Round icon button (back, close, replay…).
class CircleIconButton extends StatelessWidget {
  const CircleIconButton({
    super.key,
    required this.icon,
    required this.onTap,
    required this.label,
    this.size = 44,
    this.iconSize = 22,
    this.background = RaaeyColors.surface,
    this.foreground = RaaeyColors.navy,
    this.border = const Border.fromBorderSide(BorderSide(color: Color(0x14172338))),
    this.shadows = RaaeyShadows.button,
  });

  final IconData icon;
  final VoidCallback? onTap;
  final String label;
  final double size;
  final double iconSize;
  final Color background;
  final Color foreground;
  final BoxBorder? border;
  final List<BoxShadow>? shadows;

  @override
  Widget build(BuildContext context) {
    return Pressable(
      onTap: onTap,
      semanticLabel: label,
      child: Container(
        width: size,
        height: size,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: background,
          shape: BoxShape.circle,
          border: border,
          boxShadow: webShadows(shadows),
        ),
        child: Icon(icon, size: iconSize, color: foreground),
      ),
    );
  }
}

/// Back button + title row used by Live view, Settings and Routine.
class BackHeader extends StatelessWidget {
  const BackHeader({
    super.key,
    required this.title,
    required this.onBack,
    required this.backLabel,
    this.trailing,
  });

  final String title;
  final VoidCallback onBack;
  final String backLabel;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        CircleIconButton(
          icon: Icons.arrow_back_rounded,
          onTap: onBack,
          label: backLabel,
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Semantics(
            header: true,
            child: Text(title, style: rx(22, weight: FontWeight.w600)),
          ),
        ),
        if (trailing != null) trailing!,
      ],
    );
  }
}

/// Visual on/off switch. Wrap it in a [Pressable] with `toggled` set.
class RaaeySwitch extends StatelessWidget {
  const RaaeySwitch({super.key, required this.value});

  final bool value;

  @override
  Widget build(BuildContext context) {
    return AnimatedContainer(
      duration: const Duration(milliseconds: 250),
      width: 50,
      height: 30,
      padding: const EdgeInsets.all(3),
      decoration: BoxDecoration(
        color: value ? RaaeyColors.emerald : RaaeyColors.switchOff,
        borderRadius: BorderRadius.circular(999),
      ),
      child: AnimatedAlign(
        duration: const Duration(milliseconds: 280),
        curve: Curves.easeOutBack,
        alignment: value ? AlignmentDirectional.centerEnd : AlignmentDirectional.centerStart,
        child: Container(
          width: 24,
          height: 24,
          decoration: BoxDecoration(
            color: Colors.white,
            shape: BoxShape.circle,
            boxShadow: webShadows([
              BoxShadow(color: Color(0x40000000), offset: Offset(0, 1), blurRadius: 3),
              BoxShadow(color: Color(0x1A000000), offset: Offset(0, 3), blurRadius: 8),
            ]),
          ),
        ),
      ),
    );
  }
}

/// Small rounded label, optionally with a leading widget (dot, icon).
class Pill extends StatelessWidget {
  const Pill({
    super.key,
    required this.text,
    this.leading,
    this.foreground = RaaeyColors.emeraldText,
    this.background = RaaeyColors.emeraldTint,
    this.border,
    this.fontSize = 12,
    this.padding = const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
  });

  final String text;
  final Widget? leading;
  final Color foreground;
  final Color background;
  final Color? border;
  final double fontSize;
  final EdgeInsetsGeometry padding;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: padding,
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(999),
        border: border == null ? null : Border.all(color: border!),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (leading != null) ...[leading!, const SizedBox(width: 7)],
          Text(text, style: rx(fontSize, weight: FontWeight.w600, color: foreground)),
        ],
      ),
    );
  }
}

/// Full-width action button used in sheets and simple mode.
class ActionButton extends StatelessWidget {
  const ActionButton({
    super.key,
    required this.label,
    required this.onTap,
    this.icon,
    this.background,
    this.gradient,
    this.foreground = Colors.white,
    this.borderColor,
    this.height = 56,
    this.radius = 18,
    this.fontSize = 15.5,
    this.iconSize = 21,
    this.shadows,
  });

  final String label;
  final VoidCallback? onTap;
  final IconData? icon;
  final Color? background;
  final Gradient? gradient;
  final Color foreground;
  final Color? borderColor;
  final double height;
  final double radius;
  final double fontSize;
  final double iconSize;
  final List<BoxShadow>? shadows;

  @override
  Widget build(BuildContext context) {
    return Pressable(
      onTap: onTap,
      child: Container(
        width: double.infinity,
        constraints: BoxConstraints(minHeight: height),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
        decoration: BoxDecoration(
          color: gradient == null ? background : null,
          gradient: gradient,
          borderRadius: BorderRadius.circular(radius),
          border: borderColor == null ? null : Border.all(color: borderColor!, width: 1.5),
          boxShadow: webShadows(shadows),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            if (icon != null) ...[
              Icon(icon, size: iconSize, color: foreground),
              const SizedBox(width: 9),
            ],
            Flexible(
              child: Text(
                label,
                textAlign: TextAlign.center,
                style: rx(fontSize, weight: FontWeight.w600, color: foreground),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Dashed "add" button (Add a sensor, Add to routine).
class DashedAddButton extends StatelessWidget {
  const DashedAddButton({super.key, required this.label, this.onTap});

  final String label;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Pressable(
      onTap: onTap,
      child: CustomPaint(
        painter: const _DashedRRectPainter(color: RaaeyColors.dashedBorder, radius: 20),
        child: Container(
          constraints: const BoxConstraints(minHeight: 56),
          decoration: BoxDecoration(
            color: const Color(0x8CFFFFFF),
            borderRadius: BorderRadius.circular(20),
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const IconTile(
                Icons.add_rounded,
                size: 26,
                iconSize: 18,
                circle: true,
                background: RaaeyColors.navy,
                foreground: Colors.white,
              ),
              const SizedBox(width: 8),
              Text(label, style: rx(14, weight: FontWeight.w600, color: RaaeyColors.navy)),
            ],
          ),
        ),
      ),
    );
  }
}

class _DashedRRectPainter extends CustomPainter {
  const _DashedRRectPainter({required this.color, required this.radius});

  final Color color;
  final double radius;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5;
    final rrect = RRect.fromRectAndRadius(
      Offset.zero & size,
      Radius.circular(radius),
    ).deflate(0.75);
    final path = Path()..addRRect(rrect);
    for (final metric in path.computeMetrics()) {
      var distance = 0.0;
      while (distance < metric.length) {
        canvas.drawPath(metric.extractPath(distance, distance + 6), paint);
        distance += 10;
      }
    }
  }

  @override
  bool shouldRepaint(_DashedRRectPainter oldDelegate) =>
      oldDelegate.color != color || oldDelegate.radius != radius;
}

/// Bottom-sheet drag handle.
class SheetHandle extends StatelessWidget {
  const SheetHandle({super.key});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Container(
        width: 40,
        height: 5,
        decoration: BoxDecoration(
          color: RaaeyColors.handle,
          borderRadius: BorderRadius.circular(3),
        ),
      ),
    );
  }
}

/// Frosted-glass blur of whatever is behind [child].
///
/// Skipped on the web: there the blur is recomputed on every frame while the
/// page scrolls underneath it, which makes scrolling stutter on phones.
class Frosted extends StatelessWidget {
  const Frosted({super.key, required this.sigma, required this.child});

  final double sigma;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    if (kIsWeb) return child;
    return BackdropFilter(
      filter: ImageFilter.blur(sigmaX: sigma, sigmaY: sigma),
      child: child,
    );
  }
}
