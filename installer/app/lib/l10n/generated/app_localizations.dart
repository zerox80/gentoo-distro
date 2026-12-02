import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_ar.dart';
import 'app_localizations_de.dart';
import 'app_localizations_en.dart';
import 'app_localizations_es.dart';
import 'app_localizations_fr.dart';
import 'app_localizations_it.dart';
import 'app_localizations_ja.dart';
import 'app_localizations_ko.dart';
import 'app_localizations_nl.dart';
import 'app_localizations_pl.dart';
import 'app_localizations_pt.dart';
import 'app_localizations_ru.dart';
import 'app_localizations_tr.dart';
import 'app_localizations_uk.dart';
import 'app_localizations_zh.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'generated/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('ar'),
    Locale('de'),
    Locale('en'),
    Locale('es'),
    Locale('fr'),
    Locale('it'),
    Locale('ja'),
    Locale('ko'),
    Locale('nl'),
    Locale('pl'),
    Locale('pt'),
    Locale('pt', 'BR'),
    Locale('ru'),
    Locale('tr'),
    Locale('uk'),
    Locale('zh'),
    Locale('zh', 'TW'),
  ];

  /// No description provided for @appTitle.
  ///
  /// In en, this message translates to:
  /// **'Install {distro}'**
  String appTitle(String distro);

  /// No description provided for @sidebarSafe.
  ///
  /// In en, this message translates to:
  /// **'Nothing on your disks changes until you confirm on the last page.'**
  String get sidebarSafe;

  /// No description provided for @tryLive.
  ///
  /// In en, this message translates to:
  /// **'Try the Live System'**
  String get tryLive;

  /// No description provided for @tryLiveHint.
  ///
  /// In en, this message translates to:
  /// **'Everything chosen so far is kept. The installer in the dock brings you back.'**
  String get tryLiveHint;

  /// No description provided for @stepLanguage.
  ///
  /// In en, this message translates to:
  /// **'Language'**
  String get stepLanguage;

  /// No description provided for @stepKeyboard.
  ///
  /// In en, this message translates to:
  /// **'Keyboard'**
  String get stepKeyboard;

  /// No description provided for @stepTimezone.
  ///
  /// In en, this message translates to:
  /// **'Time Zone'**
  String get stepTimezone;

  /// No description provided for @stepDisk.
  ///
  /// In en, this message translates to:
  /// **'Disk'**
  String get stepDisk;

  /// No description provided for @stepEncryption.
  ///
  /// In en, this message translates to:
  /// **'Encryption'**
  String get stepEncryption;

  /// No description provided for @encryptionSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Choose whether your files are encrypted, and how the system is opened at every start.'**
  String get encryptionSubtitle;

  /// No description provided for @stepSoftware.
  ///
  /// In en, this message translates to:
  /// **'Software'**
  String get stepSoftware;

  /// No description provided for @stepAccount.
  ///
  /// In en, this message translates to:
  /// **'Account'**
  String get stepAccount;

  /// No description provided for @stepSummary.
  ///
  /// In en, this message translates to:
  /// **'Summary'**
  String get stepSummary;

  /// No description provided for @stepInstall.
  ///
  /// In en, this message translates to:
  /// **'Installation'**
  String get stepInstall;

  /// No description provided for @back.
  ///
  /// In en, this message translates to:
  /// **'Back'**
  String get back;

  /// No description provided for @next.
  ///
  /// In en, this message translates to:
  /// **'Next'**
  String get next;

  /// No description provided for @close.
  ///
  /// In en, this message translates to:
  /// **'Close'**
  String get close;

  /// No description provided for @retry.
  ///
  /// In en, this message translates to:
  /// **'Try Again'**
  String get retry;

  /// No description provided for @searchClear.
  ///
  /// In en, this message translates to:
  /// **'Clear search'**
  String get searchClear;

  /// No description provided for @loadingTitle.
  ///
  /// In en, this message translates to:
  /// **'Getting ready…'**
  String get loadingTitle;

  /// No description provided for @loadingBody.
  ///
  /// In en, this message translates to:
  /// **'Looking at the disks of this computer.'**
  String get loadingBody;

  /// No description provided for @alreadyRunningTitle.
  ///
  /// In en, this message translates to:
  /// **'The installer is already running'**
  String get alreadyRunningTitle;

  /// No description provided for @alreadyRunningBody.
  ///
  /// In en, this message translates to:
  /// **'An installation is under way in another window. A second installer would interfere with it, so none was started. If you cannot find that window, give it a few minutes; if nothing changes, restart the computer.'**
  String get alreadyRunningBody;

  /// No description provided for @helperFailedTitle.
  ///
  /// In en, this message translates to:
  /// **'The installer could not start'**
  String get helperFailedTitle;

  /// No description provided for @helperFailedBody.
  ///
  /// In en, this message translates to:
  /// **'The part of the installer that works on the disks did not answer. Nothing was changed on this computer.'**
  String get helperFailedBody;

  /// No description provided for @welcomeTitle.
  ///
  /// In en, this message translates to:
  /// **'Welcome to {distro}'**
  String welcomeTitle(String distro);

  /// No description provided for @welcomeSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Choose your language. It is used for this installer and for the installed system.'**
  String get welcomeSubtitle;

  /// No description provided for @languageSearchHint.
  ///
  /// In en, this message translates to:
  /// **'Search languages'**
  String get languageSearchHint;

  /// No description provided for @languageNotTranslated.
  ///
  /// In en, this message translates to:
  /// **'This installer is not translated into {language} yet, so it is shown in English. The installed system will use {language}.'**
  String languageNotTranslated(String language);

  /// No description provided for @noMatch.
  ///
  /// In en, this message translates to:
  /// **'Nothing matches “{query}”.'**
  String noMatch(String query);

  /// No description provided for @keyboardTitle.
  ///
  /// In en, this message translates to:
  /// **'Keyboard Layout'**
  String get keyboardTitle;

  /// No description provided for @keyboardSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Choose the layout of your keyboard. It takes effect right away, so you can try it below.'**
  String get keyboardSubtitle;

  /// No description provided for @keyboardSearchHint.
  ///
  /// In en, this message translates to:
  /// **'Search keyboard layouts'**
  String get keyboardSearchHint;

  /// No description provided for @keyboardVariants.
  ///
  /// In en, this message translates to:
  /// **'Variants'**
  String get keyboardVariants;

  /// No description provided for @keyboardStandard.
  ///
  /// In en, this message translates to:
  /// **'Standard'**
  String get keyboardStandard;

  /// No description provided for @keyboardTestLabel.
  ///
  /// In en, this message translates to:
  /// **'Try your keyboard'**
  String get keyboardTestLabel;

  /// No description provided for @keyboardTestHint.
  ///
  /// In en, this message translates to:
  /// **'Type some letters, digits and special characters'**
  String get keyboardTestHint;

  /// No description provided for @keyboardLatinCompanion.
  ///
  /// In en, this message translates to:
  /// **'English (US) is added beside {layout}, so that you can type user names and commands. Switch between them with Super+Space.'**
  String keyboardLatinCompanion(String layout);

  /// No description provided for @keyboardInputMethod.
  ///
  /// In en, this message translates to:
  /// **'To type {language}, the input method {engine} is set up as well. Switch between it and the layout with Super+Space.'**
  String keyboardInputMethod(String language, String engine);

  /// No description provided for @timezoneTitle.
  ///
  /// In en, this message translates to:
  /// **'Time Zone'**
  String get timezoneTitle;

  /// No description provided for @timezoneSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Choose where you are, so that the clock shows the right time.'**
  String get timezoneSubtitle;

  /// No description provided for @timezoneSearchHint.
  ///
  /// In en, this message translates to:
  /// **'Search cities and countries'**
  String get timezoneSearchHint;

  /// No description provided for @timezoneUtc.
  ///
  /// In en, this message translates to:
  /// **'Coordinated Universal Time'**
  String get timezoneUtc;

  /// No description provided for @diskTitle.
  ///
  /// In en, this message translates to:
  /// **'Installation Disk'**
  String get diskTitle;

  /// No description provided for @diskSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Choose where {distro} will be installed.'**
  String diskSubtitle(String distro);

  /// No description provided for @diskInternal.
  ///
  /// In en, this message translates to:
  /// **'Internal'**
  String get diskInternal;

  /// No description provided for @diskExternal.
  ///
  /// In en, this message translates to:
  /// **'External'**
  String get diskExternal;

  /// No description provided for @diskEmpty.
  ///
  /// In en, this message translates to:
  /// **'Empty'**
  String get diskEmpty;

  /// No description provided for @diskWindows.
  ///
  /// In en, this message translates to:
  /// **'Windows'**
  String get diskWindows;

  /// No description provided for @diskBitlocker.
  ///
  /// In en, this message translates to:
  /// **'Windows with BitLocker'**
  String get diskBitlocker;

  /// No description provided for @diskData.
  ///
  /// In en, this message translates to:
  /// **'Contains data'**
  String get diskData;

  /// No description provided for @diskLiveMedium.
  ///
  /// In en, this message translates to:
  /// **'This is the installation medium'**
  String get diskLiveMedium;

  /// No description provided for @diskInUse.
  ///
  /// In en, this message translates to:
  /// **'In use by the running system'**
  String get diskInUse;

  /// No description provided for @diskTooSmall.
  ///
  /// In en, this message translates to:
  /// **'Too small: at least {size} are needed'**
  String diskTooSmall(String size);

  /// No description provided for @diskReadOnly.
  ///
  /// In en, this message translates to:
  /// **'Write-protected'**
  String get diskReadOnly;

  /// No description provided for @diskMbr.
  ///
  /// In en, this message translates to:
  /// **'MBR partition table: its free space cannot be used'**
  String get diskMbr;

  /// No description provided for @diskMounted.
  ///
  /// In en, this message translates to:
  /// **'Opened on the desktop; it is closed before installing'**
  String get diskMounted;

  /// No description provided for @diskNoneTitle.
  ///
  /// In en, this message translates to:
  /// **'No suitable disk was found'**
  String get diskNoneTitle;

  /// No description provided for @diskNoneBody.
  ///
  /// In en, this message translates to:
  /// **'There is no disk in this computer that {distro} can be installed to. Connect a disk of at least {size} and look again.'**
  String diskNoneBody(String distro, String size);

  /// No description provided for @diskRescan.
  ///
  /// In en, this message translates to:
  /// **'Look Again'**
  String get diskRescan;

  /// No description provided for @methodTitle.
  ///
  /// In en, this message translates to:
  /// **'How should this disk be used?'**
  String get methodTitle;

  /// No description provided for @choiceIsolatedTitle.
  ///
  /// In en, this message translates to:
  /// **'Use this external disk'**
  String get choiceIsolatedTitle;

  /// Way of installing on an external disk that holds data: erase all of it and use it for the new system (other ways keep what is on it).
  ///
  /// In en, this message translates to:
  /// **'Erase this external disk and use it'**
  String get choiceIsolatedEraseTitle;

  /// No description provided for @choiceIsolatedDetail.
  ///
  /// In en, this message translates to:
  /// **'The system and its boot loader go on this disk only. The disks inside this computer and its firmware settings are not changed, and the disk also starts on other computers.'**
  String get choiceIsolatedDetail;

  /// No description provided for @choiceFreeSpaceTitle.
  ///
  /// In en, this message translates to:
  /// **'Install next to what is there'**
  String get choiceFreeSpaceTitle;

  /// No description provided for @choiceFreeSpaceDetail.
  ///
  /// In en, this message translates to:
  /// **'Uses the {size} of unallocated space on this disk. Every existing partition is kept as it is.'**
  String choiceFreeSpaceDetail(String size);

  /// No description provided for @choiceReplaceTitle.
  ///
  /// In en, this message translates to:
  /// **'Replace {partition}'**
  String choiceReplaceTitle(String partition);

  /// No description provided for @choiceReplaceDetail.
  ///
  /// In en, this message translates to:
  /// **'{contents}, {size}. This partition is erased; every other partition is kept.'**
  String choiceReplaceDetail(String contents, String size);

  /// No description provided for @choiceUnknownContents.
  ///
  /// In en, this message translates to:
  /// **'Unknown contents'**
  String get choiceUnknownContents;

  /// Added to the ways of installing next to what is on an external disk: nothing outside that disk changes, and it is started from a computer's boot menu.
  ///
  /// In en, this message translates to:
  /// **'Nothing outside this disk is changed. To start the system, choose this disk in the computer’s boot menu; that works on other computers too.'**
  String get choiceExternalKept;

  /// Added when an external disk has no EFI system partition: a small one is made in the space the new system gets.
  ///
  /// In en, this message translates to:
  /// **'A small EFI system partition, which computers start from, is made there as well.'**
  String get choiceExternalEsp;

  /// No description provided for @choiceEraseTitle.
  ///
  /// In en, this message translates to:
  /// **'Erase the whole disk'**
  String get choiceEraseTitle;

  /// No description provided for @choiceEraseDetail.
  ///
  /// In en, this message translates to:
  /// **'Everything on this disk is removed and the disk is used for {distro}.'**
  String choiceEraseDetail(String distro);

  /// No description provided for @choiceUseTitle.
  ///
  /// In en, this message translates to:
  /// **'Use the whole disk'**
  String get choiceUseTitle;

  /// No description provided for @choiceUseDetail.
  ///
  /// In en, this message translates to:
  /// **'The disk is empty and will be used completely.'**
  String get choiceUseDetail;

  /// No description provided for @makeRoomHint.
  ///
  /// In en, this message translates to:
  /// **'To install next to Windows, first free at least {size} of space: shrink the Windows partition with Windows’ own Disk Management, then look again.'**
  String makeRoomHint(String size);

  /// No description provided for @encryptTitle.
  ///
  /// In en, this message translates to:
  /// **'Encrypt the system'**
  String get encryptTitle;

  /// No description provided for @encryptBody.
  ///
  /// In en, this message translates to:
  /// **'Your files can then only be read with a password, which is asked for at every start. They stay safe if the computer is lost or stolen.'**
  String get encryptBody;

  /// Encryption choice on the disk page: no encryption.
  ///
  /// In en, this message translates to:
  /// **'Do not encrypt'**
  String get encryptionNoneTitle;

  /// What no encryption means.
  ///
  /// In en, this message translates to:
  /// **'Whoever has the disk can read your files, for example after taking it out of the computer.'**
  String get encryptionNoneBody;

  /// Encryption choice: LUKS, the password typed at every start (the body is encryptBody).
  ///
  /// In en, this message translates to:
  /// **'With a password at every start'**
  String get encryptionPasswordTitle;

  /// No description provided for @encryptNoRoom.
  ///
  /// In en, this message translates to:
  /// **'There is no room for an encrypted system here: it needs 2 GiB more, for a start partition of its own.'**
  String get encryptNoRoom;

  /// No description provided for @encryptPassword.
  ///
  /// In en, this message translates to:
  /// **'Password for the disk'**
  String get encryptPassword;

  /// No description provided for @encryptRepeat.
  ///
  /// In en, this message translates to:
  /// **'Repeat the password for the disk'**
  String get encryptRepeat;

  /// No description provided for @encryptWarning.
  ///
  /// In en, this message translates to:
  /// **'Without this password nobody can read the files again, not even you. Write it down and keep it in a safe place.'**
  String get encryptWarning;

  /// Button under the disk password's fields: the installer makes a password of five random English words and fills it in.
  ///
  /// In en, this message translates to:
  /// **'Make a password of five random words'**
  String get passphraseGenerate;

  /// The same button once a password was made: make another one.
  ///
  /// In en, this message translates to:
  /// **'Make five other words'**
  String get passphraseGenerateAgain;

  /// Shown when the installer could not make a password.
  ///
  /// In en, this message translates to:
  /// **'No password could be made here. Type one of your own.'**
  String get passphraseGenerateFailed;

  /// Heading of the panel that shows the five words that were made.
  ///
  /// In en, this message translates to:
  /// **'Five words, picked at random'**
  String get passphraseGeneratedTitle;

  /// Under the five words: they are the disk's password now, typed exactly as shown (capital first letters, hyphens, one digit); keep them.
  ///
  /// In en, this message translates to:
  /// **'They are the password for the disk now, exactly as shown: each word begins with a capital letter, with hyphens between them and one digit. Write them down and keep them in a safe place.'**
  String get passphraseGeneratedBody;

  /// Beside the QR code of the five words. Some phone scanners offer a web search for text they read, which would send the password to a search engine.
  ///
  /// In en, this message translates to:
  /// **'Or scan this code with a phone and keep the words there, in a password manager for example. If the scanner offers to search the web for them, copy them instead.'**
  String get passphraseQrBody;

  /// Names a scanner app for the QR code. {android} is the app's name, never translated.
  ///
  /// In en, this message translates to:
  /// **'A scanner that is open source and needs no internet: {android} for Android. An iPhone’s Camera reads the code as well.'**
  String passphraseQrApps(String android);

  /// What a screen reader says for the QR code picture.
  ///
  /// In en, this message translates to:
  /// **'QR code of the five words'**
  String get passphraseQrLabel;

  /// Switch under the disk encryption: open the encrypted system with the computer's TPM chip instead of typing the password at every start.
  ///
  /// In en, this message translates to:
  /// **'Open with this computer’s TPM'**
  String get tpmUnlockTitle;

  /// Explains the TPM switch: when the password is still needed, and that whoever has the computer reaches the login screen.
  ///
  /// In en, this message translates to:
  /// **'The system then starts without the password, as long as Secure Boot stays on and nothing about the start changes. The password is asked for again if the disk goes into another computer or something about the start changes. Whoever has the computer gets as far as the login, so give your account a good password.'**
  String get tpmUnlockBody;

  /// Added to the TPM choice for an external disk: only the computer it was last opened on with the password opens it by itself.
  ///
  /// In en, this message translates to:
  /// **'On an external disk, one computer at a time opens it this way: on another one the password is asked for, and from then on that computer opens it instead.'**
  String get tpmUnlockExternal;

  /// Added to the TPM choice: automatic login cannot be combined with it.
  ///
  /// In en, this message translates to:
  /// **'Automatic login stays off.'**
  String get tpmUnlockAutologin;

  /// No description provided for @errorPassphraseEmpty.
  ///
  /// In en, this message translates to:
  /// **'Enter a password for the disk.'**
  String get errorPassphraseEmpty;

  /// No description provided for @errorPassphraseShort.
  ///
  /// In en, this message translates to:
  /// **'Use at least {count} characters.'**
  String errorPassphraseShort(int count);

  /// No description provided for @errorPassphraseNotLatin.
  ///
  /// In en, this message translates to:
  /// **'Use only Latin letters, digits and symbols: at the start the keyboard types Latin letters.'**
  String get errorPassphraseNotLatin;

  /// No description provided for @errorPassphraseInvalid.
  ///
  /// In en, this message translates to:
  /// **'The password contains characters that cannot be typed.'**
  String get errorPassphraseInvalid;

  /// No description provided for @errorPassphraseMismatch.
  ///
  /// In en, this message translates to:
  /// **'The two passwords are not the same.'**
  String get errorPassphraseMismatch;

  /// No description provided for @summaryEncryption.
  ///
  /// In en, this message translates to:
  /// **'Encryption'**
  String get summaryEncryption;

  /// No description provided for @summaryEncryptionOn.
  ///
  /// In en, this message translates to:
  /// **'On: the disk’s password is asked for at every start'**
  String get summaryEncryptionOn;

  /// Summary row value for encryption opened by the TPM.
  ///
  /// In en, this message translates to:
  /// **'On: opened by this computer’s TPM; the password is asked for once, at the first start'**
  String get summaryEncryptionTpm;

  /// No description provided for @recommended.
  ///
  /// In en, this message translates to:
  /// **'Recommended'**
  String get recommended;

  /// No description provided for @choiceShrinkTitle.
  ///
  /// In en, this message translates to:
  /// **'Install next to {name}'**
  String choiceShrinkTitle(String name);

  /// No description provided for @choiceShrinkDetail.
  ///
  /// In en, this message translates to:
  /// **'{name} keeps every file and gets smaller; {distro} gets the space it gives up. Move the line to share the space.'**
  String choiceShrinkDetail(String name, String distro);

  /// No description provided for @shareKeep.
  ///
  /// In en, this message translates to:
  /// **'{name} keeps {size}'**
  String shareKeep(String name, String size);

  /// No description provided for @shareNew.
  ///
  /// In en, this message translates to:
  /// **'{distro} gets {size}'**
  String shareNew(String distro, String size);

  /// No description provided for @shareSuggested.
  ///
  /// In en, this message translates to:
  /// **'Suggested: half each, as long as {name} keeps room to grow.'**
  String shareSuggested(String name);

  /// No description provided for @shareUseSuggested.
  ///
  /// In en, this message translates to:
  /// **'Use the suggestion'**
  String get shareUseSuggested;

  /// No description provided for @shareSlider.
  ///
  /// In en, this message translates to:
  /// **'Space for {name} and for {distro}'**
  String shareSlider(String name, String distro);

  /// Beside the slider for the new system's size: what it leaves unallocated.
  ///
  /// In en, this message translates to:
  /// **'{size} stays free'**
  String sizeFree(String size);

  /// Screen reader label of the slider that sets how much of the disk the new system takes.
  ///
  /// In en, this message translates to:
  /// **'Space for {distro}'**
  String sizeSlider(String distro);

  /// Button that moves the size slider back to all of the space.
  ///
  /// In en, this message translates to:
  /// **'Use all of it'**
  String get sizeUseAll;

  /// Below the size slider: the space the new system does not take stays unallocated.
  ///
  /// In en, this message translates to:
  /// **'The rest stays free, for a partition of your own later.'**
  String get sizeHint;

  /// No description provided for @confirmBackup.
  ///
  /// In en, this message translates to:
  /// **'My important files on {partition} are backed up'**
  String confirmBackup(String partition);

  /// No description provided for @shrinkHibernated.
  ///
  /// In en, this message translates to:
  /// **'Windows on {partition} was not shut down completely (hibernation or Fast startup) and cannot be made smaller now. Start Windows, switch Fast startup off, shut it down, then look again.'**
  String shrinkHibernated(String partition);

  /// No description provided for @shrinkNeedsCheck.
  ///
  /// In en, this message translates to:
  /// **'Windows wants to check {partition} first. Start Windows twice, then look again.'**
  String shrinkNeedsCheck(String partition);

  /// No description provided for @shrinkNoRoom.
  ///
  /// In en, this message translates to:
  /// **'{partition} is too full to give {distro} room.'**
  String shrinkNoRoom(String partition, String distro);

  /// No description provided for @shrinkUnreadable.
  ///
  /// In en, this message translates to:
  /// **'{partition} cannot be made smaller.'**
  String shrinkUnreadable(String partition);

  /// No description provided for @a11yDisk.
  ///
  /// In en, this message translates to:
  /// **'The disk from start to end: {parts}'**
  String a11yDisk(String parts);

  /// No description provided for @a11yPart.
  ///
  /// In en, this message translates to:
  /// **'{name}, {size}'**
  String a11yPart(String name, String size);

  /// No description provided for @a11yPartKept.
  ///
  /// In en, this message translates to:
  /// **'{name}, {size}, stays as it is'**
  String a11yPartKept(String name, String size);

  /// No description provided for @a11yPartNew.
  ///
  /// In en, this message translates to:
  /// **'{name}, {size}, new'**
  String a11yPartNew(String name, String size);

  /// No description provided for @a11yStep.
  ///
  /// In en, this message translates to:
  /// **'Step {number} of {count}: {title}'**
  String a11yStep(int number, int count, String title);

  /// No description provided for @a11yStepDone.
  ///
  /// In en, this message translates to:
  /// **'Step {number} of {count}: {title}, done'**
  String a11yStepDone(int number, int count, String title);

  /// No description provided for @slidesPause.
  ///
  /// In en, this message translates to:
  /// **'Pause the slides'**
  String get slidesPause;

  /// No description provided for @slidesPlay.
  ///
  /// In en, this message translates to:
  /// **'Play the slides'**
  String get slidesPlay;

  /// No description provided for @diskNow.
  ///
  /// In en, this message translates to:
  /// **'Now'**
  String get diskNow;

  /// No description provided for @diskAfter.
  ///
  /// In en, this message translates to:
  /// **'After the installation'**
  String get diskAfter;

  /// No description provided for @segFree.
  ///
  /// In en, this message translates to:
  /// **'Free space'**
  String get segFree;

  /// No description provided for @segEsp.
  ///
  /// In en, this message translates to:
  /// **'EFI system partition'**
  String get segEsp;

  /// No description provided for @segMsr.
  ///
  /// In en, this message translates to:
  /// **'Microsoft reserved'**
  String get segMsr;

  /// No description provided for @segWindows.
  ///
  /// In en, this message translates to:
  /// **'Windows'**
  String get segWindows;

  /// No description provided for @segBitlocker.
  ///
  /// In en, this message translates to:
  /// **'Windows (BitLocker)'**
  String get segBitlocker;

  /// No description provided for @segRecovery.
  ///
  /// In en, this message translates to:
  /// **'Windows recovery'**
  String get segRecovery;

  /// No description provided for @segLinux.
  ///
  /// In en, this message translates to:
  /// **'Linux'**
  String get segLinux;

  /// No description provided for @segSwap.
  ///
  /// In en, this message translates to:
  /// **'Swap'**
  String get segSwap;

  /// No description provided for @segData.
  ///
  /// In en, this message translates to:
  /// **'Data'**
  String get segData;

  /// No description provided for @segUnknown.
  ///
  /// In en, this message translates to:
  /// **'Unknown'**
  String get segUnknown;

  /// No description provided for @segNewEsp.
  ///
  /// In en, this message translates to:
  /// **'New EFI system partition'**
  String get segNewEsp;

  /// No description provided for @softwareTitle.
  ///
  /// In en, this message translates to:
  /// **'Additional Software'**
  String get softwareTitle;

  /// No description provided for @softwareSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Installed from this medium, without an internet connection. These components are not open source or are covered by patents.'**
  String get softwareSubtitle;

  /// No description provided for @extraMultimediaTitle.
  ///
  /// In en, this message translates to:
  /// **'Additional media formats'**
  String get extraMultimediaTitle;

  /// No description provided for @extraMultimediaBody.
  ///
  /// In en, this message translates to:
  /// **'Plays H.264, H.265 and other patent-encumbered video formats in the built-in video player, and opens RAR archives. Whether these formats may be used without a licence depends on where you live.'**
  String get extraMultimediaBody;

  /// No description provided for @extraNvidiaCurrentTitle.
  ///
  /// In en, this message translates to:
  /// **'NVIDIA graphics driver'**
  String get extraNvidiaCurrentTitle;

  /// No description provided for @extraNvidiaCurrentBody.
  ///
  /// In en, this message translates to:
  /// **'NVIDIA’s own driver. It is not open source.'**
  String get extraNvidiaCurrentBody;

  /// No description provided for @extraNvidia580Title.
  ///
  /// In en, this message translates to:
  /// **'NVIDIA graphics driver (580 series)'**
  String get extraNvidia580Title;

  /// No description provided for @extraNvidia580Body.
  ///
  /// In en, this message translates to:
  /// **'NVIDIA’s own driver in the last series that supports this older graphics card. It is not open source.'**
  String get extraNvidia580Body;

  /// No description provided for @driverDetected.
  ///
  /// In en, this message translates to:
  /// **'{device}: found in this computer.'**
  String driverDetected(String device);

  /// No description provided for @driverUnsupported.
  ///
  /// In en, this message translates to:
  /// **'{device}: this card is not in NVIDIA’s list of supported cards, so the open-source driver is used.'**
  String driverUnsupported(String device);

  /// No description provided for @driverLegacy.
  ///
  /// In en, this message translates to:
  /// **'{device}: NVIDIA supports this card only in its {series} driver series, which is not provided, so the open-source driver is used.'**
  String driverLegacy(String device, String series);

  /// No description provided for @driverNotOnMedium.
  ///
  /// In en, this message translates to:
  /// **'{device}: the matching driver is not on this installation medium, so the open-source driver is used.'**
  String driverNotOnMedium(String device);

  /// No description provided for @accountTitle.
  ///
  /// In en, this message translates to:
  /// **'Your Account'**
  String get accountTitle;

  /// No description provided for @accountSubtitle.
  ///
  /// In en, this message translates to:
  /// **'This account is an administrator: it can install software and change settings, confirmed with its password.'**
  String get accountSubtitle;

  /// No description provided for @fullNameLabel.
  ///
  /// In en, this message translates to:
  /// **'Full name'**
  String get fullNameLabel;

  /// No description provided for @usernameLabel.
  ///
  /// In en, this message translates to:
  /// **'User name'**
  String get usernameLabel;

  /// No description provided for @usernameHelp.
  ///
  /// In en, this message translates to:
  /// **'For logging in and for your home folder.'**
  String get usernameHelp;

  /// No description provided for @hostnameLabel.
  ///
  /// In en, this message translates to:
  /// **'Computer name'**
  String get hostnameLabel;

  /// No description provided for @hostnameHelp.
  ///
  /// In en, this message translates to:
  /// **'How this computer appears to others on the network.'**
  String get hostnameHelp;

  /// No description provided for @passwordLabel.
  ///
  /// In en, this message translates to:
  /// **'Password'**
  String get passwordLabel;

  /// No description provided for @passwordRepeatLabel.
  ///
  /// In en, this message translates to:
  /// **'Repeat the password'**
  String get passwordRepeatLabel;

  /// No description provided for @passwordShow.
  ///
  /// In en, this message translates to:
  /// **'Show password'**
  String get passwordShow;

  /// No description provided for @passwordHide.
  ///
  /// In en, this message translates to:
  /// **'Hide password'**
  String get passwordHide;

  /// No description provided for @passwordWeak.
  ///
  /// In en, this message translates to:
  /// **'Weak'**
  String get passwordWeak;

  /// No description provided for @passwordFair.
  ///
  /// In en, this message translates to:
  /// **'Fair'**
  String get passwordFair;

  /// No description provided for @passwordGood.
  ///
  /// In en, this message translates to:
  /// **'Good'**
  String get passwordGood;

  /// No description provided for @passwordStrong.
  ///
  /// In en, this message translates to:
  /// **'Strong'**
  String get passwordStrong;

  /// No description provided for @passwordWeakHint.
  ///
  /// In en, this message translates to:
  /// **'A longer password, or one with digits and symbols, is harder to guess.'**
  String get passwordWeakHint;

  /// No description provided for @capsLockOn.
  ///
  /// In en, this message translates to:
  /// **'Caps Lock is on.'**
  String get capsLockOn;

  /// No description provided for @typingWith.
  ///
  /// In en, this message translates to:
  /// **'You are typing with {layout}.'**
  String typingWith(String layout);

  /// No description provided for @autologinLabel.
  ///
  /// In en, this message translates to:
  /// **'Log in automatically'**
  String get autologinLabel;

  /// No description provided for @autologinHelp.
  ///
  /// In en, this message translates to:
  /// **'Starts the desktop without asking for the password. Anyone with access to this computer can then use it.'**
  String get autologinHelp;

  /// Account page: why the automatic login switch is off and cannot be turned on.
  ///
  /// In en, this message translates to:
  /// **'Off while the TPM opens the disk: otherwise anyone who switches the computer on would reach your files.'**
  String get autologinTpmOff;

  /// No description provided for @errorUsernameEmpty.
  ///
  /// In en, this message translates to:
  /// **'Enter a user name.'**
  String get errorUsernameEmpty;

  /// No description provided for @errorUsernameInvalid.
  ///
  /// In en, this message translates to:
  /// **'Start with a lower-case letter, and use only lower-case letters, digits, “-” and “_” — at most 32.'**
  String get errorUsernameInvalid;

  /// No description provided for @errorUsernameTaken.
  ///
  /// In en, this message translates to:
  /// **'This name is already used by the system. Choose another one.'**
  String get errorUsernameTaken;

  /// No description provided for @errorHostnameInvalid.
  ///
  /// In en, this message translates to:
  /// **'Use lower-case letters, digits and “-” — at most 63, and not “-” at the start or end.'**
  String get errorHostnameInvalid;

  /// No description provided for @errorFullnameInvalid.
  ///
  /// In en, this message translates to:
  /// **'The full name must not contain “:” or “,”.'**
  String get errorFullnameInvalid;

  /// No description provided for @errorPasswordEmpty.
  ///
  /// In en, this message translates to:
  /// **'Enter a password.'**
  String get errorPasswordEmpty;

  /// No description provided for @errorPasswordMismatch.
  ///
  /// In en, this message translates to:
  /// **'The passwords do not match.'**
  String get errorPasswordMismatch;

  /// No description provided for @summaryTitle.
  ///
  /// In en, this message translates to:
  /// **'Ready to Install'**
  String get summaryTitle;

  /// No description provided for @summarySubtitle.
  ///
  /// In en, this message translates to:
  /// **'Check everything once more. Nothing has been changed yet.'**
  String get summarySubtitle;

  /// No description provided for @summaryRegion.
  ///
  /// In en, this message translates to:
  /// **'Language and region'**
  String get summaryRegion;

  /// No description provided for @summaryLanguage.
  ///
  /// In en, this message translates to:
  /// **'Language'**
  String get summaryLanguage;

  /// No description provided for @summaryKeyboard.
  ///
  /// In en, this message translates to:
  /// **'Keyboard'**
  String get summaryKeyboard;

  /// No description provided for @summaryTimezone.
  ///
  /// In en, this message translates to:
  /// **'Time zone'**
  String get summaryTimezone;

  /// No description provided for @summaryAccount.
  ///
  /// In en, this message translates to:
  /// **'Account'**
  String get summaryAccount;

  /// No description provided for @summaryUser.
  ///
  /// In en, this message translates to:
  /// **'User'**
  String get summaryUser;

  /// No description provided for @summaryComputer.
  ///
  /// In en, this message translates to:
  /// **'Computer name'**
  String get summaryComputer;

  /// No description provided for @summaryAutologin.
  ///
  /// In en, this message translates to:
  /// **'Automatic login'**
  String get summaryAutologin;

  /// No description provided for @on.
  ///
  /// In en, this message translates to:
  /// **'On'**
  String get on;

  /// No description provided for @off.
  ///
  /// In en, this message translates to:
  /// **'Off'**
  String get off;

  /// No description provided for @summaryDisk.
  ///
  /// In en, this message translates to:
  /// **'Disk'**
  String get summaryDisk;

  /// No description provided for @summarySoftware.
  ///
  /// In en, this message translates to:
  /// **'Additional software'**
  String get summarySoftware;

  /// No description provided for @summaryNoSoftware.
  ///
  /// In en, this message translates to:
  /// **'None'**
  String get summaryNoSoftware;

  /// No description provided for @change.
  ///
  /// In en, this message translates to:
  /// **'Change'**
  String get change;

  /// No description provided for @untouchedTitle.
  ///
  /// In en, this message translates to:
  /// **'What stays untouched'**
  String get untouchedTitle;

  /// No description provided for @untouchedDisk.
  ///
  /// In en, this message translates to:
  /// **'{disk}: write-protected during the installation'**
  String untouchedDisk(String disk);

  /// No description provided for @untouchedFirmware.
  ///
  /// In en, this message translates to:
  /// **'The boot entries in this computer’s firmware: not changed'**
  String get untouchedFirmware;

  /// No description provided for @untouchedPartitions.
  ///
  /// In en, this message translates to:
  /// **'Kept on this disk: {partitions}'**
  String untouchedPartitions(String partitions);

  /// No description provided for @untouchedNothing.
  ///
  /// In en, this message translates to:
  /// **'There is no other disk in this computer.'**
  String get untouchedNothing;

  /// No description provided for @confirmTitle.
  ///
  /// In en, this message translates to:
  /// **'Please confirm'**
  String get confirmTitle;

  /// No description provided for @confirmErase.
  ///
  /// In en, this message translates to:
  /// **'Erase everything on {disk}'**
  String confirmErase(String disk);

  /// No description provided for @confirmWindowsThisDisk.
  ///
  /// In en, this message translates to:
  /// **'This deletes the Windows installation on this disk'**
  String get confirmWindowsThisDisk;

  /// No description provided for @confirmWindowsBootFiles.
  ///
  /// In en, this message translates to:
  /// **'This disk holds an EFI system partition that Windows on another disk may start from. Erasing it can stop that Windows from starting'**
  String get confirmWindowsBootFiles;

  /// No description provided for @confirmPartition.
  ///
  /// In en, this message translates to:
  /// **'Erase the partition {partition}'**
  String confirmPartition(String partition);

  /// No description provided for @confirmRecoveryKey.
  ///
  /// In en, this message translates to:
  /// **'I have the BitLocker recovery key for Windows at hand'**
  String get confirmRecoveryKey;

  /// No description provided for @notesTitle.
  ///
  /// In en, this message translates to:
  /// **'Good to know'**
  String get notesTitle;

  /// No description provided for @noteBitlockerPresent.
  ///
  /// In en, this message translates to:
  /// **'Keep your BitLocker recovery key within reach. Windows asks for it when firmware settings such as Secure Boot are changed.'**
  String get noteBitlockerPresent;

  /// No description provided for @noteBitlockerNoChainload.
  ///
  /// In en, this message translates to:
  /// **'Windows will not appear in the {distro} boot menu, because BitLocker only unlocks when the firmware starts Windows directly. Start Windows from your computer’s boot menu.'**
  String noteBitlockerNoChainload(String distro);

  /// No description provided for @noteBitlockerKeyUnconfirmed.
  ///
  /// In en, this message translates to:
  /// **'Confirm that you have the BitLocker recovery key.'**
  String get noteBitlockerKeyUnconfirmed;

  /// No description provided for @noteEraseNotConfirmed.
  ///
  /// In en, this message translates to:
  /// **'Confirm that this disk may be erased.'**
  String get noteEraseNotConfirmed;

  /// No description provided for @noteWindowsWouldBeDestroyed.
  ///
  /// In en, this message translates to:
  /// **'Confirm that Windows on this disk may be deleted.'**
  String get noteWindowsWouldBeDestroyed;

  /// No description provided for @noteWindowsBootAtRisk.
  ///
  /// In en, this message translates to:
  /// **'A Windows on another disk may start from the EFI system partition of this disk. Erasing this disk can stop that Windows from starting; confirm that this is all right.'**
  String get noteWindowsBootAtRisk;

  /// No description provided for @noteTargetMounted.
  ///
  /// In en, this message translates to:
  /// **'The desktop has opened this disk. It is closed before anything is written.'**
  String get noteTargetMounted;

  /// No description provided for @noteBiosDualboot.
  ///
  /// In en, this message translates to:
  /// **'Installing next to Windows is not possible on this computer’s legacy BIOS.'**
  String get noteBiosDualboot;

  /// No description provided for @noteTargetChanged.
  ///
  /// In en, this message translates to:
  /// **'The disk is no longer the one that was chosen: a different drive now has its name. Look at the disks again.'**
  String get noteTargetChanged;

  /// No description provided for @noteTargetTooSmall.
  ///
  /// In en, this message translates to:
  /// **'This disk is too small for {distro}.'**
  String noteTargetTooSmall(String distro);

  /// No description provided for @noteTableNotGpt.
  ///
  /// In en, this message translates to:
  /// **'This disk uses an MBR partition table. Installing next to what is there needs GPT.'**
  String get noteTableNotGpt;

  /// No description provided for @noteExternalIsolated.
  ///
  /// In en, this message translates to:
  /// **'An external disk can only be installed to on its own, without changing this computer.'**
  String get noteExternalIsolated;

  /// No description provided for @noteTargetInUse.
  ///
  /// In en, this message translates to:
  /// **'This disk is in use by the running system.'**
  String get noteTargetInUse;

  /// No description provided for @noteOther.
  ///
  /// In en, this message translates to:
  /// **'The installation cannot go ahead: {detail}'**
  String noteOther(String detail);

  /// No description provided for @settingsNeedAttention.
  ///
  /// In en, this message translates to:
  /// **'Some settings need another look: go back to “{page}”.'**
  String settingsNeedAttention(String page);

  /// No description provided for @installButton.
  ///
  /// In en, this message translates to:
  /// **'Install'**
  String get installButton;

  /// No description provided for @eraseAndInstallButton.
  ///
  /// In en, this message translates to:
  /// **'Erase and Install'**
  String get eraseAndInstallButton;

  /// No description provided for @installingTitle.
  ///
  /// In en, this message translates to:
  /// **'Installing {distro}'**
  String installingTitle(String distro);

  /// No description provided for @installingSubtitle.
  ///
  /// In en, this message translates to:
  /// **'This takes a while. You can go on using this computer, but do not switch it off.'**
  String get installingSubtitle;

  /// No description provided for @phasePrepare.
  ///
  /// In en, this message translates to:
  /// **'Preparing the disk'**
  String get phasePrepare;

  /// No description provided for @phaseCopy.
  ///
  /// In en, this message translates to:
  /// **'Copying the system'**
  String get phaseCopy;

  /// No description provided for @phaseMount.
  ///
  /// In en, this message translates to:
  /// **'Preparing the copied system'**
  String get phaseMount;

  /// No description provided for @phaseConfigure.
  ///
  /// In en, this message translates to:
  /// **'Setting up language, keyboard and your account'**
  String get phaseConfigure;

  /// No description provided for @phaseExtras.
  ///
  /// In en, this message translates to:
  /// **'Installing additional software'**
  String get phaseExtras;

  /// No description provided for @phaseBootloader.
  ///
  /// In en, this message translates to:
  /// **'Installing the boot loader'**
  String get phaseBootloader;

  /// No description provided for @phaseVerify.
  ///
  /// In en, this message translates to:
  /// **'Checking the installed settings'**
  String get phaseVerify;

  /// No description provided for @phaseFinish.
  ///
  /// In en, this message translates to:
  /// **'Checking that other systems are untouched'**
  String get phaseFinish;

  /// No description provided for @phaseHelper.
  ///
  /// In en, this message translates to:
  /// **'Talking to the disks'**
  String get phaseHelper;

  /// No description provided for @minutesLeft.
  ///
  /// In en, this message translates to:
  /// **'{minutes, plural, one{About 1 minute left} other{About {minutes} minutes left}}'**
  String minutesLeft(int minutes);

  /// No description provided for @lessThanAMinute.
  ///
  /// In en, this message translates to:
  /// **'Less than a minute left'**
  String get lessThanAMinute;

  /// No description provided for @estimating.
  ///
  /// In en, this message translates to:
  /// **'Estimating the time left…'**
  String get estimating;

  /// No description provided for @cannotClose.
  ///
  /// In en, this message translates to:
  /// **'The installer cannot be closed while it installs.'**
  String get cannotClose;

  /// No description provided for @slideDockTitle.
  ///
  /// In en, this message translates to:
  /// **'A dock that is yours'**
  String get slideDockTitle;

  /// No description provided for @slideDockBody.
  ///
  /// In en, this message translates to:
  /// **'GDX Dock keeps your favourite apps at hand. Pin, rearrange or turn it off in Extensions.'**
  String get slideDockBody;

  /// No description provided for @slideFlathubTitle.
  ///
  /// In en, this message translates to:
  /// **'Thousands of apps from Flathub'**
  String get slideFlathubTitle;

  /// No description provided for @slideFlathubBody.
  ///
  /// In en, this message translates to:
  /// **'The Software app installs from Flathub, and every app runs in its own sandbox.'**
  String get slideFlathubBody;

  /// No description provided for @slidePackagesTitle.
  ///
  /// In en, this message translates to:
  /// **'Software from other distributions'**
  String get slidePackagesTitle;

  /// No description provided for @slidePackagesBody.
  ///
  /// In en, this message translates to:
  /// **'Opens .deb and .rpm files. What does not fit the system runs in a container of its own.'**
  String get slidePackagesBody;

  /// No description provided for @slideUpdatesTitle.
  ///
  /// In en, this message translates to:
  /// **'Updates you can undo'**
  String get slideUpdatesTitle;

  /// No description provided for @slideUpdatesBody.
  ///
  /// In en, this message translates to:
  /// **'Every update starts with a restore point, and an update cut off by a power failure finishes by itself.'**
  String get slideUpdatesBody;

  /// No description provided for @slideSafetyTitle.
  ///
  /// In en, this message translates to:
  /// **'Safe for what is already there'**
  String get slideSafetyTitle;

  /// No description provided for @slideSafetyBody.
  ///
  /// In en, this message translates to:
  /// **'Every other disk is write-protected while installing, and the installer checks afterwards that they are exactly as they were.'**
  String get slideSafetyBody;

  /// No description provided for @doneTitle.
  ///
  /// In en, this message translates to:
  /// **'{distro} is installed'**
  String doneTitle(String distro);

  /// No description provided for @doneBody.
  ///
  /// In en, this message translates to:
  /// **'Shut the computer down. Once it is off, remove the installation medium (USB stick or DVD). Then switch it on: your new system starts.'**
  String get doneBody;

  /// Last page, for a system opened by the TPM: the first start asks for the password once.
  ///
  /// In en, this message translates to:
  /// **'At the first start, the disk’s password is asked for once more. After that, this computer’s TPM opens the system by itself.'**
  String get doneTpm;

  /// No description provided for @doneIsolatedBody.
  ///
  /// In en, this message translates to:
  /// **'Shut the computer down. Once it is off, remove the installation medium you started from (USB stick or DVD), but not this disk. To use the new system, start a computer from this disk: choose it in the computer’s boot menu. The disks inside this computer were not changed.'**
  String get doneIsolatedBody;

  /// No description provided for @doneVerified.
  ///
  /// In en, this message translates to:
  /// **'Every setting was checked, and every other disk is exactly as it was.'**
  String get doneVerified;

  /// No description provided for @summarySecureBoot.
  ///
  /// In en, this message translates to:
  /// **'Secure Boot'**
  String get summarySecureBoot;

  /// No description provided for @summarySecureBootOn.
  ///
  /// In en, this message translates to:
  /// **'Stays on. At the first start you let {distro} in once, with a code shown at the end.'**
  String summarySecureBootOn(String distro);

  /// Summary row when the computer runs with Secure Boot off (UEFI).
  ///
  /// In en, this message translates to:
  /// **'Off. {distro} starts without it. The last page says what to do should you switch it on one day.'**
  String summarySecureBootOff(String distro);

  /// No description provided for @secureBootTitle.
  ///
  /// In en, this message translates to:
  /// **'Once, at the first start'**
  String get secureBootTitle;

  /// No description provided for @secureBootQueued.
  ///
  /// In en, this message translates to:
  /// **'Secure Boot stays on, so Windows starts just as before. At the first start a blue screen asks once to enrol the key of {distro}:'**
  String secureBootQueued(String distro);

  /// No description provided for @secureBootStepKey.
  ///
  /// In en, this message translates to:
  /// **'When “Press any key to perform MOK management” appears, press a key.'**
  String get secureBootStepKey;

  /// No description provided for @secureBootStepEnroll.
  ///
  /// In en, this message translates to:
  /// **'Choose “Enroll MOK”, then “Continue” and “Yes”.'**
  String get secureBootStepEnroll;

  /// No description provided for @secureBootStepCode.
  ///
  /// In en, this message translates to:
  /// **'Type this code and press Enter:'**
  String get secureBootStepCode;

  /// No description provided for @secureBootStepReboot.
  ///
  /// In en, this message translates to:
  /// **'Choose “Reboot”.'**
  String get secureBootStepReboot;

  /// No description provided for @secureBootWriteDown.
  ///
  /// In en, this message translates to:
  /// **'Write the code down before you shut down. It is shown only here.'**
  String get secureBootWriteDown;

  /// No description provided for @secureBootMissed.
  ///
  /// In en, this message translates to:
  /// **'If the computer says “Verification failed” instead, press Enter and go on with “Enroll MOK”.'**
  String get secureBootMissed;

  /// No description provided for @secureBootFromDisk.
  ///
  /// In en, this message translates to:
  /// **'Secure Boot is on. At the first start the computer says “Verification failed”. Press Enter, then:'**
  String get secureBootFromDisk;

  /// No description provided for @secureBootStepFromDisk.
  ///
  /// In en, this message translates to:
  /// **'Choose “Enroll key from disk”, then the disk and the file {file}.'**
  String secureBootStepFromDisk(String file);

  /// No description provided for @secureBootStepConfirm.
  ///
  /// In en, this message translates to:
  /// **'Choose “Continue” and “Yes”, then “Reboot”.'**
  String get secureBootStepConfirm;

  /// No description provided for @secureBootIsolated.
  ///
  /// In en, this message translates to:
  /// **'On a computer with Secure Boot, this disk asks once at its first start to enrol its key: after “Verification failed”, press Enter, choose “Enroll key from disk” and the file {file} at the top of the disk.'**
  String secureBootIsolated(String file);

  /// No description provided for @secureBootElsewhere.
  ///
  /// In en, this message translates to:
  /// **'On any other computer with Secure Boot, this disk asks once at its first start to enrol its key: after “Verification failed”, press Enter, choose “Enroll key from disk” and the file {file} at the top of the disk.'**
  String secureBootElsewhere(String file);

  /// No description provided for @secureBootVolume.
  ///
  /// In en, this message translates to:
  /// **'In MokManager\'s list it is the one called {volume}.'**
  String secureBootVolume(String volume);

  /// Last page when Secure Boot was off during the installation: what happens should it be switched on later. The menu entries are shim's MokManager's and stay in English.
  ///
  /// In en, this message translates to:
  /// **'Secure Boot is off on this computer, and {distro} starts without it. Should you switch it on one day, the next start says “Verification failed” once: press Enter, choose “Enroll key from disk” and the file {file}, then “Continue” and “Yes”.'**
  String secureBootOff(String distro, String file);

  /// No description provided for @shutDownNow.
  ///
  /// In en, this message translates to:
  /// **'Shut Down Now'**
  String get shutDownNow;

  /// No description provided for @keepExploring.
  ///
  /// In en, this message translates to:
  /// **'Keep Exploring'**
  String get keepExploring;

  /// No description provided for @failedTitle.
  ///
  /// In en, this message translates to:
  /// **'The installation did not finish'**
  String get failedTitle;

  /// No description provided for @failedBody.
  ///
  /// In en, this message translates to:
  /// **'It stopped at this step: {step}. Nothing is mounted any more, and the write protection of the other disks has been lifted.'**
  String failedBody(String step);

  /// No description provided for @failedHelperGone.
  ///
  /// In en, this message translates to:
  /// **'The part of the installer that works on the disks stopped unexpectedly.'**
  String get failedHelperGone;

  /// No description provided for @failedDetails.
  ///
  /// In en, this message translates to:
  /// **'What happened'**
  String get failedDetails;

  /// No description provided for @showLog.
  ///
  /// In en, this message translates to:
  /// **'Show the Log'**
  String get showLog;

  /// No description provided for @hideLog.
  ///
  /// In en, this message translates to:
  /// **'Hide the Log'**
  String get hideLog;

  /// No description provided for @logPath.
  ///
  /// In en, this message translates to:
  /// **'The whole log is in {path}.'**
  String logPath(String path);

  /// No description provided for @sizeBytes.
  ///
  /// In en, this message translates to:
  /// **'{size} B'**
  String sizeBytes(String size);

  /// No description provided for @sizeKB.
  ///
  /// In en, this message translates to:
  /// **'{size} kB'**
  String sizeKB(String size);

  /// No description provided for @sizeMB.
  ///
  /// In en, this message translates to:
  /// **'{size} MB'**
  String sizeMB(String size);

  /// No description provided for @sizeGB.
  ///
  /// In en, this message translates to:
  /// **'{size} GB'**
  String sizeGB(String size);

  /// No description provided for @sizeTB.
  ///
  /// In en, this message translates to:
  /// **'{size} TB'**
  String sizeTB(String size);

  /// No description provided for @listSeparator.
  ///
  /// In en, this message translates to:
  /// **', '**
  String get listSeparator;

  /// No description provided for @diskLabel.
  ///
  /// In en, this message translates to:
  /// **'{model} ({size})'**
  String diskLabel(String model, String size);

  /// No description provided for @diskUnnamed.
  ///
  /// In en, this message translates to:
  /// **'Disk'**
  String get diskUnnamed;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) => <String>[
    'ar',
    'de',
    'en',
    'es',
    'fr',
    'it',
    'ja',
    'ko',
    'nl',
    'pl',
    'pt',
    'ru',
    'tr',
    'uk',
    'zh',
  ].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when language+country codes are specified.
  switch (locale.languageCode) {
    case 'pt':
      {
        switch (locale.countryCode) {
          case 'BR':
            return AppLocalizationsPtBr();
        }
        break;
      }
    case 'zh':
      {
        switch (locale.countryCode) {
          case 'TW':
            return AppLocalizationsZhTw();
        }
        break;
      }
  }

  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'ar':
      return AppLocalizationsAr();
    case 'de':
      return AppLocalizationsDe();
    case 'en':
      return AppLocalizationsEn();
    case 'es':
      return AppLocalizationsEs();
    case 'fr':
      return AppLocalizationsFr();
    case 'it':
      return AppLocalizationsIt();
    case 'ja':
      return AppLocalizationsJa();
    case 'ko':
      return AppLocalizationsKo();
    case 'nl':
      return AppLocalizationsNl();
    case 'pl':
      return AppLocalizationsPl();
    case 'pt':
      return AppLocalizationsPt();
    case 'ru':
      return AppLocalizationsRu();
    case 'tr':
      return AppLocalizationsTr();
    case 'uk':
      return AppLocalizationsUk();
    case 'zh':
      return AppLocalizationsZh();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
