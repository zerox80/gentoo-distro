// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for German (`de`).
class AppLocalizationsDe extends AppLocalizations {
  AppLocalizationsDe([String locale = 'de']) : super(locale);

  @override
  String appTitle(String distro) {
    return '$distro installieren';
  }

  @override
  String get sidebarSafe =>
      'Auf Ihren Datenträgern ändert sich nichts, bevor Sie auf der letzten Seite bestätigen.';

  @override
  String get tryLive => 'Live-System ausprobieren';

  @override
  String get tryLiveHint =>
      'Alle bisherigen Angaben bleiben erhalten. Der Installer im Dock bringt Sie zurück.';

  @override
  String get stepLanguage => 'Sprache';

  @override
  String get stepKeyboard => 'Tastatur';

  @override
  String get stepTimezone => 'Zeitzone';

  @override
  String get stepDisk => 'Datenträger';

  @override
  String get stepEncryption => 'Verschlüsselung';

  @override
  String get encryptionSubtitle =>
      'Wählen Sie, ob Ihre Dateien verschlüsselt werden und wie das System bei jedem Start geöffnet wird.';

  @override
  String get stepSoftware => 'Software';

  @override
  String get stepAccount => 'Konto';

  @override
  String get stepSummary => 'Zusammenfassung';

  @override
  String get stepInstall => 'Installation';

  @override
  String get back => 'Zurück';

  @override
  String get next => 'Weiter';

  @override
  String get close => 'Schließen';

  @override
  String get retry => 'Erneut versuchen';

  @override
  String get searchClear => 'Suche leeren';

  @override
  String get loadingTitle => 'Wird vorbereitet …';

  @override
  String get loadingBody =>
      'Die Datenträger dieses Computers werden angesehen.';

  @override
  String get alreadyRunningTitle => 'Das Installationsprogramm läuft bereits';

  @override
  String get alreadyRunningBody =>
      'In einem anderen Fenster läuft bereits eine Installation. Ein zweites Installationsprogramm würde sie stören, deshalb wurde keines gestartet. Wenn Sie das Fenster nicht finden, warten Sie ein paar Minuten; ändert sich nichts, starten Sie den Computer neu.';

  @override
  String get helperFailedTitle =>
      'Das Installationsprogramm konnte nicht starten';

  @override
  String get helperFailedBody =>
      'Der Teil des Installationsprogramms, der mit den Datenträgern arbeitet, hat nicht geantwortet. An diesem Computer wurde nichts verändert.';

  @override
  String welcomeTitle(String distro) {
    return 'Willkommen bei $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Wählen Sie Ihre Sprache. Sie gilt für dieses Installationsprogramm und für das installierte System.';

  @override
  String get languageSearchHint => 'Sprachen durchsuchen';

  @override
  String languageNotTranslated(String language) {
    return 'Dieses Installationsprogramm ist noch nicht in $language übersetzt und wird deshalb auf Englisch angezeigt. Das installierte System verwendet $language.';
  }

  @override
  String noMatch(String query) {
    return 'Nichts passt zu „$query“.';
  }

  @override
  String get keyboardTitle => 'Tastaturbelegung';

  @override
  String get keyboardSubtitle =>
      'Wählen Sie die Belegung Ihrer Tastatur. Sie gilt sofort, Sie können sie unten ausprobieren.';

  @override
  String get keyboardSearchHint => 'Tastaturbelegungen durchsuchen';

  @override
  String get keyboardVariants => 'Varianten';

  @override
  String get keyboardStandard => 'Standard';

  @override
  String get keyboardTestLabel => 'Tastatur ausprobieren';

  @override
  String get keyboardTestHint =>
      'Tippen Sie ein paar Buchstaben, Ziffern und Sonderzeichen';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'Neben $layout wird Englisch (USA) hinzugefügt, damit Sie Benutzernamen und Befehle tippen können. Mit Super+Leertaste wechseln Sie zwischen beiden.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Damit Sie $language tippen können, wird auch die Eingabemethode $engine eingerichtet. Mit Super+Leertaste wechseln Sie zwischen ihr und der Belegung.';
  }

  @override
  String get timezoneTitle => 'Zeitzone';

  @override
  String get timezoneSubtitle =>
      'Wählen Sie, wo Sie sind, damit die Uhr die richtige Zeit zeigt.';

  @override
  String get timezoneSearchHint => 'Städte und Länder durchsuchen';

  @override
  String get timezoneUtc => 'Koordinierte Weltzeit';

  @override
  String get diskTitle => 'Installationsziel';

  @override
  String diskSubtitle(String distro) {
    return 'Wählen Sie, wohin $distro installiert wird.';
  }

  @override
  String get diskInternal => 'Intern';

  @override
  String get diskExternal => 'Extern';

  @override
  String get diskEmpty => 'Leer';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows mit BitLocker';

  @override
  String get diskData => 'Enthält Daten';

  @override
  String get diskLiveMedium => 'Das ist das Installationsmedium';

  @override
  String get diskInUse => 'Wird vom laufenden System verwendet';

  @override
  String diskTooSmall(String size) {
    return 'Zu klein: Es werden mindestens $size gebraucht';
  }

  @override
  String get diskReadOnly => 'Schreibgeschützt';

  @override
  String get diskMbr =>
      'MBR-Partitionstabelle: Ihr freier Platz kann nicht genutzt werden';

  @override
  String get diskMounted =>
      'Auf dem Schreibtisch geöffnet; wird vor der Installation geschlossen';

  @override
  String get diskNoneTitle => 'Kein geeigneter Datenträger gefunden';

  @override
  String diskNoneBody(String distro, String size) {
    return 'In diesem Computer gibt es keinen Datenträger, auf den $distro installiert werden kann. Schließen Sie einen Datenträger mit mindestens $size an und suchen Sie erneut.';
  }

  @override
  String get diskRescan => 'Erneut suchen';

  @override
  String get methodTitle => 'Wie soll dieser Datenträger verwendet werden?';

  @override
  String get choiceIsolatedTitle => 'Diesen externen Datenträger verwenden';

  @override
  String get choiceIsolatedEraseTitle =>
      'Diesen externen Datenträger löschen und verwenden';

  @override
  String get choiceIsolatedDetail =>
      'Das System und sein Bootloader kommen nur auf diesen Datenträger. Die Datenträger in diesem Computer und seine Firmware-Einstellungen werden nicht verändert, und der Datenträger startet auch an anderen Computern.';

  @override
  String get choiceFreeSpaceTitle => 'Neben dem Vorhandenen installieren';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Nutzt die $size nicht zugewiesenen Platz auf diesem Datenträger. Jede vorhandene Partition bleibt, wie sie ist.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return '$partition ersetzen';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Diese Partition wird gelöscht; alle anderen Partitionen bleiben erhalten.';
  }

  @override
  String get choiceUnknownContents => 'Unbekannter Inhalt';

  @override
  String get choiceExternalKept =>
      'Außerhalb dieses Datenträgers wird nichts verändert. Zum Starten wählen Sie den Datenträger im Bootmenü des Computers; das geht auch an anderen Computern.';

  @override
  String get choiceExternalEsp =>
      'Dort wird außerdem eine kleine EFI-Systempartition angelegt, von der Computer starten.';

  @override
  String get choiceEraseTitle => 'Den ganzen Datenträger löschen';

  @override
  String choiceEraseDetail(String distro) {
    return 'Alles auf diesem Datenträger wird entfernt, und der Datenträger wird für $distro verwendet.';
  }

  @override
  String get choiceUseTitle => 'Den ganzen Datenträger verwenden';

  @override
  String get choiceUseDetail =>
      'Der Datenträger ist leer und wird vollständig verwendet.';

  @override
  String makeRoomHint(String size) {
    return 'Um neben Windows zu installieren, machen Sie zuerst mindestens $size frei: Verkleinern Sie die Windows-Partition mit der Datenträgerverwaltung von Windows und suchen Sie dann erneut.';
  }

  @override
  String get encryptTitle => 'System verschlüsseln';

  @override
  String get encryptBody =>
      'Ihre Dateien lassen sich dann nur mit einem Passwort lesen, das bei jedem Start abgefragt wird. Sie bleiben geschützt, wenn der Computer verloren geht oder gestohlen wird.';

  @override
  String get encryptionNoneTitle => 'Nicht verschlüsseln';

  @override
  String get encryptionNoneBody =>
      'Wer den Datenträger hat, kann Ihre Dateien lesen, zum Beispiel nachdem er ihn ausgebaut hat.';

  @override
  String get encryptionPasswordTitle => 'Mit Passwort bei jedem Start';

  @override
  String get encryptNoRoom =>
      'Hier ist kein Platz für ein verschlüsseltes System: Es braucht 2 GiB mehr für eine eigene Startpartition.';

  @override
  String get encryptPassword => 'Passwort für den Datenträger';

  @override
  String get encryptRepeat => 'Passwort für den Datenträger wiederholen';

  @override
  String get encryptWarning =>
      'Ohne dieses Passwort kann niemand die Dateien wieder lesen, auch Sie nicht. Schreiben Sie es auf und bewahren Sie es sicher auf.';

  @override
  String get passphraseGenerate =>
      'Passwort aus fünf zufälligen Wörtern erzeugen';

  @override
  String get passphraseGenerateAgain => 'Fünf andere Wörter erzeugen';

  @override
  String get passphraseGenerateFailed =>
      'Hier konnte kein Passwort erzeugt werden. Geben Sie ein eigenes ein.';

  @override
  String get passphraseGeneratedTitle => 'Fünf zufällig gewählte Wörter';

  @override
  String get passphraseGeneratedBody =>
      'Sie sind jetzt das Passwort für den Datenträger, genau wie angezeigt: Jedes Wort beginnt mit einem Großbuchstaben, dazwischen stehen Bindestriche, und eine Ziffer gehört dazu. Schreiben Sie sie auf und bewahren Sie sie sicher auf.';

  @override
  String get passphraseQrBody =>
      'Oder scannen Sie diesen Code mit einem Telefon und bewahren Sie die Wörter dort auf, zum Beispiel in einem Passwortmanager. Bietet der Scanner an, im Internet nach ihnen zu suchen, kopieren Sie sie stattdessen.';

  @override
  String passphraseQrApps(String android) {
    return 'Ein quelloffener Scanner, der kein Internet braucht: $android für Android. Die Kamera eines iPhones liest den Code ebenfalls.';
  }

  @override
  String get passphraseQrLabel => 'QR-Code der fünf Wörter';

  @override
  String get tpmUnlockTitle => 'Mit dem TPM dieses Computers entsperren';

  @override
  String get tpmUnlockBody =>
      'Das System startet dann ohne das Passwort, solange Secure Boot an bleibt und sich am Start nichts ändert. Kommt der Datenträger in einen anderen Computer oder ändert sich etwas am Start, wird wieder nach dem Passwort gefragt. Wer den Computer hat, kommt bis zur Anmeldung: Geben Sie Ihrem Konto ein gutes Passwort.';

  @override
  String get tpmUnlockExternal =>
      'Einen externen Datenträger öffnet so immer nur ein Computer: An einem anderen wird nach dem Passwort gefragt, und ab dann öffnet ihn stattdessen dieser Computer.';

  @override
  String get tpmUnlockAutologin =>
      'Die automatische Anmeldung bleibt dabei aus.';

  @override
  String get errorPassphraseEmpty =>
      'Geben Sie ein Passwort für den Datenträger ein.';

  @override
  String errorPassphraseShort(int count) {
    return 'Verwenden Sie mindestens $count Zeichen.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Verwenden Sie nur lateinische Buchstaben, Ziffern und Zeichen: Beim Start tippt die Tastatur lateinische Buchstaben.';

  @override
  String get errorPassphraseInvalid =>
      'Das Passwort enthält Zeichen, die sich nicht tippen lassen.';

  @override
  String get errorPassphraseMismatch =>
      'Die beiden Passwörter stimmen nicht überein.';

  @override
  String get summaryEncryption => 'Verschlüsselung';

  @override
  String get summaryEncryptionOn =>
      'Ein: Das Passwort des Datenträgers wird bei jedem Start abgefragt';

  @override
  String get summaryEncryptionTpm =>
      'Ein: Das TPM dieses Computers entsperrt; das Passwort wird nur beim ersten Start einmal abgefragt';

  @override
  String get recommended => 'Empfohlen';

  @override
  String choiceShrinkTitle(String name) {
    return 'Neben $name installieren';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name behält alle Dateien und wird kleiner; $distro bekommt den frei werdenden Platz. Verschieben Sie die Linie, um den Platz aufzuteilen.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name behält $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro bekommt $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Vorschlag: halbe-halbe, solange $name genug Platz zum Wachsen behält.';
  }

  @override
  String get shareUseSuggested => 'Vorschlag übernehmen';

  @override
  String shareSlider(String name, String distro) {
    return 'Platz für $name und für $distro';
  }

  @override
  String sizeFree(String size) {
    return '$size bleiben frei';
  }

  @override
  String sizeSlider(String distro) {
    return 'Platz für $distro';
  }

  @override
  String get sizeUseAll => 'Alles nutzen';

  @override
  String get sizeHint =>
      'Der Rest bleibt frei, etwa für eine eigene Partition später.';

  @override
  String confirmBackup(String partition) {
    return 'Meine wichtigen Dateien auf $partition sind gesichert';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'Windows auf $partition wurde nicht vollständig heruntergefahren (Ruhezustand oder Schnellstart) und lässt sich jetzt nicht verkleinern. Starten Sie Windows, schalten Sie den Schnellstart aus, fahren Sie es herunter und suchen Sie dann erneut.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows möchte $partition zuerst prüfen. Starten Sie Windows zweimal und suchen Sie dann erneut.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition ist zu voll, um Platz für $distro abzugeben.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition lässt sich nicht verkleinern.';
  }

  @override
  String a11yDisk(String parts) {
    return 'Der Datenträger von Anfang bis Ende: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, bleibt wie es ist';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, neu';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Schritt $number von $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Schritt $number von $count: $title, erledigt';
  }

  @override
  String get slidesPause => 'Bilder anhalten';

  @override
  String get slidesPlay => 'Bilder abspielen';

  @override
  String get diskNow => 'Jetzt';

  @override
  String get diskAfter => 'Nach der Installation';

  @override
  String get segFree => 'Freier Platz';

  @override
  String get segEsp => 'EFI-Systempartition';

  @override
  String get segMsr => 'Microsoft-reserviert';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Windows-Wiederherstellung';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Auslagerung';

  @override
  String get segData => 'Daten';

  @override
  String get segUnknown => 'Unbekannt';

  @override
  String get segNewEsp => 'Neue EFI-Systempartition';

  @override
  String get softwareTitle => 'Zusätzliche Software';

  @override
  String get softwareSubtitle =>
      'Wird von diesem Medium installiert, ohne Internetverbindung. Diese Bestandteile sind nicht quelloffen oder durch Patente geschützt.';

  @override
  String get extraMultimediaTitle => 'Zusätzliche Medienformate';

  @override
  String get extraMultimediaBody =>
      'Spielt H.264, H.265 und andere patentbelastete Videoformate im eingebauten Videoplayer ab und öffnet RAR-Archive. Ob diese Formate ohne Lizenz genutzt werden dürfen, hängt davon ab, wo Sie leben.';

  @override
  String get extraNvidiaCurrentTitle => 'NVIDIA-Grafiktreiber';

  @override
  String get extraNvidiaCurrentBody =>
      'Der eigene Treiber von NVIDIA. Er ist nicht quelloffen.';

  @override
  String get extraNvidia580Title => 'NVIDIA-Grafiktreiber (Serie 580)';

  @override
  String get extraNvidia580Body =>
      'Der eigene Treiber von NVIDIA in der letzten Serie, die diese ältere Grafikkarte unterstützt. Er ist nicht quelloffen.';

  @override
  String driverDetected(String device) {
    return '$device: in diesem Computer gefunden.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: Diese Karte steht nicht in der Liste der von NVIDIA unterstützten Karten, deshalb wird der quelloffene Treiber verwendet.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA unterstützt diese Karte nur in der Treiberserie $series, die nicht mitgeliefert wird, deshalb wird der quelloffene Treiber verwendet.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: Der passende Treiber ist nicht auf diesem Installationsmedium, deshalb wird der quelloffene Treiber verwendet.';
  }

  @override
  String get accountTitle => 'Ihr Konto';

  @override
  String get accountSubtitle =>
      'Dieses Konto ist ein Administrator: Es kann Software installieren und Einstellungen ändern, bestätigt mit seinem Passwort.';

  @override
  String get fullNameLabel => 'Vollständiger Name';

  @override
  String get usernameLabel => 'Benutzername';

  @override
  String get usernameHelp => 'Zum Anmelden und für Ihren persönlichen Ordner.';

  @override
  String get hostnameLabel => 'Gerätename';

  @override
  String get hostnameHelp =>
      'So erscheint dieser Computer für andere im Netzwerk.';

  @override
  String get passwordLabel => 'Passwort';

  @override
  String get passwordRepeatLabel => 'Passwort wiederholen';

  @override
  String get passwordShow => 'Passwort anzeigen';

  @override
  String get passwordHide => 'Passwort verbergen';

  @override
  String get passwordWeak => 'Schwach';

  @override
  String get passwordFair => 'Mittel';

  @override
  String get passwordGood => 'Gut';

  @override
  String get passwordStrong => 'Stark';

  @override
  String get passwordWeakHint =>
      'Ein längeres Passwort oder eines mit Ziffern und Sonderzeichen ist schwerer zu erraten.';

  @override
  String get capsLockOn => 'Die Feststelltaste ist aktiv.';

  @override
  String typingWith(String layout) {
    return 'Sie tippen mit $layout.';
  }

  @override
  String get autologinLabel => 'Automatisch anmelden';

  @override
  String get autologinHelp =>
      'Startet den Schreibtisch, ohne nach dem Passwort zu fragen. Dann kann jeder, der an diesen Computer kommt, ihn benutzen.';

  @override
  String get autologinTpmOff =>
      'Aus, solange das TPM den Datenträger entsperrt: Sonst käme jeder, der den Computer einschaltet, an Ihre Dateien.';

  @override
  String get errorUsernameEmpty => 'Geben Sie einen Benutzernamen ein.';

  @override
  String get errorUsernameInvalid =>
      'Beginnen Sie mit einem Kleinbuchstaben und verwenden Sie nur Kleinbuchstaben, Ziffern, „-“ und „_“ – höchstens 32.';

  @override
  String get errorUsernameTaken =>
      'Dieser Name wird bereits vom System verwendet. Wählen Sie einen anderen.';

  @override
  String get errorHostnameInvalid =>
      'Verwenden Sie Kleinbuchstaben, Ziffern und „-“ – höchstens 63, und „-“ nicht am Anfang oder Ende.';

  @override
  String get errorFullnameInvalid =>
      'Der vollständige Name darf weder „:“ noch „,“ enthalten.';

  @override
  String get errorPasswordEmpty => 'Geben Sie ein Passwort ein.';

  @override
  String get errorPasswordMismatch => 'Die Passwörter stimmen nicht überein.';

  @override
  String get summaryTitle => 'Bereit zur Installation';

  @override
  String get summarySubtitle =>
      'Prüfen Sie alles noch einmal. Bisher wurde nichts verändert.';

  @override
  String get summaryRegion => 'Sprache und Region';

  @override
  String get summaryLanguage => 'Sprache';

  @override
  String get summaryKeyboard => 'Tastatur';

  @override
  String get summaryTimezone => 'Zeitzone';

  @override
  String get summaryAccount => 'Konto';

  @override
  String get summaryUser => 'Benutzer';

  @override
  String get summaryComputer => 'Gerätename';

  @override
  String get summaryAutologin => 'Automatische Anmeldung';

  @override
  String get on => 'Ein';

  @override
  String get off => 'Aus';

  @override
  String get summaryDisk => 'Datenträger';

  @override
  String get summarySoftware => 'Zusätzliche Software';

  @override
  String get summaryNoSoftware => 'Keine';

  @override
  String get change => 'Ändern';

  @override
  String get untouchedTitle => 'Was unverändert bleibt';

  @override
  String untouchedDisk(String disk) {
    return '$disk: während der Installation schreibgeschützt';
  }

  @override
  String get untouchedFirmware =>
      'Die Starteinträge in der Firmware dieses Computers: nicht verändert';

  @override
  String untouchedPartitions(String partitions) {
    return 'Bleiben auf diesem Datenträger: $partitions';
  }

  @override
  String get untouchedNothing =>
      'In diesem Computer gibt es keinen anderen Datenträger.';

  @override
  String get confirmTitle => 'Bitte bestätigen';

  @override
  String confirmErase(String disk) {
    return 'Alles auf $disk löschen';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Dadurch wird die Windows-Installation auf diesem Datenträger gelöscht';

  @override
  String get confirmWindowsBootFiles =>
      'Dieser Datenträger enthält eine EFI-Systempartition, von der ein Windows auf einem anderen Datenträger starten kann. Wird sie gelöscht, startet dieses Windows möglicherweise nicht mehr';

  @override
  String confirmPartition(String partition) {
    return 'Die Partition $partition löschen';
  }

  @override
  String get confirmRecoveryKey =>
      'Ich habe den BitLocker-Wiederherstellungsschlüssel für Windows zur Hand';

  @override
  String get notesTitle => 'Gut zu wissen';

  @override
  String get noteBitlockerPresent =>
      'Halten Sie Ihren BitLocker-Wiederherstellungsschlüssel bereit. Windows fragt danach, wenn Firmware-Einstellungen wie Secure Boot geändert werden.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows erscheint nicht im Startmenü von $distro, weil BitLocker nur entsperrt, wenn die Firmware Windows direkt startet. Starten Sie Windows über das Startmenü Ihres Computers.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Bestätigen Sie, dass Sie den BitLocker-Wiederherstellungsschlüssel haben.';

  @override
  String get noteEraseNotConfirmed =>
      'Bestätigen Sie, dass dieser Datenträger gelöscht werden darf.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Bestätigen Sie, dass Windows auf diesem Datenträger gelöscht werden darf.';

  @override
  String get noteWindowsBootAtRisk =>
      'Ein Windows auf einem anderen Datenträger startet möglicherweise von der EFI-Systempartition dieses Datenträgers. Wird dieser Datenträger gelöscht, startet dieses Windows vielleicht nicht mehr; bestätigen Sie, dass das in Ordnung ist.';

  @override
  String get noteTargetMounted =>
      'Der Schreibtisch hat diesen Datenträger geöffnet. Er wird geschlossen, bevor etwas geschrieben wird.';

  @override
  String get noteBiosDualboot =>
      'Neben Windows zu installieren ist mit dem herkömmlichen BIOS dieses Computers nicht möglich.';

  @override
  String get noteTargetChanged =>
      'Der Datenträger ist nicht mehr der gewählte: Ein anderes Laufwerk trägt jetzt seinen Namen. Sehen Sie sich die Datenträger erneut an.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Dieser Datenträger ist zu klein für $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'Dieser Datenträger verwendet eine MBR-Partitionstabelle. Neben dem Vorhandenen zu installieren erfordert GPT.';

  @override
  String get noteExternalIsolated =>
      'Auf einen externen Datenträger kann nur eigenständig installiert werden, ohne diesen Computer zu verändern.';

  @override
  String get noteTargetInUse =>
      'Dieser Datenträger wird vom laufenden System verwendet.';

  @override
  String noteOther(String detail) {
    return 'Die Installation kann nicht fortgesetzt werden: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Einige Einstellungen brauchen noch einen Blick: Gehen Sie zurück zu „$page“.';
  }

  @override
  String get installButton => 'Installieren';

  @override
  String get eraseAndInstallButton => 'Löschen und installieren';

  @override
  String installingTitle(String distro) {
    return '$distro wird installiert';
  }

  @override
  String get installingSubtitle =>
      'Das dauert eine Weile. Sie können den Computer weiter benutzen, schalten Sie ihn aber nicht aus.';

  @override
  String get phasePrepare => 'Datenträger wird vorbereitet';

  @override
  String get phaseCopy => 'System wird kopiert';

  @override
  String get phaseMount => 'Kopiertes System wird vorbereitet';

  @override
  String get phaseConfigure =>
      'Sprache, Tastatur und Ihr Konto werden eingerichtet';

  @override
  String get phaseExtras => 'Zusätzliche Software wird installiert';

  @override
  String get phaseBootloader => 'Bootloader wird installiert';

  @override
  String get phaseVerify => 'Installierte Einstellungen werden geprüft';

  @override
  String get phaseFinish =>
      'Es wird geprüft, dass andere Systeme unverändert sind';

  @override
  String get phaseHelper => 'Verbindung zu den Datenträgern';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Noch etwa $minutes Minuten',
      one: 'Noch etwa 1 Minute',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Noch weniger als eine Minute';

  @override
  String get estimating => 'Die verbleibende Zeit wird geschätzt …';

  @override
  String get cannotClose =>
      'Das Installationsprogramm kann nicht geschlossen werden, während es installiert.';

  @override
  String get slideDockTitle => 'Ein Dock, das Ihnen gehört';

  @override
  String get slideDockBody =>
      'GDX Dock hält Ihre Lieblingsanwendungen griffbereit. Anheften, umsortieren oder in „Erweiterungen“ ausschalten.';

  @override
  String get slideFlathubTitle => 'Tausende Anwendungen von Flathub';

  @override
  String get slideFlathubBody =>
      'Die Anwendung „Software“ installiert von Flathub, und jede Anwendung läuft in ihrer eigenen Sandbox.';

  @override
  String get slidePackagesTitle => 'Software anderer Distributionen';

  @override
  String get slidePackagesBody =>
      'Öffnet .deb- und .rpm-Dateien. Was nicht zum System passt, läuft in einem eigenen Container.';

  @override
  String get slideUpdatesTitle =>
      'Aktualisierungen, die sich rückgängig machen lassen';

  @override
  String get slideUpdatesBody =>
      'Jede Aktualisierung beginnt mit einem Wiederherstellungspunkt, und eine durch einen Stromausfall unterbrochene Aktualisierung beendet sich von selbst.';

  @override
  String get slideSafetyTitle => 'Sicher für das, was schon da ist';

  @override
  String get slideSafetyBody =>
      'Während der Installation ist jeder andere Datenträger schreibgeschützt, und danach prüft das Installationsprogramm, dass sie genau so sind wie vorher.';

  @override
  String doneTitle(String distro) {
    return '$distro ist installiert';
  }

  @override
  String get doneBody =>
      'Schalten Sie den Computer aus. Wenn er aus ist, entfernen Sie das Installationsmedium (USB-Stick oder DVD). Schalten Sie ihn dann wieder ein: Ihr neues System startet.';

  @override
  String get doneTpm =>
      'Beim ersten Start wird das Passwort des Datenträgers noch einmal abgefragt. Danach entsperrt das TPM dieses Computers das System von selbst.';

  @override
  String get doneIsolatedBody =>
      'Schalten Sie den Computer aus. Wenn er aus ist, entfernen Sie das Installationsmedium, von dem Sie gestartet haben (USB-Stick oder DVD), aber nicht diesen Datenträger. Um das neue System zu benutzen, starten Sie einen Computer von diesem Datenträger: Wählen Sie ihn im Startmenü des Computers. Die Datenträger in diesem Computer wurden nicht verändert.';

  @override
  String get doneVerified =>
      'Jede Einstellung wurde geprüft, und jeder andere Datenträger ist genau so wie vorher.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Bleibt eingeschaltet. Beim ersten Start lassen Sie $distro einmal zu, mit einem Code, der am Ende angezeigt wird.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Aus. $distro startet auch ohne. Was zu tun ist, falls Sie es einmal einschalten, steht auf der letzten Seite.';
  }

  @override
  String get secureBootTitle => 'Einmal, beim ersten Start';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot bleibt eingeschaltet, Windows startet also wie bisher. Beim ersten Start fragt ein blauer Bildschirm einmal, ob der Schlüssel von $distro aufgenommen werden soll:';
  }

  @override
  String get secureBootStepKey =>
      'Wenn „Press any key to perform MOK management“ erscheint, drücken Sie eine Taste.';

  @override
  String get secureBootStepEnroll =>
      'Wählen Sie „Enroll MOK“, dann „Continue“ und „Yes“.';

  @override
  String get secureBootStepCode =>
      'Geben Sie diesen Code ein und drücken Sie die Eingabetaste:';

  @override
  String get secureBootStepReboot => 'Wählen Sie „Reboot“.';

  @override
  String get secureBootWriteDown =>
      'Schreiben Sie den Code auf, bevor Sie ausschalten. Er wird nur hier angezeigt.';

  @override
  String get secureBootMissed =>
      'Zeigt der Computer stattdessen „Verification failed“, drücken Sie die Eingabetaste und machen Sie bei „Enroll MOK“ weiter.';

  @override
  String get secureBootFromDisk =>
      'Secure Boot ist eingeschaltet. Beim ersten Start meldet der Computer „Verification failed“. Drücken Sie die Eingabetaste, dann:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Wählen Sie „Enroll key from disk“, dann den Datenträger und die Datei $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Wählen Sie „Continue“ und „Yes“, dann „Reboot“.';

  @override
  String secureBootIsolated(String file) {
    return 'Auf einem Computer mit Secure Boot fragt dieser Datenträger beim ersten Start einmal, ob sein Schlüssel aufgenommen werden soll: Drücken Sie nach „Verification failed“ die Eingabetaste, wählen Sie „Enroll key from disk“ und die Datei $file ganz oben auf dem Datenträger.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'An jedem anderen Computer mit Secure Boot fragt dieser Datenträger beim ersten Start einmal, ob sein Schlüssel aufgenommen werden soll: Drücken Sie nach „Verification failed“ die Eingabetaste, wählen Sie „Enroll key from disk“ und die Datei $file ganz oben auf dem Datenträger.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'In der Liste von MokManager ist es der Eintrag $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Secure Boot ist auf diesem Computer ausgeschaltet, und $distro startet auch ohne. Schalten Sie es einmal ein, meldet der nächste Start einmal „Verification failed“: Drücken Sie die Eingabetaste, wählen Sie „Enroll key from disk“ und die Datei $file, dann „Continue“ und „Yes“.';
  }

  @override
  String get shutDownNow => 'Jetzt ausschalten';

  @override
  String get keepExploring => 'Weiter ausprobieren';

  @override
  String get failedTitle => 'Die Installation wurde nicht abgeschlossen';

  @override
  String failedBody(String step) {
    return 'Sie ist bei diesem Schritt stehen geblieben: $step. Es ist nichts mehr eingehängt, und der Schreibschutz der anderen Datenträger ist aufgehoben.';
  }

  @override
  String get failedHelperGone =>
      'Der Teil des Installationsprogramms, der mit den Datenträgern arbeitet, wurde unerwartet beendet.';

  @override
  String get failedDetails => 'Was passiert ist';

  @override
  String get showLog => 'Protokoll anzeigen';

  @override
  String get hideLog => 'Protokoll verbergen';

  @override
  String logPath(String path) {
    return 'Das vollständige Protokoll liegt in $path.';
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
  String get diskUnnamed => 'Datenträger';
}
