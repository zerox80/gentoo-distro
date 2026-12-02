// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Dutch Flemish (`nl`).
class AppLocalizationsNl extends AppLocalizations {
  AppLocalizationsNl([String locale = 'nl']) : super(locale);

  @override
  String appTitle(String distro) {
    return '$distro installeren';
  }

  @override
  String get sidebarSafe =>
      'Er verandert niets op uw schijven voordat u op de laatste pagina bevestigt.';

  @override
  String get tryLive => 'Het livesysteem uitproberen';

  @override
  String get tryLiveHint =>
      'Alles wat u al hebt gekozen blijft bewaard. Het installatieprogramma in het dock brengt u terug.';

  @override
  String get stepLanguage => 'Taal';

  @override
  String get stepKeyboard => 'Toetsenbord';

  @override
  String get stepTimezone => 'Tijdzone';

  @override
  String get stepDisk => 'Schijf';

  @override
  String get stepEncryption => 'Versleuteling';

  @override
  String get encryptionSubtitle =>
      'Kies of uw bestanden worden versleuteld en hoe het systeem bij elke start wordt geopend.';

  @override
  String get stepSoftware => 'Software';

  @override
  String get stepAccount => 'Account';

  @override
  String get stepSummary => 'Overzicht';

  @override
  String get stepInstall => 'Installatie';

  @override
  String get back => 'Terug';

  @override
  String get next => 'Volgende';

  @override
  String get close => 'Sluiten';

  @override
  String get retry => 'Opnieuw proberen';

  @override
  String get searchClear => 'Zoekopdracht wissen';

  @override
  String get loadingTitle => 'Bezig met voorbereiden…';

  @override
  String get loadingBody => 'De schijven van deze computer worden bekeken.';

  @override
  String get alreadyRunningTitle => 'Het installatieprogramma draait al';

  @override
  String get alreadyRunningBody =>
      'Er loopt al een installatie in een ander venster. Een tweede installatieprogramma zou die verstoren, daarom is er geen gestart. Kunt u dat venster niet vinden, wacht dan een paar minuten; verandert er niets, start de computer dan opnieuw op.';

  @override
  String get helperFailedTitle => 'Het installatieprogramma kon niet starten';

  @override
  String get helperFailedBody =>
      'Het deel van het installatieprogramma dat met de schijven werkt, reageerde niet. Er is niets veranderd op deze computer.';

  @override
  String welcomeTitle(String distro) {
    return 'Welkom bij $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Kies uw taal. Die geldt voor dit installatieprogramma en voor het geïnstalleerde systeem.';

  @override
  String get languageSearchHint => 'Talen zoeken';

  @override
  String languageNotTranslated(String language) {
    return 'Dit installatieprogramma is nog niet vertaald in het $language en wordt daarom in het Engels getoond. Het geïnstalleerde systeem gebruikt het $language.';
  }

  @override
  String noMatch(String query) {
    return 'Niets komt overeen met ‘$query’.';
  }

  @override
  String get keyboardTitle => 'Toetsenbordindeling';

  @override
  String get keyboardSubtitle =>
      'Kies de indeling van uw toetsenbord. Die werkt meteen, dus u kunt haar hieronder uitproberen.';

  @override
  String get keyboardSearchHint => 'Toetsenbordindelingen zoeken';

  @override
  String get keyboardVariants => 'Varianten';

  @override
  String get keyboardStandard => 'Standaard';

  @override
  String get keyboardTestLabel => 'Probeer uw toetsenbord';

  @override
  String get keyboardTestHint =>
      'Typ een paar letters, cijfers en speciale tekens';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'Naast $layout wordt Engels (VS) toegevoegd, zodat u gebruikersnamen en opdrachten kunt typen. Wissel ertussen met Super+Spatie.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Om $language te typen wordt ook de invoermethode $engine ingesteld. Wissel tussen haar en de indeling met Super+Spatie.';
  }

  @override
  String get timezoneTitle => 'Tijdzone';

  @override
  String get timezoneSubtitle =>
      'Kies waar u bent, zodat de klok de juiste tijd toont.';

  @override
  String get timezoneSearchHint => 'Steden en landen zoeken';

  @override
  String get timezoneUtc => 'Gecoördineerde wereldtijd';

  @override
  String get diskTitle => 'Installatieschijf';

  @override
  String diskSubtitle(String distro) {
    return 'Kies waar $distro wordt geïnstalleerd.';
  }

  @override
  String get diskInternal => 'Intern';

  @override
  String get diskExternal => 'Extern';

  @override
  String get diskEmpty => 'Leeg';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows met BitLocker';

  @override
  String get diskData => 'Bevat gegevens';

  @override
  String get diskLiveMedium => 'Dit is het installatiemedium';

  @override
  String get diskInUse => 'In gebruik door het draaiende systeem';

  @override
  String diskTooSmall(String size) {
    return 'Te klein: er is minstens $size nodig';
  }

  @override
  String get diskReadOnly => 'Schrijfbeveiligd';

  @override
  String get diskMbr =>
      'MBR-partitietabel: de vrije ruimte kan niet worden gebruikt';

  @override
  String get diskMounted =>
      'Geopend op het bureaublad; wordt vóór de installatie gesloten';

  @override
  String get diskNoneTitle => 'Geen geschikte schijf gevonden';

  @override
  String diskNoneBody(String distro, String size) {
    return 'Deze computer heeft geen schijf waarop $distro kan worden geïnstalleerd. Sluit een schijf van minstens $size aan en zoek opnieuw.';
  }

  @override
  String get diskRescan => 'Opnieuw zoeken';

  @override
  String get methodTitle => 'Hoe moet deze schijf worden gebruikt?';

  @override
  String get choiceIsolatedTitle => 'Deze externe schijf gebruiken';

  @override
  String get choiceIsolatedEraseTitle =>
      'Deze externe schijf wissen en gebruiken';

  @override
  String get choiceIsolatedDetail =>
      'Het systeem en zijn opstartlader komen alleen op deze schijf. De schijven in deze computer en de firmware-instellingen veranderen niet, en de schijf start ook op andere computers.';

  @override
  String get choiceFreeSpaceTitle => 'Naast wat er al is installeren';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Gebruikt de $size niet-toegewezen ruimte op deze schijf. Elke bestaande partitie blijft zoals ze is.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return '$partition vervangen';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Deze partitie wordt gewist; alle andere partities blijven behouden.';
  }

  @override
  String get choiceUnknownContents => 'Onbekende inhoud';

  @override
  String get choiceExternalKept =>
      'Buiten deze schijf verandert er niets. Om het systeem te starten, kies je deze schijf in het opstartmenu van de computer; dat werkt ook op andere computers.';

  @override
  String get choiceExternalEsp =>
      'Daar komt ook een kleine EFI-systeempartitie bij, waarvan computers opstarten.';

  @override
  String get choiceEraseTitle => 'De hele schijf wissen';

  @override
  String choiceEraseDetail(String distro) {
    return 'Alles op deze schijf wordt verwijderd en de schijf wordt gebruikt voor $distro.';
  }

  @override
  String get choiceUseTitle => 'De hele schijf gebruiken';

  @override
  String get choiceUseDetail => 'De schijf is leeg en wordt volledig gebruikt.';

  @override
  String makeRoomHint(String size) {
    return 'Om naast Windows te installeren, maakt u eerst minstens $size vrij: verklein de Windows-partitie met Schijfbeheer van Windows en zoek daarna opnieuw.';
  }

  @override
  String get encryptTitle => 'Het systeem versleutelen';

  @override
  String get encryptBody =>
      'Je bestanden zijn dan alleen te lezen met een wachtwoord dat bij elke start wordt gevraagd. Ze blijven beschermd als de computer kwijtraakt of wordt gestolen.';

  @override
  String get encryptionNoneTitle => 'Niet versleutelen';

  @override
  String get encryptionNoneBody =>
      'Wie de schijf heeft, kan je bestanden lezen, bijvoorbeeld na het uitbouwen ervan.';

  @override
  String get encryptionPasswordTitle => 'Met een wachtwoord bij elke start';

  @override
  String get encryptNoRoom =>
      'Hier is geen ruimte voor een versleuteld systeem: het heeft 2 GiB meer nodig, voor een eigen startpartitie.';

  @override
  String get encryptPassword => 'Wachtwoord voor de schijf';

  @override
  String get encryptRepeat => 'Herhaal het wachtwoord voor de schijf';

  @override
  String get encryptWarning =>
      'Zonder dit wachtwoord kan niemand de bestanden ooit nog lezen, ook jij niet. Schrijf het op en bewaar het op een veilige plek.';

  @override
  String get passphraseGenerate =>
      'Wachtwoord van vijf willekeurige woorden maken';

  @override
  String get passphraseGenerateAgain => 'Vijf andere woorden maken';

  @override
  String get passphraseGenerateFailed =>
      'Hier kon geen wachtwoord worden gemaakt. Typ er zelf een.';

  @override
  String get passphraseGeneratedTitle => 'Vijf willekeurig gekozen woorden';

  @override
  String get passphraseGeneratedBody =>
      'Ze zijn nu het wachtwoord voor de schijf, precies zoals getoond: elk woord begint met een hoofdletter, met koppeltekens ertussen en één cijfer. Schrijf ze op en bewaar ze op een veilige plek.';

  @override
  String get passphraseQrBody =>
      'Of scan deze code met een telefoon en bewaar de woorden daar, bijvoorbeeld in een wachtwoordmanager. Biedt de scanner aan om ze op internet te zoeken, kopieer ze dan in plaats daarvan.';

  @override
  String passphraseQrApps(String android) {
    return 'Een opensourcescanner die geen internet nodig heeft: $android voor Android. De camera van een iPhone leest de code ook.';
  }

  @override
  String get passphraseQrLabel => 'QR-code van de vijf woorden';

  @override
  String get tpmUnlockTitle => 'Ontgrendelen met de TPM van deze computer';

  @override
  String get tpmUnlockBody =>
      'Het systeem start dan zonder het wachtwoord, zolang Secure Boot aan blijft en er niets aan het starten verandert. Het wachtwoord wordt opnieuw gevraagd als de schijf in een andere computer komt of als er iets aan het starten verandert. Wie de computer heeft, komt tot aan het aanmelden: geef je account een goed wachtwoord.';

  @override
  String get tpmUnlockExternal =>
      'Een externe schijf wordt zo door één computer tegelijk geopend: op een andere wordt het wachtwoord gevraagd, en vanaf dan opent die computer hem in plaats daarvan.';

  @override
  String get tpmUnlockAutologin => 'Automatisch aanmelden blijft uit.';

  @override
  String get errorPassphraseEmpty => 'Voer een wachtwoord voor de schijf in.';

  @override
  String errorPassphraseShort(int count) {
    return 'Gebruik minstens $count tekens.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Gebruik alleen Latijnse letters, cijfers en symbolen: bij de start typt het toetsenbord Latijnse letters.';

  @override
  String get errorPassphraseInvalid =>
      'Het wachtwoord bevat tekens die niet te typen zijn.';

  @override
  String get errorPassphraseMismatch =>
      'De twee wachtwoorden zijn niet hetzelfde.';

  @override
  String get summaryEncryption => 'Versleuteling';

  @override
  String get summaryEncryptionOn =>
      'Aan: het wachtwoord van de schijf wordt bij elke start gevraagd';

  @override
  String get summaryEncryptionTpm =>
      'Aan: de TPM van deze computer ontgrendelt; het wachtwoord wordt alleen bij de eerste start één keer gevraagd';

  @override
  String get recommended => 'Aanbevolen';

  @override
  String choiceShrinkTitle(String name) {
    return 'Naast $name installeren';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name houdt al zijn bestanden en wordt kleiner; $distro krijgt de ruimte die vrijkomt. Verschuif de lijn om de ruimte te verdelen.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name houdt $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro krijgt $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Voorstel: half om half, zolang $name ruimte houdt om te groeien.';
  }

  @override
  String get shareUseSuggested => 'Voorstel gebruiken';

  @override
  String shareSlider(String name, String distro) {
    return 'Ruimte voor $name en voor $distro';
  }

  @override
  String sizeFree(String size) {
    return '$size blijft vrij';
  }

  @override
  String sizeSlider(String distro) {
    return 'Ruimte voor $distro';
  }

  @override
  String get sizeUseAll => 'Alles gebruiken';

  @override
  String get sizeHint => 'De rest blijft vrij, voor een eigen partitie later.';

  @override
  String confirmBackup(String partition) {
    return 'Van mijn belangrijke bestanden op $partition is een reservekopie';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'Windows op $partition is niet volledig afgesloten (slaapstand of snel opstarten) en kan nu niet kleiner worden gemaakt. Start Windows, zet snel opstarten uit, sluit het af en zoek dan opnieuw.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows wil $partition eerst controleren. Start Windows twee keer en zoek dan opnieuw.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition is te vol om ruimte aan $distro te geven.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition kan niet kleiner worden gemaakt.';
  }

  @override
  String a11yDisk(String parts) {
    return 'De schijf van begin tot eind: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, blijft zoals het is';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, nieuw';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Stap $number van $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Stap $number van $count: $title, klaar';
  }

  @override
  String get slidesPause => 'Afbeeldingen pauzeren';

  @override
  String get slidesPlay => 'Afbeeldingen afspelen';

  @override
  String get diskNow => 'Nu';

  @override
  String get diskAfter => 'Na de installatie';

  @override
  String get segFree => 'Vrije ruimte';

  @override
  String get segEsp => 'EFI-systeempartitie';

  @override
  String get segMsr => 'Gereserveerd voor Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Windows-herstel';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Wisselgeheugen';

  @override
  String get segData => 'Gegevens';

  @override
  String get segUnknown => 'Onbekend';

  @override
  String get segNewEsp => 'Nieuwe EFI-systeempartitie';

  @override
  String get softwareTitle => 'Extra software';

  @override
  String get softwareSubtitle =>
      'Geïnstalleerd vanaf dit medium, zonder internetverbinding. Deze onderdelen zijn niet open source of vallen onder patenten.';

  @override
  String get extraMultimediaTitle => 'Extra mediaformaten';

  @override
  String get extraMultimediaBody =>
      'Speelt H.264, H.265 en andere gepatenteerde videoformaten af in de ingebouwde videospeler en opent RAR-archieven. Of u deze formaten zonder licentie mag gebruiken, hangt af van waar u woont.';

  @override
  String get extraNvidiaCurrentTitle => 'NVIDIA-grafisch stuurprogramma';

  @override
  String get extraNvidiaCurrentBody =>
      'Het eigen stuurprogramma van NVIDIA. Het is niet open source.';

  @override
  String get extraNvidia580Title =>
      'NVIDIA-grafisch stuurprogramma (580-serie)';

  @override
  String get extraNvidia580Body =>
      'Het eigen stuurprogramma van NVIDIA in de laatste serie die deze oudere grafische kaart ondersteunt. Het is niet open source.';

  @override
  String driverDetected(String device) {
    return '$device: in deze computer gevonden.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: deze kaart staat niet op de lijst van door NVIDIA ondersteunde kaarten, dus wordt het opensource-stuurprogramma gebruikt.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA ondersteunt deze kaart alleen in de stuurprogrammaserie $series, die niet wordt meegeleverd, dus wordt het opensource-stuurprogramma gebruikt.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: het passende stuurprogramma staat niet op dit installatiemedium, dus wordt het opensource-stuurprogramma gebruikt.';
  }

  @override
  String get accountTitle => 'Uw account';

  @override
  String get accountSubtitle =>
      'Dit account is een beheerder: het kan software installeren en instellingen wijzigen, bevestigd met het eigen wachtwoord.';

  @override
  String get fullNameLabel => 'Volledige naam';

  @override
  String get usernameLabel => 'Gebruikersnaam';

  @override
  String get usernameHelp => 'Om in te loggen en voor uw persoonlijke map.';

  @override
  String get hostnameLabel => 'Computernaam';

  @override
  String get hostnameHelp =>
      'Hoe deze computer voor anderen op het netwerk verschijnt.';

  @override
  String get passwordLabel => 'Wachtwoord';

  @override
  String get passwordRepeatLabel => 'Herhaal het wachtwoord';

  @override
  String get passwordShow => 'Wachtwoord tonen';

  @override
  String get passwordHide => 'Wachtwoord verbergen';

  @override
  String get passwordWeak => 'Zwak';

  @override
  String get passwordFair => 'Redelijk';

  @override
  String get passwordGood => 'Goed';

  @override
  String get passwordStrong => 'Sterk';

  @override
  String get passwordWeakHint =>
      'Een langer wachtwoord, of een met cijfers en symbolen, is moeilijker te raden.';

  @override
  String get capsLockOn => 'Caps Lock staat aan.';

  @override
  String typingWith(String layout) {
    return 'U typt met $layout.';
  }

  @override
  String get autologinLabel => 'Automatisch aanmelden';

  @override
  String get autologinHelp =>
      'Start het bureaublad zonder om het wachtwoord te vragen. Iedereen met toegang tot deze computer kan hem dan gebruiken.';

  @override
  String get autologinTpmOff =>
      'Uit zolang de TPM de schijf ontgrendelt: anders zou iedereen die de computer aanzet bij je bestanden kunnen.';

  @override
  String get errorUsernameEmpty => 'Voer een gebruikersnaam in.';

  @override
  String get errorUsernameInvalid =>
      'Begin met een kleine letter en gebruik alleen kleine letters, cijfers, ‘-’ en ‘_’ – hoogstens 32.';

  @override
  String get errorUsernameTaken =>
      'Deze naam wordt al door het systeem gebruikt. Kies een andere.';

  @override
  String get errorHostnameInvalid =>
      'Gebruik kleine letters, cijfers en ‘-’ – hoogstens 63, en geen ‘-’ aan het begin of eind.';

  @override
  String get errorFullnameInvalid =>
      'De volledige naam mag geen ‘:’ of ‘,’ bevatten.';

  @override
  String get errorPasswordEmpty => 'Voer een wachtwoord in.';

  @override
  String get errorPasswordMismatch => 'De wachtwoorden komen niet overeen.';

  @override
  String get summaryTitle => 'Klaar om te installeren';

  @override
  String get summarySubtitle =>
      'Controleer alles nog één keer. Er is nog niets veranderd.';

  @override
  String get summaryRegion => 'Taal en regio';

  @override
  String get summaryLanguage => 'Taal';

  @override
  String get summaryKeyboard => 'Toetsenbord';

  @override
  String get summaryTimezone => 'Tijdzone';

  @override
  String get summaryAccount => 'Account';

  @override
  String get summaryUser => 'Gebruiker';

  @override
  String get summaryComputer => 'Computernaam';

  @override
  String get summaryAutologin => 'Automatisch aanmelden';

  @override
  String get on => 'Aan';

  @override
  String get off => 'Uit';

  @override
  String get summaryDisk => 'Schijf';

  @override
  String get summarySoftware => 'Extra software';

  @override
  String get summaryNoSoftware => 'Geen';

  @override
  String get change => 'Wijzigen';

  @override
  String get untouchedTitle => 'Wat onaangeroerd blijft';

  @override
  String untouchedDisk(String disk) {
    return '$disk: schrijfbeveiligd tijdens de installatie';
  }

  @override
  String get untouchedFirmware =>
      'De opstartitems in de firmware van deze computer: niet gewijzigd';

  @override
  String untouchedPartitions(String partitions) {
    return 'Behouden op deze schijf: $partitions';
  }

  @override
  String get untouchedNothing => 'Deze computer heeft geen andere schijf.';

  @override
  String get confirmTitle => 'Bevestig alstublieft';

  @override
  String confirmErase(String disk) {
    return 'Alles op $disk wissen';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Hierdoor wordt de Windows-installatie op deze schijf verwijderd';

  @override
  String get confirmWindowsBootFiles =>
      'Deze schijf bevat een EFI-systeempartitie waarvan een Windows op een andere schijf kan opstarten. Als die wordt gewist, start dat Windows mogelijk niet meer';

  @override
  String confirmPartition(String partition) {
    return 'De partitie $partition wissen';
  }

  @override
  String get confirmRecoveryKey =>
      'Ik heb de BitLocker-herstelsleutel voor Windows bij de hand';

  @override
  String get notesTitle => 'Goed om te weten';

  @override
  String get noteBitlockerPresent =>
      'Houd uw BitLocker-herstelsleutel bij de hand. Windows vraagt erom als firmware-instellingen zoals Secure Boot veranderen.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows verschijnt niet in het opstartmenu van $distro, omdat BitLocker alleen ontgrendelt als de firmware Windows rechtstreeks start. Start Windows vanuit het opstartmenu van uw computer.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Bevestig dat u de BitLocker-herstelsleutel hebt.';

  @override
  String get noteEraseNotConfirmed =>
      'Bevestig dat deze schijf mag worden gewist.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Bevestig dat Windows op deze schijf mag worden verwijderd.';

  @override
  String get noteWindowsBootAtRisk =>
      'Een Windows op een andere schijf start mogelijk vanaf de EFI-systeempartitie van deze schijf. Als deze schijf wordt gewist, start dat Windows misschien niet meer; bevestig dat dat in orde is.';

  @override
  String get noteTargetMounted =>
      'Het bureaublad heeft deze schijf geopend. Ze wordt gesloten voordat er iets wordt geschreven.';

  @override
  String get noteBiosDualboot =>
      'Naast Windows installeren is met het traditionele BIOS van deze computer niet mogelijk.';

  @override
  String get noteTargetChanged =>
      'De schijf is niet meer de gekozen schijf: een ander station heeft nu haar naam. Bekijk de schijven opnieuw.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Deze schijf is te klein voor $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'Deze schijf gebruikt een MBR-partitietabel. Naast wat er al is installeren vereist GPT.';

  @override
  String get noteExternalIsolated =>
      'Op een externe schijf kan alleen zelfstandig worden geïnstalleerd, zonder deze computer te veranderen.';

  @override
  String get noteTargetInUse =>
      'Deze schijf wordt door het draaiende systeem gebruikt.';

  @override
  String noteOther(String detail) {
    return 'De installatie kan niet doorgaan: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Sommige instellingen hebben nog aandacht nodig: ga terug naar ‘$page’.';
  }

  @override
  String get installButton => 'Installeren';

  @override
  String get eraseAndInstallButton => 'Wissen en installeren';

  @override
  String installingTitle(String distro) {
    return '$distro wordt geïnstalleerd';
  }

  @override
  String get installingSubtitle =>
      'Dit duurt even. U kunt de computer blijven gebruiken, maar zet hem niet uit.';

  @override
  String get phasePrepare => 'Schijf wordt voorbereid';

  @override
  String get phaseCopy => 'Systeem wordt gekopieerd';

  @override
  String get phaseMount => 'Gekopieerd systeem wordt voorbereid';

  @override
  String get phaseConfigure =>
      'Taal, toetsenbord en uw account worden ingesteld';

  @override
  String get phaseExtras => 'Extra software wordt geïnstalleerd';

  @override
  String get phaseBootloader => 'Opstartlader wordt geïnstalleerd';

  @override
  String get phaseVerify => 'Geïnstalleerde instellingen worden gecontroleerd';

  @override
  String get phaseFinish =>
      'Er wordt gecontroleerd dat andere systemen onaangeroerd zijn';

  @override
  String get phaseHelper => 'Verbinding met de schijven';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Nog ongeveer $minutes minuten',
      one: 'Nog ongeveer $minutes minuut',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Nog minder dan een minuut';

  @override
  String get estimating => 'De resterende tijd wordt geschat…';

  @override
  String get cannotClose =>
      'Het installatieprogramma kan niet worden gesloten terwijl het installeert.';

  @override
  String get slideDockTitle => 'Een dock van uzelf';

  @override
  String get slideDockBody =>
      'GDX Dock houdt uw favoriete apps bij de hand. Vastzetten, herschikken of uitzetten in Uitbreidingen.';

  @override
  String get slideFlathubTitle => 'Duizenden apps van Flathub';

  @override
  String get slideFlathubBody =>
      'De app Software installeert vanaf Flathub, en elke app draait in een eigen afgeschermde omgeving.';

  @override
  String get slidePackagesTitle => 'Software van andere distributies';

  @override
  String get slidePackagesBody =>
      'Opent .deb- en .rpm-bestanden. Wat niet bij het systeem past, draait in een eigen container.';

  @override
  String get slideUpdatesTitle => 'Updates die u ongedaan kunt maken';

  @override
  String get slideUpdatesBody =>
      'Elke update begint met een herstelpunt, en een update die door een stroomstoring werd onderbroken, maakt zichzelf af.';

  @override
  String get slideSafetyTitle => 'Veilig voor wat er al is';

  @override
  String get slideSafetyBody =>
      'Tijdens de installatie is elke andere schijf schrijfbeveiligd, en daarna controleert het installatieprogramma dat ze precies zo zijn als voorheen.';

  @override
  String doneTitle(String distro) {
    return '$distro is geïnstalleerd';
  }

  @override
  String get doneBody =>
      'Schakel de computer uit. Verwijder het installatiemedium (USB-stick of dvd) zodra hij uit is. Zet hem daarna weer aan: uw nieuwe systeem start.';

  @override
  String get doneTpm =>
      'Bij de eerste start wordt het wachtwoord van de schijf nog één keer gevraagd. Daarna ontgrendelt de TPM van deze computer het systeem zelf.';

  @override
  String get doneIsolatedBody =>
      'Schakel de computer uit. Verwijder het installatiemedium waarvan u hebt opgestart (USB-stick of dvd) zodra hij uit is, maar niet deze schijf. Start een computer vanaf deze schijf om het nieuwe systeem te gebruiken: kies haar in het opstartmenu van de computer. De schijven in deze computer zijn niet veranderd.';

  @override
  String get doneVerified =>
      'Elke instelling is gecontroleerd, en elke andere schijf is precies zoals voorheen.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Blijft aan. Bij de eerste start laat je $distro één keer toe, met een code die aan het eind wordt getoond.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Uit. $distro start ook zonder. Op de laatste pagina staat wat je moet doen als je het ooit aanzet.';
  }

  @override
  String get secureBootTitle => 'Eén keer, bij de eerste start';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot blijft aan, dus Windows start zoals altijd. Bij de eerste start vraagt een blauw scherm één keer om de sleutel van $distro in te schrijven:';
  }

  @override
  String get secureBootStepKey =>
      'Druk op een toets als ‘Press any key to perform MOK management’ verschijnt.';

  @override
  String get secureBootStepEnroll =>
      'Kies ‘Enroll MOK’, daarna ‘Continue’ en ‘Yes’.';

  @override
  String get secureBootStepCode => 'Typ deze code en druk op Enter:';

  @override
  String get secureBootStepReboot => 'Kies ‘Reboot’.';

  @override
  String get secureBootWriteDown =>
      'Schrijf de code op voordat je uitschakelt. Hij wordt alleen hier getoond.';

  @override
  String get secureBootMissed =>
      'Zegt de computer in plaats daarvan ‘Verification failed’, druk dan op Enter en ga verder met ‘Enroll MOK’.';

  @override
  String get secureBootFromDisk =>
      'Secure Boot staat aan. Bij de eerste start meldt de computer ‘Verification failed’. Druk op Enter, daarna:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Kies ‘Enroll key from disk’, dan de schijf en het bestand $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Kies ‘Continue’ en ‘Yes’, daarna ‘Reboot’.';

  @override
  String secureBootIsolated(String file) {
    return 'Op een computer met Secure Boot vraagt deze schijf bij de eerste start één keer om zijn sleutel in te schrijven: druk na ‘Verification failed’ op Enter, kies ‘Enroll key from disk’ en het bestand $file bovenaan de schijf.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'Op elke andere computer met Secure Boot vraagt deze schijf bij de eerste start één keer om zijn sleutel in te schrijven: druk na ‘Verification failed’ op Enter, kies ‘Enroll key from disk’ en het bestand $file bovenaan de schijf.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'In de lijst van MokManager is het de vermelding $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Secure Boot staat uit op deze computer, en $distro start ook zonder. Zet je het ooit aan, dan meldt de volgende start één keer ‘Verification failed’: druk op Enter, kies ‘Enroll key from disk’ en het bestand $file, daarna ‘Continue’ en ‘Yes’.';
  }

  @override
  String get shutDownNow => 'Nu uitschakelen';

  @override
  String get keepExploring => 'Verder verkennen';

  @override
  String get failedTitle => 'De installatie is niet voltooid';

  @override
  String failedBody(String step) {
    return 'Ze is gestopt bij deze stap: $step. Er is niets meer aangekoppeld en de schrijfbeveiliging van de andere schijven is opgeheven.';
  }

  @override
  String get failedHelperGone =>
      'Het deel van het installatieprogramma dat met de schijven werkt, is onverwacht gestopt.';

  @override
  String get failedDetails => 'Wat er gebeurde';

  @override
  String get showLog => 'Logboek tonen';

  @override
  String get hideLog => 'Logboek verbergen';

  @override
  String logPath(String path) {
    return 'Het volledige logboek staat in $path.';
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
  String get diskUnnamed => 'Schijf';
}
