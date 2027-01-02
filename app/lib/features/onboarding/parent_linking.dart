import 'package:flutter/material.dart';

import '../../data/raaey_service.dart';
import '../../l10n/app_strings.dart';
import '../../state/app_state.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import 'onboarding_widgets.dart';

/// First launch of Mom's app: type the code from the caregiver's app once,
/// then the phone stays linked and opens straight to her home screen.
class ParentLinking extends StatefulWidget {
  const ParentLinking({super.key});

  @override
  State<ParentLinking> createState() => _ParentLinkingState();
}

class _ParentLinkingState extends State<ParentLinking> {
  final _code = TextEditingController();
  String? _error;
  bool _busy = false;
  bool _done = false;

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _link() async {
    final s = AppStrings.of(context);
    final code = digitsOnly(_code.text);
    if (code.length != 6 || _busy) return;
    final service = AppScope.read(context).service;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await service.linkWithCode(code);
      if (mounted) setState(() => _done = true);
    } on ServiceException catch (e) {
      if (mounted) {
        setState(() => _error = switch (e.problem) {
              ServiceProblem.wrongCode => s.parentCodeWrong,
              ServiceProblem.offline => s.offlineBody,
              ServiceProblem.tooManyTries => s.tooManyTries,
              ServiceProblem.failed ||
              ServiceProblem.refused ||
              ServiceProblem.signedOut => s.somethingWrong,
            });
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    if (_done) {
      return OnboardingPage(
        large: true,
        title: AppScope.of(context).isLive ? s.linkedTitle : s.parentConnected,
        body: '',
        primaryLabel: s.parentStart,
        onPrimary: () => AppScope.read(context).finishLinking(),
        children: [
          Center(
            child: Container(
              width: 120,
              height: 120,
              decoration: const BoxDecoration(color: RaaeyColors.emeraldTint, shape: BoxShape.circle),
              child: const Icon(Icons.check_rounded, size: 64, color: RaaeyColors.emeraldText),
            ),
          ),
        ],
      );
    }
    return OnboardingPage(
      large: true,
      showLanguage: true,
      title: s.parentWelcomeTitle,
      body: s.parentWelcomeBody,
      primaryLabel: s.parentLinkButton,
      busy: _busy,
      onPrimary: _link,
      children: [
        CodeField(
          controller: _code,
          onCompleted: _link,
          onEdited: () {
            if (_error != null) setState(() => _error = null);
          },
          hasError: _error != null,
          large: true,
        ),
        FieldError(_error, large: true),
        const SizedBox(height: 4),
        Text(
          s.linkValid,
          textAlign: TextAlign.center,
          style: rx(14, color: RaaeyColors.inkMuted),
        ),
      ],
    );
  }
}
