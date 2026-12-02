// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String appTitle(String distro) {
    return 'Install $distro';
  }

  @override
  String get sidebarSafe =>
      'Nothing on your disks changes until you confirm on the last page.';

  @override
  String get tryLive => 'Try the Live System';

  @override
  String get tryLiveHint =>
      'Everything chosen so far is kept. The installer in the dock brings you back.';

  @override
  String get stepLanguage => 'Language';

  @override
  String get stepKeyboard => 'Keyboard';

  @override
  String get stepTimezone => 'Time Zone';

  @override
  String get stepDisk => 'Disk';

  @override
  String get stepEncryption => 'Encryption';

  @override
  String get encryptionSubtitle =>
      'Choose whether your files are encrypted, and how the system is opened at every start.';

  @override
  String get stepSoftware => 'Software';

  @override
  String get stepAccount => 'Account';

  @override
  String get stepSummary => 'Summary';

  @override
  String get stepInstall => 'Installation';

  @override
  String get back => 'Back';

  @override
  String get next => 'Next';

  @override
  String get close => 'Close';

  @override
  String get retry => 'Try Again';

  @override
  String get searchClear => 'Clear search';

  @override
  String get loadingTitle => 'Getting ready…';

  @override
  String get loadingBody => 'Looking at the disks of this computer.';

  @override
  String get alreadyRunningTitle => 'The installer is already running';

  @override
  String get alreadyRunningBody =>
      'An installation is under way in another window. A second installer would interfere with it, so none was started. If you cannot find that window, give it a few minutes; if nothing changes, restart the computer.';

  @override
  String get helperFailedTitle => 'The installer could not start';

  @override
  String get helperFailedBody =>
      'The part of the installer that works on the disks did not answer. Nothing was changed on this computer.';

  @override
  String welcomeTitle(String distro) {
    return 'Welcome to $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Choose your language. It is used for this installer and for the installed system.';

  @override
  String get languageSearchHint => 'Search languages';

  @override
  String languageNotTranslated(String language) {
    return 'This installer is not translated into $language yet, so it is shown in English. The installed system will use $language.';
  }

  @override
  String noMatch(String query) {
    return 'Nothing matches “$query”.';
  }

  @override
  String get keyboardTitle => 'Keyboard Layout';

  @override
  String get keyboardSubtitle =>
      'Choose the layout of your keyboard. It takes effect right away, so you can try it below.';

  @override
  String get keyboardSearchHint => 'Search keyboard layouts';

  @override
  String get keyboardVariants => 'Variants';

  @override
  String get keyboardStandard => 'Standard';

  @override
  String get keyboardTestLabel => 'Try your keyboard';

  @override
  String get keyboardTestHint =>
      'Type some letters, digits and special characters';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'English (US) is added beside $layout, so that you can type user names and commands. Switch between them with Super+Space.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'To type $language, the input method $engine is set up as well. Switch between it and the layout with Super+Space.';
  }

  @override
  String get timezoneTitle => 'Time Zone';

  @override
  String get timezoneSubtitle =>
      'Choose where you are, so that the clock shows the right time.';

  @override
  String get timezoneSearchHint => 'Search cities and countries';

  @override
  String get timezoneUtc => 'Coordinated Universal Time';

  @override
  String get diskTitle => 'Installation Disk';

  @override
  String diskSubtitle(String distro) {
    return 'Choose where $distro will be installed.';
  }

  @override
  String get diskInternal => 'Internal';

  @override
  String get diskExternal => 'External';

  @override
  String get diskEmpty => 'Empty';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows with BitLocker';

  @override
  String get diskData => 'Contains data';

  @override
  String get diskLiveMedium => 'This is the installation medium';

  @override
  String get diskInUse => 'In use by the running system';

  @override
  String diskTooSmall(String size) {
    return 'Too small: at least $size are needed';
  }

  @override
  String get diskReadOnly => 'Write-protected';

  @override
  String get diskMbr => 'MBR partition table: its free space cannot be used';

  @override
  String get diskMounted =>
      'Opened on the desktop; it is closed before installing';

  @override
  String get diskNoneTitle => 'No suitable disk was found';

  @override
  String diskNoneBody(String distro, String size) {
    return 'There is no disk in this computer that $distro can be installed to. Connect a disk of at least $size and look again.';
  }

  @override
  String get diskRescan => 'Look Again';

  @override
  String get methodTitle => 'How should this disk be used?';

  @override
  String get choiceIsolatedTitle => 'Use this external disk';

  @override
  String get choiceIsolatedEraseTitle => 'Erase this external disk and use it';

  @override
  String get choiceIsolatedDetail =>
      'The system and its boot loader go on this disk only. The disks inside this computer and its firmware settings are not changed, and the disk also starts on other computers.';

  @override
  String get choiceFreeSpaceTitle => 'Install next to what is there';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Uses the $size of unallocated space on this disk. Every existing partition is kept as it is.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'Replace $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. This partition is erased; every other partition is kept.';
  }

  @override
  String get choiceUnknownContents => 'Unknown contents';

  @override
  String get choiceExternalKept =>
      'Nothing outside this disk is changed. To start the system, choose this disk in the computer’s boot menu; that works on other computers too.';

  @override
  String get choiceExternalEsp =>
      'A small EFI system partition, which computers start from, is made there as well.';

  @override
  String get choiceEraseTitle => 'Erase the whole disk';

  @override
  String choiceEraseDetail(String distro) {
    return 'Everything on this disk is removed and the disk is used for $distro.';
  }

  @override
  String get choiceUseTitle => 'Use the whole disk';

  @override
  String get choiceUseDetail =>
      'The disk is empty and will be used completely.';

  @override
  String makeRoomHint(String size) {
    return 'To install next to Windows, first free at least $size of space: shrink the Windows partition with Windows’ own Disk Management, then look again.';
  }

  @override
  String get encryptTitle => 'Encrypt the system';

  @override
  String get encryptBody =>
      'Your files can then only be read with a password, which is asked for at every start. They stay safe if the computer is lost or stolen.';

  @override
  String get encryptionNoneTitle => 'Do not encrypt';

  @override
  String get encryptionNoneBody =>
      'Whoever has the disk can read your files, for example after taking it out of the computer.';

  @override
  String get encryptionPasswordTitle => 'With a password at every start';

  @override
  String get encryptNoRoom =>
      'There is no room for an encrypted system here: it needs 2 GiB more, for a start partition of its own.';

  @override
  String get encryptPassword => 'Password for the disk';

  @override
  String get encryptRepeat => 'Repeat the password for the disk';

  @override
  String get encryptWarning =>
      'Without this password nobody can read the files again, not even you. Write it down and keep it in a safe place.';

  @override
  String get passphraseGenerate => 'Make a password of five random words';

  @override
  String get passphraseGenerateAgain => 'Make five other words';

  @override
  String get passphraseGenerateFailed =>
      'No password could be made here. Type one of your own.';

  @override
  String get passphraseGeneratedTitle => 'Five words, picked at random';

  @override
  String get passphraseGeneratedBody =>
      'They are the password for the disk now, exactly as shown: each word begins with a capital letter, with hyphens between them and one digit. Write them down and keep them in a safe place.';

  @override
  String get passphraseQrBody =>
      'Or scan this code with a phone and keep the words there, in a password manager for example. If the scanner offers to search the web for them, copy them instead.';

  @override
  String passphraseQrApps(String android) {
    return 'A scanner that is open source and needs no internet: $android for Android. An iPhone’s Camera reads the code as well.';
  }

  @override
  String get passphraseQrLabel => 'QR code of the five words';

  @override
  String get tpmUnlockTitle => 'Open with this computer’s TPM';

  @override
  String get tpmUnlockBody =>
      'The system then starts without the password, as long as Secure Boot stays on and nothing about the start changes. The password is asked for again if the disk goes into another computer or something about the start changes. Whoever has the computer gets as far as the login, so give your account a good password.';

  @override
  String get tpmUnlockExternal =>
      'On an external disk, one computer at a time opens it this way: on another one the password is asked for, and from then on that computer opens it instead.';

  @override
  String get tpmUnlockAutologin => 'Automatic login stays off.';

  @override
  String get errorPassphraseEmpty => 'Enter a password for the disk.';

  @override
  String errorPassphraseShort(int count) {
    return 'Use at least $count characters.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Use only Latin letters, digits and symbols: at the start the keyboard types Latin letters.';

  @override
  String get errorPassphraseInvalid =>
      'The password contains characters that cannot be typed.';

  @override
  String get errorPassphraseMismatch => 'The two passwords are not the same.';

  @override
  String get summaryEncryption => 'Encryption';

  @override
  String get summaryEncryptionOn =>
      'On: the disk’s password is asked for at every start';

  @override
  String get summaryEncryptionTpm =>
      'On: opened by this computer’s TPM; the password is asked for once, at the first start';

  @override
  String get recommended => 'Recommended';

  @override
  String choiceShrinkTitle(String name) {
    return 'Install next to $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name keeps every file and gets smaller; $distro gets the space it gives up. Move the line to share the space.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name keeps $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro gets $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Suggested: half each, as long as $name keeps room to grow.';
  }

  @override
  String get shareUseSuggested => 'Use the suggestion';

  @override
  String shareSlider(String name, String distro) {
    return 'Space for $name and for $distro';
  }

  @override
  String sizeFree(String size) {
    return '$size stays free';
  }

  @override
  String sizeSlider(String distro) {
    return 'Space for $distro';
  }

  @override
  String get sizeUseAll => 'Use all of it';

  @override
  String get sizeHint =>
      'The rest stays free, for a partition of your own later.';

  @override
  String confirmBackup(String partition) {
    return 'My important files on $partition are backed up';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'Windows on $partition was not shut down completely (hibernation or Fast startup) and cannot be made smaller now. Start Windows, switch Fast startup off, shut it down, then look again.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows wants to check $partition first. Start Windows twice, then look again.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition is too full to give $distro room.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition cannot be made smaller.';
  }

  @override
  String a11yDisk(String parts) {
    return 'The disk from start to end: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, stays as it is';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, new';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Step $number of $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Step $number of $count: $title, done';
  }

  @override
  String get slidesPause => 'Pause the slides';

  @override
  String get slidesPlay => 'Play the slides';

  @override
  String get diskNow => 'Now';

  @override
  String get diskAfter => 'After the installation';

  @override
  String get segFree => 'Free space';

  @override
  String get segEsp => 'EFI system partition';

  @override
  String get segMsr => 'Microsoft reserved';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Windows recovery';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Swap';

  @override
  String get segData => 'Data';

  @override
  String get segUnknown => 'Unknown';

  @override
  String get segNewEsp => 'New EFI system partition';

  @override
  String get softwareTitle => 'Additional Software';

  @override
  String get softwareSubtitle =>
      'Installed from this medium, without an internet connection. These components are not open source or are covered by patents.';

  @override
  String get extraMultimediaTitle => 'Additional media formats';

  @override
  String get extraMultimediaBody =>
      'Plays H.264, H.265 and other patent-encumbered video formats in the built-in video player, and opens RAR archives. Whether these formats may be used without a licence depends on where you live.';

  @override
  String get extraNvidiaCurrentTitle => 'NVIDIA graphics driver';

  @override
  String get extraNvidiaCurrentBody =>
      'NVIDIA’s own driver. It is not open source.';

  @override
  String get extraNvidia580Title => 'NVIDIA graphics driver (580 series)';

  @override
  String get extraNvidia580Body =>
      'NVIDIA’s own driver in the last series that supports this older graphics card. It is not open source.';

  @override
  String driverDetected(String device) {
    return '$device: found in this computer.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: this card is not in NVIDIA’s list of supported cards, so the open-source driver is used.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA supports this card only in its $series driver series, which is not provided, so the open-source driver is used.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: the matching driver is not on this installation medium, so the open-source driver is used.';
  }

  @override
  String get accountTitle => 'Your Account';

  @override
  String get accountSubtitle =>
      'This account is an administrator: it can install software and change settings, confirmed with its password.';

  @override
  String get fullNameLabel => 'Full name';

  @override
  String get usernameLabel => 'User name';

  @override
  String get usernameHelp => 'For logging in and for your home folder.';

  @override
  String get hostnameLabel => 'Computer name';

  @override
  String get hostnameHelp =>
      'How this computer appears to others on the network.';

  @override
  String get passwordLabel => 'Password';

  @override
  String get passwordRepeatLabel => 'Repeat the password';

  @override
  String get passwordShow => 'Show password';

  @override
  String get passwordHide => 'Hide password';

  @override
  String get passwordWeak => 'Weak';

  @override
  String get passwordFair => 'Fair';

  @override
  String get passwordGood => 'Good';

  @override
  String get passwordStrong => 'Strong';

  @override
  String get passwordWeakHint =>
      'A longer password, or one with digits and symbols, is harder to guess.';

  @override
  String get capsLockOn => 'Caps Lock is on.';

  @override
  String typingWith(String layout) {
    return 'You are typing with $layout.';
  }

  @override
  String get autologinLabel => 'Log in automatically';

  @override
  String get autologinHelp =>
      'Starts the desktop without asking for the password. Anyone with access to this computer can then use it.';

  @override
  String get autologinTpmOff =>
      'Off while the TPM opens the disk: otherwise anyone who switches the computer on would reach your files.';

  @override
  String get errorUsernameEmpty => 'Enter a user name.';

  @override
  String get errorUsernameInvalid =>
      'Start with a lower-case letter, and use only lower-case letters, digits, “-” and “_” — at most 32.';

  @override
  String get errorUsernameTaken =>
      'This name is already used by the system. Choose another one.';

  @override
  String get errorHostnameInvalid =>
      'Use lower-case letters, digits and “-” — at most 63, and not “-” at the start or end.';

  @override
  String get errorFullnameInvalid =>
      'The full name must not contain “:” or “,”.';

  @override
  String get errorPasswordEmpty => 'Enter a password.';

  @override
  String get errorPasswordMismatch => 'The passwords do not match.';

  @override
  String get summaryTitle => 'Ready to Install';

  @override
  String get summarySubtitle =>
      'Check everything once more. Nothing has been changed yet.';

  @override
  String get summaryRegion => 'Language and region';

  @override
  String get summaryLanguage => 'Language';

  @override
  String get summaryKeyboard => 'Keyboard';

  @override
  String get summaryTimezone => 'Time zone';

  @override
  String get summaryAccount => 'Account';

  @override
  String get summaryUser => 'User';

  @override
  String get summaryComputer => 'Computer name';

  @override
  String get summaryAutologin => 'Automatic login';

  @override
  String get on => 'On';

  @override
  String get off => 'Off';

  @override
  String get summaryDisk => 'Disk';

  @override
  String get summarySoftware => 'Additional software';

  @override
  String get summaryNoSoftware => 'None';

  @override
  String get change => 'Change';

  @override
  String get untouchedTitle => 'What stays untouched';

  @override
  String untouchedDisk(String disk) {
    return '$disk: write-protected during the installation';
  }

  @override
  String get untouchedFirmware =>
      'The boot entries in this computer’s firmware: not changed';

  @override
  String untouchedPartitions(String partitions) {
    return 'Kept on this disk: $partitions';
  }

  @override
  String get untouchedNothing => 'There is no other disk in this computer.';

  @override
  String get confirmTitle => 'Please confirm';

  @override
  String confirmErase(String disk) {
    return 'Erase everything on $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'This deletes the Windows installation on this disk';

  @override
  String get confirmWindowsBootFiles =>
      'This disk holds an EFI system partition that Windows on another disk may start from. Erasing it can stop that Windows from starting';

  @override
  String confirmPartition(String partition) {
    return 'Erase the partition $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'I have the BitLocker recovery key for Windows at hand';

  @override
  String get notesTitle => 'Good to know';

  @override
  String get noteBitlockerPresent =>
      'Keep your BitLocker recovery key within reach. Windows asks for it when firmware settings such as Secure Boot are changed.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows will not appear in the $distro boot menu, because BitLocker only unlocks when the firmware starts Windows directly. Start Windows from your computer’s boot menu.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Confirm that you have the BitLocker recovery key.';

  @override
  String get noteEraseNotConfirmed => 'Confirm that this disk may be erased.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Confirm that Windows on this disk may be deleted.';

  @override
  String get noteWindowsBootAtRisk =>
      'A Windows on another disk may start from the EFI system partition of this disk. Erasing this disk can stop that Windows from starting; confirm that this is all right.';

  @override
  String get noteTargetMounted =>
      'The desktop has opened this disk. It is closed before anything is written.';

  @override
  String get noteBiosDualboot =>
      'Installing next to Windows is not possible on this computer’s legacy BIOS.';

  @override
  String get noteTargetChanged =>
      'The disk is no longer the one that was chosen: a different drive now has its name. Look at the disks again.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'This disk is too small for $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'This disk uses an MBR partition table. Installing next to what is there needs GPT.';

  @override
  String get noteExternalIsolated =>
      'An external disk can only be installed to on its own, without changing this computer.';

  @override
  String get noteTargetInUse => 'This disk is in use by the running system.';

  @override
  String noteOther(String detail) {
    return 'The installation cannot go ahead: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Some settings need another look: go back to “$page”.';
  }

  @override
  String get installButton => 'Install';

  @override
  String get eraseAndInstallButton => 'Erase and Install';

  @override
  String installingTitle(String distro) {
    return 'Installing $distro';
  }

  @override
  String get installingSubtitle =>
      'This takes a while. You can go on using this computer, but do not switch it off.';

  @override
  String get phasePrepare => 'Preparing the disk';

  @override
  String get phaseCopy => 'Copying the system';

  @override
  String get phaseMount => 'Preparing the copied system';

  @override
  String get phaseConfigure => 'Setting up language, keyboard and your account';

  @override
  String get phaseExtras => 'Installing additional software';

  @override
  String get phaseBootloader => 'Installing the boot loader';

  @override
  String get phaseVerify => 'Checking the installed settings';

  @override
  String get phaseFinish => 'Checking that other systems are untouched';

  @override
  String get phaseHelper => 'Talking to the disks';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'About $minutes minutes left',
      one: 'About 1 minute left',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Less than a minute left';

  @override
  String get estimating => 'Estimating the time left…';

  @override
  String get cannotClose => 'The installer cannot be closed while it installs.';

  @override
  String get slideDockTitle => 'A dock that is yours';

  @override
  String get slideDockBody =>
      'GDX Dock keeps your favourite apps at hand. Pin, rearrange or turn it off in Extensions.';

  @override
  String get slideFlathubTitle => 'Thousands of apps from Flathub';

  @override
  String get slideFlathubBody =>
      'The Software app installs from Flathub, and every app runs in its own sandbox.';

  @override
  String get slidePackagesTitle => 'Software from other distributions';

  @override
  String get slidePackagesBody =>
      'Opens .deb and .rpm files. What does not fit the system runs in a container of its own.';

  @override
  String get slideUpdatesTitle => 'Updates you can undo';

  @override
  String get slideUpdatesBody =>
      'Every update starts with a restore point, and an update cut off by a power failure finishes by itself.';

  @override
  String get slideSafetyTitle => 'Safe for what is already there';

  @override
  String get slideSafetyBody =>
      'Every other disk is write-protected while installing, and the installer checks afterwards that they are exactly as they were.';

  @override
  String doneTitle(String distro) {
    return '$distro is installed';
  }

  @override
  String get doneBody =>
      'Shut the computer down. Once it is off, remove the installation medium (USB stick or DVD). Then switch it on: your new system starts.';

  @override
  String get doneTpm =>
      'At the first start, the disk’s password is asked for once more. After that, this computer’s TPM opens the system by itself.';

  @override
  String get doneIsolatedBody =>
      'Shut the computer down. Once it is off, remove the installation medium you started from (USB stick or DVD), but not this disk. To use the new system, start a computer from this disk: choose it in the computer’s boot menu. The disks inside this computer were not changed.';

  @override
  String get doneVerified =>
      'Every setting was checked, and every other disk is exactly as it was.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Stays on. At the first start you let $distro in once, with a code shown at the end.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Off. $distro starts without it. The last page says what to do should you switch it on one day.';
  }

  @override
  String get secureBootTitle => 'Once, at the first start';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot stays on, so Windows starts just as before. At the first start a blue screen asks once to enrol the key of $distro:';
  }

  @override
  String get secureBootStepKey =>
      'When “Press any key to perform MOK management” appears, press a key.';

  @override
  String get secureBootStepEnroll =>
      'Choose “Enroll MOK”, then “Continue” and “Yes”.';

  @override
  String get secureBootStepCode => 'Type this code and press Enter:';

  @override
  String get secureBootStepReboot => 'Choose “Reboot”.';

  @override
  String get secureBootWriteDown =>
      'Write the code down before you shut down. It is shown only here.';

  @override
  String get secureBootMissed =>
      'If the computer says “Verification failed” instead, press Enter and go on with “Enroll MOK”.';

  @override
  String get secureBootFromDisk =>
      'Secure Boot is on. At the first start the computer says “Verification failed”. Press Enter, then:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Choose “Enroll key from disk”, then the disk and the file $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Choose “Continue” and “Yes”, then “Reboot”.';

  @override
  String secureBootIsolated(String file) {
    return 'On a computer with Secure Boot, this disk asks once at its first start to enrol its key: after “Verification failed”, press Enter, choose “Enroll key from disk” and the file $file at the top of the disk.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'On any other computer with Secure Boot, this disk asks once at its first start to enrol its key: after “Verification failed”, press Enter, choose “Enroll key from disk” and the file $file at the top of the disk.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'In MokManager\'s list it is the one called $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Secure Boot is off on this computer, and $distro starts without it. Should you switch it on one day, the next start says “Verification failed” once: press Enter, choose “Enroll key from disk” and the file $file, then “Continue” and “Yes”.';
  }

  @override
  String get shutDownNow => 'Shut Down Now';

  @override
  String get keepExploring => 'Keep Exploring';

  @override
  String get failedTitle => 'The installation did not finish';

  @override
  String failedBody(String step) {
    return 'It stopped at this step: $step. Nothing is mounted any more, and the write protection of the other disks has been lifted.';
  }

  @override
  String get failedHelperGone =>
      'The part of the installer that works on the disks stopped unexpectedly.';

  @override
  String get failedDetails => 'What happened';

  @override
  String get showLog => 'Show the Log';

  @override
  String get hideLog => 'Hide the Log';

  @override
  String logPath(String path) {
    return 'The whole log is in $path.';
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
  String get diskUnnamed => 'Disk';
}
