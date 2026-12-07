import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../state/app_state.dart';
import '../../state/presenters.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../utils/formatters.dart';
import '../../widgets/common.dart';

/// Opens the sheet to add a routine item, or edit [item].
Future<void> showRoutineEditor(BuildContext context, {RoutineItem? item}) {
  final state = AppScope.read(context);
  final draft = item == null
      ? RoutineDraft(type: RoutineType.med, minutes: 12 * 60, days: Set.of(allDays), remind: true)
      : RoutineDraft(
          type: item.type,
          customType: item.customType ?? '',
          name: item.nameFor(state.isArabic),
          minutes: item.minutes,
          days: Set.of(item.days),
          remind: item.remind,
        );
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    barrierColor: const Color(0x80081224),
    builder: (_) => RoutineEditorSheet(draft: draft, editingId: item?.id),
  );
}

class RoutineEditorSheet extends StatefulWidget {
  const RoutineEditorSheet({super.key, required this.draft, this.editingId});

  final RoutineDraft draft;
  final int? editingId;

  @override
  State<RoutineEditorSheet> createState() => _RoutineEditorSheetState();
}

class _RoutineEditorSheetState extends State<RoutineEditorSheet> {
  late final RoutineDraft _d = widget.draft;
  late final _name = TextEditingController(text: _d.name);
  late final _typeName = TextEditingController(text: _d.newCustomType ? _d.customType : '');
  late final _hour = FixedExtentScrollController(initialItem: _hour12(_d.minutes) - 1);
  late final _minute = FixedExtentScrollController(initialItem: _d.minutes % 60);
  late final _period = FixedExtentScrollController(initialItem: _d.minutes >= 12 * 60 ? 1 : 0);

  static int _hour12(int minutes) {
    final h = (minutes ~/ 60) % 12;
    return h == 0 ? 12 : h;
  }

  @override
  void dispose() {
    _name.dispose();
    _typeName.dispose();
    _hour.dispose();
    _minute.dispose();
    _period.dispose();
    super.dispose();
  }

  void _setTime({int? hour12, int? minute, bool? pm}) {
    final currentPm = _d.minutes >= 12 * 60;
    final h12 = hour12 ?? _hour12(_d.minutes);
    final m = minute ?? _d.minutes % 60;
    final isPm = pm ?? currentPm;
    final h24 = (h12 % 12) + (isPm ? 12 : 0);
    setState(() => _d.minutes = h24 * 60 + m);
  }

  void _toggleDay(int day) {
    setState(() {
      if (_d.days.contains(day)) {
        if (_d.days.length > 1) _d.days.remove(day);
      } else {
        _d.days.add(day);
      }
    });
  }

  void _save(AppStrings s) {
    _d
      ..name = _name.text
      ..customType = _d.newCustomType ? _typeName.text : _d.customType;
    AppScope.read(context).saveRoutine(_d, s, editingId: widget.editingId);
    Navigator.of(context).pop();
  }

  void _delete() {
    AppScope.read(context).deleteRoutine(widget.editingId!);
    Navigator.of(context).pop();
  }

  String _hintFor(AppStrings s) => switch (_d.type) {
        RoutineType.med => s.hintMed,
        RoutineType.meal => s.hintMeal,
        RoutineType.activity => s.hintActivity,
        RoutineType.sleep => s.hintSleep,
        RoutineType.custom => s.hintCustom,
      };

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final keyboard = MediaQuery.viewInsetsOf(context).bottom;

    final typeOptions = <_TypeOption>[
      for (final t in const [RoutineType.med, RoutineType.meal, RoutineType.activity, RoutineType.sleep])
        _TypeOption(
          icon: routineTypeIcon(t),
          label: AppState.typeLabel(t, s),
          selected: _d.type == t,
          onTap: () => setState(() {
            _d
              ..type = t
              ..customType = ''
              ..newCustomType = false;
          }),
        ),
      for (final custom in state.customTypes)
        _TypeOption(
          icon: Icons.category_rounded,
          label: custom,
          selected: _d.type == RoutineType.custom && !_d.newCustomType && _d.customType == custom,
          onTap: () => setState(() {
            _d
              ..type = RoutineType.custom
              ..customType = custom
              ..newCustomType = false;
          }),
        ),
      _TypeOption(
        icon: Icons.add_rounded,
        label: s.typeNew,
        selected: _d.type == RoutineType.custom && _d.newCustomType,
        onTap: () => setState(() {
          _d
            ..type = RoutineType.custom
            ..customType = ''
            ..newCustomType = true;
        }),
      ),
    ];

    return Padding(
      padding: EdgeInsets.only(bottom: keyboard),
      child: Container(
        constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.92),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.vertical(top: Radius.circular(34)),
          boxShadow: webShadows(RaaeyShadows.sheet),
        ),
        child: SafeArea(
          top: false,
          child: Stack(
            children: [
              SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(22, 12, 22, 24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const SheetHandle(),
                    const SizedBox(height: 16),
                    Padding(
                      padding: const EdgeInsetsDirectional.only(end: 48),
                      child: Text(
                        widget.editingId == null ? s.routineAdd : s.routineEdit,
                        style: rx(23, weight: FontWeight.w600),
                      ),
                    ),
                    const SizedBox(height: 18),
                    _Label(s.routineType),
                    LayoutBuilder(
                      builder: (context, constraints) {
                        final width = ((constraints.maxWidth - 3 * 8) / 4).floorToDouble();
                        return Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            for (final option in typeOptions)
                              SizedBox(width: width, child: _TypeButton(option: option)),
                          ],
                        );
                      },
                    ),
                    if (_d.type == RoutineType.custom && _d.newCustomType) ...[
                      const SizedBox(height: 8),
                      _Field(controller: _typeName, hint: s.hintTypeName, label: s.routineType),
                    ],
                    const SizedBox(height: 18),
                    _Label(s.routineName),
                    _Field(controller: _name, hint: _hintFor(s), label: s.routineName),
                    const SizedBox(height: 18),
                    _Label(s.routineTime),
                    _TimeWheels(
                      s: s,
                      hour: _hour,
                      minute: _minute,
                      period: _period,
                      minutes: _d.minutes,
                      onHour: (i) => _setTime(hour12: i + 1),
                      onMinute: (i) => _setTime(minute: i),
                      onPeriod: (i) => _setTime(pm: i == 1),
                    ),
                    const SizedBox(height: 18),
                    _Label(s.routineDays),
                    Row(
                      children: [
                        for (var day = 0; day < 7; day++) ...[
                          if (day > 0) const SizedBox(width: 5),
                          Expanded(
                            child: _DayButton(
                              label: s.dayShort[day],
                              selected: _d.days.contains(day),
                              onTap: () => _toggleDay(day),
                            ),
                          ),
                        ],
                      ],
                    ),
                    const SizedBox(height: 18),
                    Pressable(
                      onTap: () => setState(() => _d.remind = !_d.remind),
                      toggled: _d.remind,
                      semanticLabel: s.routineRemind,
                      child: Container(
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: RaaeyColors.surfaceWarm,
                          borderRadius: BorderRadius.circular(18),
                          border: Border.all(color: RaaeyColors.surfaceWarmBorder),
                        ),
                        child: Row(
                          children: [
                            const IconTile(
                              Icons.notifications_active_rounded,
                              size: 40,
                              radius: 13,
                              iconSize: 21,
                              background: Colors.white,
                              shadows: [
                                BoxShadow(
                                  color: Color(0x4D172338),
                                  offset: Offset(0, 4),
                                  blurRadius: 10,
                                  spreadRadius: -6,
                                ),
                              ],
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(s.routineRemind, style: rx(14, weight: FontWeight.w600)),
                                  const SizedBox(height: 2),
                                  Text(s.routineRemindSub, style: rx(12, color: RaaeyColors.inkSecondary)),
                                ],
                              ),
                            ),
                            const SizedBox(width: 12),
                            RaaeySwitch(value: _d.remind),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 18),
                    ActionButton(
                      label: s.routineSave,
                      onTap: () => _save(s),
                      background: RaaeyColors.navy,
                      shadows: const [
                        BoxShadow(
                          color: Color(0x9913294B),
                          offset: Offset(0, 12),
                          blurRadius: 24,
                          spreadRadius: -12,
                        ),
                      ],
                    ),
                    if (widget.editingId != null) ...[
                      const SizedBox(height: 6),
                      ActionButton(
                        label: s.routineDelete,
                        icon: Icons.delete_rounded,
                        onTap: _delete,
                        background: Colors.transparent,
                        foreground: RaaeyColors.critical,
                        height: 44,
                        fontSize: 14,
                        iconSize: 19,
                      ),
                    ],
                  ],
                ),
              ),
              PositionedDirectional(
                top: 20,
                end: 18,
                child: CircleIconButton(
                  icon: Icons.close_rounded,
                  onTap: () => Navigator.of(context).pop(),
                  label: s.close,
                  size: 40,
                  iconSize: 20,
                  background: RaaeyColors.appBackground,
                  foreground: RaaeyColors.inkSecondary,
                  border: null,
                  shadows: null,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Label extends StatelessWidget {
  const _Label(this.text);

  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 9),
      child: Text(text, style: rx(13, weight: FontWeight.w600, color: RaaeyColors.inkSecondary)),
    );
  }
}

class _Field extends StatelessWidget {
  const _Field({required this.controller, required this.hint, required this.label});

  final TextEditingController controller;
  final String hint;
  final String label;

  @override
  Widget build(BuildContext context) {
    OutlineInputBorder border(Color color) => OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: BorderSide(color: color, width: 1.5),
        );
    return Semantics(
      label: label,
      child: TextField(
        controller: controller,
        style: rx(15),
        textInputAction: TextInputAction.done,
        decoration: InputDecoration(
          hintText: hint,
          hintStyle: rx(15, color: RaaeyColors.inkMuted),
          filled: true,
          fillColor: RaaeyColors.inputFill,
          contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          enabledBorder: border(RaaeyColors.warmBorder),
          focusedBorder: border(RaaeyColors.emerald),
          border: border(RaaeyColors.warmBorder),
        ),
      ),
    );
  }
}

class _TypeOption {
  const _TypeOption({
    required this.icon,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final bool selected;
  final VoidCallback onTap;
}

class _TypeButton extends StatelessWidget {
  const _TypeButton({required this.option});

  final _TypeOption option;

  @override
  Widget build(BuildContext context) {
    final selected = option.selected;
    return Semantics(
      selected: selected,
      child: Pressable(
        onTap: option.onTap,
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 200),
          constraints: const BoxConstraints(minHeight: 64),
          padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 11),
          decoration: BoxDecoration(
            color: selected ? RaaeyColors.navy : Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(
              color: selected ? RaaeyColors.navy : RaaeyColors.warmBorder,
              width: 1.5,
            ),
            boxShadow: webShadows(selected
                ? const [
                    BoxShadow(
                      color: Color(0x9913294B),
                      offset: Offset(0, 10),
                      blurRadius: 20,
                      spreadRadius: -10,
                    ),
                  ]
                : null),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(option.icon, size: 22, color: selected ? Colors.white : RaaeyColors.navy),
              const SizedBox(height: 5),
              Text(
                option.label,
                textAlign: TextAlign.center,
                style: rx(
                  12,
                  weight: FontWeight.w500,
                  color: selected ? Colors.white : RaaeyColors.navy,
                  height: 1.3,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _DayButton extends StatelessWidget {
  const _DayButton({required this.label, required this.selected, required this.onTap});

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Pressable(
      onTap: onTap,
      toggled: selected,
      semanticLabel: label,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        height: 46,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: selected ? RaaeyColors.emeraldTint : Colors.white,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: selected ? RaaeyColors.emerald : RaaeyColors.warmBorder,
            width: 1.5,
          ),
        ),
        child: FittedBox(
          fit: BoxFit.scaleDown,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 2),
            child: Text(
              label,
              style: rx(
                11,
                weight: FontWeight.w600,
                color: selected ? RaaeyColors.emeraldText : RaaeyColors.inkSecondary,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Hour : minute and am/pm wheels. Always laid out left-to-right.
class _TimeWheels extends StatelessWidget {
  const _TimeWheels({
    required this.s,
    required this.hour,
    required this.minute,
    required this.period,
    required this.minutes,
    required this.onHour,
    required this.onMinute,
    required this.onPeriod,
  });

  final AppStrings s;
  final FixedExtentScrollController hour;
  final FixedExtentScrollController minute;
  final FixedExtentScrollController period;
  final int minutes;
  final ValueChanged<int> onHour;
  final ValueChanged<int> onMinute;
  final ValueChanged<int> onPeriod;

  @override
  Widget build(BuildContext context) {
    final h12 = (minutes ~/ 60) % 12 == 0 ? 12 : (minutes ~/ 60) % 12;
    final m = minutes % 60;
    final pm = minutes >= 12 * 60;

    Widget wheel({
      required double width,
      required FixedExtentScrollController controller,
      required List<String> labels,
      required int selected,
      required ValueChanged<int> onChanged,
    }) {
      return SizedBox(
        width: width,
        height: 144,
        child: CupertinoPicker(
          scrollController: controller,
          itemExtent: 48,
          diameterRatio: 1.6,
          squeeze: 1,
          selectionOverlay: const SizedBox.shrink(),
          onSelectedItemChanged: onChanged,
          children: [
            for (var i = 0; i < labels.length; i++)
              Center(
                child: Text(
                  labels[i],
                  style: rx(
                    i == selected ? 24 : 18,
                    weight: i == selected ? FontWeight.w600 : FontWeight.w400,
                    color: i == selected ? RaaeyColors.navy : RaaeyColors.wheelMuted,
                  ),
                ),
              ),
          ],
        ),
      );
    }

    return Semantics(
      label: '${s.routineTime}: ${formatTime(minutes, s)}',
      child: Directionality(
        textDirection: TextDirection.ltr,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
          decoration: BoxDecoration(
            color: RaaeyColors.surfaceWarm,
            borderRadius: BorderRadius.circular(22),
            border: Border.all(color: RaaeyColors.surfaceWarmBorder),
          ),
          child: Stack(
            alignment: Alignment.center,
            children: [
              Container(
                height: 50,
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(15),
                  border: Border.all(color: RaaeyColors.warmBorder),
                  boxShadow: webShadows(const [
                    BoxShadow(
                      color: Color(0x4D172338),
                      offset: Offset(0, 6),
                      blurRadius: 16,
                      spreadRadius: -10,
                    ),
                  ]),
                ),
              ),
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  wheel(
                    width: 72,
                    controller: hour,
                    labels: [for (var i = 1; i <= 12; i++) localDigits('$i', s)],
                    selected: h12 - 1,
                    onChanged: onHour,
                  ),
                  Text(':', style: rx(26, weight: FontWeight.w600, color: RaaeyColors.navy)),
                  wheel(
                    width: 72,
                    controller: minute,
                    labels: [for (var i = 0; i < 60; i++) localDigits(i.toString().padLeft(2, '0'), s)],
                    selected: m,
                    onChanged: onMinute,
                  ),
                  const SizedBox(width: 6),
                  wheel(
                    width: 64,
                    controller: period,
                    labels: [s.am, s.pm],
                    selected: pm ? 1 : 0,
                    onChanged: onPeriod,
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
