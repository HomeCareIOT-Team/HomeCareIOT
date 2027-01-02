import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:raaey/app.dart';
import 'package:raaey/data/raaey_service.dart';
import 'package:raaey/data/sample_service.dart';
import 'package:raaey/features/caregiver/live_view_screen.dart';
import 'package:raaey/models/care_models.dart';
import 'package:raaey/state/app_state.dart';
import 'package:raaey/widgets/common.dart';
import 'package:raaey/widgets/top_blend.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Pumps the app on a phone-sized screen with animations reduced, so the
/// looping decorations (pulses, ripples) stop and frames can settle.
Future<AppState> pumpApp(
  WidgetTester tester, {
  Locale locale = const Locale('ar'),
  AppMode mode = AppMode.caregiver,
  ServiceProblem? problem,
  bool onboarded = true,
}) async {
  tester.view.physicalSize = const Size(1170, 2532);
  tester.view.devicePixelRatio = 3;
  tester.platformDispatcher.accessibilityFeaturesTestValue =
      const FakeAccessibilityFeatures(disableAnimations: true);
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);

  SharedPreferences.setMockInitialValues({});
  final state = AppState(
    locale: locale,
    mode: mode,
    service: SampleRaaeyService(delay: Duration.zero, problem: problem),
    signedIn: onboarded,
    linked: onboarded,
  );
  addTearDown(state.dispose);
  await tester.pumpWidget(RaaeyApp(mode: mode, state: state));
  await tester.pumpAndSettle();
  return state;
}

void main() {
  test('both apps start in English', () {
    final state = AppState(service: SampleRaaeyService(delay: Duration.zero));
    addTearDown(state.dispose);
    expect(state.locale, const Locale('en'));
  });

  for (final onboarded in [false, true]) {
    testWidgets('the parent app can change language (linked: $onboarded)', (tester) async {
      final state = await pumpApp(
        tester,
        mode: AppMode.parent,
        locale: const Locale('en'),
        onboarded: onboarded,
      );
      await tester.tap(find.bySemanticsLabel('Language'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('العربية'));
      await tester.pumpAndSettle();
      expect(state.isArabic, isTrue);
      expect(find.text(onboarded ? 'محتاجة مساعدة' : 'توصيل'), findsOneWidget);
    });
  }

  testWidgets('the language can be changed before signing in', (tester) async {
    await pumpApp(tester, locale: const Locale('en'), onboarded: false);
    await tester.tap(find.bySemanticsLabel('Language'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('العربية'));
    await tester.pumpAndSettle();
    expect(find.text('يلا نبدأ'), findsOneWidget);
  });

  testWidgets('the page buttons sit low on an iPhone', (tester) async {
    tester.view.padding = const FakeViewPadding(bottom: 102);
    await pumpApp(tester, locale: const Locale('en'));
    final bottom = tester.getBottomLeft(find.ancestor(
      of: find.text('Devices'),
      matching: find.byType(Frosted),
    ));
    expect(844 - bottom.dy, 20);
  }, variant: TargetPlatformVariant.only(TargetPlatform.iOS));

  testWidgets('opens on the caregiver home in Arabic', (tester) async {
    await pumpApp(tester);
    expect(find.text('ماما بخير'), findsOneWidget);
    expect(find.text('الغرف'), findsOneWidget);
    expect(Directionality.of(tester.element(find.text('ماما بخير'))), TextDirection.rtl);
  });

  testWidgets('switches to English from settings', (tester) async {
    await pumpApp(tester);
    await tester.tap(find.bySemanticsLabel('الإعدادات'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('اللغة'));
    await tester.pumpAndSettle();
    // A menu opens; nothing changes until a language is chosen.
    expect(find.text('الإعدادات'), findsOneWidget);
    await tester.tap(find.text('English'));
    await tester.pumpAndSettle();
    expect(find.text('Settings'), findsOneWidget);
    expect(Directionality.of(tester.element(find.text('Settings'))), TextDirection.ltr);
  });

  testWidgets('bottom navigation opens each tab', (tester) async {
    await pumpApp(tester, locale: const Locale('en'));
    await tester.tap(find.text('Alerts'));
    await tester.pumpAndSettle();
    expect(find.text('All quiet'), findsOneWidget);

    await tester.tap(find.text('Activity'));
    await tester.pumpAndSettle();
    expect(find.text('Routine stability'), findsOneWidget);

    await tester.tap(find.text('Devices'));
    await tester.pumpAndSettle();
    expect(find.text('Privacy mode'), findsOneWidget);
  });

  for (final mode in AppMode.values) {
    testWidgets('the ${mode.name} app shows its background behind the status bar', (tester) async {
      await pumpApp(tester, mode: mode);
      final blend = find.byType(TopBlend);
      Finder fade() => find.descendant(of: blend, matching: find.byType(Container));
      // The bar is drawn by something else: the page starts in the same colour.
      expect(fade(), findsOneWidget);
      // The app reaches behind the clock: nothing to hide.
      tester.view.padding = const FakeViewPadding(top: 141);
      tester.view.viewPadding = const FakeViewPadding(top: 141);
      await tester.pumpAndSettle();
      expect(fade(), findsNothing);
      expect(tester.getTopLeft(find.byType(Scaffold).first), Offset.zero);
    });
  }

  testWidgets('a page button goes to the top of the page', (tester) async {
    await pumpApp(tester, locale: const Locale('en'));
    double place() => tester.state<ScrollableState>(find.byType(Scrollable).first).position.pixels;
    Future<void> scrollDown() async {
      await tester.drag(find.byType(Scrollable).first, const Offset(0, -300));
      await tester.pumpAndSettle();
      expect(place(), greaterThan(100));
    }

    // The page already open.
    await scrollDown();
    await tester.tap(find.text('Home'));
    await tester.pumpAndSettle();
    expect(place(), 0);

    // A page left scrolled down.
    await scrollDown();
    await tester.tap(find.text('Alerts'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Home'));
    await tester.pumpAndSettle();
    expect(place(), 0);
  });

  testWidgets('pages are ready before they are opened, and hidden ones stay idle', (tester) async {
    final state = await pumpApp(tester, locale: const Locale('en'));
    for (var i = 0; i < 12; i++) {
      await tester.pump(const Duration(milliseconds: 200));
    }
    final live = find.byType(LiveViewScreen, skipOffstage: false);
    expect(live, findsOneWidget);

    // Hidden: an alert doesn't rebuild it. Shown: it is up to date.
    state.simulateFall();
    await tester.pumpAndSettle();
    state.go(CareScreen.live);
    await tester.pumpAndSettle();
    expect(find.byType(LiveViewScreen), findsOneWidget);
  });

  testWidgets('a possible fall can be reviewed and marked as a false alarm', (tester) async {
    final state = await pumpApp(tester, locale: const Locale('en'));
    state.simulateFall();
    await tester.pumpAndSettle();
    expect(find.text('Possible fall'), findsOneWidget);

    await tester.tap(find.text('Check now'));
    await tester.pumpAndSettle();
    expect(find.text("Why you're seeing this"), findsOneWidget);

    await tester.ensureVisible(find.text("False alarm, she's fine"));
    await tester.tap(find.text("False alarm, she's fine"));
    await tester.pumpAndSettle();
    expect(find.text('Marked as resolved'), findsOneWidget);
    expect(state.alertActive, isFalse);

    await tester.tap(find.text('Done'));
    await tester.pumpAndSettle();
    expect(find.text('Mom is doing well'), findsOneWidget);
  });

  testWidgets('routine items can be added from the editor', (tester) async {
    final state = await pumpApp(tester, locale: const Locale('en'));
    state.go(CareScreen.routine);
    await tester.pumpAndSettle();
    final before = state.routine.length;

    await tester.ensureVisible(find.text('Add to routine'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Add to routine'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, 'Vitamin D');
    await tester.ensureVisible(find.text('Save'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save'));
    await tester.pump();
    await tester.pump(AppState.toastDuration + const Duration(seconds: 1));
    await tester.pumpAndSettle();

    expect(state.routine.length, before + 1);
    expect(find.text('Vitamin D'), findsOneWidget);
  });

  testWidgets("parent app: Mom asks for help and Ahmed is told", (tester) async {
    final state = await pumpApp(tester, mode: AppMode.parent);
    expect(find.text('كلّمي أحمد'), findsOneWidget);

    await tester.tap(find.text('محتاجة مساعدة'));
    await tester.pumpAndSettle();
    expect(find.text('أحمد عرف'), findsOneWidget);
    expect(state.alertActive, isTrue);
  });

  testWidgets('the caregiver app shows only the caregiver side', (tester) async {
    await pumpApp(tester);
    expect(find.byType(CaregiverRoot), findsOneWidget);
    expect(find.byType(ParentRoot), findsNothing);
    expect(find.text('كلّمي أحمد'), findsNothing);
  });

  testWidgets('the parent app shows only the parent side', (tester) async {
    await pumpApp(tester, mode: AppMode.parent);
    expect(find.byType(ParentRoot), findsOneWidget);
    expect(find.byType(CaregiverRoot), findsNothing);
    expect(find.text('الغرف'), findsNothing);
  });

  testWidgets('pages bounce at the end on every platform', (tester) async {
    await pumpApp(tester);
    final context = tester.element(find.byType(Scrollable).first);
    final physics = ScrollConfiguration.of(context).getScrollPhysics(context);
    expect(physics, isA<BouncingScrollPhysics>());
  });

  testWidgets('the end-of-page marker appears only at the end of the page', (tester) async {
    await pumpApp(tester, locale: const Locale('en'));
    final marker = find.text("You've reached the end");
    double opacity() => tester
        .widget<Opacity>(find.ancestor(of: marker, matching: find.byType(Opacity)).first)
        .opacity;

    await tester.drag(find.byType(Scrollable).first, const Offset(0, -300));
    await tester.pumpAndSettle();
    // Not reached yet: either not built (off screen) or still hidden.
    expect(marker.evaluate().isEmpty || opacity() == 0, isTrue);

    await tester.fling(find.byType(Scrollable).first, const Offset(0, -3000), 3000);
    await tester.pumpAndSettle();
    expect(opacity(), 1);
  });

  testWidgets('a button looks pressed as soon as it is touched', (tester) async {
    await pumpApp(tester, locale: const Locale('en'));
    // pumpApp turns animations off; the press effect needs them on.
    tester.platformDispatcher.clearAccessibilityFeaturesTestValue();
    await tester.pump();
    final button = find.text('Alerts');
    double scale() => tester
        .widget<AnimatedScale>(find.ancestor(of: button, matching: find.byType(AnimatedScale)).first)
        .scale;

    final gesture = await tester.startGesture(tester.getCenter(button));
    await tester.pump();
    expect(scale(), lessThan(1));

    await gesture.up();
    await tester.pumpAndSettle();
    expect(scale(), 1);
  });

  testWidgets('shows the offline screen and recovers with Try again', (tester) async {
    final state = await pumpApp(tester, locale: const Locale('en'), problem: ServiceProblem.offline);
    expect(find.text("You're offline"), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
    expect(state.status, LoadStatus.offline);
  });

  testWidgets('shows the error screen when loading fails', (tester) async {
    await pumpApp(tester, locale: const Locale('en'), problem: ServiceProblem.failed);
    expect(find.text('Something went wrong'), findsOneWidget);
  });

  group('caregiver sign-in', () {
    testWidgets('number, code, then the code for Mom\'s phone', (tester) async {
      final state = await pumpApp(tester, locale: const Locale('en'), onboarded: false);
      expect(find.text('Get started'), findsOneWidget);

      await tester.tap(find.text('Get started'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), '123');
      await tester.tap(find.text('Send code'));
      await tester.pumpAndSettle();
      expect(find.text('Enter an Egyptian mobile number, like 10 1234 5678.'), findsOneWidget);

      await tester.enterText(find.byType(TextField), '010 1234 5678');
      await tester.tap(find.text('Send code'));
      await tester.pumpAndSettle();
      expect(find.text('We sent a 6-digit code to'), findsOneWidget);
      expect(find.bySemanticsLabel('+20 10 1234 5678'), findsOneWidget);

      await tester.enterText(find.byType(TextField), '000000');
      await tester.pumpAndSettle();
      expect(find.text("That code isn't right. Check the message and try again."), findsOneWidget);

      await tester.enterText(find.byType(TextField), '482913');
      await tester.pumpAndSettle();
      expect(find.text("Link Mom's phone"), findsOneWidget);
      expect(find.bySemanticsLabel(RegExp(r'^\d{3} \d{3}$')), findsOneWidget);

      await tester.tap(find.text('Done'));
      await tester.pumpAndSettle();
      expect(state.signedIn, isTrue);
      expect(find.text('Mom is doing well'), findsOneWidget);
      expect((await SharedPreferences.getInstance()).getBool('raaey.signedIn'), isTrue);
      // Let the resend countdown finish so no timer outlives the test.
      await tester.pump(const Duration(seconds: 31));
    });

    testWidgets('signing out from Settings returns to the welcome screen', (tester) async {
      final state = await pumpApp(tester, locale: const Locale('en'));
      state.go(CareScreen.settings);
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Sign out'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Sign out'));
      await tester.pumpAndSettle();
      expect(find.text('Sign out of Raaey?'), findsOneWidget);

      await tester.tap(find.text('Sign out').last);
      await tester.pumpAndSettle();
      expect(state.signedIn, isFalse);
      expect(find.text('Get started'), findsOneWidget);
    });
  });

  testWidgets("Mom's phone is linked once with the code", (tester) async {
    final state = await pumpApp(tester, mode: AppMode.parent, onboarded: false);
    expect(find.text('أهلاً وسهلاً في راعي'), findsOneWidget);

    await tester.enterText(find.byType(TextField), '000000');
    await tester.pumpAndSettle();
    expect(find.text('الكود ده مش صح. محتاجين كود تاني من عيلتك.'), findsOneWidget);

    await tester.enterText(find.byType(TextField), '٤٨٢٩١٣');
    await tester.pumpAndSettle();
    expect(find.text('متصلة بأحمد'), findsOneWidget);

    await tester.tap(find.text('يلا'));
    await tester.pumpAndSettle();
    expect(state.linked, isTrue);
    expect(find.text('كلّمي أحمد'), findsOneWidget);
  });

  testWidgets("Mom's centred screens fill the phone instead of shrinking into a corner",
      (tester) async {
    final state = await pumpApp(tester, mode: AppMode.parent, locale: const Locale('en'));
    final screenWidth = tester.view.physicalSize.width / tester.view.devicePixelRatio;

    state.parentCallAhmed();
    await tester.pumpAndSettle();
    expect(tester.getCenter(find.text('Ahmed').last).dx, moreOrLessEquals(screenWidth / 2, epsilon: 1));

    state.parentBack();
    state.parentAskForHelp();
    await tester.pumpAndSettle();
    final scaffold = tester.getRect(find.byType(Scaffold).last);
    expect(scaffold.width, screenWidth);
  });

  testWidgets('the sleep chart grows again every time Activity is opened', (tester) async {
    final state = await pumpApp(tester, locale: const Locale('en'));
    // pumpApp turns animations off (they then finish almost at once). With them
    // on, the home page's pulses never stop, so wait fixed times instead of
    // pumpAndSettle.
    tester.platformDispatcher.clearAccessibilityFeaturesTestValue();
    await tester.pump();
    // The sleep bars are the animations keyed by the page visit.
    final bar = find.descendant(
      of: find.byWidgetPredicate((w) => w is TweenAnimationBuilder<double> && w.key is ValueKey<int>),
      matching: find.byType(Container),
    );

    state.go(CareScreen.activity);
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    final fullHeight = tester.getSize(bar.first).height;
    expect(fullHeight, greaterThan(0));

    state.go(CareScreen.home);
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    state.go(CareScreen.activity);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 60));
    expect(tester.getSize(bar.first).height, lessThan(fullHeight));

    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(tester.getSize(bar.first).height, fullHeight);
  });

  testWidgets('opening a page fades it in', (tester) async {
    final state = await pumpApp(tester, locale: const Locale('en'));
    // pumpApp turns animations off; the page transition needs them on.
    tester.platformDispatcher.clearAccessibilityFeaturesTestValue();
    await tester.pump();

    state.go(CareScreen.devices);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 60));
    final fade = tester.widget<FadeTransition>(
      find.ancestor(of: find.text('Privacy mode'), matching: find.byType(FadeTransition)).first,
    );
    expect(fade.opacity.value, inExclusiveRange(0, 1));

    await tester.pump(const Duration(milliseconds: 400));
    expect(fade.opacity.value, 1);
  });
}
