import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../models/home_status.dart';
import '../../state/app_state.dart';
import '../../state/presenters.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../utils/formatters.dart';
import '../../widgets/common.dart';
import 'alert_sheet.dart';
import 'caregiver_shell.dart';

class AlertsScreen extends StatelessWidget {
  const AlertsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final offline = state.isLive && !state.online;
    final past = [
      if (state.isLive)
        for (final alert in state.home?.alerts ?? const <CareAlert>[])
          if (alert.resolved)
            (
              alert.kind == AlertKind.fall ? s.fallTitle : s.helpTitle,
              [
                formatWhen(alert.occurredAt, state.now(), s),
                switch (alert.resolution) {
                  AlertResolution.falseAlarm => s.falseAlarm,
                  AlertResolution.parentFine => s.sheMayBeFine,
                  _ => s.handled,
                },
              ].join(' · '),
            ),
      if (!state.isLive) ...[(s.past1, s.past1d), (s.past2, s.past2d)],
    ].take(20).toList();
    return CareScreenScroll(
      showTopBar: true,
      children: [
        PageTitle(
          title: s.alertsTitle,
          subtitle: state.alertActive
              ? s.alertsSubActive
              : offline
                  ? s.disconnectedTitle
                  : s.alertsSubOk,
        ),
        if (state.alertActive) _ActiveAlertCard(state: state, s: s) else _AllQuiet(
            title: offline ? s.disconnectedTitle : s.allQuiet,
            body: offline
                ? s.disconnectedBody
                : state.isLive
                    ? s.keepOpen
                    : s.allQuietSub,
            icon: offline ? Icons.cloud_off_rounded : Icons.verified_user_rounded,
          ),
        Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SectionTitle(s.emergency),
            const SizedBox(height: 12),
            _EmergencyGrid(state: state, s: s),
          ],
        ),
        Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SectionTitle(s.resolvedHeading),
            const SizedBox(height: 12),
            RaaeyCard(
              radius: 24,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Column(
                children: [
                  for (var i = 0; i < past.length; i++)
                    _ResolvedRow(
                      title: past[i].$1,
                      detail: past[i].$2,
                      divider: i < past.length - 1,
                    ),
                  if (past.isEmpty)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 18),
                      child: Text(s.nothingYet, style: rx(14, color: RaaeyColors.inkSecondary)),
                    ),
                ],
              ),
            ),
          ],
        ),
      ],
    );
  }
}

class _ActiveAlertCard extends StatelessWidget {
  const _ActiveAlertCard({required this.state, required this.s});

  final AppState state;
  final AppStrings s;

  @override
  Widget build(BuildContext context) {
    return RaaeyCard(
      onTap: () => showAlertSheet(context),
      radius: 24,
      padding: const EdgeInsets.all(16),
      border: Border.all(color: RaaeyColors.criticalBorder),
      gradient: const LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [RaaeyColors.criticalSurfaceTop, RaaeyColors.criticalSurfaceBottom],
      ),
      child: Row(
        children: [
          const IconTile(
            Icons.warning_rounded,
            size: 48,
            radius: 16,
            iconSize: 24,
            background: RaaeyColors.critical,
            foreground: Colors.white,
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  AlertText.of(state, s).title,
                  style: rx(16, weight: FontWeight.w600),
                ),
                const SizedBox(height: 3),
                Text(
                  AlertText.of(state, s).summary,
                  style: rx(12.5, color: RaaeyColors.inkSecondary, height: 1.5),
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          const IconTile(
            Icons.chevron_right_rounded,
            size: 32,
            iconSize: 20,
            circle: true,
            background: RaaeyColors.criticalTintStrong,
            foreground: RaaeyColors.critical,
          ),
        ],
      ),
    );
  }
}

class _AllQuiet extends StatelessWidget {
  const _AllQuiet({required this.title, required this.body, required this.icon});

  final String title;
  final String body;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 6, 20, 2),
      child: Column(
        children: [
          SizedBox(
            width: 128,
            height: 128,
            child: Stack(
              alignment: Alignment.center,
              children: [
                Container(
                  decoration: const BoxDecoration(color: Color(0x121F9E7A), shape: BoxShape.circle),
                ),
                Padding(
                  padding: const EdgeInsets.all(16),
                  child: Container(
                    decoration: const BoxDecoration(color: Color(0x1C1F9E7A), shape: BoxShape.circle),
                  ),
                ),
                IconTile(
                  icon,
                  size: 64,
                  iconSize: 32,
                  circle: true,
                  background: Colors.white,
                  foreground: RaaeyColors.emerald,
                  border: const Border.fromBorderSide(BorderSide(color: RaaeyColors.emeraldTintBorder)),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
          Text(title, style: rx(20, weight: FontWeight.w600)),
          const SizedBox(height: 10),
          Text(
            body,
            textAlign: TextAlign.center,
            style: rx(13, color: RaaeyColors.inkSecondary, height: 1.6),
          ),
        ],
      ),
    );
  }
}

class _EmergencyGrid extends StatelessWidget {
  const _EmergencyGrid({required this.state, required this.s});

  final AppState state;
  final AppStrings s;

  @override
  Widget build(BuildContext context) {
    Widget tile(CallTarget target) => Expanded(
          child: RaaeyCard(
            onTap: () => state.callService(target, Actor.caregiver),
            semanticLabel: s.callingName(targetName(target, s)),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                IconTile(
                  serviceIcon(target),
                  size: 40,
                  radius: 13,
                  iconSize: 21,
                  background: RaaeyColors.criticalTint,
                  foreground: RaaeyColors.critical,
                ),
                const SizedBox(height: 12),
                Text(
                  serviceNumber(target, s),
                  style: rx(28, weight: FontWeight.w700, color: RaaeyColors.critical, height: 1.15),
                ),
                Text(serviceLabel(target, s), style: rx(12.5, color: RaaeyColors.inkSecondary)),
              ],
            ),
          ),
        );

    return Column(
      children: [
        Row(children: [tile(CallTarget.ambulance), const SizedBox(width: 10), tile(CallTarget.police)]),
        const SizedBox(height: 10),
        Row(children: [tile(CallTarget.fire), const SizedBox(width: 10), tile(CallTarget.gas)]),
      ],
    );
  }
}

class _ResolvedRow extends StatelessWidget {
  const _ResolvedRow({required this.title, required this.detail, required this.divider});

  final String title;
  final String detail;
  final bool divider;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 14),
      decoration: BoxDecoration(
        border: divider ? const Border(bottom: BorderSide(color: RaaeyColors.divider)) : null,
      ),
      child: Row(
        children: [
          const IconTile(
            Icons.check_rounded,
            size: 38,
            iconSize: 20,
            circle: true,
            background: RaaeyColors.emeraldTint,
            foreground: RaaeyColors.emeraldText,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: rx(14, weight: FontWeight.w500)),
                const SizedBox(height: 2),
                Text(detail, style: rx(12, color: RaaeyColors.inkSecondary)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
