// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Polish (`pl`).
class AppLocalizationsPl extends AppLocalizations {
  AppLocalizationsPl([String locale = 'pl']) : super(locale);

  @override
  String appTitle(String distro) {
    return 'Instalacja systemu $distro';
  }

  @override
  String get sidebarSafe =>
      'Nic na dyskach się nie zmieni, dopóki nie potwierdzisz tego na ostatniej stronie.';

  @override
  String get tryLive => 'Wypróbuj system live';

  @override
  String get tryLiveHint =>
      'Wszystko, co wybrano, zostanie zachowane. Instalator w doku przeniesie cię z powrotem.';

  @override
  String get stepLanguage => 'Język';

  @override
  String get stepKeyboard => 'Klawiatura';

  @override
  String get stepTimezone => 'Strefa czasowa';

  @override
  String get stepDisk => 'Dysk';

  @override
  String get stepEncryption => 'Szyfrowanie';

  @override
  String get encryptionSubtitle =>
      'Wybierz, czy twoje pliki mają być zaszyfrowane i jak system ma być otwierany przy każdym uruchomieniu.';

  @override
  String get stepSoftware => 'Oprogramowanie';

  @override
  String get stepAccount => 'Konto';

  @override
  String get stepSummary => 'Podsumowanie';

  @override
  String get stepInstall => 'Instalacja';

  @override
  String get back => 'Wstecz';

  @override
  String get next => 'Dalej';

  @override
  String get close => 'Zamknij';

  @override
  String get retry => 'Spróbuj ponownie';

  @override
  String get searchClear => 'Wyczyść wyszukiwanie';

  @override
  String get loadingTitle => 'Przygotowywanie…';

  @override
  String get loadingBody => 'Sprawdzanie dysków tego komputera.';

  @override
  String get alreadyRunningTitle => 'Instalator jest już uruchomiony';

  @override
  String get alreadyRunningBody =>
      'W innym oknie trwa już instalacja. Drugi instalator by jej przeszkadzał, więc nie został uruchomiony. Jeśli nie możesz znaleźć tego okna, odczekaj kilka minut; jeśli nic się nie zmieni, uruchom komputer ponownie.';

  @override
  String get helperFailedTitle => 'Nie udało się uruchomić instalatora';

  @override
  String get helperFailedBody =>
      'Część instalatora, która pracuje z dyskami, nie odpowiedziała. Na tym komputerze nic nie zostało zmienione.';

  @override
  String welcomeTitle(String distro) {
    return 'Witaj w systemie $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Wybierz język. Będzie używany w tym instalatorze i w zainstalowanym systemie.';

  @override
  String get languageSearchHint => 'Szukaj języków';

  @override
  String languageNotTranslated(String language) {
    return 'Ten instalator nie został jeszcze przetłumaczony na język: $language, dlatego jest wyświetlany po angielsku. Zainstalowany system będzie używał języka: $language.';
  }

  @override
  String noMatch(String query) {
    return 'Nic nie pasuje do „$query”.';
  }

  @override
  String get keyboardTitle => 'Układ klawiatury';

  @override
  String get keyboardSubtitle =>
      'Wybierz układ swojej klawiatury. Działa od razu, więc możesz go wypróbować poniżej.';

  @override
  String get keyboardSearchHint => 'Szukaj układów klawiatury';

  @override
  String get keyboardVariants => 'Warianty';

  @override
  String get keyboardStandard => 'Standardowy';

  @override
  String get keyboardTestLabel => 'Wypróbuj klawiaturę';

  @override
  String get keyboardTestHint => 'Wpisz kilka liter, cyfr i znaków specjalnych';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'Obok układu $layout dodawany jest angielski (USA), aby można było wpisywać nazwy użytkowników i polecenia. Przełączaj między nimi skrótem Super+Spacja.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Aby pisać w języku: $language, konfigurowana jest też metoda wprowadzania $engine. Przełączaj między nią a układem skrótem Super+Spacja.';
  }

  @override
  String get timezoneTitle => 'Strefa czasowa';

  @override
  String get timezoneSubtitle =>
      'Wybierz, gdzie jesteś, aby zegar pokazywał właściwą godzinę.';

  @override
  String get timezoneSearchHint => 'Szukaj miast i krajów';

  @override
  String get timezoneUtc => 'Uniwersalny czas koordynowany';

  @override
  String get diskTitle => 'Dysk instalacyjny';

  @override
  String diskSubtitle(String distro) {
    return 'Wybierz, gdzie ma zostać zainstalowany system $distro.';
  }

  @override
  String get diskInternal => 'Wewnętrzny';

  @override
  String get diskExternal => 'Zewnętrzny';

  @override
  String get diskEmpty => 'Pusty';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows z funkcją BitLocker';

  @override
  String get diskData => 'Zawiera dane';

  @override
  String get diskLiveMedium => 'To jest nośnik instalacyjny';

  @override
  String get diskInUse => 'Używany przez działający system';

  @override
  String diskTooSmall(String size) {
    return 'Za mały: potrzeba co najmniej $size';
  }

  @override
  String get diskReadOnly => 'Zabezpieczony przed zapisem';

  @override
  String get diskMbr =>
      'Tablica partycji MBR: jej wolnego miejsca nie można użyć';

  @override
  String get diskMounted =>
      'Otwarty na pulpicie; zostanie zamknięty przed instalacją';

  @override
  String get diskNoneTitle => 'Nie znaleziono odpowiedniego dysku';

  @override
  String diskNoneBody(String distro, String size) {
    return 'W tym komputerze nie ma dysku, na którym można zainstalować system $distro. Podłącz dysk o pojemności co najmniej $size i wyszukaj ponownie.';
  }

  @override
  String get diskRescan => 'Szukaj ponownie';

  @override
  String get methodTitle => 'Jak użyć tego dysku?';

  @override
  String get choiceIsolatedTitle => 'Użyj tego dysku zewnętrznego';

  @override
  String get choiceIsolatedEraseTitle => 'Wymaż ten dysk zewnętrzny i użyj go';

  @override
  String get choiceIsolatedDetail =>
      'System i jego program rozruchowy trafią tylko na ten dysk. Dyski wewnątrz komputera i ustawienia jego oprogramowania układowego nie zostaną zmienione, a dysk uruchomi się także na innych komputerach.';

  @override
  String get choiceFreeSpaceTitle => 'Zainstaluj obok tego, co już jest';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Używa $size nieprzydzielonego miejsca na tym dysku. Wszystkie istniejące partycje pozostaną bez zmian.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'Zastąp $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Ta partycja zostanie wymazana; wszystkie pozostałe zostaną zachowane.';
  }

  @override
  String get choiceUnknownContents => 'Nieznana zawartość';

  @override
  String get choiceExternalKept =>
      'Poza tym dyskiem nic nie zostanie zmienione. Aby uruchomić system, wybierz ten dysk w menu rozruchowym komputera; działa to także na innych komputerach.';

  @override
  String get choiceExternalEsp =>
      'Powstanie tam też mała partycja systemowa EFI, z której uruchamiają się komputery.';

  @override
  String get choiceEraseTitle => 'Wymaż cały dysk';

  @override
  String choiceEraseDetail(String distro) {
    return 'Wszystko na tym dysku zostanie usunięte, a dysk zostanie użyty dla systemu $distro.';
  }

  @override
  String get choiceUseTitle => 'Użyj całego dysku';

  @override
  String get choiceUseDetail => 'Dysk jest pusty i zostanie użyty w całości.';

  @override
  String makeRoomHint(String size) {
    return 'Aby zainstalować obok systemu Windows, najpierw zwolnij co najmniej $size: zmniejsz partycję Windows narzędziem Zarządzanie dyskami w systemie Windows, a potem wyszukaj ponownie.';
  }

  @override
  String get encryptTitle => 'Zaszyfruj system';

  @override
  String get encryptBody =>
      'Pliki będzie można wtedy odczytać tylko za pomocą hasła, o które system pyta przy każdym uruchomieniu. Pozostają bezpieczne, jeśli komputer zginie lub zostanie skradziony.';

  @override
  String get encryptionNoneTitle => 'Nie szyfruj';

  @override
  String get encryptionNoneBody =>
      'Kto ma dysk, może odczytać Twoje pliki, na przykład po wyjęciu go z komputera.';

  @override
  String get encryptionPasswordTitle => 'Z hasłem przy każdym uruchomieniu';

  @override
  String get encryptNoRoom =>
      'Nie ma tu miejsca na zaszyfrowany system: potrzebuje on 2 GiB więcej na własną partycję startową.';

  @override
  String get encryptPassword => 'Hasło do dysku';

  @override
  String get encryptRepeat => 'Powtórz hasło do dysku';

  @override
  String get encryptWarning =>
      'Bez tego hasła nikt już nie odczyta plików, nawet Ty. Zapisz je i przechowuj w bezpiecznym miejscu.';

  @override
  String get passphraseGenerate => 'Utwórz hasło z pięciu losowych słów';

  @override
  String get passphraseGenerateAgain => 'Utwórz pięć innych słów';

  @override
  String get passphraseGenerateFailed =>
      'Nie udało się tu utworzyć hasła. Wpisz własne.';

  @override
  String get passphraseGeneratedTitle => 'Pięć losowo wybranych słów';

  @override
  String get passphraseGeneratedBody =>
      'Są teraz hasłem do dysku, dokładnie tak, jak je widać: każde słowo zaczyna się wielką literą, między słowami są łączniki, a po jednym z nich stoi cyfra. Zapisz je i przechowuj w bezpiecznym miejscu.';

  @override
  String get passphraseQrBody =>
      'Możesz też zeskanować ten kod telefonem i przechować słowa tam, na przykład w menedżerze haseł. Jeśli skaner zaproponuje wyszukanie ich w internecie, zamiast tego je skopiuj.';

  @override
  String passphraseQrApps(String android) {
    return 'Skaner o otwartym kodzie, który nie potrzebuje internetu: $android dla Androida. Aparat iPhone’a również odczyta kod.';
  }

  @override
  String get passphraseQrLabel => 'Kod QR pięciu słów';

  @override
  String get tpmUnlockTitle => 'Odblokowuj za pomocą modułu TPM tego komputera';

  @override
  String get tpmUnlockBody =>
      'System będzie wtedy uruchamiał się bez hasła, dopóki Secure Boot pozostaje włączony i nic nie zmienia się przy uruchamianiu. Hasło będzie znowu wymagane, jeśli dysk trafi do innego komputera albo coś zmieni się przy uruchamianiu. Kto ma komputer, dojdzie do ekranu logowania, więc ustaw dobre hasło do swojego konta.';

  @override
  String get tpmUnlockExternal =>
      'Dysk zewnętrzny otwiera w ten sposób tylko jeden komputer naraz: na innym pojawi się pytanie o hasło, a od tej pory to ten komputer będzie go otwierał.';

  @override
  String get tpmUnlockAutologin =>
      'Automatyczne logowanie pozostaje wyłączone.';

  @override
  String get errorPassphraseEmpty => 'Wpisz hasło do dysku.';

  @override
  String errorPassphraseShort(int count) {
    return 'Użyj co najmniej $count znaków.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Używaj tylko liter łacińskich, cyfr i symboli: przy uruchamianiu klawiatura pisze literami łacińskimi.';

  @override
  String get errorPassphraseInvalid =>
      'Hasło zawiera znaki, których nie da się wpisać.';

  @override
  String get errorPassphraseMismatch => 'Te dwa hasła nie są takie same.';

  @override
  String get summaryEncryption => 'Szyfrowanie';

  @override
  String get summaryEncryptionOn =>
      'Włączone: hasło do dysku jest wymagane przy każdym uruchomieniu';

  @override
  String get summaryEncryptionTpm =>
      'Włączone: odblokowuje moduł TPM tego komputera; hasło jest wymagane tylko raz, przy pierwszym uruchomieniu';

  @override
  String get recommended => 'Zalecane';

  @override
  String choiceShrinkTitle(String name) {
    return 'Zainstaluj obok systemu $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name zachowuje wszystkie pliki i się zmniejsza; $distro dostaje zwolnione miejsce. Przesuń linię, aby podzielić miejsce.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name zachowuje $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro dostaje $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Propozycja: po połowie, dopóki $name ma miejsce, by rosnąć.';
  }

  @override
  String get shareUseSuggested => 'Użyj propozycji';

  @override
  String shareSlider(String name, String distro) {
    return 'Miejsce dla $name i dla $distro';
  }

  @override
  String sizeFree(String size) {
    return 'Wolne pozostanie $size';
  }

  @override
  String sizeSlider(String distro) {
    return 'Miejsce dla $distro';
  }

  @override
  String get sizeUseAll => 'Użyj całości';

  @override
  String get sizeHint => 'Reszta pozostanie wolna, na własną partycję później.';

  @override
  String confirmBackup(String partition) {
    return 'Mam kopię zapasową ważnych plików z $partition';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'Windows na $partition nie został całkowicie zamknięty (hibernacja lub szybkie uruchamianie) i nie można go teraz zmniejszyć. Uruchom Windows, wyłącz szybkie uruchamianie, zamknij go i wyszukaj ponownie.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows chce najpierw sprawdzić $partition. Uruchom Windows dwa razy i wyszukaj ponownie.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition jest zbyt pełna, by oddać miejsce dla $distro.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return 'Nie można zmniejszyć $partition.';
  }

  @override
  String a11yDisk(String parts) {
    return 'Dysk od początku do końca: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, pozostaje bez zmian';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, nowa';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Krok $number z $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Krok $number z $count: $title, gotowe';
  }

  @override
  String get slidesPause => 'Wstrzymaj obrazy';

  @override
  String get slidesPlay => 'Odtwarzaj obrazy';

  @override
  String get diskNow => 'Teraz';

  @override
  String get diskAfter => 'Po instalacji';

  @override
  String get segFree => 'Wolne miejsce';

  @override
  String get segEsp => 'Partycja systemowa EFI';

  @override
  String get segMsr => 'Zastrzeżona przez Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Odzyskiwanie systemu Windows';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Pamięć wymiany';

  @override
  String get segData => 'Dane';

  @override
  String get segUnknown => 'Nieznana';

  @override
  String get segNewEsp => 'Nowa partycja systemowa EFI';

  @override
  String get softwareTitle => 'Dodatkowe oprogramowanie';

  @override
  String get softwareSubtitle =>
      'Instalowane z tego nośnika, bez połączenia z internetem. Te składniki nie są otwartoźródłowe lub są objęte patentami.';

  @override
  String get extraMultimediaTitle => 'Dodatkowe formaty multimedialne';

  @override
  String get extraMultimediaBody =>
      'Odtwarza H.264, H.265 i inne opatentowane formaty wideo we wbudowanym odtwarzaczu oraz otwiera archiwa RAR. To, czy wolno ich używać bez licencji, zależy od miejsca zamieszkania.';

  @override
  String get extraNvidiaCurrentTitle => 'Sterownik grafiki NVIDIA';

  @override
  String get extraNvidiaCurrentBody =>
      'Własny sterownik firmy NVIDIA. Nie jest otwartoźródłowy.';

  @override
  String get extraNvidia580Title => 'Sterownik grafiki NVIDIA (seria 580)';

  @override
  String get extraNvidia580Body =>
      'Własny sterownik firmy NVIDIA w ostatniej serii obsługującej tę starszą kartę graficzną. Nie jest otwartoźródłowy.';

  @override
  String driverDetected(String device) {
    return '$device: wykryto w tym komputerze.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: tej karty nie ma na liście kart obsługiwanych przez firmę NVIDIA, więc używany jest otwartoźródłowy sterownik.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA obsługuje tę kartę tylko w serii sterowników $series, której nie dołączono, więc używany jest otwartoźródłowy sterownik.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: odpowiedniego sterownika nie ma na tym nośniku instalacyjnym, więc używany jest otwartoźródłowy sterownik.';
  }

  @override
  String get accountTitle => 'Twoje konto';

  @override
  String get accountSubtitle =>
      'To konto jest kontem administratora: może instalować oprogramowanie i zmieniać ustawienia po potwierdzeniu swoim hasłem.';

  @override
  String get fullNameLabel => 'Imię i nazwisko';

  @override
  String get usernameLabel => 'Nazwa użytkownika';

  @override
  String get usernameHelp => 'Do logowania i dla katalogu domowego.';

  @override
  String get hostnameLabel => 'Nazwa komputera';

  @override
  String get hostnameHelp =>
      'Pod tą nazwą komputer jest widoczny dla innych w sieci.';

  @override
  String get passwordLabel => 'Hasło';

  @override
  String get passwordRepeatLabel => 'Powtórz hasło';

  @override
  String get passwordShow => 'Pokaż hasło';

  @override
  String get passwordHide => 'Ukryj hasło';

  @override
  String get passwordWeak => 'Słabe';

  @override
  String get passwordFair => 'Średnie';

  @override
  String get passwordGood => 'Dobre';

  @override
  String get passwordStrong => 'Silne';

  @override
  String get passwordWeakHint =>
      'Dłuższe hasło albo hasło z cyframi i symbolami trudniej odgadnąć.';

  @override
  String get capsLockOn => 'Caps Lock jest włączony.';

  @override
  String typingWith(String layout) {
    return 'Piszesz w układzie $layout.';
  }

  @override
  String get autologinLabel => 'Logowanie automatyczne';

  @override
  String get autologinHelp =>
      'Uruchamia pulpit bez pytania o hasło. Każdy, kto ma dostęp do tego komputera, będzie mógł go wtedy używać.';

  @override
  String get autologinTpmOff =>
      'Wyłączone, dopóki moduł TPM odblokowuje dysk: inaczej każdy, kto włączy komputer, dostałby się do Twoich plików.';

  @override
  String get errorUsernameEmpty => 'Wpisz nazwę użytkownika.';

  @override
  String get errorUsernameInvalid =>
      'Zacznij od małej litery i używaj tylko małych liter, cyfr, „-” i „_” – najwyżej 32 znaków.';

  @override
  String get errorUsernameTaken =>
      'Ta nazwa jest już używana przez system. Wybierz inną.';

  @override
  String get errorHostnameInvalid =>
      'Używaj małych liter, cyfr i „-” – najwyżej 63 znaków, bez „-” na początku i na końcu.';

  @override
  String get errorFullnameInvalid =>
      'Imię i nazwisko nie mogą zawierać „:” ani „,”.';

  @override
  String get errorPasswordEmpty => 'Wpisz hasło.';

  @override
  String get errorPasswordMismatch => 'Hasła się nie zgadzają.';

  @override
  String get summaryTitle => 'Wszystko gotowe do instalacji';

  @override
  String get summarySubtitle =>
      'Sprawdź wszystko jeszcze raz. Nic nie zostało jeszcze zmienione.';

  @override
  String get summaryRegion => 'Język i region';

  @override
  String get summaryLanguage => 'Język';

  @override
  String get summaryKeyboard => 'Klawiatura';

  @override
  String get summaryTimezone => 'Strefa czasowa';

  @override
  String get summaryAccount => 'Konto';

  @override
  String get summaryUser => 'Użytkownik';

  @override
  String get summaryComputer => 'Nazwa komputera';

  @override
  String get summaryAutologin => 'Logowanie automatyczne';

  @override
  String get on => 'Włączone';

  @override
  String get off => 'Wyłączone';

  @override
  String get summaryDisk => 'Dysk';

  @override
  String get summarySoftware => 'Dodatkowe oprogramowanie';

  @override
  String get summaryNoSoftware => 'Brak';

  @override
  String get change => 'Zmień';

  @override
  String get untouchedTitle => 'Co pozostanie nietknięte';

  @override
  String untouchedDisk(String disk) {
    return '$disk: zabezpieczony przed zapisem podczas instalacji';
  }

  @override
  String get untouchedFirmware =>
      'Wpisy rozruchowe w oprogramowaniu układowym tego komputera: bez zmian';

  @override
  String untouchedPartitions(String partitions) {
    return 'Zachowane na tym dysku: $partitions';
  }

  @override
  String get untouchedNothing => 'W tym komputerze nie ma innego dysku.';

  @override
  String get confirmTitle => 'Potwierdź';

  @override
  String confirmErase(String disk) {
    return 'Wymaż wszystko na dysku $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Spowoduje to usunięcie instalacji systemu Windows z tego dysku';

  @override
  String get confirmWindowsBootFiles =>
      'Ten dysk zawiera partycję systemową EFI, z której może się uruchamiać Windows z innego dysku. Jej wymazanie może uniemożliwić uruchomienie tego systemu Windows';

  @override
  String confirmPartition(String partition) {
    return 'Wymaż partycję $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'Mam pod ręką klucz odzyskiwania funkcji BitLocker dla systemu Windows';

  @override
  String get notesTitle => 'Dobrze wiedzieć';

  @override
  String get noteBitlockerPresent =>
      'Miej pod ręką klucz odzyskiwania funkcji BitLocker. Windows prosi o niego po zmianie ustawień oprogramowania układowego, takich jak Secure Boot.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows nie pojawi się w menu rozruchowym systemu $distro, ponieważ BitLocker odblokowuje się tylko wtedy, gdy oprogramowanie układowe uruchamia Windows bezpośrednio. Uruchamiaj Windows z menu rozruchowego komputera.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Potwierdź, że masz klucz odzyskiwania funkcji BitLocker.';

  @override
  String get noteEraseNotConfirmed =>
      'Potwierdź, że ten dysk może zostać wymazany.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Potwierdź, że system Windows na tym dysku może zostać usunięty.';

  @override
  String get noteWindowsBootAtRisk =>
      'Windows z innego dysku może się uruchamiać z partycji systemowej EFI tego dysku. Wymazanie tego dysku może uniemożliwić jego uruchomienie; potwierdź, że to w porządku.';

  @override
  String get noteTargetMounted =>
      'Pulpit otworzył ten dysk. Zostanie on zamknięty, zanim cokolwiek zostanie zapisane.';

  @override
  String get noteBiosDualboot =>
      'Instalacja obok systemu Windows nie jest możliwa z tradycyjnym BIOS-em tego komputera.';

  @override
  String get noteTargetChanged =>
      'To już nie jest wybrany dysk: jego nazwę ma teraz inny napęd. Sprawdź dyski ponownie.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Ten dysk jest za mały dla systemu $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'Ten dysk używa tablicy partycji MBR. Instalacja obok tego, co już jest, wymaga GPT.';

  @override
  String get noteExternalIsolated =>
      'Na dysku zewnętrznym można instalować tylko samodzielnie, bez zmieniania tego komputera.';

  @override
  String get noteTargetInUse =>
      'Ten dysk jest używany przez działający system.';

  @override
  String noteOther(String detail) {
    return 'Instalacja nie może być kontynuowana: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Niektóre ustawienia wymagają uwagi: wróć do strony „$page”.';
  }

  @override
  String get installButton => 'Zainstaluj';

  @override
  String get eraseAndInstallButton => 'Wymaż i zainstaluj';

  @override
  String installingTitle(String distro) {
    return 'Instalowanie systemu $distro';
  }

  @override
  String get installingSubtitle =>
      'To potrwa chwilę. Możesz dalej korzystać z komputera, ale go nie wyłączaj.';

  @override
  String get phasePrepare => 'Przygotowywanie dysku';

  @override
  String get phaseCopy => 'Kopiowanie systemu';

  @override
  String get phaseMount => 'Przygotowywanie skopiowanego systemu';

  @override
  String get phaseConfigure => 'Ustawianie języka, klawiatury i konta';

  @override
  String get phaseExtras => 'Instalowanie dodatkowego oprogramowania';

  @override
  String get phaseBootloader => 'Instalowanie programu rozruchowego';

  @override
  String get phaseVerify => 'Sprawdzanie zainstalowanych ustawień';

  @override
  String get phaseFinish => 'Sprawdzanie, czy inne systemy są nietknięte';

  @override
  String get phaseHelper => 'Komunikacja z dyskami';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Zostało około $minutes minuty',
      many: 'Zostało około $minutes minut',
      few: 'Zostały około $minutes minuty',
      one: 'Została około $minutes minuta',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Została niecała minuta';

  @override
  String get estimating => 'Szacowanie pozostałego czasu…';

  @override
  String get cannotClose =>
      'Instalatora nie można zamknąć w trakcie instalacji.';

  @override
  String get slideDockTitle => 'Dok, który należy do ciebie';

  @override
  String get slideDockBody =>
      'GDX Dock trzyma ulubione aplikacje pod ręką. Przypinaj je, zmieniaj kolejność albo wyłącz go w Rozszerzeniach.';

  @override
  String get slideFlathubTitle => 'Tysiące aplikacji z Flathub';

  @override
  String get slideFlathubBody =>
      'Aplikacja Oprogramowanie instaluje z Flathub, a każda aplikacja działa we własnej piaskownicy.';

  @override
  String get slidePackagesTitle => 'Oprogramowanie z innych dystrybucji';

  @override
  String get slidePackagesBody =>
      'Otwiera pliki .deb i .rpm. To, co nie pasuje do systemu, działa we własnym kontenerze.';

  @override
  String get slideUpdatesTitle => 'Aktualizacje, które można cofnąć';

  @override
  String get slideUpdatesBody =>
      'Każda aktualizacja zaczyna się od punktu przywracania, a aktualizacja przerwana awarią zasilania sama się dokończy.';

  @override
  String get slideSafetyTitle => 'Bezpieczne dla tego, co już jest';

  @override
  String get slideSafetyBody =>
      'Podczas instalacji każdy inny dysk jest zabezpieczony przed zapisem, a potem instalator sprawdza, czy wszystkie są dokładnie takie jak przedtem.';

  @override
  String doneTitle(String distro) {
    return 'System $distro został zainstalowany';
  }

  @override
  String get doneBody =>
      'Wyłącz komputer. Gdy będzie wyłączony, wyjmij nośnik instalacyjny (pendrive lub płytę DVD). Potem włącz go ponownie: uruchomi się nowy system.';

  @override
  String get doneTpm =>
      'Przy pierwszym uruchomieniu hasło do dysku będzie wymagane jeszcze raz. Potem moduł TPM tego komputera sam odblokuje system.';

  @override
  String get doneIsolatedBody =>
      'Wyłącz komputer. Gdy będzie wyłączony, wyjmij nośnik instalacyjny, z którego go uruchomiono (pendrive lub płytę DVD), ale nie ten dysk. Aby korzystać z nowego systemu, uruchom komputer z tego dysku, wybierając go w menu rozruchowym komputera. Dyski wewnątrz tego komputera nie zostały zmienione.';

  @override
  String get doneVerified =>
      'Każde ustawienie zostało sprawdzone, a każdy inny dysk jest dokładnie taki jak przedtem.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Pozostaje włączony. Przy pierwszym uruchomieniu raz dopuszczasz $distro za pomocą kodu pokazanego na końcu.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Wyłączony. $distro uruchamia się i bez niego. Co zrobić, jeśli kiedyś go włączysz, podaje ostatnia strona.';
  }

  @override
  String get secureBootTitle => 'Raz, przy pierwszym uruchomieniu';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot pozostaje włączony, więc Windows uruchamia się tak jak dotąd. Przy pierwszym uruchomieniu niebieski ekran raz poprosi o dodanie klucza $distro:';
  }

  @override
  String get secureBootStepKey =>
      'Gdy pojawi się „Press any key to perform MOK management”, naciśnij dowolny klawisz.';

  @override
  String get secureBootStepEnroll =>
      'Wybierz „Enroll MOK”, potem „Continue” i „Yes”.';

  @override
  String get secureBootStepCode => 'Wpisz ten kod i naciśnij Enter:';

  @override
  String get secureBootStepReboot => 'Wybierz „Reboot”.';

  @override
  String get secureBootWriteDown =>
      'Zapisz kod przed wyłączeniem komputera. Jest pokazywany tylko tutaj.';

  @override
  String get secureBootMissed =>
      'Jeśli komputer zamiast tego pokaże „Verification failed”, naciśnij Enter i kontynuuj od „Enroll MOK”.';

  @override
  String get secureBootFromDisk =>
      'Secure Boot jest włączony. Przy pierwszym uruchomieniu komputer pokaże „Verification failed”. Naciśnij Enter, a potem:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Wybierz „Enroll key from disk”, potem dysk i plik $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Wybierz „Continue” i „Yes”, potem „Reboot”.';

  @override
  String secureBootIsolated(String file) {
    return 'Na komputerze z Secure Boot ten dysk przy pierwszym uruchomieniu raz poprosi o dodanie swojego klucza: po „Verification failed” naciśnij Enter, wybierz „Enroll key from disk” i plik $file w głównym katalogu dysku.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'Na każdym innym komputerze z Secure Boot ten dysk przy pierwszym uruchomieniu raz poprosi o dodanie swojego klucza: po „Verification failed” naciśnij Enter, wybierz „Enroll key from disk” i plik $file w głównym katalogu dysku.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'Na liście MokManagera to pozycja o nazwie $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Secure Boot jest na tym komputerze wyłączony, a $distro uruchamia się i bez niego. Jeśli kiedyś go włączysz, przy następnym uruchomieniu raz pojawi się „Verification failed”: naciśnij Enter, wybierz „Enroll key from disk” i plik $file, a potem „Continue” i „Yes”.';
  }

  @override
  String get shutDownNow => 'Wyłącz teraz';

  @override
  String get keepExploring => 'Odkrywaj dalej';

  @override
  String get failedTitle => 'Instalacja nie została ukończona';

  @override
  String failedBody(String step) {
    return 'Zatrzymała się na tym kroku: $step. Nic nie jest już zamontowane, a zabezpieczenie przed zapisem pozostałych dysków zostało zdjęte.';
  }

  @override
  String get failedHelperGone =>
      'Część instalatora, która pracuje z dyskami, nieoczekiwanie zakończyła działanie.';

  @override
  String get failedDetails => 'Co się stało';

  @override
  String get showLog => 'Pokaż dziennik';

  @override
  String get hideLog => 'Ukryj dziennik';

  @override
  String logPath(String path) {
    return 'Pełny dziennik znajduje się w $path.';
  }

  @override
  String sizeBytes(String size) {
    return '$size B';
  }

  @override
  String sizeKB(String size) {
    return '$size kB';
  }

  @override
  String sizeMB(String size) {
    return '$size MB';
  }

  @override
  String sizeGB(String size) {
    return '$size GB';
  }

  @override
  String sizeTB(String size) {
    return '$size TB';
  }

  @override
  String get listSeparator => ', ';

  @override
  String diskLabel(String model, String size) {
    return '$model ($size)';
  }

  @override
  String get diskUnnamed => 'Dysk';
}
