import 'package:flutter/material.dart';

import '../../data/raaey_service.dart';
import '../../l10n/app_strings.dart';
import '../../models/cared_for.dart';
import '../../state/app_state.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../widgets/common.dart';
import 'onboarding_widgets.dart';

/// Asks who is being cared for: name, woman or man, and mobile number. Used
/// during sign-in and from Settings.
class PersonPage extends StatefulWidget {
  const PersonPage({super.key, required this.onDone, this.onBack});

  final VoidCallback onDone;
  final VoidCallback? onBack;

  /// Opens it on top of the app, filled in with what is known.
  static void open(BuildContext context) {
    Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (route) => PersonPage(
        onBack: () => Navigator.of(route).pop(),
        onDone: () => Navigator.of(route).pop(),
      ),
    ));
  }

  @override
  State<PersonPage> createState() => _PersonPageState();
}

class _PersonPageState extends State<PersonPage> {
  late final _before = AppScope.read(context).person;
  late final _name = TextEditingController(text: _before.name);
  late final _phone = TextEditingController(text: _shown(_before.phone));
  late Gender? _gender = _before.gender;
  String? _nameError;
  String? _genderError;
  String? _phoneError;
  String? _saveError;
  bool _busy = false;

  static String? _shown(String? phone) {
    final mobile = phone == null ? null : egyptianMobile(phone);
    return mobile == null ? null : formatMobile(mobile).substring(4);
  }

  @override
  void dispose() {
    _name.dispose();
    _phone.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (_busy) return;
    final s = AppStrings.of(context);
    final name = _name.text.trim();
    final gender = _gender;
    final typed = digitsOnly(_phone.text);
    final mobile = egyptianMobile(_phone.text);
    setState(() {
      _nameError = name.isEmpty ? s.personMissing : null;
      _genderError = gender == null ? s.genderMissing : null;
      _phoneError = typed.isNotEmpty && mobile == null ? s.phoneInvalid : null;
      _saveError = null;
    });
    if (_nameError != null || _genderError != null || _phoneError != null) return;
    setState(() => _busy = true);
    try {
      await AppScope.read(context).savePerson(
        CaredFor(name: name, gender: gender, phone: mobile == null ? null : '+20$mobile'),
      );
      if (mounted) widget.onDone();
    } on ServiceException catch (e) {
      if (mounted) {
        setState(() => _saveError =
            e.problem == ServiceProblem.offline ? s.offlineBody : s.somethingWrong);
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    final label = rx(15, weight: FontWeight.w600, color: RaaeyColors.navy);
    return OnboardingPage(
      title: s.personTitle,
      body: s.personBody,
      onBack: widget.onBack,
      primaryLabel: s.save,
      busy: _busy,
      onPrimary: _save,
      children: [
        NameField(
          controller: _name,
          hint: s.personHint,
          // Not the caregiver's own name, which the phone would suggest.
          autofillHints: const [],
          autofocus: _before.name == null,
          onSubmitted: FocusScope.of(context).unfocus,
          onEdited: () {
            if (_nameError != null) setState(() => _nameError = null);
          },
          hasError: _nameError != null,
        ),
        FieldError(_nameError),
        const SizedBox(height: 12),
        Text(s.genderLabel, style: label),
        const SizedBox(height: 10),
        Row(
          children: [
            for (final (gender, text) in [(Gender.female, s.woman), (Gender.male, s.man)]) ...[
              if (gender == Gender.male) const SizedBox(width: 10),
              Expanded(
                child: _Choice(
                  label: text,
                  selected: _gender == gender,
                  hasError: _genderError != null,
                  onTap: () => setState(() {
                    _gender = gender;
                    _genderError = null;
                  }),
                ),
              ),
            ],
          ],
        ),
        FieldError(_genderError),
        const SizedBox(height: 12),
        Text(s.personPhoneLabel, style: label),
        const SizedBox(height: 4),
        Text(s.personPhoneBody, style: rx(13.5, color: RaaeyColors.inkSecondary)),
        const SizedBox(height: 10),
        PhoneField(
          controller: _phone,
          autofocus: false,
          autofillHints: const [],
          onSubmitted: _save,
          onEdited: () {
            if (_phoneError != null) setState(() => _phoneError = null);
          },
          hasError: _phoneError != null,
        ),
        FieldError(_phoneError ?? _saveError),
      ],
    );
  }
}

class _Choice extends StatelessWidget {
  const _Choice({
    required this.label,
    required this.selected,
    required this.hasError,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final bool hasError;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Semantics(
        button: true,
        inMutuallyExclusiveGroup: true,
        selected: selected,
        child: Pressable(
          onTap: onTap,
          child: Container(
            height: 56,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: selected ? RaaeyColors.emeraldTint : RaaeyColors.inputFill,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(
                width: selected ? 2 : 1,
                color: hasError
                    ? RaaeyColors.critical
                    : selected
                        ? RaaeyColors.emerald
                        : RaaeyColors.warmBorder,
              ),
            ),
            child: Text(
              label,
              style: rx(
                17,
                weight: FontWeight.w600,
                color: selected ? RaaeyColors.emeraldText : RaaeyColors.navy,
              ),
            ),
          ),
        ),
      );
}
