// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Arabic (`ar`).
class AppLocalizationsAr extends AppLocalizations {
  AppLocalizationsAr([String locale = 'ar']) : super(locale);

  @override
  String appTitle(String distro) {
    return 'تثبيت $distro';
  }

  @override
  String get sidebarSafe =>
      'لن يتغيّر شيء على أقراصك قبل أن تؤكّد في الصفحة الأخيرة.';

  @override
  String get tryLive => 'تجربة النظام الحي';

  @override
  String get tryLiveHint =>
      'تبقى كل اختياراتك محفوظة. يعيدك المثبِّت الموجود في الشريط إلى هنا.';

  @override
  String get stepLanguage => 'اللغة';

  @override
  String get stepKeyboard => 'لوحة المفاتيح';

  @override
  String get stepTimezone => 'المنطقة الزمنية';

  @override
  String get stepDisk => 'القرص';

  @override
  String get stepEncryption => 'التشفير';

  @override
  String get encryptionSubtitle =>
      'اختر ما إذا كانت ملفاتك ستُشفَّر، وكيف يُفتح النظام عند كل تشغيل.';

  @override
  String get stepSoftware => 'البرمجيات';

  @override
  String get stepAccount => 'الحساب';

  @override
  String get stepSummary => 'الملخّص';

  @override
  String get stepInstall => 'التثبيت';

  @override
  String get back => 'رجوع';

  @override
  String get next => 'التالي';

  @override
  String get close => 'إغلاق';

  @override
  String get retry => 'إعادة المحاولة';

  @override
  String get searchClear => 'مسح البحث';

  @override
  String get loadingTitle => 'جارٍ التحضير…';

  @override
  String get loadingBody => 'جارٍ فحص أقراص هذا الحاسوب.';

  @override
  String get alreadyRunningTitle => 'المثبِّت يعمل بالفعل';

  @override
  String get alreadyRunningBody =>
      'هناك تثبيت جارٍ في نافذة أخرى. سيعيقه مثبِّت ثانٍ، لذلك لم يُشغَّل. إن لم تجد تلك النافذة فانتظر بضع دقائق؛ وإن لم يتغيّر شيء فأعد تشغيل الحاسوب.';

  @override
  String get helperFailedTitle => 'تعذّر تشغيل المثبِّت';

  @override
  String get helperFailedBody =>
      'لم يستجب جزء المثبِّت الذي يعمل على الأقراص. لم يُغيَّر أي شيء على هذا الحاسوب.';

  @override
  String welcomeTitle(String distro) {
    return 'مرحبًا بك في $distro';
  }

  @override
  String get welcomeSubtitle =>
      'اختر لغتك. ستُستخدم في هذا المثبِّت وفي النظام المثبَّت.';

  @override
  String get languageSearchHint => 'البحث عن لغة';

  @override
  String languageNotTranslated(String language) {
    return 'لم يُترجم هذا المثبِّت بعد إلى $language، لذلك يُعرض بالإنجليزية. سيستخدم النظام المثبَّت $language.';
  }

  @override
  String noMatch(String query) {
    return 'لا شيء يطابق «$query».';
  }

  @override
  String get keyboardTitle => 'تخطيط لوحة المفاتيح';

  @override
  String get keyboardSubtitle =>
      'اختر تخطيط لوحة مفاتيحك. يسري فورًا، فيمكنك تجربته في الأسفل.';

  @override
  String get keyboardSearchHint => 'البحث عن تخطيط';

  @override
  String get keyboardVariants => 'الأشكال';

  @override
  String get keyboardStandard => 'قياسي';

  @override
  String get keyboardTestLabel => 'جرّب لوحة المفاتيح';

  @override
  String get keyboardTestHint => 'اكتب بعض الحروف والأرقام والرموز الخاصة';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'تُضاف الإنجليزية (الولايات المتحدة) إلى جانب $layout لتتمكّن من كتابة أسماء المستخدمين والأوامر. بدّل بينهما بالضغط على Super+مسافة.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'لتتمكّن من الكتابة بـ$language، يُضبط أيضًا أسلوب الإدخال $engine. بدّل بينه وبين التخطيط بالضغط على Super+مسافة.';
  }

  @override
  String get timezoneTitle => 'المنطقة الزمنية';

  @override
  String get timezoneSubtitle => 'اختر مكان وجودك لتعرض الساعة الوقت الصحيح.';

  @override
  String get timezoneSearchHint => 'البحث عن مدن وبلدان';

  @override
  String get timezoneUtc => 'التوقيت العالمي المنسَّق';

  @override
  String get diskTitle => 'قرص التثبيت';

  @override
  String diskSubtitle(String distro) {
    return 'اختر أين سيُثبَّت $distro.';
  }

  @override
  String get diskInternal => 'داخلي';

  @override
  String get diskExternal => 'خارجي';

  @override
  String get diskEmpty => 'فارغ';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows مع BitLocker';

  @override
  String get diskData => 'يحتوي على بيانات';

  @override
  String get diskLiveMedium => 'هذا هو وسيط التثبيت';

  @override
  String get diskInUse => 'يستخدمه النظام العامل';

  @override
  String diskTooSmall(String size) {
    return 'صغير جدًا: يلزم $size على الأقل';
  }

  @override
  String get diskReadOnly => 'محميّ من الكتابة';

  @override
  String get diskMbr => 'جدول أقسام MBR: لا يمكن استخدام مساحته الحرة';

  @override
  String get diskMounted => 'مفتوح على سطح المكتب؛ سيُغلق قبل التثبيت';

  @override
  String get diskNoneTitle => 'لم يُعثر على قرص مناسب';

  @override
  String diskNoneBody(String distro, String size) {
    return 'لا يوجد في هذا الحاسوب قرص يمكن تثبيت $distro عليه. صِل قرصًا سعته $size على الأقل ثم ابحث مجددًا.';
  }

  @override
  String get diskRescan => 'البحث مجددًا';

  @override
  String get methodTitle => 'كيف تريد استخدام هذا القرص؟';

  @override
  String get choiceIsolatedTitle => 'استخدام هذا القرص الخارجي';

  @override
  String get choiceIsolatedEraseTitle => 'مسح هذا القرص الخارجي واستخدامه';

  @override
  String get choiceIsolatedDetail =>
      'يُكتب النظام ومحمِّل الإقلاع على هذا القرص وحده. لا تتغيّر أقراص هذا الحاسوب الداخلية ولا إعدادات برنامجه الثابت، ويُقلع القرص على حواسيب أخرى أيضًا.';

  @override
  String get choiceFreeSpaceTitle => 'التثبيت إلى جانب ما هو موجود';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'يستخدم $size من المساحة غير المخصَّصة على هذا القرص. تبقى جميع الأقسام الموجودة كما هي.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'استبدال $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents، $size. يُمسح هذا القسم؛ وتبقى جميع الأقسام الأخرى.';
  }

  @override
  String get choiceUnknownContents => 'محتوى غير معروف';

  @override
  String get choiceExternalKept =>
      'لا يتغيّر شيء خارج هذا القرص. لتشغيل النظام، اختر هذا القرص من قائمة الإقلاع في الحاسوب؛ ويعمل ذلك على حواسيب أخرى أيضًا.';

  @override
  String get choiceExternalEsp =>
      'ويُنشأ هناك أيضًا قسم نظام EFI صغير تُقلع منه الحواسيب.';

  @override
  String get choiceEraseTitle => 'مسح القرص بالكامل';

  @override
  String choiceEraseDetail(String distro) {
    return 'يُحذف كل ما على هذا القرص ويُستخدم القرص لـ $distro.';
  }

  @override
  String get choiceUseTitle => 'استخدام القرص بالكامل';

  @override
  String get choiceUseDetail => 'القرص فارغ وسيُستخدم بالكامل.';

  @override
  String makeRoomHint(String size) {
    return 'للتثبيت إلى جانب Windows، حرِّر أولًا $size على الأقل: قلّص قسم Windows بأداة «إدارة الأقراص» في Windows، ثم ابحث مجددًا.';
  }

  @override
  String get encryptTitle => 'تشفير النظام';

  @override
  String get encryptBody =>
      'لن يمكن قراءة ملفاتك عندها إلا بكلمة مرور تُطلب عند كل تشغيل. وتبقى محمية إذا فُقد الحاسوب أو سُرق.';

  @override
  String get encryptionNoneTitle => 'بلا تشفير';

  @override
  String get encryptionNoneBody =>
      'يستطيع من يحوز القرص قراءة ملفاتك، مثلًا بعد نزعه من الحاسوب.';

  @override
  String get encryptionPasswordTitle => 'بكلمة مرور عند كل تشغيل';

  @override
  String get encryptNoRoom =>
      'لا توجد هنا مساحة لنظام مشفّر: يحتاج إلى 2 غيبيبايت إضافية لقسم إقلاع خاص به.';

  @override
  String get encryptPassword => 'كلمة مرور القرص';

  @override
  String get encryptRepeat => 'أعد كتابة كلمة مرور القرص';

  @override
  String get encryptWarning =>
      'بدون كلمة المرور هذه لن يتمكن أحد من قراءة الملفات مرة أخرى، ولا حتى أنت. دوّنها واحفظها في مكان آمن.';

  @override
  String get passphraseGenerate => 'إنشاء كلمة مرور من خمس كلمات عشوائية';

  @override
  String get passphraseGenerateAgain => 'إنشاء خمس كلمات أخرى';

  @override
  String get passphraseGenerateFailed =>
      'تعذّر إنشاء كلمة مرور هنا. اكتب كلمة مرور من عندك.';

  @override
  String get passphraseGeneratedTitle => 'خمس كلمات مختارة عشوائيًا';

  @override
  String get passphraseGeneratedBody =>
      'هي الآن كلمة مرور القرص، تمامًا كما تظهر: كل كلمة تبدأ بحرف كبير، وبين الكلمات شرطات، ومعها رقم واحد. دوّنها واحفظها في مكان آمن.';

  @override
  String get passphraseQrBody =>
      'أو امسح هذا الرمز بهاتف واحفظ الكلمات هناك، في مدير كلمات مرور مثلًا. إذا عرض الماسح البحث عنها في الإنترنت فلا تفعل، بل انسخها.';

  @override
  String passphraseQrApps(String android) {
    return 'ماسح مفتوح المصدر لا يحتاج إلى الإنترنت: $android لنظام Android. وكاميرا iPhone تقرأ الرمز أيضًا.';
  }

  @override
  String get passphraseQrLabel => 'رمز QR للكلمات الخمس';

  @override
  String get tpmUnlockTitle => 'فتح القفل بشريحة TPM في هذا الحاسوب';

  @override
  String get tpmUnlockBody =>
      'سيبدأ النظام عندها دون كلمة المرور، ما دام الإقلاع الآمن مفعّلًا ولم يتغير شيء في بدء التشغيل. وتُطلب كلمة المرور من جديد إذا نُقل القرص إلى حاسوب آخر أو تغيّر شيء في بدء التشغيل. ومن يحوز الحاسوب يصل إلى شاشة تسجيل الدخول، لذا اختر كلمة مرور جيدة لحسابك.';

  @override
  String get tpmUnlockExternal =>
      'على قرص خارجي، يفتحه بهذه الطريقة حاسوب واحد فقط في كل مرة: على حاسوب آخر تُطلب كلمة المرور، ومن بعدها يصبح ذلك الحاسوب هو الذي يفتحه.';

  @override
  String get tpmUnlockAutologin => 'يبقى تسجيل الدخول التلقائي معطّلًا.';

  @override
  String get errorPassphraseEmpty => 'أدخل كلمة مرور للقرص.';

  @override
  String errorPassphraseShort(int count) {
    return 'استخدم $count أحرف على الأقل.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'استخدم الحروف اللاتينية والأرقام والرموز فقط: عند التشغيل تكتب لوحة المفاتيح بالحروف اللاتينية.';

  @override
  String get errorPassphraseInvalid =>
      'تحتوي كلمة المرور على أحرف لا يمكن كتابتها.';

  @override
  String get errorPassphraseMismatch => 'كلمتا المرور غير متطابقتين.';

  @override
  String get summaryEncryption => 'التشفير';

  @override
  String get summaryEncryptionOn => 'مفعّل: تُطلب كلمة مرور القرص عند كل تشغيل';

  @override
  String get summaryEncryptionTpm =>
      'مفعّل: تفتح شريحة TPM في هذا الحاسوب القفل؛ وتُطلب كلمة المرور مرة واحدة فقط عند أول تشغيل';

  @override
  String get recommended => 'موصى به';

  @override
  String choiceShrinkTitle(String name) {
    return 'التثبيت بجانب $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return 'يحتفظ $name بكل ملفاته ويصغر، ويحصل $distro على المساحة التي يتركها. حرّك الخط لتقسيم المساحة.';
  }

  @override
  String shareKeep(String name, String size) {
    return 'يحتفظ $name بـ $size';
  }

  @override
  String shareNew(String distro, String size) {
    return 'يحصل $distro على $size';
  }

  @override
  String shareSuggested(String name) {
    return 'الاقتراح: النصف لكل منهما، ما دام $name يحتفظ بمساحة للنمو.';
  }

  @override
  String get shareUseSuggested => 'استخدام الاقتراح';

  @override
  String shareSlider(String name, String distro) {
    return 'مساحة لـ $name ولـ $distro';
  }

  @override
  String sizeFree(String size) {
    return 'تبقى $size حرة';
  }

  @override
  String sizeSlider(String distro) {
    return 'مساحة لـ $distro';
  }

  @override
  String get sizeUseAll => 'استخدام كل المساحة';

  @override
  String get sizeHint => 'تبقى المساحة المتبقية حرة، لقسم خاص بك لاحقًا.';

  @override
  String confirmBackup(String partition) {
    return 'لدي نسخة احتياطية من ملفاتي المهمة على $partition';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'لم يُغلق Windows على $partition إغلاقًا كاملًا (السبات أو بدء التشغيل السريع)، ولا يمكن تصغيره الآن. شغّل Windows وأوقف بدء التشغيل السريع ثم أغلقه، وابحث مرة أخرى.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'يريد Windows فحص $partition أولًا. شغّل Windows مرتين ثم ابحث مرة أخرى.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition ممتلئ جدًا ليترك مساحة لـ $distro.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return 'لا يمكن تصغير $partition.';
  }

  @override
  String a11yDisk(String parts) {
    return 'القرص من بدايته إلى نهايته: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name، $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name، $size، يبقى كما هو';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name، $size، جديد';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'الخطوة $number من $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'الخطوة $number من $count: $title، مكتملة';
  }

  @override
  String get slidesPause => 'إيقاف الصور مؤقتًا';

  @override
  String get slidesPlay => 'تشغيل الصور';

  @override
  String get diskNow => 'الآن';

  @override
  String get diskAfter => 'بعد التثبيت';

  @override
  String get segFree => 'مساحة حرة';

  @override
  String get segEsp => 'قسم نظام EFI';

  @override
  String get segMsr => 'محجوز لـ Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'استرداد Windows';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'التبديل';

  @override
  String get segData => 'بيانات';

  @override
  String get segUnknown => 'غير معروف';

  @override
  String get segNewEsp => 'قسم نظام EFI جديد';

  @override
  String get softwareTitle => 'برمجيات إضافية';

  @override
  String get softwareSubtitle =>
      'تُثبَّت من هذا الوسيط دون اتصال بالإنترنت. هذه المكوّنات ليست مفتوحة المصدر أو تشملها براءات اختراع.';

  @override
  String get extraMultimediaTitle => 'صيغ وسائط إضافية';

  @override
  String get extraMultimediaBody =>
      'يشغّل H.264 وH.265 وغيرها من صيغ الفيديو المحميّة ببراءات اختراع في مشغّل الفيديو المدمج، ويفتح أرشيفات RAR. يتوقّف استخدام هذه الصيغ دون ترخيص على مكان إقامتك.';

  @override
  String get extraNvidiaCurrentTitle => 'مشغّل رسوميات NVIDIA';

  @override
  String get extraNvidiaCurrentBody =>
      'المشغّل الخاص بشركة NVIDIA. وهو ليس مفتوح المصدر.';

  @override
  String get extraNvidia580Title => 'مشغّل رسوميات NVIDIA (السلسلة 580)';

  @override
  String get extraNvidia580Body =>
      'المشغّل الخاص بشركة NVIDIA من آخر سلسلة تدعم بطاقة الرسوميات الأقدم هذه. وهو ليس مفتوح المصدر.';

  @override
  String driverDetected(String device) {
    return '$device: عُثر عليها في هذا الحاسوب.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: هذه البطاقة ليست في قائمة البطاقات التي تدعمها NVIDIA، لذلك يُستخدم المشغّل مفتوح المصدر.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: لا تدعم NVIDIA هذه البطاقة إلا في سلسلة المشغّلات $series غير المرفقة، لذلك يُستخدم المشغّل مفتوح المصدر.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: المشغّل المناسب غير موجود على وسيط التثبيت هذا، لذلك يُستخدم المشغّل مفتوح المصدر.';
  }

  @override
  String get accountTitle => 'حسابك';

  @override
  String get accountSubtitle =>
      'هذا الحساب مدير: يمكنه تثبيت البرمجيات وتغيير الإعدادات بعد التأكيد بكلمة مروره.';

  @override
  String get fullNameLabel => 'الاسم الكامل';

  @override
  String get usernameLabel => 'اسم المستخدم';

  @override
  String get usernameHelp => 'لتسجيل الدخول ولمجلّد المنزل.';

  @override
  String get hostnameLabel => 'اسم الحاسوب';

  @override
  String get hostnameHelp =>
      'الاسم الذي يظهر به هذا الحاسوب للآخرين على الشبكة.';

  @override
  String get passwordLabel => 'كلمة المرور';

  @override
  String get passwordRepeatLabel => 'أعد كتابة كلمة المرور';

  @override
  String get passwordShow => 'إظهار كلمة المرور';

  @override
  String get passwordHide => 'إخفاء كلمة المرور';

  @override
  String get passwordWeak => 'ضعيفة';

  @override
  String get passwordFair => 'مقبولة';

  @override
  String get passwordGood => 'جيدة';

  @override
  String get passwordStrong => 'قوية';

  @override
  String get passwordWeakHint =>
      'كلمة المرور الأطول، أو التي تحتوي على أرقام ورموز، أصعب في التخمين.';

  @override
  String get capsLockOn => 'مفتاح Caps Lock مفعَّل.';

  @override
  String typingWith(String layout) {
    return 'أنت تكتب باستخدام $layout.';
  }

  @override
  String get autologinLabel => 'تسجيل الدخول تلقائيًا';

  @override
  String get autologinHelp =>
      'يبدأ سطح المكتب دون طلب كلمة المرور. عندها يمكن لأي شخص يصل إلى هذا الحاسوب أن يستخدمه.';

  @override
  String get autologinTpmOff =>
      'معطّل ما دامت شريحة TPM تفتح قفل القرص: وإلا لوصل كل من يشغّل الحاسوب إلى ملفاتك.';

  @override
  String get errorUsernameEmpty => 'اكتب اسم مستخدم.';

  @override
  String get errorUsernameInvalid =>
      'ابدأ بحرف لاتيني صغير، واستخدم فقط الحروف اللاتينية الصغيرة والأرقام و«-» و«_» — 32 على الأكثر.';

  @override
  String get errorUsernameTaken =>
      'هذا الاسم مستخدَم بالفعل في النظام. اختر اسمًا آخر.';

  @override
  String get errorHostnameInvalid =>
      'استخدم الحروف اللاتينية الصغيرة والأرقام و«-» — 63 على الأكثر، ولا تضع «-» في البداية أو النهاية.';

  @override
  String get errorFullnameInvalid =>
      'يجب ألّا يحتوي الاسم الكامل على «:» أو «,».';

  @override
  String get errorPasswordEmpty => 'اكتب كلمة مرور.';

  @override
  String get errorPasswordMismatch => 'كلمتا المرور غير متطابقتين.';

  @override
  String get summaryTitle => 'جاهز للتثبيت';

  @override
  String get summarySubtitle => 'راجع كل شيء مرة أخرى. لم يُغيَّر أي شيء بعد.';

  @override
  String get summaryRegion => 'اللغة والمنطقة';

  @override
  String get summaryLanguage => 'اللغة';

  @override
  String get summaryKeyboard => 'لوحة المفاتيح';

  @override
  String get summaryTimezone => 'المنطقة الزمنية';

  @override
  String get summaryAccount => 'الحساب';

  @override
  String get summaryUser => 'المستخدم';

  @override
  String get summaryComputer => 'اسم الحاسوب';

  @override
  String get summaryAutologin => 'تسجيل الدخول التلقائي';

  @override
  String get on => 'مفعَّل';

  @override
  String get off => 'معطَّل';

  @override
  String get summaryDisk => 'القرص';

  @override
  String get summarySoftware => 'برمجيات إضافية';

  @override
  String get summaryNoSoftware => 'لا شيء';

  @override
  String get change => 'تغيير';

  @override
  String get untouchedTitle => 'ما يبقى دون تغيير';

  @override
  String untouchedDisk(String disk) {
    return '$disk: محميّ من الكتابة أثناء التثبيت';
  }

  @override
  String get untouchedFirmware =>
      'مُدخلات الإقلاع في البرنامج الثابت لهذا الحاسوب: دون تغيير';

  @override
  String untouchedPartitions(String partitions) {
    return 'يبقى على هذا القرص: $partitions';
  }

  @override
  String get untouchedNothing => 'لا يوجد قرص آخر في هذا الحاسوب.';

  @override
  String get confirmTitle => 'يُرجى التأكيد';

  @override
  String confirmErase(String disk) {
    return 'مسح كل ما على $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'يحذف هذا نظام Windows المثبَّت على هذا القرص';

  @override
  String get confirmWindowsBootFiles =>
      'يحتوي هذا القرص على قسم نظام EFI قد يُقلع منه Windows موجود على قرص آخر. قد يمنع مسحه ذلك الـ Windows من الإقلاع';

  @override
  String confirmPartition(String partition) {
    return 'مسح القسم $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'مفتاح استرداد BitLocker الخاص بـ Windows في متناول يدي';

  @override
  String get notesTitle => 'من المفيد أن تعرف';

  @override
  String get noteBitlockerPresent =>
      'احتفظ بمفتاح استرداد BitLocker في متناول يدك. يطلبه Windows عند تغيير إعدادات البرنامج الثابت مثل الإقلاع الآمن.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'لن يظهر Windows في قائمة إقلاع $distro، لأن BitLocker لا يفتح القفل إلا عندما يشغّل البرنامج الثابت Windows مباشرة. شغّل Windows من قائمة إقلاع حاسوبك.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'أكّد أن لديك مفتاح استرداد BitLocker.';

  @override
  String get noteEraseNotConfirmed => 'أكّد أنه يجوز مسح هذا القرص.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'أكّد أنه يجوز حذف Windows الموجود على هذا القرص.';

  @override
  String get noteWindowsBootAtRisk =>
      'قد يُقلع Windows موجود على قرص آخر من قسم نظام EFI في هذا القرص. قد يمنع مسح هذا القرص ذلك الـ Windows من الإقلاع؛ أكّد أن هذا مقبول.';

  @override
  String get noteTargetMounted =>
      'فتح سطح المكتب هذا القرص. سيُغلق قبل كتابة أي شيء.';

  @override
  String get noteBiosDualboot =>
      'لا يمكن التثبيت إلى جانب Windows مع نظام BIOS التقليدي في هذا الحاسوب.';

  @override
  String get noteTargetChanged =>
      'لم يعد القرص هو الذي اخترته: صار اسمه الآن لمحرّك آخر. افحص الأقراص مجددًا.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'هذا القرص صغير جدًا على $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'يستخدم هذا القرص جدول أقسام MBR. يتطلّب التثبيت إلى جانب ما هو موجود جدول GPT.';

  @override
  String get noteExternalIsolated =>
      'لا يمكن التثبيت على قرص خارجي إلا بشكل مستقل، دون تغيير هذا الحاسوب.';

  @override
  String get noteTargetInUse => 'يستخدم النظام العامل هذا القرص.';

  @override
  String noteOther(String detail) {
    return 'لا يمكن متابعة التثبيت: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'بعض الإعدادات تحتاج إلى مراجعة: عُد إلى «$page».';
  }

  @override
  String get installButton => 'تثبيت';

  @override
  String get eraseAndInstallButton => 'مسح وتثبيت';

  @override
  String installingTitle(String distro) {
    return 'جارٍ تثبيت $distro';
  }

  @override
  String get installingSubtitle =>
      'يستغرق هذا بعض الوقت. يمكنك متابعة استخدام الحاسوب، لكن لا تطفئه.';

  @override
  String get phasePrepare => 'جارٍ تحضير القرص';

  @override
  String get phaseCopy => 'جارٍ نسخ النظام';

  @override
  String get phaseMount => 'جارٍ تحضير النظام المنسوخ';

  @override
  String get phaseConfigure => 'جارٍ ضبط اللغة ولوحة المفاتيح وحسابك';

  @override
  String get phaseExtras => 'جارٍ تثبيت البرمجيات الإضافية';

  @override
  String get phaseBootloader => 'جارٍ تثبيت محمِّل الإقلاع';

  @override
  String get phaseVerify => 'جارٍ التحقّق من الإعدادات المثبَّتة';

  @override
  String get phaseFinish => 'جارٍ التحقّق من أن الأنظمة الأخرى لم تُمسّ';

  @override
  String get phaseHelper => 'جارٍ الاتصال بالأقراص';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: '$minutes دقيقة متبقية تقريبًا',
      many: '$minutes دقيقة متبقية تقريبًا',
      few: '$minutes دقائق متبقية تقريبًا',
      two: 'دقيقتان متبقيتان تقريبًا',
      one: 'دقيقة واحدة متبقية تقريبًا',
      zero: 'أقل من دقيقة متبقية',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'أقل من دقيقة متبقية';

  @override
  String get estimating => 'جارٍ تقدير الوقت المتبقي…';

  @override
  String get cannotClose => 'لا يمكن إغلاق المثبِّت أثناء التثبيت.';

  @override
  String get slideDockTitle => 'شريط خاص بك';

  @override
  String get slideDockBody =>
      'يُبقي GDX Dock تطبيقاتك المفضّلة في متناول يدك. ثبّتها أو أعد ترتيبها أو عطّله من «الامتدادات».';

  @override
  String get slideFlathubTitle => 'آلاف التطبيقات من Flathub';

  @override
  String get slideFlathubBody =>
      'يثبّت تطبيق «البرمجيات» من Flathub، ويعمل كل تطبيق في صندوق رمل خاص به.';

  @override
  String get slidePackagesTitle => 'برمجيات من توزيعات أخرى';

  @override
  String get slidePackagesBody =>
      'يفتح ملفات ‎.deb و‎.rpm. ما لا يناسب النظام يعمل في حاوية خاصة به.';

  @override
  String get slideUpdatesTitle => 'تحديثات يمكن التراجع عنها';

  @override
  String get slideUpdatesBody =>
      'يبدأ كل تحديث بنقطة استعادة، والتحديث الذي يقطعه انقطاع الكهرباء يكتمل من تلقاء نفسه.';

  @override
  String get slideSafetyTitle => 'آمن لما هو موجود';

  @override
  String get slideSafetyBody =>
      'أثناء التثبيت تكون جميع الأقراص الأخرى محميّة من الكتابة، وبعده يتحقّق المثبِّت من أنها بقيت تمامًا كما كانت.';

  @override
  String doneTitle(String distro) {
    return 'تمّ تثبيت $distro';
  }

  @override
  String get doneBody =>
      'أوقف تشغيل الحاسوب. بعد أن ينطفئ، انزع وسيط التثبيت (ذاكرة USB أو قرص DVD)، ثم شغّله من جديد ليبدأ نظامك الجديد.';

  @override
  String get doneTpm =>
      'عند أول تشغيل تُطلب كلمة مرور القرص مرة أخرى. وبعد ذلك تفتح شريحة TPM في هذا الحاسوب قفل النظام من تلقاء نفسها.';

  @override
  String get doneIsolatedBody =>
      'أوقف تشغيل الحاسوب. بعد أن ينطفئ، انزع وسيط التثبيت الذي أقلعت منه (ذاكرة USB أو قرص DVD)، لكن لا تنزع هذا القرص. لاستخدام النظام الجديد، أقلِع حاسوبًا من هذا القرص باختياره في قائمة إقلاع الحاسوب. لم تتغيّر أقراص هذا الحاسوب الداخلية.';

  @override
  String get doneVerified =>
      'جرى التحقّق من كل إعداد، وبقيت جميع الأقراص الأخرى تمامًا كما كانت.';

  @override
  String get summarySecureBoot => 'الإقلاع الآمن';

  @override
  String summarySecureBootOn(String distro) {
    return 'يبقى مفعّلًا. عند أول تشغيل تسمح لـ $distro مرة واحدة برمز يظهر في النهاية.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'معطّل. يعمل $distro بدونه. تذكر الصفحة الأخيرة ما يجب فعله إن فعّلته يومًا.';
  }

  @override
  String get secureBootTitle => 'مرة واحدة، عند أول تشغيل';

  @override
  String secureBootQueued(String distro) {
    return 'يبقى الإقلاع الآمن مفعّلًا، لذا يبدأ Windows كما كان من قبل. عند أول تشغيل تطلب شاشة زرقاء مرة واحدة تسجيل مفتاح $distro:';
  }

  @override
  String get secureBootStepKey =>
      'عندما تظهر «Press any key to perform MOK management»، اضغط أي مفتاح.';

  @override
  String get secureBootStepEnroll => 'اختر «Enroll MOK»، ثم «Continue» و«Yes».';

  @override
  String get secureBootStepCode => 'اكتب هذا الرمز واضغط Enter:';

  @override
  String get secureBootStepReboot => 'اختر «Reboot».';

  @override
  String get secureBootWriteDown =>
      'دوّن الرمز قبل إيقاف التشغيل. فهو لا يظهر إلا هنا.';

  @override
  String get secureBootMissed =>
      'إذا ظهرت بدلًا من ذلك «Verification failed»، فاضغط Enter وتابع من «Enroll MOK».';

  @override
  String get secureBootFromDisk =>
      'الإقلاع الآمن مفعّل. عند أول تشغيل يعرض الحاسوب «Verification failed». اضغط Enter، ثم:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'اختر «Enroll key from disk»، ثم القرص والملف $file.';
  }

  @override
  String get secureBootStepConfirm => 'اختر «Continue» و«Yes»، ثم «Reboot».';

  @override
  String secureBootIsolated(String file) {
    return 'على حاسوب يعمل فيه الإقلاع الآمن، يطلب هذا القرص عند أول تشغيل له مرة واحدة تسجيل مفتاحه: بعد «Verification failed» اضغط Enter، واختر «Enroll key from disk» والملف $file في أعلى القرص.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'على أي حاسوب آخر يعمل فيه الإقلاع الآمن، يطلب هذا القرص عند أول تشغيل له مرة واحدة تسجيل مفتاحه: بعد «Verification failed» اضغط Enter، واختر «Enroll key from disk» والملف $file في أعلى القرص.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'في قائمة MokManager هو الإدخال المسمّى $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'الإقلاع الآمن معطّل على هذا الحاسوب، ويعمل $distro بدونه. إن فعّلته يومًا، يظهر عند التشغيل التالي مرة واحدة «Verification failed»: اضغط Enter، واختر «Enroll key from disk» والملف $file، ثم «Continue» و«Yes».';
  }

  @override
  String get shutDownNow => 'إيقاف التشغيل الآن';

  @override
  String get keepExploring => 'متابعة الاستكشاف';

  @override
  String get failedTitle => 'لم يكتمل التثبيت';

  @override
  String failedBody(String step) {
    return 'توقّف عند هذه الخطوة: $step. لم يعد هناك شيء موصول، ورُفعت الحماية من الكتابة عن الأقراص الأخرى.';
  }

  @override
  String get failedHelperGone =>
      'توقّف جزء المثبِّت الذي يعمل على الأقراص على نحو غير متوقَّع.';

  @override
  String get failedDetails => 'ما الذي حدث';

  @override
  String get showLog => 'إظهار السجلّ';

  @override
  String get hideLog => 'إخفاء السجلّ';

  @override
  String logPath(String path) {
    return 'السجلّ الكامل موجود في $path.';
  }

  @override
  String sizeBytes(String size) {
    return '$size بايت';
  }

  @override
  String sizeKB(String size) {
    return '$size ك.بايت';
  }

  @override
  String sizeMB(String size) {
    return '$size م.بايت';
  }

  @override
  String sizeGB(String size) {
    return '$size ج.بايت';
  }

  @override
  String sizeTB(String size) {
    return '$size ت.بايت';
  }

  @override
  String get listSeparator => '، ';

  @override
  String diskLabel(String model, String size) {
    return '$model ($size)';
  }

  @override
  String get diskUnnamed => 'قرص';
}
