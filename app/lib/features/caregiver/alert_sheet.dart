import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../models/home_status.dart';
import '../../state/app_state.dart';
import '../../state/presenters.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../widgets/common.dart';

/// Opens the alert details sheet (what happened, why, and what to do).
Future<void> showAlertSheet(BuildContext context) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    barrierColor: const Color(0x80081224),
    builder: (_) => const AlertSheet(),
  );
}

enum _Stage { detail, resolved }

class AlertSheet extends StatefulWidget {
  const AlertSheet({super.key});

  @override
  State<AlertSheet> createState() => _AlertSheetState();
}

class _AlertSheetState extends State<AlertSheet> {
  _Stage _stage = _Stage.detail;
  bool _closing = false;
  bool _busy = false;

  /// The alert this sheet was opened for. A newer one must not take its place
  /// under the caregiver's finger.
  String? _alertId;

  @override
  void initState() {
    super.initState();
    final state = AppScope.read(context);
    _alertId = state.currentAlert?.id;
    if (_alertId != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) => state.openAlert(_alertId!));
    }
  }

  void _close() {
    if (_closing) return;
    _closing = true;
    Navigator.of(context).maybePop();
  }

  Future<void> _resolve({required bool falseAlarm}) async {
    final state = AppScope.read(context);
    if (!state.isLive) {
      setState(() => _stage = _Stage.resolved);
      state.resolveAsFalseAlarm();
      return;
    }
    if (_busy) return;
    _busy = true;
    final done = await state.resolveAlert(_alertId!, falseAlarm: falseAlarm);
    _busy = false;
    if (done && mounted) setState(() => _stage = _Stage.resolved);
  }

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);

    final alert = _alertId == null ? null : state.home?.alert(_alertId!);

    // The alert was cleared elsewhere (e.g. Mom said she's fine).
    final active = state.isLive ? alert != null && !alert.resolved : state.alertActive;
    if (_stage == _Stage.detail && !active && !_busy) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _close();
      });
    }

    return Container(
      constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.92),
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(top: Radius.circular(34)),
      ),
      child: SafeArea(
        top: false,
        child: Stack(
          children: [
            SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(22, 12, 22, 24),
              child: AnimatedSize(
                duration: const Duration(milliseconds: 300),
                curve: Curves.easeOutCubic,
                child: AnimatedSwitcher(
                  duration: const Duration(milliseconds: 250),
                  child: _stage == _Stage.detail
                      ? _Detail(
                          key: const ValueKey(_Stage.detail),
                          state: state,
                          s: s,
                          alert: alert,
                          onResolve: _resolve,
                        )
                      : _Resolved(key: const ValueKey(_Stage.resolved), s: s, onDone: _close),
                ),
              ),
            ),
            PositionedDirectional(
              top: 20,
              end: 18,
              child: CircleIconButton(
                icon: Icons.close_rounded,
                onTap: _close,
                label: s.close,
                size: 40,
                iconSize: 20,
                background: RaaeyColors.appBackground,
                foreground: RaaeyColors.inkSecondary,
                border: null,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _Detail extends StatelessWidget {
  const _Detail({
    super.key,
    required this.state,
    required this.s,
    required this.alert,
    required this.onResolve,
  });

  final AppState state;
  final AppStrings s;

  /// Null on sample data.
  final CareAlert? alert;
  final void Function({required bool falseAlarm}) onResolve;

  @override
  Widget build(BuildContext context) {
    final isFall = alert == null ? state.isFall : alert!.kind == AlertKind.fall;
    final text = AlertText.of(state, s, alert);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        const SheetHandle(),
        const SizedBox(height: 18),
        Align(
          alignment: AlignmentDirectional.centerStart,
          child: Container(
            width: 56,
            height: 56,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: RaaeyColors.criticalTint,
              borderRadius: BorderRadius.circular(18),
            ),
            child: const Icon(Icons.warning_rounded, size: 28, color: RaaeyColors.critical),
          ),
        ),
        const SizedBox(height: 16),
        Text(
          text.time,
          style: rx(12.5, weight: FontWeight.w600, color: RaaeyColors.critical),
        ),
        const SizedBox(height: 4),
        Text(
          text.title,
          style: rx(28, weight: FontWeight.w600, height: 1.2),
        ),
        const SizedBox(height: 6),
        Row(
          children: [
            const Icon(Icons.location_on_rounded, size: 17, color: RaaeyColors.inkSecondary),
            const SizedBox(width: 5),
            Flexible(child: Text(text.location, style: rx(13, color: RaaeyColors.inkSecondary))),
          ],
        ),
        const SizedBox(height: 16),
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: RaaeyColors.surfaceWarm,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: RaaeyColors.surfaceWarmBorder),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.info_rounded, size: 18, color: RaaeyColors.navy),
                  const SizedBox(width: 7),
                  Flexible(child: Text(s.why, style: rx(13.5, weight: FontWeight.w600))),
                ],
              ),
              for (final reason in text.reasons) ...[
                const SizedBox(height: 10),
                Row(
                  children: [
                    Container(
                      width: 7,
                      height: 7,
                      decoration: const BoxDecoration(
                        color: RaaeyColors.critical,
                        shape: BoxShape.circle,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        reason,
                        style: rx(13, color: const Color(0xFF3F4A5C), height: 1.5),
                      ),
                    ),
                  ],
                ),
              ],
              if (isFall) ...[
                const SizedBox(height: 12),
                const Divider(height: 1, thickness: 1, color: RaaeyColors.warmBorder),
                const SizedBox(height: 12),
                Row(
                  children: [
                    if (!state.isLive) ...[
                      const _ConfidenceMeter(filled: 2),
                      const SizedBox(width: 10),
                    ],
                    Expanded(
                      child: Text(
                        text.confidence,
                        style: rx(13, weight: FontWeight.w500, height: 1.5),
                      ),
                    ),
                  ],
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 18),
        ActionButton(
          label: s.callMom,
          icon: Icons.call_rounded,
          onTap: state.callMom,
          gradient: const LinearGradient(
            begin: Alignment(-0.27, -1),
            end: Alignment(0.27, 1),
            colors: [Color(0xFFC02A3A), RaaeyColors.criticalDeep],
          ),
        ),
        const SizedBox(height: 10),
        ActionButton(
          label: s.callAmbulance,
          icon: Icons.emergency_rounded,
          onTap: () => state.callService(CallTarget.ambulance, Actor.caregiver),
          background: Colors.white,
          foreground: RaaeyColors.critical,
          borderColor: RaaeyColors.critical,
          height: 54,
          fontSize: 15,
        ),
        const SizedBox(height: 10),
        ActionButton(
          label: s.whatsapp,
          icon: Icons.forum_rounded,
          onTap: state.isLive
              ? () => state.shareOnWhatsApp(isFall ? s.fallMessage(text.time) : s.helpMessage(text.time))
              : state.notifyFamily,
          background: RaaeyColors.emeraldTint,
          foreground: RaaeyColors.emeraldText,
          height: 54,
          fontSize: 15,
        ),
        if (state.isLive) ...[
          const SizedBox(height: 10),
          ActionButton(
            label: s.handled,
            icon: Icons.check_rounded,
            onTap: () => onResolve(falseAlarm: false),
            background: Colors.white,
            foreground: RaaeyColors.navy,
            borderColor: RaaeyColors.warmBorder,
            height: 54,
            fontSize: 15,
          ),
        ],
        const SizedBox(height: 4),
        ActionButton(
          label: s.falseAlarm,
          onTap: () => onResolve(falseAlarm: true),
          background: Colors.transparent,
          foreground: RaaeyColors.inkSecondary,
          height: 44,
          fontSize: 14,
        ),
      ],
    );
  }
}

class _ConfidenceMeter extends StatelessWidget {
  const _ConfidenceMeter({required this.filled});

  final int filled;

  @override
  Widget build(BuildContext context) {
    return ExcludeSemantics(
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (var i = 0; i < 3; i++) ...[
            if (i > 0) const SizedBox(width: 3),
            Container(
              width: 12,
              height: 6,
              decoration: BoxDecoration(
                color: i < filled ? RaaeyColors.amberMeter : RaaeyColors.warmBorder,
                borderRadius: BorderRadius.circular(3),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _Resolved extends StatelessWidget {
  const _Resolved({super.key, required this.s, required this.onDone});

  final AppStrings s;
  final VoidCallback onDone;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const SheetHandle(),
        const SizedBox(height: 26),
        const SuccessBadge(),
        const SizedBox(height: 12),
        Text(
          s.resolvedTitle,
          textAlign: TextAlign.center,
          style: rx(23, weight: FontWeight.w600),
        ),
        const SizedBox(height: 12),
        Text(
          s.resolvedSub,
          textAlign: TextAlign.center,
          style: rx(14, color: RaaeyColors.inkSecondary, height: 1.7),
        ),
        const SizedBox(height: 20),
        ActionButton(
          label: s.done,
          onTap: onDone,
          background: RaaeyColors.navy,
        ),
      ],
    );
  }
}

/// Green check inside soft rings.
class SuccessBadge extends StatelessWidget {
  const SuccessBadge({super.key, this.size = 112, this.core = 60, this.iconSize = 32});

  final double size;
  final double core;
  final double iconSize;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: size,
      height: size,
      child: Stack(
        alignment: Alignment.center,
        children: [
          Container(
            decoration: const BoxDecoration(color: Color(0x141F9E7A), shape: BoxShape.circle),
          ),
          Padding(
            padding: EdgeInsets.all(size * 0.125),
            child: Container(
              decoration: const BoxDecoration(color: Color(0x1F1F9E7A), shape: BoxShape.circle),
            ),
          ),
          TweenAnimationBuilder<double>(
            tween: Tween(begin: 0.85, end: 1),
            duration: const Duration(milliseconds: 500),
            curve: Curves.easeOutBack,
            builder: (context, scale, child) => Transform.scale(scale: scale, child: child),
            child: Container(
              width: core,
              height: core,
              alignment: Alignment.center,
              decoration: const BoxDecoration(
                shape: BoxShape.circle,
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [RaaeyColors.emeraldBright, RaaeyColors.emeraldDark],
                ),
              ),
              child: Icon(Icons.check_rounded, size: iconSize, color: Colors.white),
            ),
          ),
        ],
      ),
    );
  }
}
