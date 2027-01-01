import 'package:flutter/material.dart';

/// Tells a page which visit it is on, so parts of it can replay their
/// animation every time the page is opened (e.g. the sleep chart's bars).
class PageVisit extends InheritedWidget {
  const PageVisit({super.key, required this.visit, required super.child});

  final int visit;

  /// The current visit number; changes each time the page is opened.
  static int of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<PageVisit>()?.visit ?? 0;

  @override
  bool updateShouldNotify(PageVisit oldWidget) => visit != oldWidget.visit;
}

/// Fades a page in and lifts it slightly into place each time [visit]
/// changes. Only the page being opened animates, which keeps it light.
class PageEntrance extends StatefulWidget {
  const PageEntrance({super.key, required this.visit, required this.child});

  final int visit;
  final Widget child;

  @override
  State<PageEntrance> createState() => _PageEntranceState();
}

class _PageEntranceState extends State<PageEntrance> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(milliseconds: 180))..forward();
  late final Animation<double> _curve = CurvedAnimation(parent: _c, curve: Curves.easeOutCubic);
  late final Animation<Offset> _lift =
      Tween(begin: const Offset(0, 0.02), end: Offset.zero).animate(_curve);

  /// Starts half visible, so the page is there from the very first frame.
  late final Animation<double> _fade = Tween(begin: 0.5, end: 1.0).animate(_curve);

  @override
  void didUpdateWidget(PageEntrance oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.visit != oldWidget.visit) _c.forward(from: 0);
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final page = PageVisit(visit: widget.visit, child: widget.child);
    if (MediaQuery.maybeDisableAnimationsOf(context) ?? false) return page;
    return FadeTransition(
      opacity: _fade,
      child: SlideTransition(position: _lift, child: page),
    );
  }
}
