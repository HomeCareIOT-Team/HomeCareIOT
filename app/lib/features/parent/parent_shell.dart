import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../state/app_state.dart';
import '../../state/presenters.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../utils/formatters.dart';
import '../../widgets/brand.dart';
import '../../widgets/common.dart';
import '../../widgets/decor.dart';
import '../caregiver/alert_sheet.dart' show SuccessBadge;

/// The parent's phone: a calm, simple mode with very large controls.
class ParentShell extends StatelessWidget {
  const ParentShell({super.key});

  static Widget _screenFor(ParentScreen screen) => switch (screen) {
        ParentScreen.home => const _ParentHome(),
        ParentScreen.prompt => const _AreYouOkay(),
        ParentScreen.reminder => const _VoiceReminder(),
        ParentScreen.reminderDone => const _ReminderDone(),
        ParentScreen.calling => const _Calling(),
        ParentScreen.helpSent => const _HelpSent(),
      };

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    return Scaffold(
      backgroundColor: RaaeyColors.ivory,
      body: DecoratedBox(
        decoration: const BoxDecoration(
          gradient: RadialGradient(
            center: Alignment(0, -1.16),
            radius: 1.3,
            colors: [Color(0x6BFFCE8C), Color(0x00FFCE8C)],
            stops: [0, 0.62],
          ),
        ),
        child: DecoratedBox(
          decoration: const BoxDecoration(
            gradient: RadialGradient(
              center: Alignment(0, 1.16),
              radius: 1.0,
              colors: [Color(0x211F9E7A), Color(0x001F9E7A)],
              stops: [0, 0.65],
            ),
          ),
          child: SafeArea(
            child: AnimatedSwitcher(
              duration: const Duration(milliseconds: 240),
              switchInCurve: Curves.easeOutCubic,
              transitionBuilder: (child, animation) => FadeTransition(
                opacity: animation,
                child: SlideTransition(
                  position: Tween(begin: const Offset(0, 0.02), end: Offset.zero)
                      .animate(animation),
                  child: child,
                ),
              ),
              child: KeyedSubtree(
                key: ValueKey(state.parentScreen),
                child: _screenFor(state.parentScreen),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Fills the screen; scrolls only when the phone is too short.
class _ParentPage extends StatelessWidget {
  const _ParentPage({required this.children, this.centered = false, this.topPadding = 12});

  final List<Widget> children;
  final bool centered;
  final double topPadding;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) => SingleChildScrollView(
        padding: EdgeInsets.fromLTRB(22, topPadding, 22, 30),
        child: ConstrainedBox(
          constraints: BoxConstraints(
            minHeight: (constraints.maxHeight - topPadding - 30).clamp(0.0, double.infinity),
          ),
          child: IntrinsicHeight(
            child: Column(
              crossAxisAlignment:
                  centered ? CrossAxisAlignment.center : CrossAxisAlignment.stretch,
              children: children,
            ),
          ),
        ),
      ),
    );
  }
}

class _ParentHome extends StatelessWidget {
  const _ParentHome();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final next = state.nextMedicine;
    final medValue = next == null
        ? s.parentMedValue
        : '${next.nameFor(s.isArabic)} · ${formatTime(next.minutes, s)}';
    final taken = state.medTaken;

    return _ParentPage(
      children: [
        Row(
          children: [
            RaaeyLogo.primary(height: 30),
            const SizedBox(width: 12),
            Expanded(
              child: Align(
                alignment: AlignmentDirectional.centerEnd,
                child: _ConnectedChip(text: s.parentConnected),
              ),
            ),
          ],
        ),
        const SizedBox(height: 24),
        Text(s.parentGreeting, style: rx(20, color: RaaeyColors.inkSecondary)),
        Text(
          s.sampleClock,
          style: rx(76, weight: FontWeight.w500, color: RaaeyColors.navy, height: 1.08)
              .copyWith(fontFeatures: const [FontFeature.tabularFigures()]),
        ),
        Text(s.parentDate, style: rx(18, color: RaaeyColors.inkSecondary)),
        const SizedBox(height: 18),
        _MedicineCard(medValue: medValue, taken: taken, onTake: state.takeMedicine),
        const Spacer(),
        const SizedBox(height: 18),
        _BigButton(
          label: s.parentCallAhmed,
          icon: Icons.call_rounded,
          onTap: state.parentCallAhmed,
          gradient: const [RaaeyColors.navyLift, RaaeyColors.navy],
          shadow: const Color(0xA613294B),
          height: 84,
        ),
        const SizedBox(height: 18),
        _BigButton(
          label: s.parentHelp,
          icon: Icons.sos_rounded,
          onTap: state.parentAskForHelp,
          gradient: const [RaaeyColors.criticalBright, RaaeyColors.criticalDeep],
          shadow: const Color(0xB3A31E2D),
          height: 96,
          fontSize: 26,
          iconCircle: 54,
          iconSize: 30,
        ),
        const SizedBox(height: 18),
        Text(
          s.parentEmergency,
          textAlign: TextAlign.center,
          style: rx(14, color: RaaeyColors.inkSecondary),
        ),
        const SizedBox(height: 8),
        Row(
          children: [
            for (var i = 0; i < emergencyServices.length; i++) ...[
              if (i > 0) const SizedBox(width: 8),
              Expanded(child: _EmergencyKey(target: emergencyServices[i])),
            ],
          ],
        ),
      ],
    );
  }
}

class _ConnectedChip extends StatelessWidget {
  const _ConnectedChip({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 7),
      decoration: BoxDecoration(
        color: const Color(0xCCFFFFFF),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: RaaeyColors.parentChipBorder),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          const LiveDot(color: RaaeyColors.emerald),
          const SizedBox(width: 7),
          Flexible(
            child: Text(text, style: rx(13, color: const Color(0xFF4F5868))),
          ),
        ],
      ),
    );
  }
}

class _MedicineCard extends StatelessWidget {
  const _MedicineCard({required this.medValue, required this.taken, required this.onTake});

  final String medValue;
  final bool taken;
  final VoidCallback onTake;

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(26),
            border: Border.all(color: RaaeyColors.parentCardBorder),
            boxShadow: webShadows(const [
              BoxShadow(
                color: Color(0x73785A28),
                offset: Offset(0, 16),
                blurRadius: 32,
                spreadRadius: -22,
              ),
            ]),
          ),
          child: Row(
            children: [
              const IconTile(
                Icons.medication_rounded,
                size: 56,
                radius: 18,
                iconSize: 28,
                background: RaaeyColors.emeraldTint,
                foreground: RaaeyColors.emeraldText,
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(s.parentNextMed, style: rx(15, color: RaaeyColors.inkSecondary)),
                    const SizedBox(height: 3),
                    Text(medValue, style: rx(18, weight: FontWeight.w600, height: 1.35)),
                  ],
                ),
              ),
              const SizedBox(width: 10),
              Pressable(
                onTap: taken ? null : onTake,
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 250),
                  constraints: const BoxConstraints(minHeight: 52),
                  padding: const EdgeInsets.symmetric(horizontal: 18),
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: taken ? RaaeyColors.emeraldTint : RaaeyColors.emeraldDark,
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Text(
                    taken ? s.parentTaken : s.parentTook,
                    style: rx(
                      17,
                      weight: FontWeight.w600,
                      color: taken ? RaaeyColors.emeraldText : Colors.white,
                    ),
                  ),
                ),
              ),
            ],
          ),
        );
  }
}

class _EmergencyKey extends StatelessWidget {
  const _EmergencyKey({required this.target});

  final CallTarget target;

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return Pressable(
      onTap: () => AppScope.read(context).callService(target, Actor.parent),
      semanticLabel: s.callingName(targetName(target, s)),
      child: Container(
        constraints: const BoxConstraints(minHeight: 64),
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: const Color(0xD9FFFFFF),
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: RaaeyColors.parentChipBorder),
          boxShadow: webShadows(const [
            BoxShadow(
              color: Color(0x80785A28),
              offset: Offset(0, 8),
              blurRadius: 18,
              spreadRadius: -14,
            ),
          ]),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              serviceNumber(target, s),
              style: rx(20, weight: FontWeight.w700, color: RaaeyColors.critical),
            ),
            Text(
              serviceLabel(target, s),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: rx(12, color: RaaeyColors.inkSecondary),
            ),
          ],
        ),
      ),
    );
  }
}

/// Very large filled button for simple mode.
class _BigButton extends StatelessWidget {
  const _BigButton({
    required this.label,
    required this.icon,
    required this.onTap,
    required this.gradient,
    required this.shadow,
    this.height = 84,
    this.fontSize = 24,
    this.iconCircle = 48,
    this.iconSize = 26,
    this.radius = 28,
  });

  final String label;
  final IconData icon;
  final VoidCallback onTap;
  final List<Color> gradient;
  final Color shadow;
  final double height;
  final double fontSize;
  final double iconCircle;
  final double iconSize;
  final double radius;

  @override
  Widget build(BuildContext context) {
    return Pressable(
      onTap: onTap,
      child: Container(
        constraints: BoxConstraints(minHeight: height),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(radius),
          gradient: LinearGradient(
            begin: const Alignment(-0.27, -1),
            end: const Alignment(0.27, 1),
            colors: gradient,
          ),
          boxShadow: webShadows([
            BoxShadow(color: shadow, offset: const Offset(0, 18), blurRadius: 34, spreadRadius: -16),
          ]),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            if (iconCircle > 0)
              Container(
                width: iconCircle,
                height: iconCircle,
                alignment: Alignment.center,
                decoration: const BoxDecoration(color: Color(0x24FFFFFF), shape: BoxShape.circle),
                child: Icon(icon, size: iconSize, color: Colors.white),
              )
            else
              Icon(icon, size: iconSize, color: Colors.white),
            SizedBox(width: iconCircle > 0 ? 14 : 10),
            Flexible(
              child: Text(
                label,
                style: rx(fontSize, weight: FontWeight.w600, color: Colors.white),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// White outlined button (Back, Remind me later…).
class _OutlineBigButton extends StatelessWidget {
  const _OutlineBigButton({
    required this.label,
    required this.onTap,
    this.icon,
    this.color = RaaeyColors.navy,
    this.borderColor = RaaeyColors.parentButtonBorder,
    this.borderWidth = 1,
    this.height = 74,
    this.fontSize = 22,
  });

  final String label;
  final VoidCallback onTap;
  final IconData? icon;
  final Color color;
  final Color borderColor;
  final double borderWidth;
  final double height;
  final double fontSize;

  @override
  Widget build(BuildContext context) {
    return Pressable(
      onTap: onTap,
      child: Container(
        constraints: BoxConstraints(minHeight: height),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(24),
          border: Border.all(color: borderColor, width: borderWidth),
          boxShadow: webShadows(const [
            BoxShadow(
              color: Color(0x80785A28),
              offset: Offset(0, 12),
              blurRadius: 26,
              spreadRadius: -18,
            ),
          ]),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            if (icon != null) ...[
              Icon(icon, size: 26, color: color),
              const SizedBox(width: 10),
            ],
            Flexible(
              child: Text(label, style: rx(fontSize, weight: FontWeight.w600, color: color)),
            ),
          ],
        ),
      ),
    );
  }
}

/// "Are you okay, Mom?" — asked after a possible fall.
class _AreYouOkay extends StatelessWidget {
  const _AreYouOkay();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    return _ParentPage(
      centered: true,
      topPadding: 40,
      children: [
        SizedBox(
          width: 164,
          height: 164,
          child: Stack(
            alignment: Alignment.center,
            children: [
              const Positioned.fill(
                child: RippleRings(color: Color(0x661F9E7A), inset: 18),
              ),
              Breathe(
                child: Container(
                  width: 128,
                  height: 128,
                  alignment: Alignment.center,
                  decoration: const BoxDecoration(
                    color: RaaeyColors.emeraldTint,
                    shape: BoxShape.circle,
                  ),
                  child: const _GradientCircle(
                    size: 92,
                    icon: Icons.record_voice_over_rounded,
                    iconSize: 44,
                    colors: [RaaeyColors.emeraldBright, RaaeyColors.emeraldDark],
                    shadow: Color(0xA6188463),
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 18),
        Text(
          s.parentPromptTitle,
          textAlign: TextAlign.center,
          style: rx(32, weight: FontWeight.w600, color: RaaeyColors.navy, height: 1.3),
        ),
        const SizedBox(height: 18),
        Text(
          s.parentPromptBody,
          textAlign: TextAlign.center,
          style: rx(18, color: RaaeyColors.inkSecondary, height: 1.6),
        ),
        const Spacer(),
        const SizedBox(height: 18),
        _BigButton(
          label: s.parentFine,
          icon: Icons.check_circle_rounded,
          onTap: state.parentIsFine,
          gradient: const [Color(0xFF22A882), RaaeyColors.emeraldDark],
          shadow: const Color(0xB3188463),
        ),
        const SizedBox(height: 18),
        _BigButton(
          label: s.parentHelp,
          icon: Icons.sos_rounded,
          onTap: state.parentAskForHelp,
          gradient: const [RaaeyColors.criticalBright, RaaeyColors.criticalDeep],
          shadow: const Color(0xB3A31E2D),
        ),
      ],
    );
  }
}

/// Raaey speaks a medicine reminder; Mom answers with one tap.
class _VoiceReminder extends StatelessWidget {
  const _VoiceReminder();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final next = state.nextMedicine;
    final prompt = next == null ? s.voicePrompt : s.voicePromptFor(next.nameFor(s.isArabic));

    return _ParentPage(
      children: [
        Row(
          children: [
            RaaeyLogo.symbol(width: 30),
            const Spacer(),
            CircleIconButton(
              icon: Icons.replay_rounded,
              onTap: () {},
              label: s.replay,
              size: 52,
              iconSize: 24,
              border: const Border.fromBorderSide(
                BorderSide(color: RaaeyColors.parentButtonBorder),
              ),
            ),
            const SizedBox(width: 10),
            CircleIconButton(
              icon: Icons.volume_up_rounded,
              onTap: () {},
              label: s.volume,
              size: 52,
              iconSize: 24,
              border: const Border.fromBorderSide(
                BorderSide(color: RaaeyColors.parentButtonBorder),
              ),
            ),
          ],
        ),
        const SizedBox(height: 22),
        Text(
          s.voiceGreeting,
          style: rx(30, weight: FontWeight.w700, color: RaaeyColors.navy, height: 1.35),
        ),
        const SizedBox(height: 12),
        Text(prompt, style: rx(20, height: 1.6)),
        const SizedBox(height: 18),
        Container(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 14),
          decoration: BoxDecoration(
            color: const Color(0xB8FFFFFF),
            borderRadius: BorderRadius.circular(26),
            border: Border.all(color: RaaeyColors.parentCardBorder),
          ),
          child: Column(
            children: [
              const VoiceWaveform(),
              const SizedBox(height: 10),
              Text(s.voiceSpeaking, style: rx(14, color: RaaeyColors.inkSecondary)),
            ],
          ),
        ),
        const Spacer(),
        const SizedBox(height: 18),
        _BigButton(
          label: s.voiceTook,
          icon: Icons.check_circle_rounded,
          onTap: state.reminderTook,
          gradient: const [Color(0xFF22A882), RaaeyColors.emeraldDark],
          shadow: const Color(0xB3188463),
          height: 74,
          fontSize: 21,
          iconCircle: 0,
          iconSize: 28,
          radius: 24,
        ),
        const SizedBox(height: 12),
        _OutlineBigButton(
          label: s.voiceLater,
          icon: Icons.schedule_rounded,
          onTap: state.reminderLater,
          borderColor: RaaeyColors.navy,
          borderWidth: 2,
          height: 72,
          fontSize: 20,
        ),
        const SizedBox(height: 12),
        _OutlineBigButton(
          label: s.parentHelp,
          icon: Icons.sos_rounded,
          onTap: state.parentAskForHelp,
          color: RaaeyColors.critical,
          borderColor: RaaeyColors.critical,
          borderWidth: 2,
          height: 72,
          fontSize: 20,
        ),
      ],
    );
  }
}

class _ReminderDone extends StatelessWidget {
  const _ReminderDone();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final later = state.reminderOutcome == ReminderOutcome.later;
    return _ParentPage(
      children: [
        const Spacer(),
        Center(
          child: SizedBox(
            width: 150,
            height: 150,
            child: Stack(
              alignment: Alignment.center,
              children: [
                Container(
                  decoration: const BoxDecoration(color: Color(0x0D13294B), shape: BoxShape.circle),
                ),
                Padding(
                  padding: const EdgeInsets.all(18),
                  child: Container(
                    decoration: const BoxDecoration(color: Color(0x0F13294B), shape: BoxShape.circle),
                  ),
                ),
                _GradientCircle(
                  size: 100,
                  icon: later ? Icons.schedule_rounded : Icons.check_rounded,
                  iconSize: 54,
                  colors: later
                      ? const [RaaeyColors.navyLift, RaaeyColors.navy]
                      : const [RaaeyColors.emeraldBright, RaaeyColors.emeraldDark],
                  shadow: const Color(0x8C13294B),
                  pop: true,
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 22),
        Text(
          later ? s.voiceDoneLater : s.voiceDoneTook,
          textAlign: TextAlign.center,
          style: rx(24, weight: FontWeight.w600, color: RaaeyColors.navy, height: 1.55),
        ),
        const Spacer(),
        const SizedBox(height: 14),
        _OutlineBigButton(label: s.back, onTap: state.parentBack),
      ],
    );
  }
}

class _Calling extends StatelessWidget {
  const _Calling();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final isAhmed = state.callTarget == CallTarget.ahmed;
    return _ParentPage(
      centered: true,
      topPadding: 70,
      children: [
        SizedBox(
          width: 170,
          height: 170,
          child: Stack(
            alignment: Alignment.center,
            children: [
              const Positioned.fill(
                child: RippleRings(color: Color(0x4D13294B), inset: 22),
              ),
              _GradientCircle(
                size: 126,
                icon: isAhmed ? Icons.person_rounded : Icons.emergency_rounded,
                iconSize: 56,
                colors: const [RaaeyColors.navyLift, RaaeyColors.navy],
                shadow: const Color(0xB313294B),
              ),
            ],
          ),
        ),
        const SizedBox(height: 20),
        Text(s.parentCalling, style: rx(18, color: RaaeyColors.inkSecondary)),
        const SizedBox(height: 14),
        Text(
          targetName(state.callTarget, s),
          textAlign: TextAlign.center,
          style: rx(36, weight: FontWeight.w600, color: RaaeyColors.navy, height: 1.2),
        ),
        const Spacer(),
        const SizedBox(height: 14),
        Pressable(
          onTap: state.parentBack,
          semanticLabel: s.parentEndCall,
          child: Container(
            width: 88,
            height: 88,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [RaaeyColors.criticalBright, RaaeyColors.criticalDeep],
              ),
              boxShadow: webShadows([
                BoxShadow(
                  color: Color(0xB3A31E2D),
                  offset: Offset(0, 18),
                  blurRadius: 32,
                  spreadRadius: -12,
                ),
              ]),
            ),
            child: const Icon(Icons.call_end_rounded, size: 40, color: Colors.white),
          ),
        ),
        const SizedBox(height: 14),
        ExcludeSemantics(
          child: Text(s.parentEndCall, style: rx(15, color: RaaeyColors.inkSecondary)),
        ),
      ],
    );
  }
}

class _HelpSent extends StatelessWidget {
  const _HelpSent();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    return _ParentPage(
      topPadding: 70,
      children: [
        const Center(child: SuccessBadge(size: 160, core: 100, iconSize: 56)),
        const SizedBox(height: 16),
        Semantics(
          liveRegion: true,
          child: Text(
            s.parentSentTitle,
            textAlign: TextAlign.center,
            style: rx(32, weight: FontWeight.w600, color: RaaeyColors.navy),
          ),
        ),
        const SizedBox(height: 16),
        Text(
          s.parentSentBody,
          textAlign: TextAlign.center,
          style: rx(18, color: RaaeyColors.inkSecondary, height: 1.6),
        ),
        const Spacer(),
        const SizedBox(height: 16),
        _OutlineBigButton(label: s.back, onTap: state.parentBack),
      ],
    );
  }
}

class _GradientCircle extends StatelessWidget {
  const _GradientCircle({
    required this.size,
    required this.icon,
    required this.iconSize,
    required this.colors,
    required this.shadow,
    this.pop = false,
  });

  final double size;
  final IconData icon;
  final double iconSize;
  final List<Color> colors;
  final Color shadow;
  final bool pop;

  @override
  Widget build(BuildContext context) {
    final circle = Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: colors,
        ),
        boxShadow: webShadows([
          BoxShadow(color: shadow, offset: const Offset(0, 18), blurRadius: 34, spreadRadius: -14),
        ]),
      ),
      child: Icon(icon, size: iconSize, color: Colors.white),
    );
    if (!pop) return circle;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0.85, end: 1),
      duration: const Duration(milliseconds: 500),
      curve: Curves.easeOutBack,
      builder: (context, scale, child) => Transform.scale(scale: scale, child: child),
      child: circle,
    );
  }
}
