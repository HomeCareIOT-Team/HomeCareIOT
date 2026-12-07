import 'package:flutter/widgets.dart';

/// All user-facing copy, in Egyptian Arabic (default) and English.
///
/// Every getter is abstract, so a string missing from either language is a
/// compile error. Copy is taken from the Raaey v2 prototype.
abstract class AppStrings {
  const AppStrings();

  static AppStrings of(BuildContext context) =>
      forLanguage(Localizations.localeOf(context).languageCode);

  static AppStrings forLanguage(String code) =>
      code == 'ar' ? const AppStringsAr() : const AppStringsEn();

  bool get isArabic;
  String get appName;

  // Home
  String get brandTag;
  String get heroEyebrow;
  String get heroOk;
  String get heroOkSub;
  String get routineVal;
  String get routineLbl;
  String get heroAlertBtn;
  String get fallTitle;
  String get fallSub;
  String get helpTitle;
  String get helpSub;
  String get medStrip;
  String get medStripSub;
  String get medStripSent;
  String get remind;
  String get reminded;
  String get toastReminderSent;
  String get rooms;
  String get roomLiving;
  String get roomLivingSub;
  String get watch;
  String get roomBedroom;
  String get roomBedroomSub;
  String get roomKitchen;
  String get roomKitchenSub;
  String get roomBathroom;
  String get roomBathroomSub;
  String get today;
  String get seeAll;
  String get ev1;
  String get ev1d;
  String get ev2;
  String get ev2d;
  String get ev3;
  String get ev3d;
  String get ev4;
  String get ev4d;

  // Live view
  String get liveBadge;
  String get privacyChip;
  String get posture;
  String get sitting;
  String get movement;
  String get low;
  String get inRoom;
  String get inRoomVal;
  String get camera;
  String get camOn;
  String get camOff;
  String get camPausedMsg;

  // Alerts
  String get alertsTitle;
  String get alertsSubOk;
  String get alertsSubActive;
  String get allQuiet;
  String get allQuietSub;
  String get resolvedHeading;
  String get past1;
  String get past1d;
  String get past2;
  String get past2d;
  String get emergency;
  String get ambulance;
  String get police;
  String get fire;
  String get gas;
  String get fallTime;
  String get helpTime;
  String get sheetLocation;
  String get why;
  String get why1;
  String get why2;
  String get whyHelp;
  String get confidence;
  String get callMom;
  String get callAmbulance;
  String get whatsapp;
  String get falseAlarm;
  String get resolvedTitle;
  String get resolvedSub;
  String get done;

  // Activity
  String get activityTitle;
  String get activitySub;
  String get stabilityLabel;
  String get stabilitySub;
  String get sleep;
  String get sleepSub;
  String get laterBedtime;
  String get insightTitle;
  String get insightBody;

  // Devices
  String get devicesTitle;
  String get devicesSub;
  String get privacyTitle;
  String get privacyBody;
  String get sensor1;
  String get sensor1d;
  String get sensor2;
  String get sensor2d;
  String get sensor3;
  String get sensor3d;
  String get sensor4;
  String get sensor4d;
  String get addSensor;

  // Settings
  String get settingsTitle;
  String get settingsLanguage;
  String get languageName;
  String get settingsContacts;
  String get contactsValue;
  String get settingsQuiet;
  String get quietValue;
  String get settingsMomPhone;
  String get momPhoneValue;
  String get settingsEmergency;
  String get emergencyValue;
  String get settingsRoutine;
  String get routineItemsSuffix;

  // Navigation
  String get navHome;
  String get navActivity;
  String get navAlerts;
  String get navDevices;

  // Parent (simple mode)
  String get parentConnected;
  String get parentGreeting;
  String get parentDate;
  String get parentNextMed;
  String get parentMedValue;
  String get parentTook;
  String get parentTaken;
  String get parentCallAhmed;
  String get parentHelp;
  String get parentEmergency;
  String get parentPromptTitle;
  String get parentPromptBody;
  String get parentFine;
  String get parentCalling;
  String get parentEndCall;
  String get parentSentTitle;
  String get parentSentBody;
  String get back;
  String get voiceGreeting;
  String get voicePrompt;
  String get voiceSpeaking;
  String get voiceTook;
  String get voiceLater;
  String get voiceDoneTook;
  String get voiceDoneLater;
  String get replay;
  String get volume;

  // Demo controls (debug builds only)
  String get demoTitle;
  String get demoCaregiver;
  String get demoParent;
  String get demoSimulateFall;
  String get demoSendReminder;
  String get demoReset;

  // Routine
  String get routineTitle;
  String get routineSub;
  String get routineNext;
  String get routineDaily;
  String get routineAdd;
  String get endOfPage;
  String get routineEdit;
  String get routineType;
  String get routineName;
  String get routineTime;
  String get routineDays;
  String get routineRemind;
  String get routineRemindSub;
  String get routineSave;
  String get routineDelete;
  String get routineHome;
  String get routineNextPrefix;
  String get routineNoReminder;
  String get toastRoutineSaved;
  String get toastRoutineDeleted;
  String get toastSaveFailed;
  String get loading;
  String get offlineTitle;
  String get offlineBody;
  String get failedTitle;
  String get failedBody;
  String get tryAgain;
  String get typeMed;
  String get typeMeal;
  String get typeActivity;
  String get typeSleep;
  String get typeNew;
  String get typeOther;
  String get hintTypeName;
  String get hintCustom;
  String get hintMed;
  String get hintMeal;
  String get hintActivity;
  String get hintSleep;
  String get am;
  String get pm;
  List<String> get dayShort;
  List<String> get dayNames;
  String get listSeparator;

  // People and log
  String get ahmed;
  String get mom;
  String get calling;
  String get justNow;
  String get close;
  String get logCall;
  String get logByCaregiver;
  String get logByParent;
  String get logReminder;
  String get logLater;
  String get logHelp;
  String get logFine;
  String get logMedTaken;
  String get logFamily;
  String get logFalseAlarm;
  String get logRoutine;

  // Sample "now" shown on the parent's phone
  String get sampleClock;

  String get numAmbulance;
  String get numPolice;
  String get numFire;
  String get numGas;

  String voicePromptFor(String medicine);
  String callingName(String name) => '$calling $name';
  String logCallTo(String name) => '$logCall $name';
}

class AppStringsEn extends AppStrings {
  const AppStringsEn();

  @override bool get isArabic => false;
  @override String get appName => 'Raaey';

  @override String get brandTag => 'Peace of mind for Mom';
  @override String get heroEyebrow => 'Mom · Living room';
  @override String get heroOk => 'Mom is doing well';
  @override String get heroOkSub => 'Moved 3 minutes ago. All sensors are connected.';
  @override String get routineVal => '92%';
  @override String get routineLbl => 'Her routine today matches a usual day';
  @override String get heroAlertBtn => 'Check now';
  @override String get fallTitle => 'Possible fall';
  @override String get fallSub => 'Living room · 10:20 am. No movement for 2 minutes.';
  @override String get helpTitle => 'Mom asked for help';
  @override String get helpSub => 'From her phone · just now';
  @override String get medStrip => '2:00 pm medicine not confirmed yet';
  @override String get medStripSub => "We'll remind her again at 2:15";
  @override String get medStripSent => 'Reminder sent to her phone · just now';
  @override String get remind => 'Remind her';
  @override String get reminded => 'Sent';
  @override String get toastReminderSent => "Reminder sent to Mom's phone";
  @override String get rooms => 'Rooms';
  @override String get roomLiving => 'Living room';
  @override String get roomLivingSub => 'Mom is here · sitting';
  @override String get watch => 'Watch';
  @override String get roomBedroom => 'Bedroom';
  @override String get roomBedroomSub => 'Last visit 7:10 am';
  @override String get roomKitchen => 'Kitchen';
  @override String get roomKitchenSub => 'Last visit 12:40 pm';
  @override String get roomBathroom => 'Bathroom';
  @override String get roomBathroomSub => 'Last visit 1:05 pm';
  @override String get today => 'Today';
  @override String get seeAll => 'See all';
  @override String get ev1 => 'Woke up';
  @override String get ev1d => 'Bedroom · 7:05 am';
  @override String get ev2 => 'Took morning medicine';
  @override String get ev2d => 'Confirmed by Mom · 9:00 am';
  @override String get ev3 => 'Made breakfast';
  @override String get ev3d => 'Kitchen · 9:20 am';
  @override String get ev4 => 'Moved to the living room';
  @override String get ev4d => 'Living room · 9:42 am';

  @override String get liveBadge => 'Live';
  @override String get privacyChip => 'Body outline only. No video is shown or saved.';
  @override String get posture => 'Posture';
  @override String get sitting => 'Sitting';
  @override String get movement => 'Movement';
  @override String get low => 'Low';
  @override String get inRoom => 'In room';
  @override String get inRoomVal => '42 min';
  @override String get camera => 'Camera';
  @override String get camOn => 'On';
  @override String get camOff => 'Paused';
  @override String get camPausedMsg => 'Camera paused. Motion sensors are still working.';

  @override String get alertsTitle => 'Alerts';
  @override String get alertsSubOk => 'No active alerts.';
  @override String get alertsSubActive => '1 alert needs your attention.';
  @override String get allQuiet => 'All quiet';
  @override String get allQuietSub => "We'll tell you right away if anything changes.";
  @override String get resolvedHeading => 'Resolved';
  @override String get past1 => 'Long stay in the bathroom';
  @override String get past1d => 'Yesterday · 25 min · she was fine';
  @override String get past2 => 'Possible fall · test';
  @override String get past2d => 'Oct 22 · test alert';
  @override String get emergency => 'Emergency numbers';
  @override String get ambulance => 'Ambulance';
  @override String get police => 'Police';
  @override String get fire => 'Fire';
  @override String get gas => 'Gas';
  @override String get fallTime => 'Today · 10:20 am';
  @override String get helpTime => 'Today · just now';
  @override String get sheetLocation => 'Living room · Mom';
  @override String get why => "Why you're seeing this";
  @override String get why1 => 'Her phone detected a hard impact';
  @override String get why2 => 'No movement for 2 minutes';
  @override String get whyHelp => 'She pressed “I need help” on her phone';
  @override String get confidence => 'Medium confidence. A fall is not confirmed.';
  @override String get callMom => 'Call Mom now';
  @override String get callAmbulance => 'Call ambulance · 123';
  @override String get whatsapp => 'Tell the family on WhatsApp';
  @override String get falseAlarm => "False alarm, she's fine";
  @override String get resolvedTitle => 'Marked as resolved';
  @override String get resolvedSub => "We'll keep watching and tell you if anything changes.";
  @override String get done => 'Done';

  @override String get activityTitle => 'This week';
  @override String get activitySub => "Compared with Mom's usual routine.";
  @override String get stabilityLabel => 'Routine stability';
  @override String get stabilitySub => 'Her days look steady and close to normal.';
  @override String get sleep => 'Sleep';
  @override String get sleepSub => 'Hours per night';
  @override String get laterBedtime => 'Later bedtime';
  @override String get insightTitle => 'Going to bed later this week';
  @override String get insightBody => 'She went to bed about 40 minutes later than usual on 3 nights.';

  @override String get devicesTitle => 'Devices';
  @override String get devicesSub => '4 connected · all working';
  @override String get privacyTitle => 'Privacy mode';
  @override String get privacyBody => 'The camera shows a body outline only. No video is shown or saved.';
  @override String get sensor1 => 'Living room camera';
  @override String get sensor1d => 'Connected · plugged in';
  @override String get sensor2 => 'Bedroom motion sensor';
  @override String get sensor2d => 'Battery 82%';
  @override String get sensor3 => 'Bathroom door sensor';
  @override String get sensor3d => 'Battery 64%';
  @override String get sensor4 => "Mom's phone";
  @override String get sensor4d => 'Simple mode · battery 71%';
  @override String get addSensor => 'Add a sensor';

  @override String get settingsTitle => 'Settings';
  @override String get settingsLanguage => 'Language';
  @override String get languageName => 'English';
  @override String get settingsContacts => 'Who gets alerts';
  @override String get contactsValue => 'Ahmed, then Sara, then 123';
  @override String get settingsQuiet => 'Quiet hours';
  @override String get quietValue => '11 pm – 6 am';
  @override String get settingsMomPhone => "Mom's phone";
  @override String get momPhoneValue => 'Simple mode · connected';
  @override String get settingsEmergency => 'Emergency numbers';
  @override String get emergencyValue => '123 · 122 · 180 · 129';
  @override String get settingsRoutine => "Mom's routine";
  @override String get routineItemsSuffix => ' items';

  @override String get navHome => 'Home';
  @override String get navActivity => 'Activity';
  @override String get navAlerts => 'Alerts';
  @override String get navDevices => 'Devices';

  @override String get parentConnected => 'Connected to Ahmed';
  @override String get parentGreeting => 'Good morning, Mom';
  @override String get parentDate => 'Monday, October 26';
  @override String get parentNextMed => 'Next medicine';
  @override String get parentMedValue => 'Concor 5 mg · 2:00 pm';
  @override String get parentTook => 'I took it';
  @override String get parentTaken => 'Taken';
  @override String get parentCallAhmed => 'Call Ahmed';
  @override String get parentHelp => 'I need help';
  @override String get parentEmergency => 'Emergency';
  @override String get parentPromptTitle => 'Are you okay, Mom?';
  @override String get parentPromptBody => "You haven't moved for a little while.";
  @override String get parentFine => "Yes, I'm fine";
  @override String get parentCalling => 'Calling';
  @override String get parentEndCall => 'End call';
  @override String get parentSentTitle => 'Ahmed knows';
  @override String get parentSentBody => "We told him you need help. He'll call you now.";
  @override String get back => 'Back';
  @override String get voiceGreeting => 'Good morning, Hajja Souad';
  @override String get voicePrompt => "It's time for your mid-morning medicine. Have you taken it?";
  @override String get voiceSpeaking => 'Raaey is speaking…';
  @override String get voiceTook => 'I took my medicine';
  @override String get voiceLater => 'Remind me later';
  @override String get voiceDoneTook => "Wonderful, stay well. I'll let Ahmed know.";
  @override String get voiceDoneLater => "Okay, I'll remind you in 30 minutes.";
  @override String get replay => 'Replay';
  @override String get volume => 'Volume';

  @override String get demoTitle => 'Demo controls';
  @override String get demoCaregiver => 'Caregiver';
  @override String get demoParent => 'Parent';
  @override String get demoSimulateFall => 'Simulate a fall';
  @override String get demoSendReminder => 'Send medicine reminder';
  @override String get demoReset => 'Reset';

  @override String get routineTitle => "Mom's routine";
  @override String get routineSub => 'Raaey reminds her on her phone at these times and tells you if she misses one.';
  @override String get routineNext => 'Next';
  @override String get routineDaily => 'Every day';
  @override String get routineAdd => 'Add to routine';
  @override String get endOfPage => "You've reached the end";
  @override String get routineEdit => 'Edit routine';
  @override String get routineType => 'Type';
  @override String get routineName => 'Name';
  @override String get routineTime => 'Time';
  @override String get routineDays => 'Days';
  @override String get routineRemind => 'Remind her on her phone';
  @override String get routineRemindSub => 'Voice reminder with “I took it” and “Later”';
  @override String get routineSave => 'Save';
  @override String get routineDelete => 'Remove from routine';
  @override String get routineHome => "Mom's routine";
  @override String get routineNextPrefix => 'Next: ';
  @override String get routineNoReminder => 'No reminder';
  @override String get toastRoutineSaved => "Routine updated on Mom's phone";
  @override String get toastRoutineDeleted => 'Removed from routine';
  @override String get toastSaveFailed => "Couldn't save. Check your internet connection.";
  @override String get loading => 'Loading…';
  @override String get offlineTitle => "You're offline";
  @override String get offlineBody => 'Check your Wi‑Fi or mobile data, then try again.';
  @override String get failedTitle => 'Something went wrong';
  @override String get failedBody => "Raaey couldn't load the latest information. Try again in a moment.";
  @override String get tryAgain => 'Try again';
  @override String get typeMed => 'Medicine';
  @override String get typeMeal => 'Meal';
  @override String get typeActivity => 'Activity';
  @override String get typeSleep => 'Sleep';
  @override String get typeNew => 'New type';
  @override String get typeOther => 'Other';
  @override String get hintTypeName => 'Type name, e.g. Physiotherapy';
  @override String get hintCustom => 'e.g. Physio session';
  @override String get hintMed => 'e.g. Concor 5 mg';
  @override String get hintMeal => 'e.g. Lunch';
  @override String get hintActivity => 'e.g. Short walk';
  @override String get hintSleep => 'e.g. Bedtime';
  @override String get am => 'am';
  @override String get pm => 'pm';
  @override List<String> get dayShort => const ['Sat', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri'];
  @override List<String> get dayNames => const ['Sat', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri'];
  @override String get listSeparator => ', ';

  @override String get ahmed => 'Ahmed';
  @override String get mom => 'Mom';
  @override String get calling => 'Calling';
  @override String get justNow => 'just now';
  @override String get close => 'Close';
  @override String get logCall => 'Called';
  @override String get logByCaregiver => 'By Ahmed';
  @override String get logByParent => 'By Mom';
  @override String get logReminder => 'Medicine reminder sent';
  @override String get logLater => 'Mom asked to be reminded later';
  @override String get logHelp => 'Mom asked for help';
  @override String get logFine => "Mom said she's fine";
  @override String get logMedTaken => 'Took afternoon medicine';
  @override String get logFamily => 'Family notified on WhatsApp';
  @override String get logFalseAlarm => 'Alert marked as false alarm';
  @override String get logRoutine => 'Routine updated';

  @override String get sampleClock => '10:24';
  @override String get numAmbulance => '123';
  @override String get numPolice => '122';
  @override String get numFire => '180';
  @override String get numGas => '129';

  @override
  String voicePromptFor(String medicine) =>
      "It's time for your $medicine. Have you taken it?";
}

class AppStringsAr extends AppStrings {
  const AppStringsAr();

  @override bool get isArabic => true;
  @override String get appName => 'راعي';

  @override String get brandTag => 'طمّن قلبك على ماما';
  @override String get heroEyebrow => 'ماما · غرفة المعيشة';
  @override String get heroOk => 'ماما بخير';
  @override String get heroOkSub => 'آخر حركة من ٣ دقائق. كل الأجهزة متصلة.';
  @override String get routineVal => '٩٢٪';
  @override String get routineLbl => 'روتين النهارده زي يومها المعتاد';
  @override String get heroAlertBtn => 'اطمّن دلوقتي';
  @override String get fallTitle => 'سقوط محتمل';
  @override String get fallSub => 'غرفة المعيشة · ١٠:٢٠ ص. مفيش حركة من دقيقتين.';
  @override String get helpTitle => 'ماما طلبت مساعدة';
  @override String get helpSub => 'من موبايلها · دلوقتي';
  @override String get medStrip => 'دوا الساعة ٢:٠٠ لسه ما اتأكدش';
  @override String get medStripSub => 'هنفكّرها تاني الساعة ٢:١٥';
  @override String get medStripSent => 'اتبعت تذكير لموبايلها · دلوقتي';
  @override String get remind => 'فكّرها';
  @override String get reminded => 'اتبعت';
  @override String get toastReminderSent => 'اتبعت تذكير لموبايل ماما';
  @override String get rooms => 'الغرف';
  @override String get roomLiving => 'غرفة المعيشة';
  @override String get roomLivingSub => 'ماما هنا · قاعدة';
  @override String get watch => 'شوف';
  @override String get roomBedroom => 'غرفة النوم';
  @override String get roomBedroomSub => 'آخر زيارة ٧:١٠ ص';
  @override String get roomKitchen => 'المطبخ';
  @override String get roomKitchenSub => 'آخر زيارة ١٢:٤٠ م';
  @override String get roomBathroom => 'الحمّام';
  @override String get roomBathroomSub => 'آخر زيارة ١:٠٥ م';
  @override String get today => 'النهارده';
  @override String get seeAll => 'عرض الكل';
  @override String get ev1 => 'صحيت من النوم';
  @override String get ev1d => 'غرفة النوم · ٧:٠٥ ص';
  @override String get ev2 => 'خدت دوا الصبح';
  @override String get ev2d => 'أكّدته ماما · ٩:٠٠ ص';
  @override String get ev3 => 'حضّرت الفطار';
  @override String get ev3d => 'المطبخ · ٩:٢٠ ص';
  @override String get ev4 => 'راحت غرفة المعيشة';
  @override String get ev4d => 'غرفة المعيشة · ٩:٤٢ ص';

  @override String get liveBadge => 'مباشر';
  @override String get privacyChip => 'شكل الجسم بس. مفيش فيديو بيتعرض أو بيتسجّل.';
  @override String get posture => 'الوضع';
  @override String get sitting => 'قاعدة';
  @override String get movement => 'الحركة';
  @override String get low => 'قليلة';
  @override String get inRoom => 'في الغرفة';
  @override String get inRoomVal => '٤٢ دقيقة';
  @override String get camera => 'الكاميرا';
  @override String get camOn => 'شغّالة';
  @override String get camOff => 'متوقفة';
  @override String get camPausedMsg => 'الكاميرا متوقفة. حساسات الحركة لسه شغّالة.';

  @override String get alertsTitle => 'التنبيهات';
  @override String get alertsSubOk => 'مفيش تنبيهات نشطة دلوقتي.';
  @override String get alertsSubActive => 'في تنبيه محتاج انتباهك.';
  @override String get allQuiet => 'كل حاجة هادية';
  @override String get allQuietSub => 'هنبلغك فورًا لو حصل أي تغيير.';
  @override String get resolvedHeading => 'اتحلّت';
  @override String get past1 => 'قعدة طويلة في الحمّام';
  @override String get past1d => 'امبارح · ٢٥ دقيقة · كانت بخير';
  @override String get past2 => 'سقوط محتمل · تجريبي';
  @override String get past2d => '٢٢ أكتوبر · تنبيه تجريبي';
  @override String get emergency => 'أرقام الطوارئ';
  @override String get ambulance => 'الإسعاف';
  @override String get police => 'الشرطة';
  @override String get fire => 'المطافي';
  @override String get gas => 'الغاز';
  @override String get fallTime => 'النهارده · ١٠:٢٠ ص';
  @override String get helpTime => 'النهارده · دلوقتي';
  @override String get sheetLocation => 'غرفة المعيشة · ماما';
  @override String get why => 'ليه وصلك التنبيه؟';
  @override String get why1 => 'الموبايل سجّل صدمة قوية';
  @override String get why2 => 'مفيش حركة من دقيقتين';
  @override String get whyHelp => 'ضغطت «محتاجة مساعدة» من موبايلها';
  @override String get confidence => 'درجة الثقة متوسطة. السقوط مش مؤكد.';
  @override String get callMom => 'كلّم ماما دلوقتي';
  @override String get callAmbulance => 'اتصل بالإسعاف · ١٢٣';
  @override String get whatsapp => 'بلّغ العيلة على واتساب';
  @override String get falseAlarm => 'إنذار غلط، هي بخير';
  @override String get resolvedTitle => 'اتسجّل إنه اتحل';
  @override String get resolvedSub => 'هنفضل متابعين ونبلغك لو حصل أي تغيير.';
  @override String get done => 'تمام';

  @override String get activityTitle => 'الأسبوع ده';
  @override String get activitySub => 'مقارنة بروتين ماما المعتاد.';
  @override String get stabilityLabel => 'ثبات الروتين';
  @override String get stabilitySub => 'أيامها ثابتة وقريبة من العادي.';
  @override String get sleep => 'النوم';
  @override String get sleepSub => 'ساعات كل ليلة';
  @override String get laterBedtime => 'نوم متأخر';
  @override String get insightTitle => 'بتنام متأخر الأسبوع ده';
  @override String get insightBody => 'نامت متأخر حوالي ٤٠ دقيقة عن العادي ٣ ليالي.';

  @override String get devicesTitle => 'الأجهزة';
  @override String get devicesSub => '٤ متصلة · كلها شغّالة';
  @override String get privacyTitle => 'وضع الخصوصية';
  @override String get privacyBody => 'الكاميرا بتعرض شكل الجسم بس. مفيش فيديو بيتعرض أو بيتسجّل.';
  @override String get sensor1 => 'كاميرا غرفة المعيشة';
  @override String get sensor1d => 'متصلة · في الكهربا';
  @override String get sensor2 => 'حساس حركة غرفة النوم';
  @override String get sensor2d => 'البطارية ٨٢٪';
  @override String get sensor3 => 'حساس باب الحمّام';
  @override String get sensor3d => 'البطارية ٦٤٪';
  @override String get sensor4 => 'موبايل ماما';
  @override String get sensor4d => 'الوضع المبسّط · البطارية ٧١٪';
  @override String get addSensor => 'إضافة حساس';

  @override String get settingsTitle => 'الإعدادات';
  @override String get settingsLanguage => 'اللغة';
  @override String get languageName => 'العربية';
  @override String get settingsContacts => 'مين يوصله التنبيه';
  @override String get contactsValue => 'أحمد، بعدين سارة، بعدين ١٢٣';
  @override String get settingsQuiet => 'ساعات الهدوء';
  @override String get quietValue => '١١ م – ٦ ص';
  @override String get settingsMomPhone => 'موبايل ماما';
  @override String get momPhoneValue => 'الوضع المبسّط · متصل';
  @override String get settingsEmergency => 'أرقام الطوارئ';
  @override String get emergencyValue => '١٢٣ · ١٢٢ · ١٨٠ · ١٢٩';
  @override String get settingsRoutine => 'روتين ماما';
  @override String get routineItemsSuffix => ' مواعيد';

  @override String get navHome => 'الرئيسية';
  @override String get navActivity => 'النشاط';
  @override String get navAlerts => 'التنبيهات';
  @override String get navDevices => 'الأجهزة';

  @override String get parentConnected => 'متصلة بأحمد';
  @override String get parentGreeting => 'صباح الخير يا ماما';
  @override String get parentDate => 'الاثنين، ٢٦ أكتوبر';
  @override String get parentNextMed => 'الدوا الجاي';
  @override String get parentMedValue => 'كونكور ٥ مجم · ٢:٠٠ م';
  @override String get parentTook => 'خدته';
  @override String get parentTaken => 'اتاخد';
  @override String get parentCallAhmed => 'كلّمي أحمد';
  @override String get parentHelp => 'محتاجة مساعدة';
  @override String get parentEmergency => 'طوارئ';
  @override String get parentPromptTitle => 'إنتِ كويسة يا ماما؟';
  @override String get parentPromptBody => 'ما اتحركتيش من شوية.';
  @override String get parentFine => 'أيوه، أنا كويسة';
  @override String get parentCalling => 'جاري الاتصال بـ';
  @override String get parentEndCall => 'إنهاء المكالمة';
  @override String get parentSentTitle => 'أحمد عرف';
  @override String get parentSentBody => 'بلّغناه إنك محتاجة مساعدة. هيكلّمك دلوقتي.';
  @override String get back => 'رجوع';
  @override String get voiceGreeting => 'صباح الخير يا حاجة سعاد';
  @override String get voicePrompt => 'ده ميعاد دوا الضحى. أخدتيه؟';
  @override String get voiceSpeaking => 'راعي بيتكلم…';
  @override String get voiceTook => 'أخدت الدوا';
  @override String get voiceLater => 'فكّرني بعدين';
  @override String get voiceDoneTook => 'تمام، ربنا يديكي الصحة. هقول لأحمد.';
  @override String get voiceDoneLater => 'حاضر، هفكّرك كمان نص ساعة.';
  @override String get replay => 'إعادة';
  @override String get volume => 'الصوت';

  @override String get demoTitle => 'أدوات العرض';
  @override String get demoCaregiver => 'مقدّم الرعاية';
  @override String get demoParent => 'الوالدة';
  @override String get demoSimulateFall => 'محاكاة سقوط';
  @override String get demoSendReminder => 'إرسال تذكير الدوا';
  @override String get demoReset => 'إعادة';

  @override String get routineTitle => 'روتين ماما';
  @override String get routineSub => 'راعي بيفكّرها على موبايلها في المواعيد دي، وبيبلغك لو فاتها حاجة.';
  @override String get routineNext => 'الجاي';
  @override String get routineDaily => 'كل يوم';
  @override String get routineAdd => 'إضافة للروتين';
  @override String get endOfPage => 'وصلت لآخر الصفحة';
  @override String get routineEdit => 'تعديل الروتين';
  @override String get routineType => 'النوع';
  @override String get routineName => 'الاسم';
  @override String get routineTime => 'الميعاد';
  @override String get routineDays => 'الأيام';
  @override String get routineRemind => 'فكّرها على موبايلها';
  @override String get routineRemindSub => 'تذكير بالصوت مع «خدته» و«بعدين»';
  @override String get routineSave => 'حفظ';
  @override String get routineDelete => 'شيله من الروتين';
  @override String get routineHome => 'روتين ماما';
  @override String get routineNextPrefix => 'الجاي: ';
  @override String get routineNoReminder => 'من غير تذكير';
  @override String get toastRoutineSaved => 'الروتين اتحدّث على موبايل ماما';
  @override String get toastRoutineDeleted => 'اتشال من الروتين';
  @override String get toastSaveFailed => 'متحفظش. اتأكد من الإنترنت.';
  @override String get loading => 'جاري التحميل…';
  @override String get offlineTitle => 'مفيش إنترنت';
  @override String get offlineBody => 'اتأكد من الواي فاي أو باقة الموبايل وحاول تاني.';
  @override String get failedTitle => 'حصلت مشكلة';
  @override String get failedBody => 'راعي مقدرش يجيب آخر المعلومات. حاول تاني بعد شوية.';
  @override String get tryAgain => 'حاول تاني';
  @override String get typeMed => 'دوا';
  @override String get typeMeal => 'أكل';
  @override String get typeActivity => 'نشاط';
  @override String get typeSleep => 'نوم';
  @override String get typeNew => 'نوع جديد';
  @override String get typeOther => 'تاني';
  @override String get hintTypeName => 'اسم النوع، مثلاً علاج طبيعي';
  @override String get hintCustom => 'مثلاً جلسة علاج طبيعي';
  @override String get hintMed => 'مثلاً كونكور ٥ مجم';
  @override String get hintMeal => 'مثلاً الغدا';
  @override String get hintActivity => 'مثلاً تمشية خفيفة';
  @override String get hintSleep => 'مثلاً ميعاد النوم';
  @override String get am => 'ص';
  @override String get pm => 'م';
  @override List<String> get dayShort => const ['سبت', 'أحد', 'اتنين', 'تلات', 'أربع', 'خميس', 'جمعة'];
  @override List<String> get dayNames => const ['سبت', 'أحد', 'اثنين', 'ثلاثاء', 'أربعاء', 'خميس', 'جمعة'];
  @override String get listSeparator => '، ';

  @override String get ahmed => 'أحمد';
  @override String get mom => 'ماما';
  @override String get calling => 'جاري الاتصال بـ';
  @override String get justNow => 'دلوقتي';
  @override String get close => 'إغلاق';
  @override String get logCall => 'اتصال بـ';
  @override String get logByCaregiver => 'من أحمد';
  @override String get logByParent => 'من ماما';
  @override String get logReminder => 'اتبعت تذكير الدوا';
  @override String get logLater => 'ماما طلبت نفكّرها بعدين';
  @override String get logHelp => 'ماما طلبت مساعدة';
  @override String get logFine => 'ماما قالت إنها كويسة';
  @override String get logMedTaken => 'خدت دوا الضهر';
  @override String get logFamily => 'اتبلّغت العيلة على واتساب';
  @override String get logFalseAlarm => 'التنبيه اتسجّل إنذار غلط';
  @override String get logRoutine => 'الروتين اتعدّل';

  @override String get sampleClock => '١٠:٢٤';
  @override String get numAmbulance => '١٢٣';
  @override String get numPolice => '١٢٢';
  @override String get numFire => '١٨٠';
  @override String get numGas => '١٢٩';

  @override
  String voicePromptFor(String medicine) => 'ده ميعاد $medicine. أخدتيه؟';
}
