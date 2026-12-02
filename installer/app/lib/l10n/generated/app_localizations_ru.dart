// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Russian (`ru`).
class AppLocalizationsRu extends AppLocalizations {
  AppLocalizationsRu([String locale = 'ru']) : super(locale);

  @override
  String appTitle(String distro) {
    return 'Установка $distro';
  }

  @override
  String get sidebarSafe =>
      'На дисках ничего не изменится, пока вы не подтвердите это на последней странице.';

  @override
  String get tryLive => 'Попробовать live-систему';

  @override
  String get tryLiveHint =>
      'Всё выбранное сохранится. Установщик на панели вернёт вас сюда.';

  @override
  String get stepLanguage => 'Язык';

  @override
  String get stepKeyboard => 'Клавиатура';

  @override
  String get stepTimezone => 'Часовой пояс';

  @override
  String get stepDisk => 'Диск';

  @override
  String get stepEncryption => 'Шифрование';

  @override
  String get encryptionSubtitle =>
      'Выберите, будут ли ваши файлы зашифрованы и как система будет открываться при каждом запуске.';

  @override
  String get stepSoftware => 'Программы';

  @override
  String get stepAccount => 'Учётная запись';

  @override
  String get stepSummary => 'Сводка';

  @override
  String get stepInstall => 'Установка';

  @override
  String get back => 'Назад';

  @override
  String get next => 'Далее';

  @override
  String get close => 'Закрыть';

  @override
  String get retry => 'Повторить';

  @override
  String get searchClear => 'Очистить поиск';

  @override
  String get loadingTitle => 'Подготовка…';

  @override
  String get loadingBody => 'Проверяются диски этого компьютера.';

  @override
  String get alreadyRunningTitle => 'Установщик уже запущен';

  @override
  String get alreadyRunningBody =>
      'В другом окне уже идёт установка. Второй установщик помешал бы ей, поэтому он не запущен. Если вы не можете найти то окно, подождите несколько минут; если ничего не изменится, перезагрузите компьютер.';

  @override
  String get helperFailedTitle => 'Не удалось запустить установщик';

  @override
  String get helperFailedBody =>
      'Часть установщика, которая работает с дисками, не ответила. На этом компьютере ничего не изменено.';

  @override
  String welcomeTitle(String distro) {
    return 'Добро пожаловать в $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Выберите язык. Он будет использоваться в установщике и в установленной системе.';

  @override
  String get languageSearchHint => 'Поиск языков';

  @override
  String languageNotTranslated(String language) {
    return 'Установщик ещё не переведён на этот язык ($language), поэтому показан на английском. Установленная система будет использовать язык: $language.';
  }

  @override
  String noMatch(String query) {
    return 'Ничего не найдено по запросу «$query».';
  }

  @override
  String get keyboardTitle => 'Раскладка клавиатуры';

  @override
  String get keyboardSubtitle =>
      'Выберите раскладку своей клавиатуры. Она начинает действовать сразу — её можно проверить ниже.';

  @override
  String get keyboardSearchHint => 'Поиск раскладок';

  @override
  String get keyboardVariants => 'Варианты';

  @override
  String get keyboardStandard => 'Стандартная';

  @override
  String get keyboardTestLabel => 'Проверьте клавиатуру';

  @override
  String get keyboardTestHint =>
      'Наберите несколько букв, цифр и специальных символов';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'Рядом с раскладкой «$layout» добавляется английская (США), чтобы можно было вводить имена пользователей и команды. Переключайтесь между ними сочетанием Super+Пробел.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Чтобы печатать на этом языке ($language), настраивается и метод ввода $engine. Переключайтесь между ним и раскладкой сочетанием Super+Пробел.';
  }

  @override
  String get timezoneTitle => 'Часовой пояс';

  @override
  String get timezoneSubtitle =>
      'Выберите, где вы находитесь, чтобы часы показывали правильное время.';

  @override
  String get timezoneSearchHint => 'Поиск городов и стран';

  @override
  String get timezoneUtc => 'Всемирное координированное время';

  @override
  String get diskTitle => 'Диск для установки';

  @override
  String diskSubtitle(String distro) {
    return 'Выберите, куда будет установлена система $distro.';
  }

  @override
  String get diskInternal => 'Внутренний';

  @override
  String get diskExternal => 'Внешний';

  @override
  String get diskEmpty => 'Пустой';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows с BitLocker';

  @override
  String get diskData => 'Содержит данные';

  @override
  String get diskLiveMedium => 'Это установочный носитель';

  @override
  String get diskInUse => 'Используется работающей системой';

  @override
  String diskTooSmall(String size) {
    return 'Слишком мал: нужно не менее $size';
  }

  @override
  String get diskReadOnly => 'Защищён от записи';

  @override
  String get diskMbr =>
      'Таблица разделов MBR: её свободное место нельзя использовать';

  @override
  String get diskMounted =>
      'Открыт на рабочем столе; будет закрыт перед установкой';

  @override
  String get diskNoneTitle => 'Подходящий диск не найден';

  @override
  String diskNoneBody(String distro, String size) {
    return 'В этом компьютере нет диска, на который можно установить $distro. Подключите диск объёмом не менее $size и повторите поиск.';
  }

  @override
  String get diskRescan => 'Искать снова';

  @override
  String get methodTitle => 'Как использовать этот диск?';

  @override
  String get choiceIsolatedTitle => 'Использовать этот внешний диск';

  @override
  String get choiceIsolatedEraseTitle =>
      'Стереть этот внешний диск и использовать его';

  @override
  String get choiceIsolatedDetail =>
      'Система и её загрузчик будут записаны только на этот диск. Внутренние диски компьютера и настройки его прошивки не изменятся, а диск будет загружаться и на других компьютерах.';

  @override
  String get choiceFreeSpaceTitle => 'Установить рядом с тем, что есть';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Используются $size нераспределённого места на этом диске. Все существующие разделы останутся как есть.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'Заменить $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Этот раздел будет стёрт; все остальные разделы сохранятся.';
  }

  @override
  String get choiceUnknownContents => 'Неизвестное содержимое';

  @override
  String get choiceExternalKept =>
      'За пределами этого диска ничего не меняется. Чтобы запустить систему, выберите этот диск в меню загрузки компьютера; так можно и на других компьютерах.';

  @override
  String get choiceExternalEsp =>
      'Там также создаётся небольшой системный раздел EFI, с которого загружаются компьютеры.';

  @override
  String get choiceEraseTitle => 'Стереть весь диск';

  @override
  String choiceEraseDetail(String distro) {
    return 'Всё содержимое этого диска будет удалено, а диск будет использован для $distro.';
  }

  @override
  String get choiceUseTitle => 'Использовать весь диск';

  @override
  String get choiceUseDetail => 'Диск пуст и будет использован полностью.';

  @override
  String makeRoomHint(String size) {
    return 'Чтобы установить рядом с Windows, сначала освободите не менее $size: уменьшите раздел Windows в «Управлении дисками» Windows, затем повторите поиск.';
  }

  @override
  String get encryptTitle => 'Зашифровать систему';

  @override
  String get encryptBody =>
      'Тогда ваши файлы можно будет прочитать только с паролем, который запрашивается при каждом запуске. Они останутся защищены, если компьютер потеряют или украдут.';

  @override
  String get encryptionNoneTitle => 'Не шифровать';

  @override
  String get encryptionNoneBody =>
      'Тот, у кого окажется диск, сможет прочитать ваши файлы, например вынув его из компьютера.';

  @override
  String get encryptionPasswordTitle => 'С паролем при каждом запуске';

  @override
  String get encryptNoRoom =>
      'Здесь нет места для зашифрованной системы: ей нужно ещё 2 ГиБ для отдельного загрузочного раздела.';

  @override
  String get encryptPassword => 'Пароль диска';

  @override
  String get encryptRepeat => 'Повторите пароль диска';

  @override
  String get encryptWarning =>
      'Без этого пароля никто больше не сможет прочитать файлы, даже вы. Запишите его и храните в надёжном месте.';

  @override
  String get passphraseGenerate => 'Создать пароль из пяти случайных слов';

  @override
  String get passphraseGenerateAgain => 'Создать пять других слов';

  @override
  String get passphraseGenerateFailed =>
      'Здесь не удалось создать пароль. Введите свой.';

  @override
  String get passphraseGeneratedTitle => 'Пять случайно выбранных слов';

  @override
  String get passphraseGeneratedBody =>
      'Теперь они — пароль диска, в точности как показано: каждое слово с заглавной буквы, между словами дефисы и одна цифра. Запишите их и храните в надёжном месте.';

  @override
  String get passphraseQrBody =>
      'Или отсканируйте этот код телефоном и сохраните слова там, например в менеджере паролей. Если сканер предложит искать их в интернете, не ищите, а скопируйте.';

  @override
  String passphraseQrApps(String android) {
    return 'Сканер с открытым исходным кодом, которому не нужен интернет: $android для Android. Камера iPhone тоже читает этот код.';
  }

  @override
  String get passphraseQrLabel => 'QR-код пяти слов';

  @override
  String get tpmUnlockTitle => 'Разблокировать с помощью TPM этого компьютера';

  @override
  String get tpmUnlockBody =>
      'Тогда система будет запускаться без пароля, пока Secure Boot включён и при запуске ничего не меняется. Пароль снова запрашивается, если диск окажется в другом компьютере или при запуске что-то изменится. Тот, у кого компьютер, дойдёт до входа в систему, поэтому задайте для учётной записи хороший пароль.';

  @override
  String get tpmUnlockExternal =>
      'Внешний диск так открывает только один компьютер за раз: на другом запрашивается пароль, и с этого момента открывать его будет уже тот компьютер.';

  @override
  String get tpmUnlockAutologin => 'Автоматический вход остаётся выключенным.';

  @override
  String get errorPassphraseEmpty => 'Введите пароль для диска.';

  @override
  String errorPassphraseShort(int count) {
    return 'Используйте не менее $count символов.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Используйте только латинские буквы, цифры и знаки: при запуске клавиатура печатает латиницей.';

  @override
  String get errorPassphraseInvalid =>
      'Пароль содержит символы, которые нельзя набрать.';

  @override
  String get errorPassphraseMismatch => 'Пароли не совпадают.';

  @override
  String get summaryEncryption => 'Шифрование';

  @override
  String get summaryEncryptionOn =>
      'Включено: пароль диска запрашивается при каждом запуске';

  @override
  String get summaryEncryptionTpm =>
      'Включено: разблокирует TPM этого компьютера; пароль запрашивается один раз, при первом запуске';

  @override
  String get recommended => 'Рекомендуется';

  @override
  String choiceShrinkTitle(String name) {
    return 'Установить рядом с $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name сохраняет все файлы и становится меньше; $distro получает освободившееся место. Передвиньте линию, чтобы разделить место.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name сохраняет $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro получает $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Предложение: поровну, пока у $name остаётся место для роста.';
  }

  @override
  String get shareUseSuggested => 'Использовать предложение';

  @override
  String shareSlider(String name, String distro) {
    return 'Место для $name и для $distro';
  }

  @override
  String sizeFree(String size) {
    return 'Свободно останется: $size';
  }

  @override
  String sizeSlider(String distro) {
    return 'Место для $distro';
  }

  @override
  String get sizeUseAll => 'Использовать всё';

  @override
  String get sizeHint =>
      'Оставшееся место будет свободным — например, для своего раздела позже.';

  @override
  String confirmBackup(String partition) {
    return 'У меня есть резервная копия важных файлов с $partition';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'Windows на $partition не был полностью выключен (гибернация или быстрый запуск), поэтому его сейчас нельзя уменьшить. Запустите Windows, отключите быстрый запуск, выключите компьютер и выполните поиск снова.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows хочет сначала проверить $partition. Запустите Windows дважды и выполните поиск снова.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition слишком заполнен, чтобы освободить место для $distro.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition нельзя уменьшить.';
  }

  @override
  String a11yDisk(String parts) {
    return 'Диск от начала до конца: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, остаётся как есть';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, новый';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Шаг $number из $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Шаг $number из $count: $title, выполнен';
  }

  @override
  String get slidesPause => 'Приостановить показ';

  @override
  String get slidesPlay => 'Продолжить показ';

  @override
  String get diskNow => 'Сейчас';

  @override
  String get diskAfter => 'После установки';

  @override
  String get segFree => 'Свободное место';

  @override
  String get segEsp => 'Системный раздел EFI';

  @override
  String get segMsr => 'Зарезервировано Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Восстановление Windows';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Подкачка';

  @override
  String get segData => 'Данные';

  @override
  String get segUnknown => 'Неизвестно';

  @override
  String get segNewEsp => 'Новый системный раздел EFI';

  @override
  String get softwareTitle => 'Дополнительные программы';

  @override
  String get softwareSubtitle =>
      'Устанавливаются с этого носителя без подключения к интернету. Эти компоненты не являются открытыми или защищены патентами.';

  @override
  String get extraMultimediaTitle => 'Дополнительные мультимедийные форматы';

  @override
  String get extraMultimediaBody =>
      'Воспроизводит H.264, H.265 и другие запатентованные видеоформаты во встроенном видеопроигрывателе и открывает архивы RAR. Можно ли использовать эти форматы без лицензии, зависит от того, где вы живёте.';

  @override
  String get extraNvidiaCurrentTitle => 'Графический драйвер NVIDIA';

  @override
  String get extraNvidiaCurrentBody =>
      'Собственный драйвер NVIDIA. Его код закрыт.';

  @override
  String get extraNvidia580Title => 'Графический драйвер NVIDIA (серия 580)';

  @override
  String get extraNvidia580Body =>
      'Собственный драйвер NVIDIA последней серии, поддерживающей эту старую видеокарту. Его код закрыт.';

  @override
  String driverDetected(String device) {
    return '$device: найдена в этом компьютере.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: этой карты нет в списке карт, поддерживаемых NVIDIA, поэтому используется открытый драйвер.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA поддерживает эту карту только в серии драйверов $series, которая не поставляется, поэтому используется открытый драйвер.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: подходящего драйвера нет на этом установочном носителе, поэтому используется открытый драйвер.';
  }

  @override
  String get accountTitle => 'Ваша учётная запись';

  @override
  String get accountSubtitle =>
      'Эта учётная запись — администратор: она может устанавливать программы и менять настройки, подтверждая это своим паролем.';

  @override
  String get fullNameLabel => 'Полное имя';

  @override
  String get usernameLabel => 'Имя пользователя';

  @override
  String get usernameHelp => 'Для входа в систему и для домашней папки.';

  @override
  String get hostnameLabel => 'Имя компьютера';

  @override
  String get hostnameHelp => 'Под этим именем компьютер виден другим в сети.';

  @override
  String get passwordLabel => 'Пароль';

  @override
  String get passwordRepeatLabel => 'Повторите пароль';

  @override
  String get passwordShow => 'Показать пароль';

  @override
  String get passwordHide => 'Скрыть пароль';

  @override
  String get passwordWeak => 'Слабый';

  @override
  String get passwordFair => 'Средний';

  @override
  String get passwordGood => 'Хороший';

  @override
  String get passwordStrong => 'Надёжный';

  @override
  String get passwordWeakHint =>
      'Более длинный пароль или пароль с цифрами и символами сложнее подобрать.';

  @override
  String get capsLockOn => 'Включён Caps Lock.';

  @override
  String typingWith(String layout) {
    return 'Вы печатаете в раскладке «$layout».';
  }

  @override
  String get autologinLabel => 'Входить автоматически';

  @override
  String get autologinHelp =>
      'Рабочий стол запускается без запроса пароля. Тогда этим компьютером сможет пользоваться любой, у кого есть к нему доступ.';

  @override
  String get autologinTpmOff =>
      'Выключено, пока TPM разблокирует диск: иначе любой, кто включит компьютер, получил бы доступ к вашим файлам.';

  @override
  String get errorUsernameEmpty => 'Введите имя пользователя.';

  @override
  String get errorUsernameInvalid =>
      'Начните со строчной латинской буквы и используйте только строчные латинские буквы, цифры, «-» и «_» — не больше 32.';

  @override
  String get errorUsernameTaken =>
      'Это имя уже используется системой. Выберите другое.';

  @override
  String get errorHostnameInvalid =>
      'Используйте строчные латинские буквы, цифры и «-» — не больше 63, без «-» в начале и в конце.';

  @override
  String get errorFullnameInvalid =>
      'Полное имя не должно содержать «:» и «,».';

  @override
  String get errorPasswordEmpty => 'Введите пароль.';

  @override
  String get errorPasswordMismatch => 'Пароли не совпадают.';

  @override
  String get summaryTitle => 'Всё готово к установке';

  @override
  String get summarySubtitle =>
      'Проверьте всё ещё раз. Пока ничего не изменено.';

  @override
  String get summaryRegion => 'Язык и регион';

  @override
  String get summaryLanguage => 'Язык';

  @override
  String get summaryKeyboard => 'Клавиатура';

  @override
  String get summaryTimezone => 'Часовой пояс';

  @override
  String get summaryAccount => 'Учётная запись';

  @override
  String get summaryUser => 'Пользователь';

  @override
  String get summaryComputer => 'Имя компьютера';

  @override
  String get summaryAutologin => 'Автоматический вход';

  @override
  String get on => 'Вкл.';

  @override
  String get off => 'Выкл.';

  @override
  String get summaryDisk => 'Диск';

  @override
  String get summarySoftware => 'Дополнительные программы';

  @override
  String get summaryNoSoftware => 'Нет';

  @override
  String get change => 'Изменить';

  @override
  String get untouchedTitle => 'Что останется нетронутым';

  @override
  String untouchedDisk(String disk) {
    return '$disk: защищён от записи во время установки';
  }

  @override
  String get untouchedFirmware =>
      'Записи загрузки в прошивке этого компьютера: без изменений';

  @override
  String untouchedPartitions(String partitions) {
    return 'Сохраняются на этом диске: $partitions';
  }

  @override
  String get untouchedNothing => 'В этом компьютере нет другого диска.';

  @override
  String get confirmTitle => 'Подтвердите';

  @override
  String confirmErase(String disk) {
    return 'Стереть всё на диске $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Установленная на этом диске Windows будет удалена';

  @override
  String get confirmWindowsBootFiles =>
      'На этом диске есть системный раздел EFI, с которого может загружаться Windows с другого диска. Если стереть его, эта Windows может перестать загружаться';

  @override
  String confirmPartition(String partition) {
    return 'Стереть раздел $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'У меня под рукой есть ключ восстановления BitLocker для Windows';

  @override
  String get notesTitle => 'Полезно знать';

  @override
  String get noteBitlockerPresent =>
      'Держите под рукой ключ восстановления BitLocker. Windows запрашивает его, когда меняются настройки прошивки, например Secure Boot.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows не появится в меню загрузки $distro, потому что BitLocker разблокируется, только когда прошивка запускает Windows напрямую. Запускайте Windows из меню загрузки компьютера.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Подтвердите, что у вас есть ключ восстановления BitLocker.';

  @override
  String get noteEraseNotConfirmed =>
      'Подтвердите, что этот диск можно стереть.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Подтвердите, что Windows на этом диске можно удалить.';

  @override
  String get noteWindowsBootAtRisk =>
      'Windows на другом диске может загружаться с системного раздела EFI этого диска. Если стереть этот диск, эта Windows может перестать загружаться; подтвердите, что это допустимо.';

  @override
  String get noteTargetMounted =>
      'Рабочий стол открыл этот диск. Он будет закрыт до того, как что-либо будет записано.';

  @override
  String get noteBiosDualboot =>
      'Установить рядом с Windows с традиционным BIOS этого компьютера невозможно.';

  @override
  String get noteTargetChanged =>
      'Это уже не выбранный диск: теперь его имя носит другой накопитель. Проверьте диски снова.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Этот диск слишком мал для $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'На этом диске таблица разделов MBR. Для установки рядом с тем, что есть, нужна GPT.';

  @override
  String get noteExternalIsolated =>
      'На внешний диск можно установить только автономно, не меняя этот компьютер.';

  @override
  String get noteTargetInUse => 'Этот диск используется работающей системой.';

  @override
  String noteOther(String detail) {
    return 'Установку нельзя продолжить: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Некоторые настройки нужно проверить: вернитесь на страницу «$page».';
  }

  @override
  String get installButton => 'Установить';

  @override
  String get eraseAndInstallButton => 'Стереть и установить';

  @override
  String installingTitle(String distro) {
    return 'Установка $distro';
  }

  @override
  String get installingSubtitle =>
      'Это займёт некоторое время. Компьютером можно пользоваться, но не выключайте его.';

  @override
  String get phasePrepare => 'Подготовка диска';

  @override
  String get phaseCopy => 'Копирование системы';

  @override
  String get phaseMount => 'Подготовка скопированной системы';

  @override
  String get phaseConfigure => 'Настройка языка, клавиатуры и учётной записи';

  @override
  String get phaseExtras => 'Установка дополнительных программ';

  @override
  String get phaseBootloader => 'Установка загрузчика';

  @override
  String get phaseVerify => 'Проверка установленных настроек';

  @override
  String get phaseFinish => 'Проверка того, что другие системы не затронуты';

  @override
  String get phaseHelper => 'Связь с дисками';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Осталось примерно $minutes минуты',
      many: 'Осталось примерно $minutes минут',
      few: 'Осталось примерно $minutes минуты',
      one: 'Осталась примерно $minutes минута',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Осталось меньше минуты';

  @override
  String get estimating => 'Оценка оставшегося времени…';

  @override
  String get cannotClose => 'Установщик нельзя закрыть во время установки.';

  @override
  String get slideDockTitle => 'Ваша собственная панель';

  @override
  String get slideDockBody =>
      'GDX Dock держит любимые приложения под рукой. Закрепляйте их, меняйте порядок или выключите панель в «Расширениях».';

  @override
  String get slideFlathubTitle => 'Тысячи приложений из Flathub';

  @override
  String get slideFlathubBody =>
      'Приложение «Программы» устанавливает из Flathub, и каждое приложение работает в своей песочнице.';

  @override
  String get slidePackagesTitle => 'Программы из других дистрибутивов';

  @override
  String get slidePackagesBody =>
      'Открывает файлы .deb и .rpm. То, что не подходит системе, работает в отдельном контейнере.';

  @override
  String get slideUpdatesTitle => 'Обновления, которые можно отменить';

  @override
  String get slideUpdatesBody =>
      'Каждое обновление начинается с точки восстановления, а обновление, прерванное отключением питания, завершается само.';

  @override
  String get slideSafetyTitle => 'Безопасно для того, что уже есть';

  @override
  String get slideSafetyBody =>
      'Во время установки все остальные диски защищены от записи, а после неё установщик проверяет, что они остались в точности такими, как были.';

  @override
  String doneTitle(String distro) {
    return '$distro установлена';
  }

  @override
  String get doneBody =>
      'Выключите компьютер. Когда он выключится, извлеките установочный носитель (USB-накопитель или DVD). Затем включите его: запустится ваша новая система.';

  @override
  String get doneTpm =>
      'При первом запуске пароль диска будет запрошен ещё один раз. После этого TPM этого компьютера сам разблокирует систему.';

  @override
  String get doneIsolatedBody =>
      'Выключите компьютер. Когда он выключится, извлеките установочный носитель, с которого вы загрузились (USB-накопитель или DVD), но не этот диск. Чтобы пользоваться новой системой, загрузите компьютер с этого диска, выбрав его в меню загрузки компьютера. Внутренние диски этого компьютера не изменены.';

  @override
  String get doneVerified =>
      'Каждая настройка проверена, а все остальные диски остались в точности такими, как были.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Остаётся включённым. При первом запуске вы один раз разрешаете $distro с помощью кода, который будет показан в конце.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Выключен. $distro запускается и без него. Что делать, если вы когда-нибудь его включите, сказано на последней странице.';
  }

  @override
  String get secureBootTitle => 'Один раз, при первом запуске';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot остаётся включённым, поэтому Windows запускается как прежде. При первом запуске синий экран один раз попросит добавить ключ $distro:';
  }

  @override
  String get secureBootStepKey =>
      'Когда появится «Press any key to perform MOK management», нажмите любую клавишу.';

  @override
  String get secureBootStepEnroll =>
      'Выберите «Enroll MOK», затем «Continue» и «Yes».';

  @override
  String get secureBootStepCode => 'Введите этот код и нажмите Enter:';

  @override
  String get secureBootStepReboot => 'Выберите «Reboot».';

  @override
  String get secureBootWriteDown =>
      'Запишите код перед выключением. Он показывается только здесь.';

  @override
  String get secureBootMissed =>
      'Если вместо этого компьютер покажет «Verification failed», нажмите Enter и продолжайте с «Enroll MOK».';

  @override
  String get secureBootFromDisk =>
      'Secure Boot включён. При первом запуске компьютер покажет «Verification failed». Нажмите Enter, затем:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Выберите «Enroll key from disk», затем диск и файл $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Выберите «Continue» и «Yes», затем «Reboot».';

  @override
  String secureBootIsolated(String file) {
    return 'На компьютере с Secure Boot этот диск при первом запуске один раз попросит добавить свой ключ: после «Verification failed» нажмите Enter, выберите «Enroll key from disk» и файл $file в корне диска.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'На любом другом компьютере с Secure Boot этот диск при первом запуске один раз попросит добавить свой ключ: после «Verification failed» нажмите Enter, выберите «Enroll key from disk» и файл $file в корне диска.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'В списке MokManager это пункт с именем $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Secure Boot на этом компьютере выключен, и $distro запускается без него. Если вы когда-нибудь его включите, при следующем запуске один раз появится «Verification failed»: нажмите Enter, выберите «Enroll key from disk» и файл $file, затем «Continue» и «Yes».';
  }

  @override
  String get shutDownNow => 'Выключить сейчас';

  @override
  String get keepExploring => 'Продолжить знакомство';

  @override
  String get failedTitle => 'Установка не завершена';

  @override
  String failedBody(String step) {
    return 'Она остановилась на этом шаге: $step. Больше ничего не смонтировано, а защита от записи с других дисков снята.';
  }

  @override
  String get failedHelperGone =>
      'Часть установщика, которая работает с дисками, неожиданно завершила работу.';

  @override
  String get failedDetails => 'Что произошло';

  @override
  String get showLog => 'Показать журнал';

  @override
  String get hideLog => 'Скрыть журнал';

  @override
  String logPath(String path) {
    return 'Полный журнал находится в $path.';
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
