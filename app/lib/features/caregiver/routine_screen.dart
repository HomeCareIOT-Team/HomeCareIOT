import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../state/app_state.dart';
import '../../state/presenters.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../utils/formatters.dart';
import '../../widgets/common.dart';
import 'caregiver_shell.dart';
import 'routine_editor_sheet.dart';

/// Tint and icon colour for each routine type.
(Color, Color) routineTypeColors(RoutineType type) => switch (type) {
      RoutineType.med => (RaaeyColors.amberTint, RaaeyColors.amberText),
      RoutineType.meal => (RaaeyColors.emeraldTint, RaaeyColors.emeraldText),
      _ => (RaaeyColors.navyTint, RaaeyColors.navy),
    };

class RoutineScreen extends StatelessWidget {
  const RoutineScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final items = state.routine;
    final next = state.nextRoutineItem;

    return CareScreenScroll(
      padding: const EdgeInsets.fromLTRB(18, 10, 18, 8),
      gap: 16,
      children: [
        BackHeader(
          title: s.routineTitle,
          backLabel: s.back,
          onBack: () => state.go(CareScreen.home),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 4),
          child: state.isLive
              ? InfoNote(s.routineLiveNote)
              : Text(
                  s.routineSub,
                  style: rx(14, color: RaaeyColors.inkSecondary, height: 1.65),
                ),
        ),
        if (items.isNotEmpty)
          RaaeyCard(
          radius: 24,
          padding: const EdgeInsetsDirectional.fromSTEB(16, 0, 10, 0),
          child: Column(
            children: [
              for (var i = 0; i < items.length; i++)
                _RoutineRow(
                  item: items[i],
                  isNext: next?.id == items[i].id,
                  divider: i < items.length - 1,
                ),
            ],
          ),
        ),
        DashedAddButton(
          label: s.routineAdd,
          onTap: () => showRoutineEditor(context),
        ),
      ],
    );
  }
}

class _RoutineRow extends StatelessWidget {
  const _RoutineRow({required this.item, required this.isNext, required this.divider});

  final RoutineItem item;
  final bool isNext;
  final bool divider;

  @override
  Widget build(BuildContext context) {
    final state = AppScope.read(context);
    final s = AppStrings.of(context);
    final (bg, fg) = routineTypeColors(item.type);
    final details = [
      if (item.type == RoutineType.custom && item.customType != null) item.customType!,
      formatDays(item.days, s),
      if (!item.remind) s.routineNoReminder,
    ].join(' · ');

    final today = state.todayOf(item);
    final overdue = item.type == RoutineType.med && item.remind && state.isOverdue(item);

    return Container(
      decoration: BoxDecoration(
        border: divider ? const Border(bottom: BorderSide(color: RaaeyColors.divider)) : null,
      ),
      child: Row(
        children: [
          Expanded(
            child: Pressable(
              onTap: () => showRoutineEditor(context, item: item),
              pressedScale: 0.99,
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 13),
                child: Row(
                  children: [
                    IconTile(routineIcon(item), size: 42, iconSize: 21, background: bg, foreground: fg),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Wrap(
                            spacing: 6,
                            runSpacing: 4,
                            crossAxisAlignment: WrapCrossAlignment.center,
                            children: [
                              Text(item.nameFor(s.isArabic), style: rx(14.5, weight: FontWeight.w500)),
                              if (isNext)
                                Pill(
                                  text: s.routineNext,
                                  fontSize: 11,
                                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                ),
                            ],
                          ),
                          const SizedBox(height: 3),
                          Wrap(
                            spacing: 6,
                            crossAxisAlignment: WrapCrossAlignment.center,
                            children: [
                              Text(
                                formatTime(item.minutes, s),
                                style: rx(12.5, weight: FontWeight.w600, color: RaaeyColors.navy),
                              ),
                              Container(
                                width: 3,
                                height: 3,
                                decoration: const BoxDecoration(
                                  color: Color(0xFFB5BCC6),
                                  shape: BoxShape.circle,
                                ),
                              ),
                              Text(details, style: rx(12.5, color: RaaeyColors.inkSecondary)),
                            ],
                          ),
                          if (today?.takenAt case final at?) ...[
                            const SizedBox(height: 3),
                            Text(
                              '${item.type == RoutineType.med ? s.parentTaken : s.done} · '
                              '${formatTime(at.hour * 60 + at.minute, s)}',
                              style: rx(12.5, weight: FontWeight.w600, color: RaaeyColors.emeraldText),
                            ),
                          ] else if (overdue) ...[
                            const SizedBox(height: 3),
                            Text(
                              s.notConfirmed,
                              style: rx(12.5, weight: FontWeight.w600, color: RaaeyColors.amberText),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(width: 8),
          Pressable(
            onTap: () => state.toggleRoutineReminder(item.id),
            toggled: item.remind,
            semanticLabel: s.routineRemind,
            child: SizedBox(
              width: 56,
              height: 48,
              child: Center(child: RaaeySwitch(value: item.remind)),
            ),
          ),
        ],
      ),
    );
  }
}
