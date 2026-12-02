import 'package:flutter/material.dart';

import '../state/presenters.dart';
import '../theme/raaey_colors.dart';
import '../theme/raaey_theme.dart';
import 'common.dart';

/// Vertical timeline of events inside a card, joined by a thin line.
class TimelineCard extends StatelessWidget {
  const TimelineCard({super.key, required this.items});

  final List<TimelineItem> items;

  @override
  Widget build(BuildContext context) {
    return RaaeyCard(
      radius: 24,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      child: Column(
        children: [
          for (var i = 0; i < items.length; i++)
            _TimelineRow(item: items[i], showLine: i < items.length - 1),
        ],
      ),
    );
  }
}

class _TimelineRow extends StatelessWidget {
  const _TimelineRow({required this.item, required this.showLine});

  final TimelineItem item;
  final bool showLine;

  @override
  Widget build(BuildContext context) {
    final (bg, fg) = toneColors(item.tone);
    return MergeSemantics(
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          if (showLine)
            PositionedDirectional(
              start: 18,
              top: 52,
              bottom: -8,
              child: Container(
                width: 2,
                decoration: BoxDecoration(
                  color: RaaeyColors.timelineLine,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
            ),
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 10),
            child: Row(
              children: [
                IconTile(
                  item.icon,
                  size: 38,
                  iconSize: 20,
                  circle: true,
                  background: bg,
                  foreground: fg,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(item.title, style: rx(14, weight: FontWeight.w500)),
                      const SizedBox(height: 2),
                      Text(item.detail, style: rx(12, color: RaaeyColors.inkSecondary)),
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
