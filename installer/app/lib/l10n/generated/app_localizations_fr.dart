// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for French (`fr`).
class AppLocalizationsFr extends AppLocalizations {
  AppLocalizationsFr([String locale = 'fr']) : super(locale);

  @override
  String appTitle(String distro) {
    return 'Installer $distro';
  }

  @override
  String get sidebarSafe =>
      'Rien ne change sur vos disques avant votre confirmation sur la dernière page.';

  @override
  String get tryLive => 'Essayer le système live';

  @override
  String get tryLiveHint =>
      'Tout ce qui a été choisi est conservé. Le programme d’installation dans le dock vous ramène ici.';

  @override
  String get stepLanguage => 'Langue';

  @override
  String get stepKeyboard => 'Clavier';

  @override
  String get stepTimezone => 'Fuseau horaire';

  @override
  String get stepDisk => 'Disque';

  @override
  String get stepEncryption => 'Chiffrement';

  @override
  String get encryptionSubtitle =>
      'Choisissez si vos fichiers sont chiffrés, et comment le système est ouvert à chaque démarrage.';

  @override
  String get stepSoftware => 'Logiciels';

  @override
  String get stepAccount => 'Compte';

  @override
  String get stepSummary => 'Récapitulatif';

  @override
  String get stepInstall => 'Installation';

  @override
  String get back => 'Précédent';

  @override
  String get next => 'Suivant';

  @override
  String get close => 'Fermer';

  @override
  String get retry => 'Réessayer';

  @override
  String get searchClear => 'Effacer la recherche';

  @override
  String get loadingTitle => 'Préparation…';

  @override
  String get loadingBody => 'Examen des disques de cet ordinateur.';

  @override
  String get alreadyRunningTitle =>
      'Le programme d’installation est déjà ouvert';

  @override
  String get alreadyRunningBody =>
      'Une installation est en cours dans une autre fenêtre. Un second programme d’installation la perturberait, il n’a donc pas été lancé. Si vous ne trouvez pas cette fenêtre, patientez quelques minutes ; si rien ne change, redémarrez l’ordinateur.';

  @override
  String get helperFailedTitle =>
      'Le programme d’installation n’a pas pu démarrer';

  @override
  String get helperFailedBody =>
      'La partie du programme d’installation qui travaille sur les disques n’a pas répondu. Rien n’a été modifié sur cet ordinateur.';

  @override
  String welcomeTitle(String distro) {
    return 'Bienvenue dans $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Choisissez votre langue. Elle sert à ce programme d’installation et au système installé.';

  @override
  String get languageSearchHint => 'Rechercher une langue';

  @override
  String languageNotTranslated(String language) {
    return 'Ce programme d’installation n’est pas encore traduit en $language ; il s’affiche donc en anglais. Le système installé utilisera la langue $language.';
  }

  @override
  String noMatch(String query) {
    return 'Aucun résultat pour « $query ».';
  }

  @override
  String get keyboardTitle => 'Disposition du clavier';

  @override
  String get keyboardSubtitle =>
      'Choisissez la disposition de votre clavier. Elle s’applique tout de suite : vous pouvez l’essayer ci-dessous.';

  @override
  String get keyboardSearchHint => 'Rechercher une disposition';

  @override
  String get keyboardVariants => 'Variantes';

  @override
  String get keyboardStandard => 'Standard';

  @override
  String get keyboardTestLabel => 'Essayer le clavier';

  @override
  String get keyboardTestHint =>
      'Tapez quelques lettres, chiffres et caractères spéciaux';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'L’anglais (États-Unis) est ajouté à côté de $layout, pour que vous puissiez saisir des noms d’utilisateur et des commandes. Passez de l’un à l’autre avec Super+Espace.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Pour écrire en $language, la méthode de saisie $engine est aussi configurée. Passez de la disposition à celle-ci avec Super+Espace.';
  }

  @override
  String get timezoneTitle => 'Fuseau horaire';

  @override
  String get timezoneSubtitle =>
      'Choisissez où vous vous trouvez, pour que l’horloge affiche la bonne heure.';

  @override
  String get timezoneSearchHint => 'Rechercher une ville ou un pays';

  @override
  String get timezoneUtc => 'Temps universel coordonné';

  @override
  String get diskTitle => 'Disque d’installation';

  @override
  String diskSubtitle(String distro) {
    return 'Choisissez où installer $distro.';
  }

  @override
  String get diskInternal => 'Interne';

  @override
  String get diskExternal => 'Externe';

  @override
  String get diskEmpty => 'Vide';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows avec BitLocker';

  @override
  String get diskData => 'Contient des données';

  @override
  String get diskLiveMedium => 'C’est le support d’installation';

  @override
  String get diskInUse => 'Utilisé par le système en cours';

  @override
  String diskTooSmall(String size) {
    return 'Trop petit : il faut au moins $size';
  }

  @override
  String get diskReadOnly => 'Protégé en écriture';

  @override
  String get diskMbr =>
      'Table de partitions MBR : son espace libre ne peut pas être utilisé';

  @override
  String get diskMounted =>
      'Ouvert sur le bureau ; il sera fermé avant l’installation';

  @override
  String get diskNoneTitle => 'Aucun disque adapté n’a été trouvé';

  @override
  String diskNoneBody(String distro, String size) {
    return 'Cet ordinateur ne contient aucun disque sur lequel installer $distro. Branchez un disque d’au moins $size et relancez la recherche.';
  }

  @override
  String get diskRescan => 'Chercher à nouveau';

  @override
  String get methodTitle => 'Comment utiliser ce disque ?';

  @override
  String get choiceIsolatedTitle => 'Utiliser ce disque externe';

  @override
  String get choiceIsolatedEraseTitle =>
      'Effacer ce disque externe et l’utiliser';

  @override
  String get choiceIsolatedDetail =>
      'Le système et son chargeur d’amorçage vont uniquement sur ce disque. Les disques internes de cet ordinateur et ses réglages du micrologiciel ne sont pas modifiés, et le disque démarre aussi sur d’autres ordinateurs.';

  @override
  String get choiceFreeSpaceTitle => 'Installer à côté de l’existant';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Utilise les $size d’espace non alloué de ce disque. Toutes les partitions existantes restent telles quelles.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'Remplacer $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Cette partition est effacée ; toutes les autres sont conservées.';
  }

  @override
  String get choiceUnknownContents => 'Contenu inconnu';

  @override
  String get choiceExternalKept =>
      'Rien n’est modifié en dehors de ce disque. Pour démarrer le système, choisissez ce disque dans le menu de démarrage de l’ordinateur ; cela fonctionne aussi sur d’autres ordinateurs.';

  @override
  String get choiceExternalEsp =>
      'Une petite partition système EFI, à partir de laquelle les ordinateurs démarrent, y est aussi créée.';

  @override
  String get choiceEraseTitle => 'Effacer tout le disque';

  @override
  String choiceEraseDetail(String distro) {
    return 'Tout le contenu de ce disque est supprimé et le disque est utilisé pour $distro.';
  }

  @override
  String get choiceUseTitle => 'Utiliser tout le disque';

  @override
  String get choiceUseDetail =>
      'Le disque est vide et sera utilisé entièrement.';

  @override
  String makeRoomHint(String size) {
    return 'Pour installer à côté de Windows, libérez d’abord au moins $size : réduisez la partition Windows avec la Gestion des disques de Windows, puis relancez la recherche.';
  }

  @override
  String get encryptTitle => 'Chiffrer le système';

  @override
  String get encryptBody =>
      'Vos fichiers ne peuvent alors être lus qu’avec un mot de passe, demandé à chaque démarrage. Ils restent protégés si l’ordinateur est perdu ou volé.';

  @override
  String get encryptionNoneTitle => 'Ne pas chiffrer';

  @override
  String get encryptionNoneBody =>
      'Quiconque a le disque peut lire vos fichiers, par exemple après l’avoir retiré de l’ordinateur.';

  @override
  String get encryptionPasswordTitle =>
      'Avec un mot de passe à chaque démarrage';

  @override
  String get encryptNoRoom =>
      'Il n’y a pas de place ici pour un système chiffré : il lui faut 2 Gio de plus, pour une partition de démarrage à part.';

  @override
  String get encryptPassword => 'Mot de passe du disque';

  @override
  String get encryptRepeat => 'Répéter le mot de passe du disque';

  @override
  String get encryptWarning =>
      'Sans ce mot de passe, personne ne pourra plus lire les fichiers, pas même vous. Notez-le et gardez-le en lieu sûr.';

  @override
  String get passphraseGenerate =>
      'Créer un mot de passe de cinq mots au hasard';

  @override
  String get passphraseGenerateAgain => 'Créer cinq autres mots';

  @override
  String get passphraseGenerateFailed =>
      'Aucun mot de passe n’a pu être créé ici. Saisissez le vôtre.';

  @override
  String get passphraseGeneratedTitle => 'Cinq mots choisis au hasard';

  @override
  String get passphraseGeneratedBody =>
      'Ils sont maintenant le mot de passe du disque, exactement comme affichés : chaque mot commence par une majuscule, avec des traits d’union entre eux et un chiffre. Notez-les et gardez-les en lieu sûr.';

  @override
  String get passphraseQrBody =>
      'Ou scannez ce code avec un téléphone et gardez-y les mots, par exemple dans un gestionnaire de mots de passe. Si le lecteur propose de les rechercher sur le Web, copiez-les plutôt.';

  @override
  String passphraseQrApps(String android) {
    return 'Un lecteur open source qui n’a pas besoin d’Internet : $android pour Android. L’appareil photo d’un iPhone lit aussi le code.';
  }

  @override
  String get passphraseQrLabel => 'Code QR des cinq mots';

  @override
  String get tpmUnlockTitle => 'Déverrouiller avec le TPM de cet ordinateur';

  @override
  String get tpmUnlockBody =>
      'Le système démarre alors sans le mot de passe, tant que Secure Boot reste activé et que rien ne change au démarrage. Le mot de passe est de nouveau demandé si le disque passe dans un autre ordinateur ou si quelque chose change au démarrage. Qui a l’ordinateur arrive jusqu’à la connexion : donnez un bon mot de passe à votre compte.';

  @override
  String get tpmUnlockExternal =>
      'Sur un disque externe, un seul ordinateur à la fois l’ouvre ainsi : sur un autre, le mot de passe est demandé, et dès lors c’est cet ordinateur qui l’ouvre à la place.';

  @override
  String get tpmUnlockAutologin => 'La connexion automatique reste désactivée.';

  @override
  String get errorPassphraseEmpty =>
      'Saisissez un mot de passe pour le disque.';

  @override
  String errorPassphraseShort(int count) {
    return 'Utilisez au moins $count caractères.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Utilisez uniquement des lettres latines, des chiffres et des symboles : au démarrage, le clavier tape des lettres latines.';

  @override
  String get errorPassphraseInvalid =>
      'Le mot de passe contient des caractères impossibles à taper.';

  @override
  String get errorPassphraseMismatch =>
      'Les deux mots de passe ne sont pas identiques.';

  @override
  String get summaryEncryption => 'Chiffrement';

  @override
  String get summaryEncryptionOn =>
      'Activé : le mot de passe du disque est demandé à chaque démarrage';

  @override
  String get summaryEncryptionTpm =>
      'Activé : déverrouillé par le TPM de cet ordinateur ; le mot de passe n’est demandé qu’une fois, au premier démarrage';

  @override
  String get recommended => 'Recommandé';

  @override
  String choiceShrinkTitle(String name) {
    return 'Installer à côté de $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name garde tous ses fichiers et devient plus petit ; $distro reçoit l’espace libéré. Déplacez la ligne pour partager l’espace.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name garde $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro reçoit $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Suggestion : moitié-moitié, tant que $name garde de la place pour grandir.';
  }

  @override
  String get shareUseSuggested => 'Prendre la suggestion';

  @override
  String shareSlider(String name, String distro) {
    return 'Espace pour $name et pour $distro';
  }

  @override
  String sizeFree(String size) {
    return '$size restent libres';
  }

  @override
  String sizeSlider(String distro) {
    return 'Espace pour $distro';
  }

  @override
  String get sizeUseAll => 'Tout utiliser';

  @override
  String get sizeHint =>
      'Le reste demeure libre, pour une partition à vous plus tard.';

  @override
  String confirmBackup(String partition) {
    return 'Mes fichiers importants sur $partition sont sauvegardés';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'Windows sur $partition n’a pas été complètement arrêté (veille prolongée ou démarrage rapide) et ne peut pas être réduit maintenant. Démarrez Windows, désactivez le démarrage rapide, arrêtez-le, puis recherchez à nouveau.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows veut d’abord vérifier $partition. Démarrez Windows deux fois, puis recherchez à nouveau.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition est trop plein pour céder de la place à $distro.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition ne peut pas être réduit.';
  }

  @override
  String a11yDisk(String parts) {
    return 'Le disque du début à la fin : $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, reste tel quel';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, nouveau';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Étape $number sur $count : $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Étape $number sur $count : $title, terminée';
  }

  @override
  String get slidesPause => 'Mettre les images en pause';

  @override
  String get slidesPlay => 'Lire les images';

  @override
  String get diskNow => 'Maintenant';

  @override
  String get diskAfter => 'Après l’installation';

  @override
  String get segFree => 'Espace libre';

  @override
  String get segEsp => 'Partition système EFI';

  @override
  String get segMsr => 'Réservée à Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Récupération Windows';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Mémoire d’échange';

  @override
  String get segData => 'Données';

  @override
  String get segUnknown => 'Inconnu';

  @override
  String get segNewEsp => 'Nouvelle partition système EFI';

  @override
  String get softwareTitle => 'Logiciels supplémentaires';

  @override
  String get softwareSubtitle =>
      'Installés depuis ce support, sans connexion à Internet. Ces composants ne sont pas libres ou sont soumis à des brevets.';

  @override
  String get extraMultimediaTitle => 'Formats multimédias supplémentaires';

  @override
  String get extraMultimediaBody =>
      'Lit le H.264, le H.265 et d’autres formats vidéo soumis à brevets dans le lecteur vidéo intégré, et ouvre les archives RAR. Le droit de les utiliser sans licence dépend de l’endroit où vous vivez.';

  @override
  String get extraNvidiaCurrentTitle => 'Pilote graphique NVIDIA';

  @override
  String get extraNvidiaCurrentBody =>
      'Le pilote propre à NVIDIA. Il n’est pas libre.';

  @override
  String get extraNvidia580Title => 'Pilote graphique NVIDIA (série 580)';

  @override
  String get extraNvidia580Body =>
      'Le pilote propre à NVIDIA, dans la dernière série qui prend en charge cette ancienne carte graphique. Il n’est pas libre.';

  @override
  String driverDetected(String device) {
    return '$device : détectée dans cet ordinateur.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device : cette carte n’est pas dans la liste des cartes prises en charge par NVIDIA ; le pilote libre est donc utilisé.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device : NVIDIA ne prend en charge cette carte que dans sa série de pilotes $series, qui n’est pas fournie ; le pilote libre est donc utilisé.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device : le pilote correspondant n’est pas sur ce support d’installation ; le pilote libre est donc utilisé.';
  }

  @override
  String get accountTitle => 'Votre compte';

  @override
  String get accountSubtitle =>
      'Ce compte est administrateur : il peut installer des logiciels et modifier les réglages, en confirmant avec son mot de passe.';

  @override
  String get fullNameLabel => 'Nom complet';

  @override
  String get usernameLabel => 'Nom d’utilisateur';

  @override
  String get usernameHelp =>
      'Pour vous connecter et pour votre dossier personnel.';

  @override
  String get hostnameLabel => 'Nom de l’ordinateur';

  @override
  String get hostnameHelp =>
      'Le nom sous lequel cet ordinateur apparaît sur le réseau.';

  @override
  String get passwordLabel => 'Mot de passe';

  @override
  String get passwordRepeatLabel => 'Confirmer le mot de passe';

  @override
  String get passwordShow => 'Afficher le mot de passe';

  @override
  String get passwordHide => 'Masquer le mot de passe';

  @override
  String get passwordWeak => 'Faible';

  @override
  String get passwordFair => 'Moyen';

  @override
  String get passwordGood => 'Bon';

  @override
  String get passwordStrong => 'Fort';

  @override
  String get passwordWeakHint =>
      'Un mot de passe plus long, ou contenant des chiffres et des symboles, est plus difficile à deviner.';

  @override
  String get capsLockOn => 'Le verrouillage des majuscules est activé.';

  @override
  String typingWith(String layout) {
    return 'Vous tapez avec la disposition $layout.';
  }

  @override
  String get autologinLabel => 'Connexion automatique';

  @override
  String get autologinHelp =>
      'Ouvre le bureau sans demander le mot de passe. Toute personne ayant accès à cet ordinateur pourra alors l’utiliser.';

  @override
  String get autologinTpmOff =>
      'Désactivée tant que le TPM déverrouille le disque : sinon, quiconque allume l’ordinateur accéderait à vos fichiers.';

  @override
  String get errorUsernameEmpty => 'Saisissez un nom d’utilisateur.';

  @override
  String get errorUsernameInvalid =>
      'Commencez par une lettre minuscule et n’utilisez que des minuscules, des chiffres, « - » et « _ » — 32 au maximum.';

  @override
  String get errorUsernameTaken =>
      'Ce nom est déjà utilisé par le système. Choisissez-en un autre.';

  @override
  String get errorHostnameInvalid =>
      'Utilisez des minuscules, des chiffres et « - » — 63 au maximum, sans « - » au début ni à la fin.';

  @override
  String get errorFullnameInvalid =>
      'Le nom complet ne doit contenir ni « : » ni « , ».';

  @override
  String get errorPasswordEmpty => 'Saisissez un mot de passe.';

  @override
  String get errorPasswordMismatch => 'Les mots de passe ne correspondent pas.';

  @override
  String get summaryTitle => 'Prêt pour l’installation';

  @override
  String get summarySubtitle =>
      'Vérifiez tout une dernière fois. Rien n’a encore été modifié.';

  @override
  String get summaryRegion => 'Langue et région';

  @override
  String get summaryLanguage => 'Langue';

  @override
  String get summaryKeyboard => 'Clavier';

  @override
  String get summaryTimezone => 'Fuseau horaire';

  @override
  String get summaryAccount => 'Compte';

  @override
  String get summaryUser => 'Utilisateur';

  @override
  String get summaryComputer => 'Nom de l’ordinateur';

  @override
  String get summaryAutologin => 'Connexion automatique';

  @override
  String get on => 'Activée';

  @override
  String get off => 'Désactivée';

  @override
  String get summaryDisk => 'Disque';

  @override
  String get summarySoftware => 'Logiciels supplémentaires';

  @override
  String get summaryNoSoftware => 'Aucun';

  @override
  String get change => 'Modifier';

  @override
  String get untouchedTitle => 'Ce qui reste intact';

  @override
  String untouchedDisk(String disk) {
    return '$disk : protégé en écriture pendant l’installation';
  }

  @override
  String get untouchedFirmware =>
      'Les entrées de démarrage du micrologiciel de cet ordinateur : non modifiées';

  @override
  String untouchedPartitions(String partitions) {
    return 'Conservées sur ce disque : $partitions';
  }

  @override
  String get untouchedNothing => 'Cet ordinateur n’a pas d’autre disque.';

  @override
  String get confirmTitle => 'Veuillez confirmer';

  @override
  String confirmErase(String disk) {
    return 'Tout effacer sur $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Cela supprime l’installation de Windows sur ce disque';

  @override
  String get confirmWindowsBootFiles =>
      'Ce disque contient une partition système EFI à partir de laquelle un Windows situé sur un autre disque peut démarrer. L’effacer peut empêcher ce Windows de démarrer';

  @override
  String confirmPartition(String partition) {
    return 'Effacer la partition $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'J’ai la clé de récupération BitLocker de Windows sous la main';

  @override
  String get notesTitle => 'Bon à savoir';

  @override
  String get noteBitlockerPresent =>
      'Gardez votre clé de récupération BitLocker à portée de main. Windows la demande quand des réglages du micrologiciel, comme le Secure Boot, changent.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows n’apparaîtra pas dans le menu de démarrage de $distro, car BitLocker ne se déverrouille que si le micrologiciel lance Windows directement. Démarrez Windows depuis le menu de démarrage de votre ordinateur.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Confirmez que vous avez la clé de récupération BitLocker.';

  @override
  String get noteEraseNotConfirmed =>
      'Confirmez que ce disque peut être effacé.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Confirmez que le Windows de ce disque peut être supprimé.';

  @override
  String get noteWindowsBootAtRisk =>
      'Un Windows situé sur un autre disque démarre peut-être à partir de la partition système EFI de ce disque. Effacer ce disque peut empêcher ce Windows de démarrer ; confirmez que cela vous convient.';

  @override
  String get noteTargetMounted =>
      'Le bureau a ouvert ce disque. Il sera fermé avant toute écriture.';

  @override
  String get noteBiosDualboot =>
      'Installer à côté de Windows est impossible avec le BIOS traditionnel de cet ordinateur.';

  @override
  String get noteTargetChanged =>
      'Le disque n’est plus celui qui a été choisi : un autre lecteur porte désormais son nom. Examinez à nouveau les disques.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Ce disque est trop petit pour $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'Ce disque utilise une table de partitions MBR. Installer à côté de l’existant nécessite GPT.';

  @override
  String get noteExternalIsolated =>
      'Sur un disque externe, l’installation se fait seule, sans modifier cet ordinateur.';

  @override
  String get noteTargetInUse =>
      'Ce disque est utilisé par le système en cours.';

  @override
  String noteOther(String detail) {
    return 'L’installation ne peut pas continuer : $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Certains réglages sont à revoir : revenez à « $page ».';
  }

  @override
  String get installButton => 'Installer';

  @override
  String get eraseAndInstallButton => 'Effacer et installer';

  @override
  String installingTitle(String distro) {
    return 'Installation de $distro';
  }

  @override
  String get installingSubtitle =>
      'Cela prend un moment. Vous pouvez continuer à utiliser cet ordinateur, mais ne l’éteignez pas.';

  @override
  String get phasePrepare => 'Préparation du disque';

  @override
  String get phaseCopy => 'Copie du système';

  @override
  String get phaseMount => 'Préparation du système copié';

  @override
  String get phaseConfigure =>
      'Réglage de la langue, du clavier et de votre compte';

  @override
  String get phaseExtras => 'Installation des logiciels supplémentaires';

  @override
  String get phaseBootloader => 'Installation du chargeur d’amorçage';

  @override
  String get phaseVerify => 'Vérification des réglages installés';

  @override
  String get phaseFinish => 'Vérification que les autres systèmes sont intacts';

  @override
  String get phaseHelper => 'Communication avec les disques';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Environ $minutes minutes restantes',
      one: 'Environ $minutes minute restante',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Moins d’une minute restante';

  @override
  String get estimating => 'Estimation du temps restant…';

  @override
  String get cannotClose =>
      'Le programme d’installation ne peut pas être fermé pendant l’installation.';

  @override
  String get slideDockTitle => 'Un dock à vous';

  @override
  String get slideDockBody =>
      'GDX Dock garde vos applications préférées à portée de main. Épinglez-les, réorganisez-les ou désactivez-le dans Extensions.';

  @override
  String get slideFlathubTitle => 'Des milliers d’applications sur Flathub';

  @override
  String get slideFlathubBody =>
      'L’application Logiciels installe depuis Flathub, et chaque application s’exécute dans son propre bac à sable.';

  @override
  String get slidePackagesTitle => 'Des logiciels d’autres distributions';

  @override
  String get slidePackagesBody =>
      'Ouvre les fichiers .deb et .rpm. Ce qui ne convient pas au système s’exécute dans son propre conteneur.';

  @override
  String get slideUpdatesTitle => 'Des mises à jour réversibles';

  @override
  String get slideUpdatesBody =>
      'Chaque mise à jour commence par un point de restauration, et une mise à jour interrompue par une coupure de courant se termine d’elle-même.';

  @override
  String get slideSafetyTitle => 'Sans danger pour l’existant';

  @override
  String get slideSafetyBody =>
      'Pendant l’installation, tous les autres disques sont protégés en écriture, et le programme vérifie ensuite qu’ils sont exactement comme avant.';

  @override
  String doneTitle(String distro) {
    return '$distro est installé';
  }

  @override
  String get doneBody =>
      'Éteignez l’ordinateur. Une fois éteint, retirez le support d’installation (clé USB ou DVD). Rallumez-le ensuite : votre nouveau système démarre.';

  @override
  String get doneTpm =>
      'Au premier démarrage, le mot de passe du disque est demandé une dernière fois. Ensuite, le TPM de cet ordinateur déverrouille le système tout seul.';

  @override
  String get doneIsolatedBody =>
      'Éteignez l’ordinateur. Une fois éteint, retirez le support d’installation à partir duquel vous avez démarré (clé USB ou DVD), mais pas ce disque. Pour utiliser le nouveau système, démarrez un ordinateur à partir de ce disque en le choisissant dans le menu de démarrage de l’ordinateur. Les disques internes de cet ordinateur n’ont pas été modifiés.';

  @override
  String get doneVerified =>
      'Chaque réglage a été vérifié, et tous les autres disques sont exactement comme avant.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Reste activé. Au premier démarrage, vous autorisez $distro une fois, avec un code affiché à la fin.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Désactivé. $distro démarre sans. La dernière page indique quoi faire si vous l’activez un jour.';
  }

  @override
  String get secureBootTitle => 'Une fois, au premier démarrage';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot reste activé : Windows démarre donc comme avant. Au premier démarrage, un écran bleu demande une fois d’inscrire la clé de $distro :';
  }

  @override
  String get secureBootStepKey =>
      'Quand « Press any key to perform MOK management » s’affiche, appuyez sur une touche.';

  @override
  String get secureBootStepEnroll =>
      'Choisissez « Enroll MOK », puis « Continue » et « Yes ».';

  @override
  String get secureBootStepCode => 'Tapez ce code et appuyez sur Entrée :';

  @override
  String get secureBootStepReboot => 'Choisissez « Reboot ».';

  @override
  String get secureBootWriteDown =>
      'Notez le code avant d’éteindre. Il n’est affiché qu’ici.';

  @override
  String get secureBootMissed =>
      'Si l’ordinateur affiche plutôt « Verification failed », appuyez sur Entrée et continuez avec « Enroll MOK ».';

  @override
  String get secureBootFromDisk =>
      'Secure Boot est activé. Au premier démarrage, l’ordinateur affiche « Verification failed ». Appuyez sur Entrée, puis :';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Choisissez « Enroll key from disk », puis le disque et le fichier $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Choisissez « Continue » et « Yes », puis « Reboot ».';

  @override
  String secureBootIsolated(String file) {
    return 'Sur un ordinateur avec Secure Boot, ce disque demande une fois, à son premier démarrage, d’inscrire sa clé : après « Verification failed », appuyez sur Entrée, choisissez « Enroll key from disk » et le fichier $file à la racine du disque.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'Sur tout autre ordinateur avec Secure Boot, ce disque demande une fois, à son premier démarrage, d’inscrire sa clé : après « Verification failed », appuyez sur Entrée, choisissez « Enroll key from disk » et le fichier $file à la racine du disque.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'Dans la liste de MokManager, c’est l’entrée nommée $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Secure Boot est désactivé sur cet ordinateur, et $distro démarre sans. Si vous l’activez un jour, le démarrage suivant affiche une fois « Verification failed » : appuyez sur Entrée, choisissez « Enroll key from disk » et le fichier $file, puis « Continue » et « Yes ».';
  }

  @override
  String get shutDownNow => 'Éteindre maintenant';

  @override
  String get keepExploring => 'Continuer à explorer';

  @override
  String get failedTitle => 'L’installation n’a pas abouti';

  @override
  String failedBody(String step) {
    return 'Elle s’est arrêtée à cette étape : $step. Plus rien n’est monté, et la protection en écriture des autres disques a été levée.';
  }

  @override
  String get failedHelperGone =>
      'La partie du programme d’installation qui travaille sur les disques s’est arrêtée de façon inattendue.';

  @override
  String get failedDetails => 'Ce qui s’est passé';

  @override
  String get showLog => 'Afficher le journal';

  @override
  String get hideLog => 'Masquer le journal';

  @override
  String logPath(String path) {
    return 'Le journal complet se trouve dans $path.';
  }

  @override
  String sizeBytes(String size) {
    return '$size o';
  }

  @override
  String sizeKB(String size) {
    return '$size ko';
  }

  @override
  String sizeMB(String size) {
    return '$size Mo';
  }

  @override
  String sizeGB(String size) {
    return '$size Go';
  }

  @override
  String sizeTB(String size) {
    return '$size To';
  }

  @override
  String get listSeparator => ', ';

  @override
  String diskLabel(String model, String size) {
    return '$model ($size)';
  }

  @override
  String get diskUnnamed => 'Disque';
}
