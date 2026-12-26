import 'package:flutter/material.dart';

import '../../data/sample_data.dart';
import '../../l10n/app_strings.dart';
import '../../state/app_state.dart';
import '../../state/presenters.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/page_entrance.dart';
import '../../widgets/decor.dart';
import '../../widgets/surfaces.dart';
import '../../widgets/timeline.dart';
import 'caregiver_shell.dart';

class ActivityScreen extends StatelessWidget {
  const ActivityScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    return CareScreenScroll(
      showTopBar: true,
      gap: 16,
      children: [
        PageTitle(title: s.activityTitle, subtitle: s.activitySub),
        if (state.isLive) InfoNote(s.sampleNote),
        HeroSurface(
          radius: 28,
          padding: const EdgeInsets.all(18),
          ringSize: 280,
          ringSpacing: 24,
          child: Row(
            children: [
              ProgressRing(
                size: 92,
                progress: state.isLive ? 0 : 0.92,
                strokeWidth: 9,
                trackColor: const Color(0x21FFFFFF),
                child: Text(
                  state.isLive ? s.noScore : s.routineVal,
                  style: rx(22, weight: FontWeight.w600, color: RaaeyColors.mintSoft),
                ),
              ),
              const SizedBox(width: 18),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(s.stabilityLabel, style: rx(13, color: RaaeyColors.inkOnNavy)),
                    const SizedBox(height: 6),
                    Text(
                      state.isLive ? s.liveScoreSub : s.stabilitySub,
                      style: rx(17, weight: FontWeight.w500, color: Colors.white, height: 1.5),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
        _SleepCard(s: s),
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(22),
            border: Border.all(color: RaaeyColors.amberBorder),
            gradient: const LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: [RaaeyColors.amberSurfaceTop, RaaeyColors.amberSurfaceBottom],
            ),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const IconTile(
                Icons.bedtime_rounded,
                size: 40,
                radius: 13,
                iconSize: 21,
                background: RaaeyColors.amberIconBg,
                foreground: RaaeyColors.amberText,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(s.insightTitle, style: rx(14, weight: FontWeight.w600)),
                    const SizedBox(height: 4),
                    Text(
                      s.insightBody,
                      style: rx(13, color: RaaeyColors.amberBody, height: 1.6),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
        Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SectionTitle(s.today),
            const SizedBox(height: 12),
            TimelineCard(items: buildTimeline(state, s)),
          ],
        ),
      ],
    );
  }
}

class _SleepCard extends StatelessWidget {
  const _SleepCard({required this.s});

  final AppStrings s;

  @override
  Widget build(BuildContext context) {
    const hours = SampleData.sleepHours;
    return RaaeyCard(
      radius: 24,
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(s.sleep, style: rx(16, weight: FontWeight.w600)),
                    const SizedBox(height: 3),
                    Text(s.sleepSub, style: rx(12, color: RaaeyColors.inkSecondary)),
                  ],
                ),
              ),
              Pill(
                text: s.laterBedtime,
                foreground: RaaeyColors.amberText,
                background: RaaeyColors.amberTint,
                border: RaaeyColors.amberChipBorder,
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                leading: Container(
                  width: 7,
                  height: 7,
                  decoration: const BoxDecoration(color: RaaeyColors.amberBar, shape: BoxShape.circle),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Semantics(
            label: '${s.sleep}: ${s.insightBody}',
            child: ExcludeSemantics(
              child: SizedBox(
                height: 132,
                child: Stack(
                  children: [
                    const Positioned.fill(child: _ChartGuides()),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        for (var i = 0; i < hours.length; i++) ...[
                          if (i > 0) const SizedBox(width: 10),
                          Expanded(
                            child: Align(
                              alignment: Alignment.bottomCenter,
                              child: _SleepBar(
                                fraction: ((hours[i] - 4) / 4).clamp(0.0, 1.0),
                                late: i >= SampleData.lateNightsFrom,
                              ),
                            ),
                          ),
                        ],
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              for (var i = 0; i < hours.length; i++) ...[
                if (i > 0) const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    s.dayNames[i],
                    textAlign: TextAlign.center,
                    maxLines: 1,
                    overflow: TextOverflow.fade,
                    softWrap: false,
                    style: rx(11, color: RaaeyColors.inkSecondary),
                  ),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}

class _SleepBar extends StatelessWidget {
  const _SleepBar({required this.fraction, required this.late});

  final double fraction;
  final bool late;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) => TweenAnimationBuilder<double>(
        // A new key each visit restarts the bars from zero, so they grow
        // every time the Activity page is opened.
        key: ValueKey(PageVisit.of(context)),
        tween: Tween(begin: 0, end: fraction),
        duration: const Duration(milliseconds: 700),
        curve: Curves.easeOutCubic,
        builder: (context, value, _) => Container(
          width: 26,
          height: constraints.maxHeight * value,
          decoration: BoxDecoration(
            borderRadius: const BorderRadius.vertical(
              top: Radius.circular(9),
              bottom: Radius.circular(4),
            ),
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: late
                  ? const [RaaeyColors.amberBar, Color(0xFFF4D6A3)]
                  : const [RaaeyColors.emeraldBar, Color(0xFFC2E8DA)],
            ),
          ),
        ),
      ),
    );
  }
}

class _ChartGuides extends StatelessWidget {
  const _ChartGuides();

  @override
  Widget build(BuildContext context) {
    return const CustomPaint(painter: _GuidesPainter());
  }
}

class _GuidesPainter extends CustomPainter {
  const _GuidesPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final dashed = Paint()
      ..color = const Color(0xFFECE7DD)
      ..strokeWidth = 1;
    for (var i = 0; i < 3; i++) {
      final y = size.height * i / 3 + 0.5;
      for (var x = 0.0; x < size.width; x += 7) {
        canvas.drawLine(Offset(x, y), Offset(x + 4, y), dashed);
      }
    }
    canvas.drawLine(
      Offset(0, size.height - 0.5),
      Offset(size.width, size.height - 0.5),
      Paint()
        ..color = const Color(0xFFE3DED3)
        ..strokeWidth = 1,
    );
  }

  @override
  bool shouldRepaint(_GuidesPainter oldDelegate) => false;
}
