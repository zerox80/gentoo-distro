// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Italian (`it`).
class AppLocalizationsIt extends AppLocalizations {
  AppLocalizationsIt([String locale = 'it']) : super(locale);

  @override
  String appTitle(String distro) {
    return 'Installa $distro';
  }

  @override
  String get sidebarSafe =>
      'Sui tuoi dischi non cambia nulla finché non confermi nell’ultima pagina.';

  @override
  String get tryLive => 'Prova il sistema live';

  @override
  String get tryLiveHint =>
      'Tutto ciò che hai scelto viene conservato. Il programma di installazione nel dock ti riporta qui.';

  @override
  String get stepLanguage => 'Lingua';

  @override
  String get stepKeyboard => 'Tastiera';

  @override
  String get stepTimezone => 'Fuso orario';

  @override
  String get stepDisk => 'Disco';

  @override
  String get stepEncryption => 'Cifratura';

  @override
  String get encryptionSubtitle =>
      'Scegli se cifrare i tuoi file e come il sistema viene aperto a ogni avvio.';

  @override
  String get stepSoftware => 'Software';

  @override
  String get stepAccount => 'Account';

  @override
  String get stepSummary => 'Riepilogo';

  @override
  String get stepInstall => 'Installazione';

  @override
  String get back => 'Indietro';

  @override
  String get next => 'Avanti';

  @override
  String get close => 'Chiudi';

  @override
  String get retry => 'Riprova';

  @override
  String get searchClear => 'Cancella la ricerca';

  @override
  String get loadingTitle => 'Preparazione…';

  @override
  String get loadingBody => 'Esame dei dischi di questo computer.';

  @override
  String get alreadyRunningTitle =>
      'Il programma di installazione è già in esecuzione';

  @override
  String get alreadyRunningBody =>
      'È in corso un’installazione in un’altra finestra. Un secondo programma di installazione la disturberebbe, quindi non ne è stato avviato nessuno. Se non trovi quella finestra, attendi qualche minuto; se non cambia nulla, riavvia il computer.';

  @override
  String get helperFailedTitle =>
      'Impossibile avviare il programma di installazione';

  @override
  String get helperFailedBody =>
      'La parte del programma di installazione che lavora sui dischi non ha risposto. Su questo computer non è stato modificato nulla.';

  @override
  String welcomeTitle(String distro) {
    return 'Benvenuto in $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Scegli la tua lingua. Vale per questo programma di installazione e per il sistema installato.';

  @override
  String get languageSearchHint => 'Cerca lingue';

  @override
  String languageNotTranslated(String language) {
    return 'Questo programma di installazione non è ancora tradotto in $language, quindi viene mostrato in inglese. Il sistema installato userà la lingua $language.';
  }

  @override
  String noMatch(String query) {
    return 'Nessun risultato per «$query».';
  }

  @override
  String get keyboardTitle => 'Disposizione della tastiera';

  @override
  String get keyboardSubtitle =>
      'Scegli la disposizione della tua tastiera. Ha effetto subito, così puoi provarla qui sotto.';

  @override
  String get keyboardSearchHint => 'Cerca disposizioni della tastiera';

  @override
  String get keyboardVariants => 'Varianti';

  @override
  String get keyboardStandard => 'Standard';

  @override
  String get keyboardTestLabel => 'Prova la tastiera';

  @override
  String get keyboardTestHint =>
      'Digita qualche lettera, cifra e carattere speciale';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'Accanto a $layout viene aggiunto l’inglese (USA), così puoi digitare nomi utente e comandi. Passa dall’una all’altra con Super+Spazio.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Per scrivere in $language viene configurato anche il metodo di input $engine. Passa da esso alla disposizione con Super+Spazio.';
  }

  @override
  String get timezoneTitle => 'Fuso orario';

  @override
  String get timezoneSubtitle =>
      'Scegli dove ti trovi, così l’orologio mostra l’ora giusta.';

  @override
  String get timezoneSearchHint => 'Cerca città e paesi';

  @override
  String get timezoneUtc => 'Tempo coordinato universale';

  @override
  String get diskTitle => 'Disco di installazione';

  @override
  String diskSubtitle(String distro) {
    return 'Scegli dove installare $distro.';
  }

  @override
  String get diskInternal => 'Interno';

  @override
  String get diskExternal => 'Esterno';

  @override
  String get diskEmpty => 'Vuoto';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows con BitLocker';

  @override
  String get diskData => 'Contiene dati';

  @override
  String get diskLiveMedium => 'È il supporto di installazione';

  @override
  String get diskInUse => 'In uso dal sistema in esecuzione';

  @override
  String diskTooSmall(String size) {
    return 'Troppo piccolo: servono almeno $size';
  }

  @override
  String get diskReadOnly => 'Protetto da scrittura';

  @override
  String get diskMbr =>
      'Tabella delle partizioni MBR: il suo spazio libero non può essere usato';

  @override
  String get diskMounted =>
      'Aperto sulla scrivania; viene chiuso prima dell’installazione';

  @override
  String get diskNoneTitle => 'Nessun disco adatto trovato';

  @override
  String diskNoneBody(String distro, String size) {
    return 'In questo computer non c’è alcun disco su cui installare $distro. Collega un disco di almeno $size e cerca di nuovo.';
  }

  @override
  String get diskRescan => 'Cerca di nuovo';

  @override
  String get methodTitle => 'Come va usato questo disco?';

  @override
  String get choiceIsolatedTitle => 'Usa questo disco esterno';

  @override
  String get choiceIsolatedEraseTitle =>
      'Cancella questo disco esterno e usalo';

  @override
  String get choiceIsolatedDetail =>
      'Il sistema e il suo boot loader vanno solo su questo disco. I dischi interni di questo computer e le impostazioni del suo firmware non vengono modificati, e il disco si avvia anche su altri computer.';

  @override
  String get choiceFreeSpaceTitle => 'Installa accanto a ciò che c’è';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Usa i $size di spazio non allocato di questo disco. Tutte le partizioni esistenti restano come sono.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'Sostituisci $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Questa partizione viene cancellata; tutte le altre vengono mantenute.';
  }

  @override
  String get choiceUnknownContents => 'Contenuto sconosciuto';

  @override
  String get choiceExternalKept =>
      'Nulla viene modificato al di fuori di questo disco. Per avviare il sistema, scegli questo disco nel menu di avvio del computer; funziona anche su altri computer.';

  @override
  String get choiceExternalEsp =>
      'Lì viene creata anche una piccola partizione di sistema EFI, da cui i computer si avviano.';

  @override
  String get choiceEraseTitle => 'Cancella l’intero disco';

  @override
  String choiceEraseDetail(String distro) {
    return 'Tutto ciò che si trova su questo disco viene rimosso e il disco viene usato per $distro.';
  }

  @override
  String get choiceUseTitle => 'Usa l’intero disco';

  @override
  String get choiceUseDetail => 'Il disco è vuoto e verrà usato completamente.';

  @override
  String makeRoomHint(String size) {
    return 'Per installare accanto a Windows, libera prima almeno $size: riduci la partizione di Windows con Gestione disco di Windows, poi cerca di nuovo.';
  }

  @override
  String get encryptTitle => 'Cifra il sistema';

  @override
  String get encryptBody =>
      'I tuoi file si potranno leggere solo con una password, richiesta a ogni avvio. Restano protetti se il computer viene perso o rubato.';

  @override
  String get encryptionNoneTitle => 'Non cifrare';

  @override
  String get encryptionNoneBody =>
      'Chi ha il disco può leggere i tuoi file, per esempio dopo averlo tolto dal computer.';

  @override
  String get encryptionPasswordTitle => 'Con una password a ogni avvio';

  @override
  String get encryptNoRoom =>
      'Qui non c’è spazio per un sistema cifrato: servono 2 GiB in più per una partizione di avvio a sé.';

  @override
  String get encryptPassword => 'Password del disco';

  @override
  String get encryptRepeat => 'Ripeti la password del disco';

  @override
  String get encryptWarning =>
      'Senza questa password nessuno potrà più leggere i file, nemmeno tu. Annotala e conservala in un posto sicuro.';

  @override
  String get passphraseGenerate => 'Crea una password di cinque parole a caso';

  @override
  String get passphraseGenerateAgain => 'Crea altre cinque parole';

  @override
  String get passphraseGenerateFailed =>
      'Qui non è stato possibile creare una password. Scrivine una tua.';

  @override
  String get passphraseGeneratedTitle => 'Cinque parole scelte a caso';

  @override
  String get passphraseGeneratedBody =>
      'Ora sono la password del disco, esattamente come mostrate: ogni parola inizia con una maiuscola, con trattini tra l’una e l’altra e una cifra. Annotale e conservale in un posto sicuro.';

  @override
  String get passphraseQrBody =>
      'Oppure scansiona questo codice con un telefono e conserva lì le parole, per esempio in un gestore di password. Se lo scanner propone di cercarle sul web, copiale invece.';

  @override
  String passphraseQrApps(String android) {
    return 'Uno scanner open source che non ha bisogno di internet: $android per Android. Anche la fotocamera di un iPhone legge il codice.';
  }

  @override
  String get passphraseQrLabel => 'Codice QR delle cinque parole';

  @override
  String get tpmUnlockTitle => 'Sblocca con il TPM di questo computer';

  @override
  String get tpmUnlockBody =>
      'Il sistema si avvierà quindi senza la password, finché Secure Boot resta attivo e nulla cambia all’avvio. La password viene chiesta di nuovo se il disco finisce in un altro computer o se cambia qualcosa all’avvio. Chi ha il computer arriva fino all’accesso: dai al tuo account una buona password.';

  @override
  String get tpmUnlockExternal =>
      'Su un disco esterno, un solo computer alla volta lo apre così: su un altro viene chiesta la password, e da quel momento è quel computer ad aprirlo.';

  @override
  String get tpmUnlockAutologin => 'L’accesso automatico resta disattivato.';

  @override
  String get errorPassphraseEmpty => 'Inserisci una password per il disco.';

  @override
  String errorPassphraseShort(int count) {
    return 'Usa almeno $count caratteri.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Usa solo lettere latine, cifre e simboli: all’avvio la tastiera scrive lettere latine.';

  @override
  String get errorPassphraseInvalid =>
      'La password contiene caratteri che non si possono digitare.';

  @override
  String get errorPassphraseMismatch => 'Le due password non coincidono.';

  @override
  String get summaryEncryption => 'Cifratura';

  @override
  String get summaryEncryptionOn =>
      'Attiva: la password del disco viene chiesta a ogni avvio';

  @override
  String get summaryEncryptionTpm =>
      'Attiva: lo sblocca il TPM di questo computer; la password viene chiesta una sola volta, al primo avvio';

  @override
  String get recommended => 'Consigliato';

  @override
  String choiceShrinkTitle(String name) {
    return 'Installa accanto a $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name conserva tutti i file e diventa più piccolo; $distro riceve lo spazio liberato. Sposta la linea per dividere lo spazio.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name conserva $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro riceve $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Suggerimento: metà ciascuno, finché $name ha spazio per crescere.';
  }

  @override
  String get shareUseSuggested => 'Usa il suggerimento';

  @override
  String shareSlider(String name, String distro) {
    return 'Spazio per $name e per $distro';
  }

  @override
  String sizeFree(String size) {
    return 'Restano liberi $size';
  }

  @override
  String sizeSlider(String distro) {
    return 'Spazio per $distro';
  }

  @override
  String get sizeUseAll => 'Usa tutto';

  @override
  String get sizeHint =>
      'Il resto rimane libero, per una tua partizione in seguito.';

  @override
  String confirmBackup(String partition) {
    return 'I miei file importanti su $partition hanno una copia di sicurezza';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'Windows su $partition non è stato spento del tutto (ibernazione o avvio rapido) e ora non può essere ridotto. Avvia Windows, disattiva l’avvio rapido, spegnilo e poi cerca di nuovo.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows vuole prima controllare $partition. Avvia Windows due volte, poi cerca di nuovo.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition è troppo pieno per cedere spazio a $distro.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition non può essere ridotto.';
  }

  @override
  String a11yDisk(String parts) {
    return 'Il disco dall’inizio alla fine: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, resta com’è';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, nuovo';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Passo $number di $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Passo $number di $count: $title, fatto';
  }

  @override
  String get slidesPause => 'Metti in pausa le immagini';

  @override
  String get slidesPlay => 'Riproduci le immagini';

  @override
  String get diskNow => 'Ora';

  @override
  String get diskAfter => 'Dopo l’installazione';

  @override
  String get segFree => 'Spazio libero';

  @override
  String get segEsp => 'Partizione di sistema EFI';

  @override
  String get segMsr => 'Riservata Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Ripristino di Windows';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Swap';

  @override
  String get segData => 'Dati';

  @override
  String get segUnknown => 'Sconosciuto';

  @override
  String get segNewEsp => 'Nuova partizione di sistema EFI';

  @override
  String get softwareTitle => 'Software aggiuntivo';

  @override
  String get softwareSubtitle =>
      'Installato da questo supporto, senza connessione a Internet. Questi componenti non sono open source o sono coperti da brevetti.';

  @override
  String get extraMultimediaTitle => 'Formati multimediali aggiuntivi';

  @override
  String get extraMultimediaBody =>
      'Riproduce H.264, H.265 e altri formati video coperti da brevetti nel lettore video integrato, e apre gli archivi RAR. Se si possano usare senza licenza dipende da dove vivi.';

  @override
  String get extraNvidiaCurrentTitle => 'Driver grafico NVIDIA';

  @override
  String get extraNvidiaCurrentBody =>
      'Il driver proprietario di NVIDIA. Non è open source.';

  @override
  String get extraNvidia580Title => 'Driver grafico NVIDIA (serie 580)';

  @override
  String get extraNvidia580Body =>
      'Il driver proprietario di NVIDIA nell’ultima serie che supporta questa scheda grafica più vecchia. Non è open source.';

  @override
  String driverDetected(String device) {
    return '$device: rilevata in questo computer.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: questa scheda non è nell’elenco delle schede supportate da NVIDIA, quindi viene usato il driver open source.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA supporta questa scheda solo con la serie di driver $series, che non è inclusa, quindi viene usato il driver open source.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: il driver adatto non è su questo supporto di installazione, quindi viene usato il driver open source.';
  }

  @override
  String get accountTitle => 'Il tuo account';

  @override
  String get accountSubtitle =>
      'Questo account è un amministratore: può installare software e cambiare le impostazioni, confermando con la sua password.';

  @override
  String get fullNameLabel => 'Nome completo';

  @override
  String get usernameLabel => 'Nome utente';

  @override
  String get usernameHelp => 'Per accedere e per la tua cartella personale.';

  @override
  String get hostnameLabel => 'Nome del computer';

  @override
  String get hostnameHelp =>
      'Come appare questo computer agli altri sulla rete.';

  @override
  String get passwordLabel => 'Password';

  @override
  String get passwordRepeatLabel => 'Ripeti la password';

  @override
  String get passwordShow => 'Mostra la password';

  @override
  String get passwordHide => 'Nascondi la password';

  @override
  String get passwordWeak => 'Debole';

  @override
  String get passwordFair => 'Discreta';

  @override
  String get passwordGood => 'Buona';

  @override
  String get passwordStrong => 'Forte';

  @override
  String get passwordWeakHint =>
      'Una password più lunga, o con cifre e simboli, è più difficile da indovinare.';

  @override
  String get capsLockOn => 'Il blocco maiuscole è attivo.';

  @override
  String typingWith(String layout) {
    return 'Stai digitando con $layout.';
  }

  @override
  String get autologinLabel => 'Accesso automatico';

  @override
  String get autologinHelp =>
      'Avvia la scrivania senza chiedere la password. Chiunque abbia accesso a questo computer potrà usarlo.';

  @override
  String get autologinTpmOff =>
      'Disattivato finché il TPM sblocca il disco: altrimenti chiunque accenda il computer arriverebbe ai tuoi file.';

  @override
  String get errorUsernameEmpty => 'Inserisci un nome utente.';

  @override
  String get errorUsernameInvalid =>
      'Inizia con una lettera minuscola e usa solo minuscole, cifre, «-» e «_», al massimo 32.';

  @override
  String get errorUsernameTaken =>
      'Questo nome è già usato dal sistema. Scegline un altro.';

  @override
  String get errorHostnameInvalid =>
      'Usa minuscole, cifre e «-», al massimo 63, senza «-» all’inizio o alla fine.';

  @override
  String get errorFullnameInvalid =>
      'Il nome completo non può contenere «:» né «,».';

  @override
  String get errorPasswordEmpty => 'Inserisci una password.';

  @override
  String get errorPasswordMismatch => 'Le password non coincidono.';

  @override
  String get summaryTitle => 'Pronto per l’installazione';

  @override
  String get summarySubtitle =>
      'Controlla tutto un’ultima volta. Finora non è stato modificato nulla.';

  @override
  String get summaryRegion => 'Lingua e regione';

  @override
  String get summaryLanguage => 'Lingua';

  @override
  String get summaryKeyboard => 'Tastiera';

  @override
  String get summaryTimezone => 'Fuso orario';

  @override
  String get summaryAccount => 'Account';

  @override
  String get summaryUser => 'Utente';

  @override
  String get summaryComputer => 'Nome del computer';

  @override
  String get summaryAutologin => 'Accesso automatico';

  @override
  String get on => 'Attivo';

  @override
  String get off => 'Disattivo';

  @override
  String get summaryDisk => 'Disco';

  @override
  String get summarySoftware => 'Software aggiuntivo';

  @override
  String get summaryNoSoftware => 'Nessuno';

  @override
  String get change => 'Modifica';

  @override
  String get untouchedTitle => 'Cosa resta intatto';

  @override
  String untouchedDisk(String disk) {
    return '$disk: protetto da scrittura durante l’installazione';
  }

  @override
  String get untouchedFirmware =>
      'Le voci di avvio nel firmware di questo computer: non modificate';

  @override
  String untouchedPartitions(String partitions) {
    return 'Mantenute su questo disco: $partitions';
  }

  @override
  String get untouchedNothing => 'In questo computer non c’è un altro disco.';

  @override
  String get confirmTitle => 'Conferma';

  @override
  String confirmErase(String disk) {
    return 'Cancella tutto su $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Questo elimina l’installazione di Windows su questo disco';

  @override
  String get confirmWindowsBootFiles =>
      'Questo disco contiene una partizione di sistema EFI da cui può avviarsi un Windows su un altro disco. Cancellarla può impedire l’avvio di quel Windows';

  @override
  String confirmPartition(String partition) {
    return 'Cancella la partizione $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'Ho a portata di mano la chiave di ripristino BitLocker di Windows';

  @override
  String get notesTitle => 'Buono a sapersi';

  @override
  String get noteBitlockerPresent =>
      'Tieni a portata di mano la chiave di ripristino BitLocker. Windows la chiede quando cambiano impostazioni del firmware come Secure Boot.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows non comparirà nel menu di avvio di $distro, perché BitLocker si sblocca solo quando il firmware avvia Windows direttamente. Avvia Windows dal menu di avvio del computer.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Conferma di avere la chiave di ripristino BitLocker.';

  @override
  String get noteEraseNotConfirmed =>
      'Conferma che questo disco può essere cancellato.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Conferma che il Windows su questo disco può essere eliminato.';

  @override
  String get noteWindowsBootAtRisk =>
      'Un Windows su un altro disco potrebbe avviarsi dalla partizione di sistema EFI di questo disco. Cancellare questo disco può impedirne l’avvio; conferma che va bene.';

  @override
  String get noteTargetMounted =>
      'La scrivania ha aperto questo disco. Verrà chiuso prima di scrivere qualsiasi cosa.';

  @override
  String get noteBiosDualboot =>
      'Con il BIOS tradizionale di questo computer non è possibile installare accanto a Windows.';

  @override
  String get noteTargetChanged =>
      'Il disco non è più quello scelto: ora un’altra unità ha il suo nome. Esamina di nuovo i dischi.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Questo disco è troppo piccolo per $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'Questo disco usa una tabella delle partizioni MBR. Per installare accanto a ciò che c’è serve GPT.';

  @override
  String get noteExternalIsolated =>
      'Su un disco esterno si può installare solo in modo autonomo, senza modificare questo computer.';

  @override
  String get noteTargetInUse =>
      'Questo disco è in uso dal sistema in esecuzione.';

  @override
  String noteOther(String detail) {
    return 'L’installazione non può proseguire: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Alcune impostazioni vanno ricontrollate: torna a «$page».';
  }

  @override
  String get installButton => 'Installa';

  @override
  String get eraseAndInstallButton => 'Cancella e installa';

  @override
  String installingTitle(String distro) {
    return 'Installazione di $distro';
  }

  @override
  String get installingSubtitle =>
      'Ci vuole un po’. Puoi continuare a usare il computer, ma non spegnerlo.';

  @override
  String get phasePrepare => 'Preparazione del disco';

  @override
  String get phaseCopy => 'Copia del sistema';

  @override
  String get phaseMount => 'Preparazione del sistema copiato';

  @override
  String get phaseConfigure => 'Impostazione di lingua, tastiera e account';

  @override
  String get phaseExtras => 'Installazione del software aggiuntivo';

  @override
  String get phaseBootloader => 'Installazione del boot loader';

  @override
  String get phaseVerify => 'Verifica delle impostazioni installate';

  @override
  String get phaseFinish => 'Verifica che gli altri sistemi siano intatti';

  @override
  String get phaseHelper => 'Comunicazione con i dischi';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Circa $minutes minuti rimanenti',
      one: 'Circa $minutes minuto rimanente',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Meno di un minuto rimanente';

  @override
  String get estimating => 'Stima del tempo rimanente…';

  @override
  String get cannotClose =>
      'Il programma di installazione non può essere chiuso mentre installa.';

  @override
  String get slideDockTitle => 'Un dock tutto tuo';

  @override
  String get slideDockBody =>
      'GDX Dock tiene a portata di mano le tue applicazioni preferite. Fissale, riordinale o disattivalo in Estensioni.';

  @override
  String get slideFlathubTitle => 'Migliaia di applicazioni da Flathub';

  @override
  String get slideFlathubBody =>
      'L’applicazione Software installa da Flathub, e ogni applicazione viene eseguita nel proprio ambiente isolato.';

  @override
  String get slidePackagesTitle => 'Software di altre distribuzioni';

  @override
  String get slidePackagesBody =>
      'Apre file .deb e .rpm. Ciò che non si adatta al sistema viene eseguito in un proprio container.';

  @override
  String get slideUpdatesTitle => 'Aggiornamenti che si possono annullare';

  @override
  String get slideUpdatesBody =>
      'Ogni aggiornamento inizia con un punto di ripristino, e un aggiornamento interrotto da un calo di corrente si completa da solo.';

  @override
  String get slideSafetyTitle => 'Sicuro per ciò che c’è già';

  @override
  String get slideSafetyBody =>
      'Durante l’installazione tutti gli altri dischi sono protetti da scrittura, e alla fine il programma verifica che siano esattamente come prima.';

  @override
  String doneTitle(String distro) {
    return '$distro è installato';
  }

  @override
  String get doneBody =>
      'Spegni il computer. Quando è spento, rimuovi il supporto di installazione (chiavetta USB o DVD). Poi riaccendilo: si avvierà il nuovo sistema.';

  @override
  String get doneTpm =>
      'Al primo avvio la password del disco viene chiesta ancora una volta. Dopo, il TPM di questo computer sblocca il sistema da solo.';

  @override
  String get doneIsolatedBody =>
      'Spegni il computer. Quando è spento, rimuovi il supporto di installazione da cui l’hai avviato (chiavetta USB o DVD), ma non questo disco. Per usare il nuovo sistema, avvia un computer da questo disco scegliendolo nel menu di avvio del computer. I dischi interni di questo computer non sono stati modificati.';

  @override
  String get doneVerified =>
      'Ogni impostazione è stata verificata, e tutti gli altri dischi sono esattamente come prima.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Resta attivo. Al primo avvio autorizzi $distro una volta sola, con un codice mostrato alla fine.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Disattivato. $distro si avvia anche senza. L’ultima pagina dice cosa fare se un giorno lo attivi.';
  }

  @override
  String get secureBootTitle => 'Una volta, al primo avvio';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot resta attivo, quindi Windows si avvia come prima. Al primo avvio una schermata blu chiede una volta di registrare la chiave di $distro:';
  }

  @override
  String get secureBootStepKey =>
      'Quando compare «Press any key to perform MOK management», premi un tasto.';

  @override
  String get secureBootStepEnroll =>
      'Scegli «Enroll MOK», poi «Continue» e «Yes».';

  @override
  String get secureBootStepCode => 'Digita questo codice e premi Invio:';

  @override
  String get secureBootStepReboot => 'Scegli «Reboot».';

  @override
  String get secureBootWriteDown =>
      'Annota il codice prima di spegnere. Viene mostrato solo qui.';

  @override
  String get secureBootMissed =>
      'Se invece il computer mostra «Verification failed», premi Invio e prosegui con «Enroll MOK».';

  @override
  String get secureBootFromDisk =>
      'Secure Boot è attivo. Al primo avvio il computer mostra «Verification failed». Premi Invio, poi:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Scegli «Enroll key from disk», poi il disco e il file $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Scegli «Continue» e «Yes», poi «Reboot».';

  @override
  String secureBootIsolated(String file) {
    return 'Su un computer con Secure Boot, questo disco chiede una volta, al primo avvio, di registrare la sua chiave: dopo «Verification failed» premi Invio, scegli «Enroll key from disk» e il file $file nella cartella principale del disco.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'Su qualsiasi altro computer con Secure Boot, questo disco chiede una volta, al primo avvio, di registrare la sua chiave: dopo «Verification failed» premi Invio, scegli «Enroll key from disk» e il file $file nella cartella principale del disco.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'Nell’elenco di MokManager è la voce chiamata $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Secure Boot è disattivato su questo computer e $distro si avvia anche senza. Se un giorno lo attivi, all’avvio successivo comparirà una volta «Verification failed»: premi Invio, scegli «Enroll key from disk» e il file $file, poi «Continue» e «Yes».';
  }

  @override
  String get shutDownNow => 'Spegni ora';

  @override
  String get keepExploring => 'Continua a esplorare';

  @override
  String get failedTitle => 'L’installazione non è stata completata';

  @override
  String failedBody(String step) {
    return 'Si è fermata in questo passaggio: $step. Non è più montato nulla, e la protezione da scrittura degli altri dischi è stata rimossa.';
  }

  @override
  String get failedHelperGone =>
      'La parte del programma di installazione che lavora sui dischi si è interrotta inaspettatamente.';

  @override
  String get failedDetails => 'Cosa è successo';

  @override
  String get showLog => 'Mostra il registro';

  @override
  String get hideLog => 'Nascondi il registro';

  @override
  String logPath(String path) {
    return 'Il registro completo si trova in $path.';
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
  String get diskUnnamed => 'Disco';
}
