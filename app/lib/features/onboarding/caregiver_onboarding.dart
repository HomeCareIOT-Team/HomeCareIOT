import 'dart:async';

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';

import '../../data/raaey_service.dart';
import '../../l10n/app_strings.dart';
import '../../models/home_status.dart';
import '../../state/app_state.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../utils/formatters.dart';
import '../../widgets/brand.dart';
import '../../widgets/common.dart';
import 'onboarding_widgets.dart';
import 'person_page.dart';

enum _Step { welcome, phone, code, name, person, link }

/// First launch of the caregiver app: welcome, mobile number, the code sent
/// by SMS, both names, then the code that links the phone of the person cared
/// for.
class CaregiverOnboarding extends StatefulWidget {
  const CaregiverOnboarding({super.key});

  @override
  State<CaregiverOnboarding> createState() => _CaregiverOnboardingState();
}

class _CaregiverOnboardingState extends State<CaregiverOnboarding> {
  _Step _step = _Step.welcome;
  final _phone = TextEditingController();
  final _code = TextEditingController();
  final _name = TextEditingController();
  String? _mobile;
  String? _error;
  bool _busy = false;
  int _resendIn = 0;
  Timer? _resendTimer;

  @override
  void dispose() {
    _phone.dispose();
    _code.dispose();
    _name.dispose();
    _resendTimer?.cancel();
    super.dispose();
  }

  void _clearError() {
    if (_error != null) setState(() => _error = null);
  }

  void _go(_Step step) => setState(() {
        _step = step;
        _error = null;
      });

  /// Runs a service call with the button showing a spinner; turns a failure
  /// into the message under the field.
  Future<bool> _call(Future<void> Function() action, {required String wrongCode}) async {
    final s = AppStrings.of(context);
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await action();
      return mounted;
    } on ServiceException catch (e) {
      if (!mounted) return false;
      setState(() => _error = switch (e.problem) {
            ServiceProblem.wrongCode => wrongCode,
            ServiceProblem.offline => s.offlineBody,
            ServiceProblem.tooManyTries => s.tooManyTries,
            ServiceProblem.failed ||
            ServiceProblem.refused ||
            ServiceProblem.signedOut => s.somethingWrong,
          });
      return false;
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _sendCode() async {
    final s = AppStrings.of(context);
    final mobile = egyptianMobile(_phone.text);
    if (mobile == null) {
      setState(() => _error = s.phoneInvalid);
      return;
    }
    final service = AppScope.read(context).service;
    var codeSent = true;
    if (await _call(
      () async => codeSent = await service.sendSignInCode(mobile),
      wrongCode: s.somethingWrong,
    )) {
      _mobile = mobile;
      if (!codeSent) return _afterSignIn();
      _code.clear();
      _startResendTimer();
      _go(_Step.code);
    }
  }

  void _startResendTimer() {
    _resendTimer?.cancel();
    setState(() => _resendIn = 30);
    _resendTimer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (!mounted || _resendIn <= 1) {
        t.cancel();
        if (mounted) setState(() => _resendIn = 0);
        return;
      }
      setState(() => _resendIn--);
    });
  }

  Future<void> _resend() async {
    final s = AppStrings.of(context);
    final service = AppScope.read(context).service;
    if (await _call(() => service.sendSignInCode(_mobile!), wrongCode: s.somethingWrong)) {
      _startResendTimer();
    }
  }

  Future<void> _verify() async {
    final s = AppStrings.of(context);
    final code = digitsOnly(_code.text);
    if (code.length != 6 || _busy) return;
    final service = AppScope.read(context).service;
    if (await _call(() => service.verifySignInCode(_mobile!, code), wrongCode: s.codeWrong)) {
      await _afterSignIn();
    }
  }

  /// Asks for a name the first time, since Mom's phone shows it.
  Future<void> _afterSignIn() async {
    final service = AppScope.read(context).service;
    if (service is! LiveRaaeyService) return _go(_Step.link);
    final state = AppScope.read(context);
    String? name;
    final s = AppStrings.of(context);
    if (await _call(() async {
      name = await service.myName();
      await state.loadPerson();
    }, wrongCode: s.somethingWrong)) {
      name == null ? _go(_Step.name) : await _askPerson();
    } else if (mounted) {
      // Signed in already, and the name step works without the answer.
      _go(_Step.name);
    }
  }

  Future<void> _saveName() async {
    final s = AppStrings.of(context);
    final name = _name.text.trim();
    if (name.isEmpty) return setState(() => _error = s.nameMissing);
    final service = AppScope.read(context).service as LiveRaaeyService;
    if (await _call(() => service.saveMyName(name), wrongCode: s.somethingWrong)) {
      await _askPerson();
    }
  }

  Future<void> _askPerson() async =>
      AppScope.read(context).person.isKnown ? await _linkOrFinish() : _go(_Step.person);

  /// Someone signing in again doesn't have to link the same phone again.
  Future<void> _linkOrFinish() async {
    final service = AppScope.read(context).service as LiveRaaeyService;
    LinkedDevice? phone;
    try {
      phone = await service.momPhone();
    } on ServiceException {
      // The linking page tries again itself.
    }
    if (!mounted) return;
    phone?.lastSeen == null ? _go(_Step.link) : AppScope.read(context).finishSignIn();
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return switch (_step) {
      _Step.welcome => _Welcome(onStart: () => _go(_Step.phone)),
      _Step.phone => OnboardingPage(
          title: s.phoneTitle,
          body: s.phoneBody,
          onBack: () => _go(_Step.welcome),
          primaryLabel: s.sendCode,
          busy: _busy,
          onPrimary: _sendCode,
          children: [
            PhoneField(
              controller: _phone,
              onSubmitted: _sendCode,
              onEdited: _clearError,
              hasError: _error != null,
            ),
            FieldError(_error),
            if (kIsWeb) const RecaptchaNotice(),
          ],
        ),
      _Step.code => OnboardingPage(
          title: s.codeTitle,
          body: s.codeSentTo,
          onBack: () => _go(_Step.phone),
          primaryLabel: s.confirm,
          busy: _busy,
          onPrimary: _verify,
          secondary: Wrap(
            alignment: WrapAlignment.center,
            children: [
              OnboardingTextButton(
                label: _resendIn > 0 ? s.resendIn(_resendIn) : s.resendCode,
                onTap: _resendIn > 0 || _busy ? null : _resend,
              ),
              OnboardingTextButton(label: s.changeNumber, onTap: () => _go(_Step.phone)),
            ],
          ),
          children: [
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: LtrGroups(
                formatMobile(_mobile!),
                style: rx(17, weight: FontWeight.w700, color: RaaeyColors.navy),
                gap: 6,
              ),
            ),
            const SizedBox(height: 18),
            CodeField(
              controller: _code,
              onCompleted: _verify,
              onEdited: _clearError,
              hasError: _error != null,
            ),
            FieldError(_error),
          ],
        ),
      _Step.name => OnboardingPage(
          title: s.nameTitle,
          body: s.nameBody,
          primaryLabel: s.confirm,
          busy: _busy,
          onPrimary: _saveName,
          children: [
            NameField(
              controller: _name,
              hint: s.nameHint,
              onSubmitted: _saveName,
              onEdited: _clearError,
              hasError: _error != null,
            ),
            FieldError(_error),
          ],
        ),
      _Step.person => PersonPage(onDone: _linkOrFinish),
      _Step.link => LinkMomPage(
          onDone: () => AppScope.read(context).finishSignIn(),
        ),
    };
  }
}

class _Welcome extends StatelessWidget {
  const _Welcome({required this.onStart});

  final VoidCallback onStart;

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return OnboardingPage(
      title: s.brandTag,
      body: s.welcomeBody,
      primaryLabel: s.getStarted,
      onPrimary: onStart,
      showLanguage: true,
      showLogo: false,
      children: [
        const SizedBox(height: 12),
        Center(
          child: Container(
            width: 168,
            height: 168,
            alignment: Alignment.center,
            decoration: const BoxDecoration(color: RaaeyColors.surface, shape: BoxShape.circle),
            child: RaaeyLogo.symbol(width: 76),
          ),
        ),
        const SizedBox(height: 28),
        Center(child: RaaeyLogo.primary(height: 40)),
      ],
    );
  }
}

/// Shows the one-time code to type on Mom's phone, and waits until that phone
/// has really connected. Used at the end of sign-in and from Settings → Mom's
/// phone.
class LinkMomPage extends StatefulWidget {
  const LinkMomPage({super.key, required this.onDone, this.onBack});

  final VoidCallback onDone;
  final VoidCallback? onBack;

  @override
  State<LinkMomPage> createState() => _LinkMomPageState();
}

class _LinkMomPageState extends State<LinkMomPage> {
  static const _checkEvery = Duration(seconds: 2);
  static const _codeWorksFor = Duration(minutes: 30);

  late final _service = AppScope.read(context).service;

  // Made once: a new code would cancel the one being typed on Mom's phone.
  late Future<String> _code = _newCode();
  Timer? _checkTimer;
  Timer? _expiryTimer;
  String? _phoneBefore;
  bool _connected = false;
  bool _expired = false;
  bool _checking = false;

  /// Sample data has no second phone to wait for.
  bool get _canCheck => _service is LiveRaaeyService;

  @override
  void dispose() {
    _stopWaiting();
    super.dispose();
  }

  void _stopWaiting() {
    _checkTimer?.cancel();
    _expiryTimer?.cancel();
  }

  Future<String> _newCode() async {
    final service = _service;
    // The phone linked until now doesn't count as the new one.
    if (service is LiveRaaeyService) _phoneBefore = (await service.momPhone())?.id;
    final code = await service.createLinkCode();
    if (mounted && _canCheck) {
      _stopWaiting();
      _checkTimer = Timer.periodic(_checkEvery, (_) => _check());
      _expiryTimer = Timer(_codeWorksFor, () {
        _stopWaiting();
        setState(() => _expired = true);
      });
    }
    return code;
  }

  void _startAgain() => setState(() {
        _expired = false;
        _code = _newCode();
      });

  /// Mom's phone counts once it has used its own key, so the caregiver isn't
  /// asked whether it worked.
  Future<void> _check() async {
    if (_checking) return;
    _checking = true;
    try {
      final phone = await (_service as LiveRaaeyService).momPhone();
      if (!mounted || _connected) return;
      if (phone != null && phone.id != _phoneBefore && phone.lastSeen != null) {
        _stopWaiting();
        setState(() => _connected = true);
      }
    } on ServiceException {
      // Checked again in a moment.
    } finally {
      _checking = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return OnboardingPage(
      title: _connected ? s.momConnectedTitle : s.linkTitle,
      body: _connected ? s.momConnectedBody : s.linkBody,
      onBack: widget.onBack,
      primaryLabel: s.linkDone,
      onPrimary: _connected || !_canCheck ? widget.onDone : null,
      secondary: widget.onBack == null && !_connected
          ? OnboardingTextButton(label: s.linkLater, onTap: widget.onDone)
          : null,
      children: [
        if (_connected)
          Center(
            child: Container(
              width: 112,
              height: 112,
              decoration: const BoxDecoration(color: RaaeyColors.emeraldTint, shape: BoxShape.circle),
              child: const Icon(Icons.check_rounded, size: 58, color: RaaeyColors.emeraldText),
            ),
          )
        else
          RaaeyCard(
            radius: 24,
            padding: const EdgeInsets.symmetric(vertical: 28, horizontal: 16),
            child: _expired
                ? _Again(message: s.linkExpired, label: s.linkNewCode, onTap: _startAgain)
                : FutureBuilder<String>(
                    future: _code,
                    builder: (context, snap) {
                      if (snap.hasError) {
                        return _Again(
                          message: s.somethingWrong,
                          label: s.tryAgain,
                          onTap: _startAgain,
                        );
                      }
                      final code = snap.data;
                      if (code == null || snap.connectionState != ConnectionState.done) {
                        return const Center(child: _Spinner(size: 26));
                      }
                      return _CodeShown(code: code, waiting: _canCheck);
                    },
                  ),
          ),
      ],
    );
  }
}

class _CodeShown extends StatelessWidget {
  const _CodeShown({required this.code, required this.waiting});

  final String code;
  final bool waiting;

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return Column(
      children: [
        LtrGroups(
          localDigits('${code.substring(0, 3)} ${code.substring(3)}', s),
          center: true,
          gap: 18,
          style: rx(42, weight: FontWeight.w700, color: RaaeyColors.navy).copyWith(letterSpacing: 6),
        ),
        const SizedBox(height: 10),
        Text(
          s.linkValid,
          textAlign: TextAlign.center,
          style: rx(13.5, color: RaaeyColors.inkSecondary),
        ),
        if (waiting) ...[
          const SizedBox(height: 20),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const _Spinner(size: 16),
              const SizedBox(width: 10),
              Flexible(
                child: Text(
                  s.linkWaiting,
                  style: rx(14, weight: FontWeight.w600, color: RaaeyColors.emeraldText),
                ),
              ),
            ],
          ),
        ],
      ],
    );
  }
}

class _Again extends StatelessWidget {
  const _Again({required this.message, required this.label, required this.onTap});

  final String message;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Column(
        children: [
          Text(message, textAlign: TextAlign.center, style: rx(15, color: RaaeyColors.critical)),
          const SizedBox(height: 8),
          OnboardingTextButton(label: label, onTap: onTap),
        ],
      );
}

class _Spinner extends StatelessWidget {
  const _Spinner({required this.size});

  final double size;

  @override
  Widget build(BuildContext context) => SizedBox(
        width: size,
        height: size,
        child: CircularProgressIndicator(strokeWidth: size / 9, color: RaaeyColors.emerald),
      );
}
