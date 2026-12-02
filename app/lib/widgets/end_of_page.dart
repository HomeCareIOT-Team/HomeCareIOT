import 'package:flutter/material.dart';

import '../l10n/app_strings.dart';
import '../theme/raaey_colors.dart';
import '../theme/raaey_theme.dart';
import 'brand.dart';

/// The last item of a scrolling page. When the page is scrolled to the end,
/// the Raaey mark pops in and "You've reached the end" rises into place;
/// scrolling back up resets it, so it plays every time the end is reached.
class EndOfPage extends StatefulWidget {
  const EndOfPage({super.key});

  @override
  State<EndOfPage> createState() => _EndOfPageState();
}

class _EndOfPageState extends State<EndOfPage> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(milliseconds: 650));
  late final Animation<double> _pop = CurvedAnimation(parent: _c, curve: Curves.elasticOut);
  late final Animation<double> _rise =
      CurvedAnimation(parent: _c, curve: const Interval(0.15, 0.7, curve: Curves.easeOutCubic));

  ScrollPosition? _position;
  bool _atEnd = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final position = Scrollable.maybeOf(context)?.position;
    if (position != _position) {
      _position?.removeListener(_check);
      _position = position?..addListener(_check);
      WidgetsBinding.instance.addPostFrameCallback((_) => _check());
    }
  }

  void _check() {
    final p = _position;
    if (p == null || !mounted || !p.hasContentDimensions) return;
    final atEnd = p.extentAfter <= 4;
    if (atEnd == _atEnd) return;
    _atEnd = atEnd;
    if (atEnd) {
      final reduceMotion = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
      reduceMotion ? _c.value = 1 : _c.forward(from: 0);
    } else {
      _c.value = 0;
    }
  }

  @override
  void dispose() {
    _position?.removeListener(_check);
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return Padding(
      padding: const EdgeInsets.fromLTRB(24, 18, 24, 8),
      child: AnimatedBuilder(
        animation: _c,
        builder: (context, _) => Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Transform.scale(
              scale: 0.4 + 0.6 * _pop.value,
              child: Opacity(
                opacity: _c.value == 0 ? 0 : 1,
                child: RaaeyLogo.symbol(width: 26),
              ),
            ),
            const SizedBox(height: 8),
            Transform.translate(
              offset: Offset(0, 10 * (1 - _rise.value)),
              child: Opacity(
                opacity: _rise.value,
                child: Text(
                  s.endOfPage,
                  textAlign: TextAlign.center,
                  style: rx(13, color: RaaeyColors.inkSecondary),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
