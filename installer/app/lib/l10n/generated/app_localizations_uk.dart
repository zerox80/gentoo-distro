// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Ukrainian (`uk`).
class AppLocalizationsUk extends AppLocalizations {
  AppLocalizationsUk([String locale = 'uk']) : super(locale);

  @override
  String appTitle(String distro) {
    return 'Встановлення $distro';
  }

  @override
  String get sidebarSafe =>
      'На дисках нічого не зміниться, доки ви не підтвердите це на останній сторінці.';

  @override
  String get tryLive => 'Спробувати live-систему';

  @override
  String get tryLiveHint =>
      'Усе вибране збережеться. Встановлювач на панелі поверне вас сюди.';

  @override
  String get stepLanguage => 'Мова';

  @override
  String get stepKeyboard => 'Клавіатура';

  @override
  String get stepTimezone => 'Часовий пояс';

  @override
  String get stepDisk => 'Диск';

  @override
  String get stepEncryption => 'Шифрування';

  @override
  String get encryptionSubtitle =>
      'Виберіть, чи будуть ваші файли зашифровані і як система відкриватиметься під час кожного запуску.';

  @override
  String get stepSoftware => 'Програми';

  @override
  String get stepAccount => 'Обліковий запис';

  @override
  String get stepSummary => 'Підсумок';

  @override
  String get stepInstall => 'Встановлення';

  @override
  String get back => 'Назад';

  @override
  String get next => 'Далі';

  @override
  String get close => 'Закрити';

  @override
  String get retry => 'Повторити';

  @override
  String get searchClear => 'Очистити пошук';

  @override
  String get loadingTitle => 'Підготовка…';

  @override
  String get loadingBody => 'Перевіряються диски цього комп’ютера.';

  @override
  String get alreadyRunningTitle => 'Встановлювач уже запущено';

  @override
  String get alreadyRunningBody =>
      'В іншому вікні вже триває встановлення. Другий встановлювач завадив би йому, тому його не запущено. Якщо ви не можете знайти те вікно, зачекайте кілька хвилин; якщо нічого не зміниться, перезавантажте комп’ютер.';

  @override
  String get helperFailedTitle => 'Не вдалося запустити встановлювач';

  @override
  String get helperFailedBody =>
      'Частина встановлювача, що працює з дисками, не відповіла. На цьому комп’ютері нічого не змінено.';

  @override
  String welcomeTitle(String distro) {
    return 'Ласкаво просимо до $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Виберіть мову. Її використовуватимуть цей встановлювач і встановлена система.';

  @override
  String get languageSearchHint => 'Пошук мов';

  @override
  String languageNotTranslated(String language) {
    return 'Встановлювач ще не перекладено цією мовою ($language), тому його показано англійською. Встановлена система використовуватиме мову: $language.';
  }

  @override
  String noMatch(String query) {
    return 'Нічого не знайдено за запитом «$query».';
  }

  @override
  String get keyboardTitle => 'Розкладка клавіатури';

  @override
  String get keyboardSubtitle =>
      'Виберіть розкладку своєї клавіатури. Вона діє одразу — її можна перевірити нижче.';

  @override
  String get keyboardSearchHint => 'Пошук розкладок';

  @override
  String get keyboardVariants => 'Варіанти';

  @override
  String get keyboardStandard => 'Стандартна';

  @override
  String get keyboardTestLabel => 'Перевірте клавіатуру';

  @override
  String get keyboardTestHint =>
      'Наберіть кілька літер, цифр і спеціальних символів';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'Поруч із розкладкою «$layout» додається англійська (США), щоб можна було вводити імена користувачів і команди. Перемикайтеся між ними поєднанням Super+Пробіл.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Щоб друкувати цією мовою ($language), налаштовується й метод введення $engine. Перемикайтеся між ним і розкладкою поєднанням Super+Пробіл.';
  }

  @override
  String get timezoneTitle => 'Часовий пояс';

  @override
  String get timezoneSubtitle =>
      'Виберіть, де ви перебуваєте, щоб годинник показував правильний час.';

  @override
  String get timezoneSearchHint => 'Пошук міст і країн';

  @override
  String get timezoneUtc => 'Всесвітній координований час';

  @override
  String get diskTitle => 'Диск для встановлення';

  @override
  String diskSubtitle(String distro) {
    return 'Виберіть, куди буде встановлено $distro.';
  }

  @override
  String get diskInternal => 'Внутрішній';

  @override
  String get diskExternal => 'Зовнішній';

  @override
  String get diskEmpty => 'Порожній';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows із BitLocker';

  @override
  String get diskData => 'Містить дані';

  @override
  String get diskLiveMedium => 'Це носій для встановлення';

  @override
  String get diskInUse => 'Використовується запущеною системою';

  @override
  String diskTooSmall(String size) {
    return 'Замалий: потрібно щонайменше $size';
  }

  @override
  String get diskReadOnly => 'Захищений від запису';

  @override
  String get diskMbr =>
      'Таблиця розділів MBR: її вільне місце не можна використати';

  @override
  String get diskMounted =>
      'Відкритий на стільниці; його буде закрито перед встановленням';

  @override
  String get diskNoneTitle => 'Відповідного диска не знайдено';

  @override
  String diskNoneBody(String distro, String size) {
    return 'У цьому комп’ютері немає диска, на який можна встановити $distro. Під’єднайте диск обсягом щонайменше $size і пошукайте знову.';
  }

  @override
  String get diskRescan => 'Шукати знову';

  @override
  String get methodTitle => 'Як використати цей диск?';

  @override
  String get choiceIsolatedTitle => 'Використати цей зовнішній диск';

  @override
  String get choiceIsolatedEraseTitle =>
      'Стерти цей зовнішній диск і використати його';

  @override
  String get choiceIsolatedDetail =>
      'Система та її завантажувач будуть записані лише на цей диск. Внутрішні диски комп’ютера та налаштування його мікропрограми не зміняться, а диск завантажуватиметься й на інших комп’ютерах.';

  @override
  String get choiceFreeSpaceTitle => 'Встановити поруч із тим, що є';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Використовуються $size нерозподіленого місця на цьому диску. Усі наявні розділи залишаться як є.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'Замінити $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Цей розділ буде стерто; усі інші розділи збережуться.';
  }

  @override
  String get choiceUnknownContents => 'Невідомий вміст';

  @override
  String get choiceExternalKept =>
      'Поза цим диском нічого не змінюється. Щоб запустити систему, виберіть цей диск у меню завантаження комп’ютера; так можна й на інших комп’ютерах.';

  @override
  String get choiceExternalEsp =>
      'Там також створюється невеликий системний розділ EFI, з якого завантажуються комп’ютери.';

  @override
  String get choiceEraseTitle => 'Стерти весь диск';

  @override
  String choiceEraseDetail(String distro) {
    return 'Увесь вміст цього диска буде вилучено, а диск буде використано для $distro.';
  }

  @override
  String get choiceUseTitle => 'Використати весь диск';

  @override
  String get choiceUseDetail =>
      'Диск порожній, і його буде використано повністю.';

  @override
  String makeRoomHint(String size) {
    return 'Щоб встановити поруч із Windows, спершу звільніть щонайменше $size: зменште розділ Windows у «Керуванні дисками» Windows, а потім пошукайте знову.';
  }

  @override
  String get encryptTitle => 'Зашифрувати систему';

  @override
  String get encryptBody =>
      'Тоді ваші файли можна буде прочитати лише з паролем, який запитується під час кожного запуску. Вони залишаться захищеними, якщо комп’ютер загубиться або його вкрадуть.';

  @override
  String get encryptionNoneTitle => 'Не шифрувати';

  @override
  String get encryptionNoneBody =>
      'Той, у кого опиниться диск, зможе прочитати ваші файли, наприклад вийнявши його з комп’ютера.';

  @override
  String get encryptionPasswordTitle => 'З паролем під час кожного запуску';

  @override
  String get encryptNoRoom =>
      'Тут немає місця для зашифрованої системи: їй потрібно ще 2 ГіБ для окремого завантажувального розділу.';

  @override
  String get encryptPassword => 'Пароль диска';

  @override
  String get encryptRepeat => 'Повторіть пароль диска';

  @override
  String get encryptWarning =>
      'Без цього пароля ніхто більше не зможе прочитати файли, навіть ви. Запишіть його й зберігайте в надійному місці.';

  @override
  String get passphraseGenerate => 'Створити пароль із п’яти випадкових слів';

  @override
  String get passphraseGenerateAgain => 'Створити п’ять інших слів';

  @override
  String get passphraseGenerateFailed =>
      'Тут не вдалося створити пароль. Введіть власний.';

  @override
  String get passphraseGeneratedTitle => 'П’ять випадково вибраних слів';

  @override
  String get passphraseGeneratedBody =>
      'Тепер вони — пароль диска, саме так, як показано: кожне слово з великої літери, між словами дефіси й одна цифра. Запишіть їх і зберігайте в надійному місці.';

  @override
  String get passphraseQrBody =>
      'Або відскануйте цей код телефоном і збережіть слова там, наприклад у менеджері паролів. Якщо сканер запропонує шукати їх в інтернеті, не шукайте, а скопіюйте.';

  @override
  String passphraseQrApps(String android) {
    return 'Сканер із відкритим кодом, якому не потрібен інтернет: $android для Android. Камера iPhone теж читає цей код.';
  }

  @override
  String get passphraseQrLabel => 'QR-код п’яти слів';

  @override
  String get tpmUnlockTitle =>
      'Розблоковувати за допомогою TPM цього комп’ютера';

  @override
  String get tpmUnlockBody =>
      'Тоді система запускатиметься без пароля, доки Secure Boot увімкнено і під час запуску нічого не змінюється. Пароль знову запитується, якщо диск опиниться в іншому комп’ютері або під час запуску щось зміниться. Той, у кого комп’ютер, дійде до входу в систему, тож задайте для облікового запису добрий пароль.';

  @override
  String get tpmUnlockExternal =>
      'Зовнішній диск так відкриває лише один комп’ютер за раз: на іншому запитується пароль, і відтоді відкривати його буде вже той комп’ютер.';

  @override
  String get tpmUnlockAutologin => 'Автоматичний вхід лишається вимкненим.';

  @override
  String get errorPassphraseEmpty => 'Введіть пароль для диска.';

  @override
  String errorPassphraseShort(int count) {
    return 'Використайте щонайменше $count символів.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Використовуйте лише латинські літери, цифри та знаки: під час запуску клавіатура друкує латиницею.';

  @override
  String get errorPassphraseInvalid =>
      'Пароль містить символи, які неможливо набрати.';

  @override
  String get errorPassphraseMismatch => 'Паролі не збігаються.';

  @override
  String get summaryEncryption => 'Шифрування';

  @override
  String get summaryEncryptionOn =>
      'Увімкнено: пароль диска запитується під час кожного запуску';

  @override
  String get summaryEncryptionTpm =>
      'Увімкнено: розблоковує TPM цього комп’ютера; пароль запитується лише раз, під час першого запуску';

  @override
  String get recommended => 'Рекомендовано';

  @override
  String choiceShrinkTitle(String name) {
    return 'Установити поруч із $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name зберігає всі файли й стає меншим; $distro отримує звільнене місце. Пересуньте лінію, щоб поділити місце.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name зберігає $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro отримує $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Пропозиція: порівну, поки $name має місце для зростання.';
  }

  @override
  String get shareUseSuggested => 'Використати пропозицію';

  @override
  String shareSlider(String name, String distro) {
    return 'Місце для $name і для $distro';
  }

  @override
  String sizeFree(String size) {
    return 'Вільним залишиться: $size';
  }

  @override
  String sizeSlider(String distro) {
    return 'Місце для $distro';
  }

  @override
  String get sizeUseAll => 'Використати все';

  @override
  String get sizeHint =>
      'Решта місця залишиться вільною — наприклад, для власного розділу пізніше.';

  @override
  String confirmBackup(String partition) {
    return 'Я маю резервну копію важливих файлів із $partition';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'Windows на $partition не було повністю вимкнено (сплячий режим або швидкий запуск), тому його зараз не можна зменшити. Запустіть Windows, вимкніть швидкий запуск, завершіть роботу й виконайте пошук знову.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows хоче спершу перевірити $partition. Запустіть Windows двічі й виконайте пошук знову.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition надто заповнений, щоб звільнити місце для $distro.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition не можна зменшити.';
  }

  @override
  String a11yDisk(String parts) {
    return 'Диск від початку до кінця: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, залишається як є';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, новий';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Крок $number з $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Крок $number з $count: $title, виконано';
  }

  @override
  String get slidesPause => 'Призупинити показ';

  @override
  String get slidesPlay => 'Продовжити показ';

  @override
  String get diskNow => 'Зараз';

  @override
  String get diskAfter => 'Після встановлення';

  @override
  String get segFree => 'Вільне місце';

  @override
  String get segEsp => 'Системний розділ EFI';

  @override
  String get segMsr => 'Зарезервовано Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Відновлення Windows';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Підкачка';

  @override
  String get segData => 'Дані';

  @override
  String get segUnknown => 'Невідомо';

  @override
  String get segNewEsp => 'Новий системний розділ EFI';

  @override
  String get softwareTitle => 'Додаткові програми';

  @override
  String get softwareSubtitle =>
      'Встановлюються з цього носія без під’єднання до інтернету. Ці компоненти не є відкритими або захищені патентами.';

  @override
  String get extraMultimediaTitle => 'Додаткові мультимедійні формати';

  @override
  String get extraMultimediaBody =>
      'Відтворює H.264, H.265 та інші запатентовані відеоформати у вбудованому відеопрогравачі й відкриває архіви RAR. Чи можна користуватися цими форматами без ліцензії, залежить від того, де ви живете.';

  @override
  String get extraNvidiaCurrentTitle => 'Графічний драйвер NVIDIA';

  @override
  String get extraNvidiaCurrentBody =>
      'Власний драйвер NVIDIA. Його код закритий.';

  @override
  String get extraNvidia580Title => 'Графічний драйвер NVIDIA (серія 580)';

  @override
  String get extraNvidia580Body =>
      'Власний драйвер NVIDIA останньої серії, що підтримує цю старішу відеокарту. Його код закритий.';

  @override
  String driverDetected(String device) {
    return '$device: знайдено в цьому комп’ютері.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: цієї карти немає в списку карт, які підтримує NVIDIA, тому використовується відкритий драйвер.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA підтримує цю карту лише в серії драйверів $series, яка не постачається, тому використовується відкритий драйвер.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: відповідного драйвера немає на цьому носії для встановлення, тому використовується відкритий драйвер.';
  }

  @override
  String get accountTitle => 'Ваш обліковий запис';

  @override
  String get accountSubtitle =>
      'Цей обліковий запис — адміністратор: він може встановлювати програми й змінювати налаштування, підтверджуючи це своїм паролем.';

  @override
  String get fullNameLabel => 'Повне ім’я';

  @override
  String get usernameLabel => 'Ім’я користувача';

  @override
  String get usernameHelp => 'Для входу в систему та для домашньої теки.';

  @override
  String get hostnameLabel => 'Назва комп’ютера';

  @override
  String get hostnameHelp => 'Під цією назвою комп’ютер бачать інші в мережі.';

  @override
  String get passwordLabel => 'Пароль';

  @override
  String get passwordRepeatLabel => 'Повторіть пароль';

  @override
  String get passwordShow => 'Показати пароль';

  @override
  String get passwordHide => 'Сховати пароль';

  @override
  String get passwordWeak => 'Слабкий';

  @override
  String get passwordFair => 'Середній';

  @override
  String get passwordGood => 'Добрий';

  @override
  String get passwordStrong => 'Надійний';

  @override
  String get passwordWeakHint =>
      'Довший пароль або пароль із цифрами й символами важче вгадати.';

  @override
  String get capsLockOn => 'Увімкнено Caps Lock.';

  @override
  String typingWith(String layout) {
    return 'Ви друкуєте в розкладці «$layout».';
  }

  @override
  String get autologinLabel => 'Входити автоматично';

  @override
  String get autologinHelp =>
      'Стільниця запускається без запиту пароля. Тоді цим комп’ютером зможе користуватися будь-хто, хто має до нього доступ.';

  @override
  String get autologinTpmOff =>
      'Вимкнено, доки TPM розблоковує диск: інакше будь-хто, хто ввімкне комп’ютер, дістався б до ваших файлів.';

  @override
  String get errorUsernameEmpty => 'Введіть ім’я користувача.';

  @override
  String get errorUsernameInvalid =>
      'Почніть з малої латинської літери й використовуйте лише малі латинські літери, цифри, «-» і «_» — не більше 32.';

  @override
  String get errorUsernameTaken =>
      'Це ім’я вже використовує система. Виберіть інше.';

  @override
  String get errorHostnameInvalid =>
      'Використовуйте малі латинські літери, цифри й «-» — не більше 63, без «-» на початку й у кінці.';

  @override
  String get errorFullnameInvalid => 'Повне ім’я не може містити «:» чи «,».';

  @override
  String get errorPasswordEmpty => 'Введіть пароль.';

  @override
  String get errorPasswordMismatch => 'Паролі не збігаються.';

  @override
  String get summaryTitle => 'Усе готово до встановлення';

  @override
  String get summarySubtitle => 'Перевірте все ще раз. Поки нічого не змінено.';

  @override
  String get summaryRegion => 'Мова й регіон';

  @override
  String get summaryLanguage => 'Мова';

  @override
  String get summaryKeyboard => 'Клавіатура';

  @override
  String get summaryTimezone => 'Часовий пояс';

  @override
  String get summaryAccount => 'Обліковий запис';

  @override
  String get summaryUser => 'Користувач';

  @override
  String get summaryComputer => 'Назва комп’ютера';

  @override
  String get summaryAutologin => 'Автоматичний вхід';

  @override
  String get on => 'Увімк.';

  @override
  String get off => 'Вимк.';

  @override
  String get summaryDisk => 'Диск';

  @override
  String get summarySoftware => 'Додаткові програми';

  @override
  String get summaryNoSoftware => 'Немає';

  @override
  String get change => 'Змінити';

  @override
  String get untouchedTitle => 'Що залишиться недоторканим';

  @override
  String untouchedDisk(String disk) {
    return '$disk: захищений від запису під час встановлення';
  }

  @override
  String get untouchedFirmware =>
      'Записи завантаження в мікропрограмі цього комп’ютера: без змін';

  @override
  String untouchedPartitions(String partitions) {
    return 'Зберігаються на цьому диску: $partitions';
  }

  @override
  String get untouchedNothing => 'У цьому комп’ютері немає іншого диска.';

  @override
  String get confirmTitle => 'Підтвердьте';

  @override
  String confirmErase(String disk) {
    return 'Стерти все на диску $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Встановлену на цьому диску Windows буде вилучено';

  @override
  String get confirmWindowsBootFiles =>
      'На цьому диску є системний розділ EFI, з якого може завантажуватися Windows з іншого диска. Якщо його стерти, ця Windows може перестати завантажуватися';

  @override
  String confirmPartition(String partition) {
    return 'Стерти розділ $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'У мене під рукою є ключ відновлення BitLocker для Windows';

  @override
  String get notesTitle => 'Корисно знати';

  @override
  String get noteBitlockerPresent =>
      'Тримайте під рукою ключ відновлення BitLocker. Windows запитує його, коли змінюються налаштування мікропрограми, як-от Secure Boot.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows не з’явиться в меню завантаження $distro, бо BitLocker розблоковується, лише коли мікропрограма запускає Windows напряму. Запускайте Windows з меню завантаження комп’ютера.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Підтвердьте, що у вас є ключ відновлення BitLocker.';

  @override
  String get noteEraseNotConfirmed => 'Підтвердьте, що цей диск можна стерти.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Підтвердьте, що Windows на цьому диску можна вилучити.';

  @override
  String get noteWindowsBootAtRisk =>
      'Windows на іншому диску може завантажуватися із системного розділу EFI цього диска. Якщо стерти цей диск, ця Windows може перестати завантажуватися; підтвердьте, що це прийнятно.';

  @override
  String get noteTargetMounted =>
      'Стільниця відкрила цей диск. Його буде закрито, перш ніж щось буде записано.';

  @override
  String get noteBiosDualboot =>
      'Встановити поруч із Windows із традиційним BIOS цього комп’ютера неможливо.';

  @override
  String get noteTargetChanged =>
      'Це вже не вибраний диск: тепер його назву має інший накопичувач. Перевірте диски знову.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Цей диск замалий для $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'На цьому диску таблиця розділів MBR. Для встановлення поруч із тим, що є, потрібна GPT.';

  @override
  String get noteExternalIsolated =>
      'На зовнішній диск можна встановити лише автономно, не змінюючи цей комп’ютер.';

  @override
  String get noteTargetInUse => 'Цей диск використовує запущена система.';

  @override
  String noteOther(String detail) {
    return 'Встановлення не може продовжитися: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Деякі налаштування потребують уваги: поверніться на сторінку «$page».';
  }

  @override
  String get installButton => 'Встановити';

  @override
  String get eraseAndInstallButton => 'Стерти й встановити';

  @override
  String installingTitle(String distro) {
    return 'Встановлення $distro';
  }

  @override
  String get installingSubtitle =>
      'Це триватиме певний час. Комп’ютером можна користуватися, але не вимикайте його.';

  @override
  String get phasePrepare => 'Підготовка диска';

  @override
  String get phaseCopy => 'Копіювання системи';

  @override
  String get phaseMount => 'Підготовка скопійованої системи';

  @override
  String get phaseConfigure =>
      'Налаштування мови, клавіатури й облікового запису';

  @override
  String get phaseExtras => 'Встановлення додаткових програм';

  @override
  String get phaseBootloader => 'Встановлення завантажувача';

  @override
  String get phaseVerify => 'Перевірка встановлених налаштувань';

  @override
  String get phaseFinish => 'Перевірка того, що інші системи не зачеплено';

  @override
  String get phaseHelper => 'Зв’язок із дисками';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Залишилося приблизно $minutes хвилини',
      many: 'Залишилося приблизно $minutes хвилин',
      few: 'Залишилося приблизно $minutes хвилини',
      one: 'Залишилася приблизно $minutes хвилина',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Залишилося менше хвилини';

  @override
  String get estimating => 'Оцінювання часу, що залишився…';

  @override
  String get cannotClose =>
      'Встановлювач не можна закрити під час встановлення.';

  @override
  String get slideDockTitle => 'Ваша власна панель';

  @override
  String get slideDockBody =>
      'GDX Dock тримає улюблені програми під рукою. Закріплюйте їх, змінюйте порядок або вимкніть панель у «Розширеннях».';

  @override
  String get slideFlathubTitle => 'Тисячі програм із Flathub';

  @override
  String get slideFlathubBody =>
      'Програма «Програмне забезпечення» встановлює з Flathub, і кожна програма працює у власній пісочниці.';

  @override
  String get slidePackagesTitle => 'Програми з інших дистрибутивів';

  @override
  String get slidePackagesBody =>
      'Відкриває файли .deb і .rpm. Те, що не пасує системі, працює в окремому контейнері.';

  @override
  String get slideUpdatesTitle => 'Оновлення, які можна скасувати';

  @override
  String get slideUpdatesBody =>
      'Кожне оновлення починається з точки відновлення, а оновлення, перерване вимкненням живлення, завершується саме.';

  @override
  String get slideSafetyTitle => 'Безпечно для того, що вже є';

  @override
  String get slideSafetyBody =>
      'Під час встановлення всі інші диски захищені від запису, а після нього встановлювач перевіряє, що вони залишилися точно такими, як були.';

  @override
  String doneTitle(String distro) {
    return '$distro встановлено';
  }

  @override
  String get doneBody =>
      'Вимкніть комп’ютер. Коли він вимкнеться, вийміть носій для встановлення (USB-накопичувач або DVD). Потім увімкніть його: запуститься ваша нова система.';

  @override
  String get doneTpm =>
      'Під час першого запуску пароль диска буде запитано ще один раз. Після цього TPM цього комп’ютера сам розблоковуватиме систему.';

  @override
  String get doneIsolatedBody =>
      'Вимкніть комп’ютер. Коли він вимкнеться, вийміть носій для встановлення, з якого ви завантажилися (USB-накопичувач або DVD), але не цей диск. Щоб користуватися новою системою, завантажте комп’ютер із цього диска, вибравши його в меню завантаження комп’ютера. Внутрішні диски цього комп’ютера не змінено.';

  @override
  String get doneVerified =>
      'Кожне налаштування перевірено, а всі інші диски залишилися точно такими, як були.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Залишається ввімкненим. Під час першого запуску ви один раз дозволяєте $distro за допомогою коду, який буде показано наприкінці.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Вимкнено. $distro запускається й без нього. Що робити, якщо ви колись його ввімкнете, сказано на останній сторінці.';
  }

  @override
  String get secureBootTitle => 'Один раз, під час першого запуску';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot залишається ввімкненим, тож Windows запускається як раніше. Під час першого запуску синій екран один раз попросить додати ключ $distro:';
  }

  @override
  String get secureBootStepKey =>
      'Коли з’явиться «Press any key to perform MOK management», натисніть будь-яку клавішу.';

  @override
  String get secureBootStepEnroll =>
      'Виберіть «Enroll MOK», потім «Continue» і «Yes».';

  @override
  String get secureBootStepCode => 'Введіть цей код і натисніть Enter:';

  @override
  String get secureBootStepReboot => 'Виберіть «Reboot».';

  @override
  String get secureBootWriteDown =>
      'Запишіть код перед вимкненням. Він показується лише тут.';

  @override
  String get secureBootMissed =>
      'Якщо натомість комп’ютер покаже «Verification failed», натисніть Enter і продовжуйте з «Enroll MOK».';

  @override
  String get secureBootFromDisk =>
      'Secure Boot увімкнено. Під час першого запуску комп’ютер покаже «Verification failed». Натисніть Enter, потім:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Виберіть «Enroll key from disk», потім диск і файл $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Виберіть «Continue» і «Yes», потім «Reboot».';

  @override
  String secureBootIsolated(String file) {
    return 'На комп’ютері з Secure Boot цей диск під час першого запуску один раз попросить додати свій ключ: після «Verification failed» натисніть Enter, виберіть «Enroll key from disk» і файл $file у корені диска.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'На будь-якому іншому комп’ютері з Secure Boot цей диск під час першого запуску один раз попросить додати свій ключ: після «Verification failed» натисніть Enter, виберіть «Enroll key from disk» і файл $file у корені диска.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'У списку MokManager це пункт із назвою $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Secure Boot на цьому комп’ютері вимкнено, і $distro запускається без нього. Якщо ви колись його ввімкнете, під час наступного запуску один раз з’явиться «Verification failed»: натисніть Enter, виберіть «Enroll key from disk» і файл $file, потім «Continue» і «Yes».';
  }

  @override
  String get shutDownNow => 'Вимкнути зараз';

  @override
  String get keepExploring => 'Продовжити знайомство';

  @override
  String get failedTitle => 'Встановлення не завершено';

  @override
  String failedBody(String step) {
    return 'Воно зупинилося на цьому кроці: $step. Більше нічого не змонтовано, а захист від запису з інших дисків знято.';
  }

  @override
  String get failedHelperGone =>
      'Частина встановлювача, що працює з дисками, несподівано завершила роботу.';

  @override
  String get failedDetails => 'Що сталося';

  @override
  String get showLog => 'Показати журнал';

  @override
  String get hideLog => 'Сховати журнал';

  @override
  String logPath(String path) {
    return 'Повний журнал міститься в $path.';
  }

  @override
  String sizeBytes(String size) {
    return '$size Б';
  }

  @override
  String sizeKB(String size) {
    return '$size кБ';
  }

  @override
  String sizeMB(String size) {
    return '$size МБ';
  }

  @override
  String sizeGB(String size) {
    return '$size ГБ';
  }

  @override
  String sizeTB(String size) {
    return '$size ТБ';
  }

  @override
  String get listSeparator => ', ';

  @override
  String diskLabel(String model, String size) {
    return '$model ($size)';
  }

  @override
  String get diskUnnamed => 'Диск';
}
