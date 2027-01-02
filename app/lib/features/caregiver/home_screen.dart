import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../state/app_state.dart';
import '../../state/presenters.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../utils/formatters.dart';
import '../../widgets/common.dart';
import '../../widgets/decor.dart';
import '../../widgets/surfaces.dart';
import '../../widgets/timeline.dart';
import '../onboarding/person_page.dart';
import 'alert_sheet.dart';
import 'caregiver_shell.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    return CareScreenScroll(
      showTopBar: true,
      children: [
        if (state.alertActive) const _AlertHero() else const _StatusHero(),
        if (state.home != null && !state.person.isKnown) const _WhoStrip(),
        if (state.showMedStrip) const _MedicineStrip(),
        for (final item in state.unconfirmed) _MedicineStrip(key: ValueKey(item.id), item: item),
        const _RoutineCard(),
        Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SectionTitle(s.rooms),
            const SizedBox(height: 12),
            if (state.isLive) ...[InfoNote(s.sampleNote), const SizedBox(height: 12)],
            const _LiveRoomTile(),
            const SizedBox(height: 10),
            const _RoomGrid(),
          ],
        ),
        Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SectionTitle(
              s.today,
              trailing: Pressable(
                onTap: () => state.go(CareScreen.activity),
                child: Container(
                  constraints: const BoxConstraints(minHeight: 34),
                  padding: const EdgeInsets.symmetric(horizontal: 14),
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: RaaeyColors.emeraldTint,
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    s.seeAll,
                    style: rx(13, weight: FontWeight.w600, color: RaaeyColors.emeraldText),
                  ),
                ),
              ),
            ),
            const SizedBox(height: 12),
            TimelineCard(items: buildTimeline(state, s).take(3).toList()),
          ],
        ),
      ],
    );
  }
}

/// For accounts made before the app asked who is being cared for.
class _WhoStrip extends StatelessWidget {
  const _WhoStrip();

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return Semantics(
      button: true,
      child: Pressable(
        onTap: () => PersonPage.open(context),
        child: RaaeyCard(
          radius: 20,
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              const Icon(Icons.favorite_rounded, color: RaaeyColors.emeraldText),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      s.personTitle,
                      style: rx(15, weight: FontWeight.w600, color: RaaeyColors.navy),
                    ),
                    Text(s.addDetails, style: rx(13, color: RaaeyColors.inkSecondary)),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right_rounded, color: RaaeyColors.inkMuted),
            ],
          ),
        ),
      ),
    );
  }
}

/// "Mom is doing well" — navy status card with the routine score.
class _StatusHero extends StatelessWidget {
  const _StatusHero();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    // Never "Mom is doing well" on real data: no alert only means that nobody
    // asked for help and no fall was noticed.
    final live = state.isLive;
    final (title, body) = !live
        ? (s.heroOk, s.heroOkSub)
        : state.online
            ? (s.allQuiet, '${s.settingsMomPhone}: ${momPhoneLine(state, s)}\n${s.keepOpen}')
            : (s.disconnectedTitle, s.disconnectedBody);
    return HeroSurface(
      padding: const EdgeInsets.fromLTRB(20, 20, 20, 18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Flexible(
                child: Align(
                  alignment: AlignmentDirectional.centerStart,
                  child: GlassChip(
                    text: live ? s.liveEyebrow : s.heroEyebrow,
                    leading: live && !state.online
                        ? const Icon(Icons.cloud_off_rounded, size: 14, color: Colors.white)
                        : const LiveDot(),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              GlassIcon(live && !state.online ? Icons.cloud_off_rounded : Icons.favorite_rounded),
            ],
          ),
          const SizedBox(height: 16),
          Text(
            title,
            style: rx(36, weight: FontWeight.w600, color: Colors.white, height: 1.15),
          ),
          const SizedBox(height: 6),
          Text(body, style: rx(14, color: RaaeyColors.inkOnNavy, height: 1.6)),
          const SizedBox(height: 16),
          GlassPanel(
            child: Row(
              children: [
                ProgressRing(
                  size: 58,
                  progress: live ? 0 : 0.92,
                  strokeWidth: 6,
                  child: Icon(
                    live ? Icons.sensors_off_rounded : Icons.check_rounded,
                    size: 22,
                    color: RaaeyColors.mintSoft,
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        live ? s.noScore : s.routineVal,
                        style: rx(24, weight: FontWeight.w600, color: RaaeyColors.mintSoft, height: 1.2),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        live ? s.liveScoreSub : s.routineLbl,
                        style: rx(13, color: RaaeyColors.inkOnNavy, height: 1.45),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Red card shown while an alert is active.
class _AlertHero extends StatelessWidget {
  const _AlertHero();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final alert = AlertText.of(state, s);
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0.96, end: 1),
      duration: const Duration(milliseconds: 500),
      curve: Curves.easeOutBack,
      builder: (context, scale, child) => Transform.scale(scale: scale, child: child),
      child: Semantics(
        liveRegion: true,
        child: HeroSurface(
          tone: HeroTone.critical,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Flexible(
                    child: Align(
                      alignment: AlignmentDirectional.centerStart,
                      child: GlassChip(
                        text: state.isLive ? s.liveEyebrow : s.heroEyebrow,
                        textColor: const Color(0xFFFFE1E4),
                        leading: Container(
                          width: 7,
                          height: 7,
                          decoration: const BoxDecoration(color: Colors.white, shape: BoxShape.circle),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  const GlassIcon(Icons.warning_rounded, color: Colors.white),
                ],
              ),
              const SizedBox(height: 16),
              Text(
                alert.title,
                style: rx(34, weight: FontWeight.w600, color: Colors.white, height: 1.15),
              ),
              const SizedBox(height: 6),
              Text(
                alert.summary,
                style: rx(14, color: const Color(0xFFFFE4E7), height: 1.6),
              ),
              const SizedBox(height: 16),
              ActionButton(
                label: s.heroAlertBtn,
                onTap: () => showAlertSheet(context),
                background: Colors.white,
                foreground: RaaeyColors.criticalDeep,
                fontSize: 16,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// A medicine that wasn't confirmed, with the Remind button. Without [item], the
/// sample one.
class _MedicineStrip extends StatelessWidget {
  const _MedicineStrip({super.key, this.item});

  final RoutineItem? item;

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final item = this.item;
    final sent = item == null ? state.reminderSent : state.justReminded(item);
    final title = item == null
        ? s.medStrip
        : s.notConfirmedAt(item.nameFor(s.isArabic), formatTime(item.minutes, s));
    final later = item != null && state.todayOf(item)?.state == ReminderState.snoozed;
    final subtitle = item == null
        ? (sent ? s.medStripSent : s.medStripSub)
        : sent
            ? s.reminderSentLive
            : later
                ? s.logLater
                : s.notConfirmedSub;
    return Container(
      padding: const EdgeInsets.all(14),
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
        children: [
          const IconTile(
            Icons.medication_rounded,
            background: RaaeyColors.amberIconBg,
            foreground: RaaeyColors.amberText,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: rx(14, weight: FontWeight.w600, height: 1.4)),
                const SizedBox(height: 3),
                Text(
                  subtitle,
                  style: rx(12, color: RaaeyColors.amberSub),
                ),
              ],
            ),
          ),
          const SizedBox(width: 12),
          Pressable(
            onTap: sent
                ? null
                : item == null
                    ? state.remindMom
                    : () => state.remindAbout(item),
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 250),
              constraints: const BoxConstraints(minHeight: 44),
              padding: const EdgeInsets.symmetric(horizontal: 14),
              decoration: BoxDecoration(
                color: sent ? RaaeyColors.emeraldTint : RaaeyColors.navy,
                borderRadius: BorderRadius.circular(14),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(
                    sent ? Icons.check_rounded : Icons.notifications_active_rounded,
                    size: 18,
                    color: sent ? RaaeyColors.emeraldText : Colors.white,
                  ),
                  const SizedBox(width: 6),
                  Text(
                    sent ? s.reminded : s.remind,
                    style: rx(
                      13,
                      weight: FontWeight.w600,
                      color: sent ? RaaeyColors.emeraldText : Colors.white,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Shortcut to Mom's routine with the next item.
class _RoutineCard extends StatelessWidget {
  const _RoutineCard();

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final next = state.nextRoutineItem;
    final subtitle = next == null
        ? '${localDigits('${state.routine.length}', s)}${s.routineItemsSuffix}'
        : '${s.routineNextPrefix}${next.nameFor(s.isArabic)} · ${formatTime(next.minutes, s)}';
    return RaaeyCard(
      onTap: () => state.go(CareScreen.routine),
      child: Row(
        children: [
          const IconTile(Icons.event_repeat_rounded),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(s.routineHome, style: rx(14, weight: FontWeight.w600)),
                const SizedBox(height: 3),
                Text(subtitle, style: rx(12, color: RaaeyColors.inkSecondary)),
              ],
            ),
          ),
          const IconTile(
            Icons.chevron_right_rounded,
            size: 32,
            iconSize: 20,
            circle: true,
            background: RaaeyColors.appBackground,
            foreground: RaaeyColors.inkSecondary,
          ),
        ],
      ),
    );
  }
}

/// Featured, dark tile for the room with the privacy camera.
class _LiveRoomTile extends StatelessWidget {
  const _LiveRoomTile();

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return Pressable(
      onTap: () => AppScope.read(context).go(CareScreen.live),
      child: Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(24),
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(24),
          child: DecoratedBox(
            decoration: const BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment(-0.35, -1),
                end: Alignment(0.35, 1),
                colors: [RaaeyColors.liveTileTop, RaaeyColors.liveTileBottom],
              ),
            ),
            child: DecoratedBox(
              decoration: const BoxDecoration(
                gradient: RadialGradient(
                  center: AlignmentDirectional(1, 0),
                  radius: 1.1,
                  colors: [Color(0x382FBE91), Color(0x002FBE91)],
                  stops: [0, 0.6],
                ),
              ),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Row(
                  children: [
                    const _FeedThumbnail(),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            s.roomLiving,
                            style: rx(16, weight: FontWeight.w600, color: Colors.white),
                          ),
                          const SizedBox(height: 5),
                          Row(
                            children: [
                              const LiveDot(),
                              const SizedBox(width: 7),
                              Flexible(
                                child: Text(
                                  s.roomLivingSub,
                                  style: rx(12.5, color: RaaeyColors.mintSoft),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),
                    Container(
                      padding: const EdgeInsetsDirectional.fromSTEB(12, 7, 8, 7),
                      decoration: BoxDecoration(
                        color: const Color(0x1FFFFFFF),
                        borderRadius: BorderRadius.circular(999),
                        border: Border.all(color: const Color(0x24FFFFFF)),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            s.watch,
                            style: rx(13, weight: FontWeight.w600, color: Colors.white),
                          ),
                          const SizedBox(width: 2),
                          const Icon(Icons.chevron_right_rounded, size: 18, color: Colors.white),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _FeedThumbnail extends StatelessWidget {
  const _FeedThumbnail();

  @override
  Widget build(BuildContext context) {
    return ExcludeSemantics(
      child: Container(
        width: 74,
        height: 74,
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: const Color(0x386FE0BC)),
          gradient: const RadialGradient(
            center: Alignment(0, -0.2),
            radius: 0.75,
            colors: [RaaeyColors.feedTileTop, RaaeyColors.feedTileBottom],
          ),
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(17),
          child: const Stack(
            alignment: Alignment.center,
            children: [
              Positioned.fill(child: GridLines(spacing: 12, color: Color(0x1F6FE0BC))),
              SkeletonFigure(width: 50, height: 54, strokeWidth: 11, detailed: false),
            ],
          ),
        ),
      ),
    );
  }
}

class _RoomGrid extends StatelessWidget {
  const _RoomGrid();

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    final rooms = [
      (Icons.bed_rounded, s.roomBedroom, s.roomBedroomSub),
      (Icons.kitchen_rounded, s.roomKitchen, s.roomKitchenSub),
      (Icons.bathtub_rounded, s.roomBathroom, s.roomBathroomSub),
    ];
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (var i = 0; i < rooms.length; i++) ...[
            if (i > 0) const SizedBox(width: 10),
            Expanded(
              child: RaaeyCard(
                radius: 20,
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    IconTile(rooms[i].$1, size: 38, radius: 12, iconSize: 21),
                    const SizedBox(height: 12),
                    Text(rooms[i].$2, style: rx(14, weight: FontWeight.w600)),
                    const SizedBox(height: 3),
                    Text(
                      rooms[i].$3,
                      style: rx(12, color: RaaeyColors.inkSecondary, height: 1.45),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
