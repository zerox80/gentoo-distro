// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Chinese (`zh`).
class AppLocalizationsZh extends AppLocalizations {
  AppLocalizationsZh([String locale = 'zh']) : super(locale);

  @override
  String appTitle(String distro) {
    return '安装 $distro';
  }

  @override
  String get sidebarSafe => '在最后一页确认之前，磁盘上的任何内容都不会改变。';

  @override
  String get tryLive => '试用 Live 系统';

  @override
  String get tryLiveHint => '目前的所有选择都会保留。点击程序坞中的安装程序即可返回。';

  @override
  String get stepLanguage => '语言';

  @override
  String get stepKeyboard => '键盘';

  @override
  String get stepTimezone => '时区';

  @override
  String get stepDisk => '磁盘';

  @override
  String get stepEncryption => '加密';

  @override
  String get encryptionSubtitle => '请选择是否加密您的文件，以及每次启动时如何打开系统。';

  @override
  String get stepSoftware => '软件';

  @override
  String get stepAccount => '账户';

  @override
  String get stepSummary => '摘要';

  @override
  String get stepInstall => '安装';

  @override
  String get back => '上一步';

  @override
  String get next => '下一步';

  @override
  String get close => '关闭';

  @override
  String get retry => '重试';

  @override
  String get searchClear => '清除搜索';

  @override
  String get loadingTitle => '正在准备…';

  @override
  String get loadingBody => '正在查看这台电脑的磁盘。';

  @override
  String get alreadyRunningTitle => '安装程序已在运行';

  @override
  String get alreadyRunningBody =>
      '另一个窗口中正在进行安装。第二个安装程序会干扰它，因此没有启动。如果找不到那个窗口，请等待几分钟；如果仍无变化，请重新启动电脑。';

  @override
  String get helperFailedTitle => '无法启动安装程序';

  @override
  String get helperFailedBody => '安装程序中负责处理磁盘的部分没有响应。这台电脑上没有任何改动。';

  @override
  String welcomeTitle(String distro) {
    return '欢迎使用 $distro';
  }

  @override
  String get welcomeSubtitle => '请选择您的语言。它将用于本安装程序和安装后的系统。';

  @override
  String get languageSearchHint => '搜索语言';

  @override
  String languageNotTranslated(String language) {
    return '本安装程序尚未翻译为$language，因此以英语显示。安装后的系统将使用$language。';
  }

  @override
  String noMatch(String query) {
    return '没有与“$query”匹配的内容。';
  }

  @override
  String get keyboardTitle => '键盘布局';

  @override
  String get keyboardSubtitle => '请选择您的键盘布局。它会立即生效，您可以在下方试用。';

  @override
  String get keyboardSearchHint => '搜索键盘布局';

  @override
  String get keyboardVariants => '变体';

  @override
  String get keyboardStandard => '标准';

  @override
  String get keyboardTestLabel => '试用键盘';

  @override
  String get keyboardTestHint => '输入一些字母、数字和特殊字符';

  @override
  String keyboardLatinCompanion(String layout) {
    return '将在$layout旁边添加英语（美国），以便输入用户名和命令。使用 Super+空格 在两者之间切换。';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return '为了能输入$language，还会设置输入法“$engine”。使用 Super+空格 在它和键盘布局之间切换。';
  }

  @override
  String get timezoneTitle => '时区';

  @override
  String get timezoneSubtitle => '请选择您所在的位置，以便时钟显示正确的时间。';

  @override
  String get timezoneSearchHint => '搜索城市和国家/地区';

  @override
  String get timezoneUtc => '协调世界时';

  @override
  String get diskTitle => '安装磁盘';

  @override
  String diskSubtitle(String distro) {
    return '请选择将 $distro 安装到哪里。';
  }

  @override
  String get diskInternal => '内置';

  @override
  String get diskExternal => '外置';

  @override
  String get diskEmpty => '空';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => '带 BitLocker 的 Windows';

  @override
  String get diskData => '包含数据';

  @override
  String get diskLiveMedium => '这是安装介质';

  @override
  String get diskInUse => '正被运行中的系统使用';

  @override
  String diskTooSmall(String size) {
    return '太小：至少需要 $size';
  }

  @override
  String get diskReadOnly => '写保护';

  @override
  String get diskMbr => 'MBR 分区表：无法使用其中的可用空间';

  @override
  String get diskMounted => '已在桌面上打开；安装前会将其关闭';

  @override
  String get diskNoneTitle => '未找到合适的磁盘';

  @override
  String diskNoneBody(String distro, String size) {
    return '这台电脑上没有可以安装 $distro 的磁盘。请连接一块至少 $size 的磁盘，然后重新查找。';
  }

  @override
  String get diskRescan => '重新查找';

  @override
  String get methodTitle => '要如何使用这块磁盘？';

  @override
  String get choiceIsolatedTitle => '使用这块外置磁盘';

  @override
  String get choiceIsolatedEraseTitle => '清除这块外置磁盘并使用它';

  @override
  String get choiceIsolatedDetail =>
      '系统及其引导程序只写入这块磁盘。这台电脑的内置磁盘和固件设置不会改变，这块磁盘在其他电脑上也能启动。';

  @override
  String get choiceFreeSpaceTitle => '与现有系统并存安装';

  @override
  String choiceFreeSpaceDetail(String size) {
    return '使用这块磁盘上 $size 的未分配空间。所有现有分区保持不变。';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return '替换 $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents，$size。此分区将被清除；其他所有分区都会保留。';
  }

  @override
  String get choiceUnknownContents => '未知内容';

  @override
  String get choiceExternalKept =>
      '这块磁盘以外的一切都不会改变。要启动系统，请在电脑的启动菜单中选择这块磁盘；在其他电脑上也可以这样做。';

  @override
  String get choiceExternalEsp => '那里还会创建一个小的 EFI 系统分区，供电脑从中启动。';

  @override
  String get choiceEraseTitle => '清除整块磁盘';

  @override
  String choiceEraseDetail(String distro) {
    return '这块磁盘上的所有内容都将被删除，磁盘将用于 $distro。';
  }

  @override
  String get choiceUseTitle => '使用整块磁盘';

  @override
  String get choiceUseDetail => '磁盘为空，将被完整使用。';

  @override
  String makeRoomHint(String size) {
    return '若要与 Windows 并存安装，请先腾出至少 $size：用 Windows 自带的“磁盘管理”压缩 Windows 分区，然后重新查找。';
  }

  @override
  String get encryptTitle => '加密系统';

  @override
  String get encryptBody => '这样你的文件只能凭密码读取，每次启动时都会询问该密码。即使电脑丢失或被盗，文件也受到保护。';

  @override
  String get encryptionNoneTitle => '不加密';

  @override
  String get encryptionNoneBody => '拿到磁盘的人可以读取你的文件，例如把它从电脑上拆下来之后。';

  @override
  String get encryptionPasswordTitle => '每次启动时输入密码';

  @override
  String get encryptNoRoom => '这里没有空间放置加密的系统：它还需要 2 GiB 用于单独的启动分区。';

  @override
  String get encryptPassword => '磁盘密码';

  @override
  String get encryptRepeat => '再次输入磁盘密码';

  @override
  String get encryptWarning => '没有这个密码，任何人都无法再读取这些文件，你自己也不能。请把它记下来并妥善保管。';

  @override
  String get passphraseGenerate => '用五个随机单词生成密码';

  @override
  String get passphraseGenerateAgain => '生成另外五个单词';

  @override
  String get passphraseGenerateFailed => '这里无法生成密码。请自己输入一个。';

  @override
  String get passphraseGeneratedTitle => '随机选出的五个单词';

  @override
  String get passphraseGeneratedBody =>
      '它们现在就是磁盘密码，须与显示的完全一致：每个单词首字母大写，单词之间用连字符相连，并带有一个数字。请把它们记下来并妥善保管。';

  @override
  String get passphraseQrBody =>
      '也可以用手机扫描这个二维码，把这些单词保存在手机里，例如保存在密码管理器中。如果扫码应用提议在网上搜索它们，请不要搜索，改为复制。';

  @override
  String passphraseQrApps(String android) {
    return '一款不需要联网的开源扫码应用：Android 上的 $android。iPhone 的相机也能读取这个二维码。';
  }

  @override
  String get passphraseQrLabel => '这五个单词的二维码';

  @override
  String get tpmUnlockTitle => '用这台电脑的 TPM 解锁';

  @override
  String get tpmUnlockBody =>
      '只要安全启动保持开启且启动过程没有变化，系统启动时就不再需要密码。如果磁盘被放进另一台电脑，或启动过程有所变化，就会再次询问密码。拿到电脑的人可以一直进到登录界面，所以请为你的账户设置一个好密码。';

  @override
  String get tpmUnlockExternal =>
      '外置磁盘一次只能由一台电脑这样打开：在另一台电脑上会询问密码，之后就改由那台电脑打开它。';

  @override
  String get tpmUnlockAutologin => '自动登录保持关闭。';

  @override
  String get errorPassphraseEmpty => '请输入磁盘密码。';

  @override
  String errorPassphraseShort(int count) {
    return '请至少使用 $count 个字符。';
  }

  @override
  String get errorPassphraseNotLatin => '请只使用拉丁字母、数字和符号：启动时键盘输入的是拉丁字母。';

  @override
  String get errorPassphraseInvalid => '密码包含无法输入的字符。';

  @override
  String get errorPassphraseMismatch => '两次输入的密码不一致。';

  @override
  String get summaryEncryption => '加密';

  @override
  String get summaryEncryptionOn => '开启：每次启动时询问磁盘密码';

  @override
  String get summaryEncryptionTpm => '开启：由这台电脑的 TPM 解锁；只在首次启动时询问一次密码';

  @override
  String get recommended => '推荐';

  @override
  String choiceShrinkTitle(String name) {
    return '安装在 $name 旁边';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name 保留所有文件并缩小；$distro 使用腾出的空间。拖动分隔线来分配空间。';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name 保留 $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro 获得 $size';
  }

  @override
  String shareSuggested(String name) {
    return '建议：各占一半，只要 $name 仍有增长空间。';
  }

  @override
  String get shareUseSuggested => '使用建议';

  @override
  String shareSlider(String name, String distro) {
    return '$name 和 $distro 的空间';
  }

  @override
  String sizeFree(String size) {
    return '$size 保持空闲';
  }

  @override
  String sizeSlider(String distro) {
    return '$distro 的空间';
  }

  @override
  String get sizeUseAll => '全部使用';

  @override
  String get sizeHint => '剩余的空间保持空闲，以后可以用来建立自己的分区。';

  @override
  String confirmBackup(String partition) {
    return '我已备份 $partition 上的重要文件';
  }

  @override
  String shrinkHibernated(String partition) {
    return '$partition 上的 Windows 没有完全关机（休眠或快速启动），现在无法缩小。请启动 Windows，关闭快速启动并关机，然后重新查找。';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows 想先检查 $partition。请启动 Windows 两次，然后重新查找。';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition 太满，无法为 $distro 腾出空间。';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition 无法缩小。';
  }

  @override
  String a11yDisk(String parts) {
    return '磁盘从头到尾：$parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name，$size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name，$size，保持不变';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name，$size，新建';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return '第 $number 步，共 $count 步：$title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return '第 $number 步，共 $count 步：$title，已完成';
  }

  @override
  String get slidesPause => '暂停幻灯片';

  @override
  String get slidesPlay => '播放幻灯片';

  @override
  String get diskNow => '现在';

  @override
  String get diskAfter => '安装之后';

  @override
  String get segFree => '可用空间';

  @override
  String get segEsp => 'EFI 系统分区';

  @override
  String get segMsr => 'Microsoft 保留';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows（BitLocker）';

  @override
  String get segRecovery => 'Windows 恢复';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => '交换空间';

  @override
  String get segData => '数据';

  @override
  String get segUnknown => '未知';

  @override
  String get segNewEsp => '新的 EFI 系统分区';

  @override
  String get softwareTitle => '附加软件';

  @override
  String get softwareSubtitle => '从此介质安装，无需连接互联网。这些组件不是开源的，或受专利保护。';

  @override
  String get extraMultimediaTitle => '附加媒体格式';

  @override
  String get extraMultimediaBody =>
      '在内置视频播放器中播放 H.264、H.265 等受专利保护的视频格式，并可打开 RAR 压缩包。能否在没有许可的情况下使用这些格式，取决于您所在的地区。';

  @override
  String get extraNvidiaCurrentTitle => 'NVIDIA 显卡驱动';

  @override
  String get extraNvidiaCurrentBody => 'NVIDIA 自己的驱动程序。它不是开源的。';

  @override
  String get extraNvidia580Title => 'NVIDIA 显卡驱动（580 系列）';

  @override
  String get extraNvidia580Body => '支持这款较旧显卡的最后一个系列的 NVIDIA 驱动程序。它不是开源的。';

  @override
  String driverDetected(String device) {
    return '$device：已在这台电脑中找到。';
  }

  @override
  String driverUnsupported(String device) {
    return '$device：这块显卡不在 NVIDIA 支持的显卡列表中，因此使用开源驱动。';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device：NVIDIA 仅在其 $series 驱动系列中支持这块显卡，而该系列未包含在内，因此使用开源驱动。';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device：此安装介质上没有匹配的驱动，因此使用开源驱动。';
  }

  @override
  String get accountTitle => '您的账户';

  @override
  String get accountSubtitle => '此账户是管理员：用自己的密码确认后，即可安装软件和更改设置。';

  @override
  String get fullNameLabel => '全名';

  @override
  String get usernameLabel => '用户名';

  @override
  String get usernameHelp => '用于登录和您的主文件夹。';

  @override
  String get hostnameLabel => '计算机名';

  @override
  String get hostnameHelp => '这台电脑在网络上向他人显示的名称。';

  @override
  String get passwordLabel => '密码';

  @override
  String get passwordRepeatLabel => '再次输入密码';

  @override
  String get passwordShow => '显示密码';

  @override
  String get passwordHide => '隐藏密码';

  @override
  String get passwordWeak => '弱';

  @override
  String get passwordFair => '一般';

  @override
  String get passwordGood => '良好';

  @override
  String get passwordStrong => '强';

  @override
  String get passwordWeakHint => '更长的密码，或包含数字和符号的密码，更难被猜到。';

  @override
  String get capsLockOn => '大写锁定已开启。';

  @override
  String typingWith(String layout) {
    return '您正在使用$layout输入。';
  }

  @override
  String get autologinLabel => '自动登录';

  @override
  String get autologinHelp => '不询问密码直接启动桌面。这样，任何能接触到这台电脑的人都可以使用它。';

  @override
  String get autologinTpmOff => '在 TPM 解锁磁盘期间保持关闭：否则任何打开电脑的人都能访问你的文件。';

  @override
  String get errorUsernameEmpty => '请输入用户名。';

  @override
  String get errorUsernameInvalid => '请以小写字母开头，只使用小写字母、数字、“-”和“_”，最多 32 个。';

  @override
  String get errorUsernameTaken => '系统已在使用此名称。请另选一个。';

  @override
  String get errorHostnameInvalid => '请使用小写字母、数字和“-”，最多 63 个，且开头和结尾不能是“-”。';

  @override
  String get errorFullnameInvalid => '全名中不能包含“:”或“,”。';

  @override
  String get errorPasswordEmpty => '请输入密码。';

  @override
  String get errorPasswordMismatch => '两次输入的密码不一致。';

  @override
  String get summaryTitle => '准备安装';

  @override
  String get summarySubtitle => '请再检查一遍。目前尚未做任何改动。';

  @override
  String get summaryRegion => '语言和地区';

  @override
  String get summaryLanguage => '语言';

  @override
  String get summaryKeyboard => '键盘';

  @override
  String get summaryTimezone => '时区';

  @override
  String get summaryAccount => '账户';

  @override
  String get summaryUser => '用户';

  @override
  String get summaryComputer => '计算机名';

  @override
  String get summaryAutologin => '自动登录';

  @override
  String get on => '开';

  @override
  String get off => '关';

  @override
  String get summaryDisk => '磁盘';

  @override
  String get summarySoftware => '附加软件';

  @override
  String get summaryNoSoftware => '无';

  @override
  String get change => '更改';

  @override
  String get untouchedTitle => '保持不变的内容';

  @override
  String untouchedDisk(String disk) {
    return '$disk：安装期间写保护';
  }

  @override
  String get untouchedFirmware => '这台电脑固件中的启动项：不会更改';

  @override
  String untouchedPartitions(String partitions) {
    return '保留在这块磁盘上：$partitions';
  }

  @override
  String get untouchedNothing => '这台电脑中没有其他磁盘。';

  @override
  String get confirmTitle => '请确认';

  @override
  String confirmErase(String disk) {
    return '清除 $disk 上的所有内容';
  }

  @override
  String get confirmWindowsThisDisk => '这将删除这块磁盘上安装的 Windows';

  @override
  String get confirmWindowsBootFiles =>
      '这块磁盘上有一个 EFI 系统分区，其他磁盘上的 Windows 可能从它启动。清除它可能导致那个 Windows 无法启动';

  @override
  String confirmPartition(String partition) {
    return '清除分区 $partition';
  }

  @override
  String get confirmRecoveryKey => '我手头有 Windows 的 BitLocker 恢复密钥';

  @override
  String get notesTitle => '注意事项';

  @override
  String get noteBitlockerPresent =>
      '请准备好您的 BitLocker 恢复密钥。当安全启动等固件设置改变时，Windows 会要求输入它。';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows 不会出现在 $distro 的启动菜单中，因为只有固件直接启动 Windows 时 BitLocker 才会解锁。请从电脑的启动菜单启动 Windows。';
  }

  @override
  String get noteBitlockerKeyUnconfirmed => '请确认您有 BitLocker 恢复密钥。';

  @override
  String get noteEraseNotConfirmed => '请确认可以清除这块磁盘。';

  @override
  String get noteWindowsWouldBeDestroyed => '请确认可以删除这块磁盘上的 Windows。';

  @override
  String get noteWindowsBootAtRisk =>
      '其他磁盘上的 Windows 可能从这块磁盘的 EFI 系统分区启动。清除这块磁盘可能导致那个 Windows 无法启动；请确认这没有问题。';

  @override
  String get noteTargetMounted => '桌面已打开这块磁盘。写入任何内容之前会将其关闭。';

  @override
  String get noteBiosDualboot => '使用这台电脑的传统 BIOS 无法与 Windows 并存安装。';

  @override
  String get noteTargetChanged => '这块磁盘已不是所选的那块：现在另一个驱动器使用了它的名称。请重新查看磁盘。';

  @override
  String noteTargetTooSmall(String distro) {
    return '这块磁盘对 $distro 来说太小了。';
  }

  @override
  String get noteTableNotGpt => '这块磁盘使用 MBR 分区表。与现有系统并存安装需要 GPT。';

  @override
  String get noteExternalIsolated => '在外置磁盘上只能独立安装，不会更改这台电脑。';

  @override
  String get noteTargetInUse => '这块磁盘正被运行中的系统使用。';

  @override
  String noteOther(String detail) {
    return '安装无法继续：$detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return '有些设置需要再看一下：请返回“$page”。';
  }

  @override
  String get installButton => '安装';

  @override
  String get eraseAndInstallButton => '清除并安装';

  @override
  String installingTitle(String distro) {
    return '正在安装 $distro';
  }

  @override
  String get installingSubtitle => '这需要一些时间。您可以继续使用这台电脑，但请不要关机。';

  @override
  String get phasePrepare => '正在准备磁盘';

  @override
  String get phaseCopy => '正在复制系统';

  @override
  String get phaseMount => '正在准备复制的系统';

  @override
  String get phaseConfigure => '正在设置语言、键盘和您的账户';

  @override
  String get phaseExtras => '正在安装附加软件';

  @override
  String get phaseBootloader => '正在安装引导程序';

  @override
  String get phaseVerify => '正在检查已安装的设置';

  @override
  String get phaseFinish => '正在确认其他系统未受影响';

  @override
  String get phaseHelper => '正在与磁盘通信';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: '大约还剩 $minutes 分钟',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => '还剩不到一分钟';

  @override
  String get estimating => '正在估算剩余时间…';

  @override
  String get cannotClose => '安装过程中无法关闭安装程序。';

  @override
  String get slideDockTitle => '属于您的程序坞';

  @override
  String get slideDockBody => 'GDX Dock 让常用应用触手可及。可以固定、调整顺序，或在“扩展”中关闭它。';

  @override
  String get slideFlathubTitle => '来自 Flathub 的数千款应用';

  @override
  String get slideFlathubBody => '“软件”应用从 Flathub 安装，每个应用都在自己的沙盒中运行。';

  @override
  String get slidePackagesTitle => '来自其他发行版的软件';

  @override
  String get slidePackagesBody => '可以打开 .deb 和 .rpm 文件。不适合本系统的软件会在独立的容器中运行。';

  @override
  String get slideUpdatesTitle => '可以撤销的更新';

  @override
  String get slideUpdatesBody => '每次更新都从一个还原点开始，因断电而中断的更新会自行完成。';

  @override
  String get slideSafetyTitle => '对现有内容安全';

  @override
  String get slideSafetyBody => '安装期间，其他所有磁盘都处于写保护状态；安装结束后，安装程序会确认它们与之前完全一样。';

  @override
  String doneTitle(String distro) {
    return '$distro 已安装';
  }

  @override
  String get doneBody => '请关闭电脑。关机后，移除安装介质（U 盘或 DVD），然后重新开机，您的新系统就会启动。';

  @override
  String get doneTpm => '首次启动时会再询问一次磁盘密码。之后，这台电脑的 TPM 会自动解锁系统。';

  @override
  String get doneIsolatedBody =>
      '请关闭电脑。关机后，移除您用来启动的安装介质（U 盘或 DVD），但不要移除这块磁盘。要使用新系统，请在电脑的启动菜单中选择这块磁盘来启动。这台电脑的内置磁盘没有任何改动。';

  @override
  String get doneVerified => '每项设置都已检查，其他所有磁盘与之前完全一样。';

  @override
  String get summarySecureBoot => '安全启动';

  @override
  String summarySecureBootOn(String distro) {
    return '保持开启。首次启动时，用安装结束时显示的代码允许 $distro 一次。';
  }

  @override
  String summarySecureBootOff(String distro) {
    return '已关闭。$distro 不需要它也能启动。若以后开启，最后一页会说明该怎么做。';
  }

  @override
  String get secureBootTitle => '仅一次，在首次启动时';

  @override
  String secureBootQueued(String distro) {
    return '安全启动保持开启，因此 Windows 照常启动。首次启动时，蓝色屏幕会请求一次登记 $distro 的密钥：';
  }

  @override
  String get secureBootStepKey =>
      '出现“Press any key to perform MOK management”时，按任意键。';

  @override
  String get secureBootStepEnroll => '选择“Enroll MOK”，然后选择“Continue”和“Yes”。';

  @override
  String get secureBootStepCode => '输入此代码并按回车键：';

  @override
  String get secureBootStepReboot => '选择“Reboot”。';

  @override
  String get secureBootWriteDown => '关机前请记下此代码。它只在这里显示。';

  @override
  String get secureBootMissed =>
      '如果电脑改为显示“Verification failed”，请按回车键，然后从“Enroll MOK”继续。';

  @override
  String get secureBootFromDisk =>
      '安全启动已开启。首次启动时电脑会显示“Verification failed”。按回车键，然后：';

  @override
  String secureBootStepFromDisk(String file) {
    return '选择“Enroll key from disk”，再选择磁盘和文件 $file。';
  }

  @override
  String get secureBootStepConfirm => '选择“Continue”和“Yes”，然后选择“Reboot”。';

  @override
  String secureBootIsolated(String file) {
    return '在开启安全启动的电脑上，此磁盘首次启动时会请求一次登记其密钥：出现“Verification failed”后按回车键，选择“Enroll key from disk”以及磁盘最上层的文件 $file。';
  }

  @override
  String secureBootElsewhere(String file) {
    return '在其他任何开启安全启动的电脑上，此磁盘首次启动时会请求一次登记其密钥：出现“Verification failed”后按回车键，选择“Enroll key from disk”以及磁盘最上层的文件 $file。';
  }

  @override
  String secureBootVolume(String volume) {
    return '在 MokManager 的列表中，它是名为 $volume 的条目。';
  }

  @override
  String secureBootOff(String distro, String file) {
    return '此电脑的安全启动已关闭，$distro 不需要它也能启动。若以后开启，下次启动时会出现一次“Verification failed”：按回车键，选择“Enroll key from disk”和文件 $file，然后选择“Continue”和“Yes”。';
  }

  @override
  String get shutDownNow => '立即关机';

  @override
  String get keepExploring => '继续体验';

  @override
  String get failedTitle => '安装未完成';

  @override
  String failedBody(String step) {
    return '安装停在了这一步：$step。现在没有任何挂载，其他磁盘的写保护也已解除。';
  }

  @override
  String get failedHelperGone => '安装程序中负责处理磁盘的部分意外停止了。';

  @override
  String get failedDetails => '发生了什么';

  @override
  String get showLog => '显示日志';

  @override
  String get hideLog => '隐藏日志';

  @override
  String logPath(String path) {
    return '完整日志位于 $path。';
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
  String get listSeparator => '、';

  @override
  String diskLabel(String model, String size) {
    return '$model（$size）';
  }

  @override
  String get diskUnnamed => '磁盘';
}

/// The translations for Chinese, as used in Taiwan (`zh_TW`).
class AppLocalizationsZhTw extends AppLocalizationsZh {
  AppLocalizationsZhTw() : super('zh_TW');

  @override
  String appTitle(String distro) {
    return '安裝 $distro';
  }

  @override
  String get sidebarSafe => '在最後一頁確認之前，磁碟上的任何內容都不會改變。';

  @override
  String get tryLive => '試用 Live 系統';

  @override
  String get tryLiveHint => '目前的所有選擇都會保留。點選 Dock 中的安裝程式即可返回。';

  @override
  String get stepLanguage => '語言';

  @override
  String get stepKeyboard => '鍵盤';

  @override
  String get stepTimezone => '時區';

  @override
  String get stepDisk => '磁碟';

  @override
  String get stepEncryption => '加密';

  @override
  String get encryptionSubtitle => '請選擇是否加密您的檔案，以及每次開機時如何開啟系統。';

  @override
  String get stepSoftware => '軟體';

  @override
  String get stepAccount => '帳號';

  @override
  String get stepSummary => '摘要';

  @override
  String get stepInstall => '安裝';

  @override
  String get back => '上一步';

  @override
  String get next => '下一步';

  @override
  String get close => '關閉';

  @override
  String get retry => '重試';

  @override
  String get searchClear => '清除搜尋';

  @override
  String get loadingTitle => '正在準備…';

  @override
  String get loadingBody => '正在檢視這台電腦的磁碟。';

  @override
  String get alreadyRunningTitle => '安裝程式已在執行';

  @override
  String get alreadyRunningBody =>
      '另一個視窗中正在進行安裝。第二個安裝程式會干擾它，因此沒有啟動。如果找不到那個視窗，請等待幾分鐘；如果仍沒有變化，請重新啟動電腦。';

  @override
  String get helperFailedTitle => '無法啟動安裝程式';

  @override
  String get helperFailedBody => '安裝程式中負責處理磁碟的部分沒有回應。這台電腦上沒有任何變更。';

  @override
  String welcomeTitle(String distro) {
    return '歡迎使用 $distro';
  }

  @override
  String get welcomeSubtitle => '請選擇您的語言。它會用於本安裝程式與安裝後的系統。';

  @override
  String get languageSearchHint => '搜尋語言';

  @override
  String languageNotTranslated(String language) {
    return '本安裝程式尚未翻譯為$language，因此以英文顯示。安裝後的系統將使用$language。';
  }

  @override
  String noMatch(String query) {
    return '沒有符合「$query」的項目。';
  }

  @override
  String get keyboardTitle => '鍵盤配置';

  @override
  String get keyboardSubtitle => '請選擇您的鍵盤配置。它會立即生效，您可以在下方試用。';

  @override
  String get keyboardSearchHint => '搜尋鍵盤配置';

  @override
  String get keyboardVariants => '變體';

  @override
  String get keyboardStandard => '標準';

  @override
  String get keyboardTestLabel => '試用鍵盤';

  @override
  String get keyboardTestHint => '輸入一些字母、數字與特殊字元';

  @override
  String keyboardLatinCompanion(String layout) {
    return '會在$layout旁加入英文（美國），讓您能輸入使用者名稱與指令。使用 Super+空白鍵 在兩者間切換。';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return '為了能輸入$language，也會設定輸入法「$engine」。使用 Super+空白鍵 在它與鍵盤配置之間切換。';
  }

  @override
  String get timezoneTitle => '時區';

  @override
  String get timezoneSubtitle => '請選擇您所在的位置，讓時鐘顯示正確的時間。';

  @override
  String get timezoneSearchHint => '搜尋城市與國家/地區';

  @override
  String get timezoneUtc => '世界協調時間';

  @override
  String get diskTitle => '安裝磁碟';

  @override
  String diskSubtitle(String distro) {
    return '請選擇要將 $distro 安裝到哪裡。';
  }

  @override
  String get diskInternal => '內建';

  @override
  String get diskExternal => '外接';

  @override
  String get diskEmpty => '空的';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => '使用 BitLocker 的 Windows';

  @override
  String get diskData => '含有資料';

  @override
  String get diskLiveMedium => '這是安裝媒體';

  @override
  String get diskInUse => '正被執行中的系統使用';

  @override
  String diskTooSmall(String size) {
    return '太小：至少需要 $size';
  }

  @override
  String get diskReadOnly => '防寫';

  @override
  String get diskMbr => 'MBR 分割表：無法使用其中的可用空間';

  @override
  String get diskMounted => '已在桌面上開啟；安裝前會將其關閉';

  @override
  String get diskNoneTitle => '找不到合適的磁碟';

  @override
  String diskNoneBody(String distro, String size) {
    return '這台電腦上沒有可以安裝 $distro 的磁碟。請連接一顆至少 $size 的磁碟，然後重新尋找。';
  }

  @override
  String get diskRescan => '重新尋找';

  @override
  String get methodTitle => '要如何使用這顆磁碟？';

  @override
  String get choiceIsolatedTitle => '使用這顆外接磁碟';

  @override
  String get choiceIsolatedEraseTitle => '清除這顆外接磁碟並使用它';

  @override
  String get choiceIsolatedDetail =>
      '系統與其開機載入程式只會寫入這顆磁碟。這台電腦的內建磁碟與韌體設定不會改變，這顆磁碟在其他電腦上也能開機。';

  @override
  String get choiceFreeSpaceTitle => '與現有系統並存安裝';

  @override
  String choiceFreeSpaceDetail(String size) {
    return '使用這顆磁碟上 $size 的未配置空間。所有現有分割區都保持原樣。';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return '取代 $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents，$size。此分割區會被清除；其他所有分割區都會保留。';
  }

  @override
  String get choiceUnknownContents => '未知內容';

  @override
  String get choiceExternalKept =>
      '這顆磁碟以外的一切都不會改變。要啟動系統，請在電腦的開機選單中選擇這顆磁碟；在其他電腦上也可以這樣做。';

  @override
  String get choiceExternalEsp => '那裡還會建立一個小的 EFI 系統分割區，供電腦從中開機。';

  @override
  String get choiceEraseTitle => '清除整顆磁碟';

  @override
  String choiceEraseDetail(String distro) {
    return '這顆磁碟上的所有內容都會被刪除，磁碟將用於 $distro。';
  }

  @override
  String get choiceUseTitle => '使用整顆磁碟';

  @override
  String get choiceUseDetail => '磁碟是空的，將會完整使用。';

  @override
  String makeRoomHint(String size) {
    return '若要與 Windows 並存安裝，請先騰出至少 $size：用 Windows 內建的「磁碟管理」壓縮 Windows 分割區，然後重新尋找。';
  }

  @override
  String get encryptTitle => '加密系統';

  @override
  String get encryptBody => '這樣你的檔案只能憑密碼讀取，每次開機時都會詢問該密碼。即使電腦遺失或被竊，檔案也受到保護。';

  @override
  String get encryptionNoneTitle => '不加密';

  @override
  String get encryptionNoneBody => '拿到磁碟的人可以讀取你的檔案，例如把它從電腦上拆下來之後。';

  @override
  String get encryptionPasswordTitle => '每次開機時輸入密碼';

  @override
  String get encryptNoRoom => '這裡沒有空間放置加密的系統：它還需要 2 GiB 用於獨立的開機分割區。';

  @override
  String get encryptPassword => '磁碟密碼';

  @override
  String get encryptRepeat => '再次輸入磁碟密碼';

  @override
  String get encryptWarning => '沒有這個密碼，任何人都無法再讀取這些檔案，你自己也不能。請把它記下來並妥善保管。';

  @override
  String get passphraseGenerate => '用五個隨機單字產生密碼';

  @override
  String get passphraseGenerateAgain => '產生另外五個單字';

  @override
  String get passphraseGenerateFailed => '這裡無法產生密碼。請自行輸入一個。';

  @override
  String get passphraseGeneratedTitle => '隨機選出的五個單字';

  @override
  String get passphraseGeneratedBody =>
      '它們現在就是磁碟密碼，須與顯示的完全一致：每個單字首字母大寫，單字之間以連字號相連，並帶有一個數字。請把它們記下來並妥善保管。';

  @override
  String get passphraseQrBody =>
      '也可以用手機掃描這個 QR 碼，把這些單字保存在手機裡，例如保存在密碼管理器中。如果掃描應用程式提議在網路上搜尋它們，請不要搜尋，改為複製。';

  @override
  String passphraseQrApps(String android) {
    return '一款不需要連線的開源掃描應用程式：Android 上的 $android。iPhone 的相機也能讀取這個 QR 碼。';
  }

  @override
  String get passphraseQrLabel => '這五個單字的 QR 碼';

  @override
  String get tpmUnlockTitle => '用這台電腦的 TPM 解鎖';

  @override
  String get tpmUnlockBody =>
      '只要安全開機保持開啟且開機過程沒有變化，系統開機時就不再需要密碼。如果磁碟被放進另一台電腦，或開機過程有所變化，就會再次詢問密碼。拿到電腦的人可以一直進到登入畫面，所以請為你的帳戶設定一個好密碼。';

  @override
  String get tpmUnlockExternal =>
      '外接磁碟一次只能由一台電腦這樣開啟：在另一台電腦上會詢問密碼，之後就改由那台電腦開啟它。';

  @override
  String get tpmUnlockAutologin => '自動登入保持關閉。';

  @override
  String get errorPassphraseEmpty => '請輸入磁碟密碼。';

  @override
  String errorPassphraseShort(int count) {
    return '請至少使用 $count 個字元。';
  }

  @override
  String get errorPassphraseNotLatin => '請只使用拉丁字母、數字和符號：開機時鍵盤輸入的是拉丁字母。';

  @override
  String get errorPassphraseInvalid => '密碼包含無法輸入的字元。';

  @override
  String get errorPassphraseMismatch => '兩次輸入的密碼不一致。';

  @override
  String get summaryEncryption => '加密';

  @override
  String get summaryEncryptionOn => '開啟：每次開機時詢問磁碟密碼';

  @override
  String get summaryEncryptionTpm => '開啟：由這台電腦的 TPM 解鎖；只在首次開機時詢問一次密碼';

  @override
  String get recommended => '建議';

  @override
  String choiceShrinkTitle(String name) {
    return '安裝在 $name 旁邊';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name 保留所有檔案並縮小；$distro 使用騰出的空間。拖動分隔線來分配空間。';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name 保留 $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro 取得 $size';
  }

  @override
  String shareSuggested(String name) {
    return '建議：各佔一半，只要 $name 仍有成長空間。';
  }

  @override
  String get shareUseSuggested => '使用建議';

  @override
  String shareSlider(String name, String distro) {
    return '$name 和 $distro 的空間';
  }

  @override
  String sizeFree(String size) {
    return '$size 保持空閒';
  }

  @override
  String sizeSlider(String distro) {
    return '$distro 的空間';
  }

  @override
  String get sizeUseAll => '全部使用';

  @override
  String get sizeHint => '剩餘的空間保持空閒，之後可用來建立自己的分割區。';

  @override
  String confirmBackup(String partition) {
    return '我已備份 $partition 上的重要檔案';
  }

  @override
  String shrinkHibernated(String partition) {
    return '$partition 上的 Windows 沒有完全關機（休眠或快速啟動），現在無法縮小。請啟動 Windows，關閉快速啟動並關機，然後重新尋找。';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows 想先檢查 $partition。請啟動 Windows 兩次，然後重新尋找。';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition 太滿，無法為 $distro 騰出空間。';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition 無法縮小。';
  }

  @override
  String a11yDisk(String parts) {
    return '磁碟從頭到尾：$parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name，$size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name，$size，保持不變';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name，$size，新建';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return '第 $number 步，共 $count 步：$title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return '第 $number 步，共 $count 步：$title，已完成';
  }

  @override
  String get slidesPause => '暫停投影片';

  @override
  String get slidesPlay => '播放投影片';

  @override
  String get diskNow => '現在';

  @override
  String get diskAfter => '安裝之後';

  @override
  String get segFree => '可用空間';

  @override
  String get segEsp => 'EFI 系統分割區';

  @override
  String get segMsr => 'Microsoft 保留';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows（BitLocker）';

  @override
  String get segRecovery => 'Windows 復原';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => '置換空間';

  @override
  String get segData => '資料';

  @override
  String get segUnknown => '未知';

  @override
  String get segNewEsp => '新的 EFI 系統分割區';

  @override
  String get softwareTitle => '附加軟體';

  @override
  String get softwareSubtitle => '從此媒體安裝，不需要網際網路連線。這些元件並非開放原始碼，或受專利保護。';

  @override
  String get extraMultimediaTitle => '附加媒體格式';

  @override
  String get extraMultimediaBody =>
      '讓內建影片播放器播放 H.264、H.265 與其他受專利保護的影片格式，並能開啟 RAR 封存檔。能否在沒有授權的情況下使用這些格式，取決於您所在的地區。';

  @override
  String get extraNvidiaCurrentTitle => 'NVIDIA 顯示卡驅動程式';

  @override
  String get extraNvidiaCurrentBody => 'NVIDIA 自家的驅動程式。它不是開放原始碼。';

  @override
  String get extraNvidia580Title => 'NVIDIA 顯示卡驅動程式（580 系列）';

  @override
  String get extraNvidia580Body => '支援這張較舊顯示卡的最後一個系列的 NVIDIA 驅動程式。它不是開放原始碼。';

  @override
  String driverDetected(String device) {
    return '$device：已在這台電腦中找到。';
  }

  @override
  String driverUnsupported(String device) {
    return '$device：這張顯示卡不在 NVIDIA 支援的顯示卡清單中，因此使用開放原始碼驅動程式。';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device：NVIDIA 只在其 $series 驅動程式系列中支援這張顯示卡，而該系列未包含在內，因此使用開放原始碼驅動程式。';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device：此安裝媒體上沒有相符的驅動程式，因此使用開放原始碼驅動程式。';
  }

  @override
  String get accountTitle => '您的帳號';

  @override
  String get accountSubtitle => '此帳號是管理員：用自己的密碼確認後，即可安裝軟體與變更設定。';

  @override
  String get fullNameLabel => '全名';

  @override
  String get usernameLabel => '使用者名稱';

  @override
  String get usernameHelp => '用於登入與您的家目錄。';

  @override
  String get hostnameLabel => '電腦名稱';

  @override
  String get hostnameHelp => '這台電腦在網路上向他人顯示的名稱。';

  @override
  String get passwordLabel => '密碼';

  @override
  String get passwordRepeatLabel => '再次輸入密碼';

  @override
  String get passwordShow => '顯示密碼';

  @override
  String get passwordHide => '隱藏密碼';

  @override
  String get passwordWeak => '弱';

  @override
  String get passwordFair => '普通';

  @override
  String get passwordGood => '良好';

  @override
  String get passwordStrong => '強';

  @override
  String get passwordWeakHint => '較長的密碼，或包含數字與符號的密碼，比較難被猜到。';

  @override
  String get capsLockOn => '大寫鎖定已開啟。';

  @override
  String typingWith(String layout) {
    return '您正在使用$layout輸入。';
  }

  @override
  String get autologinLabel => '自動登入';

  @override
  String get autologinHelp => '不詢問密碼直接啟動桌面。這樣一來，任何能接觸這台電腦的人都能使用它。';

  @override
  String get autologinTpmOff => '在 TPM 解鎖磁碟期間保持關閉：否則任何打開電腦的人都能存取你的檔案。';

  @override
  String get errorUsernameEmpty => '請輸入使用者名稱。';

  @override
  String get errorUsernameInvalid => '請以小寫字母開頭，只使用小寫字母、數字、「-」與「_」，最多 32 個。';

  @override
  String get errorUsernameTaken => '系統已在使用此名稱。請另選一個。';

  @override
  String get errorHostnameInvalid => '請使用小寫字母、數字與「-」，最多 63 個，且開頭與結尾不能是「-」。';

  @override
  String get errorFullnameInvalid => '全名中不能包含「:」或「,」。';

  @override
  String get errorPasswordEmpty => '請輸入密碼。';

  @override
  String get errorPasswordMismatch => '兩次輸入的密碼不一致。';

  @override
  String get summaryTitle => '準備安裝';

  @override
  String get summarySubtitle => '請再檢查一次。目前尚未做任何變更。';

  @override
  String get summaryRegion => '語言與地區';

  @override
  String get summaryLanguage => '語言';

  @override
  String get summaryKeyboard => '鍵盤';

  @override
  String get summaryTimezone => '時區';

  @override
  String get summaryAccount => '帳號';

  @override
  String get summaryUser => '使用者';

  @override
  String get summaryComputer => '電腦名稱';

  @override
  String get summaryAutologin => '自動登入';

  @override
  String get on => '開';

  @override
  String get off => '關';

  @override
  String get summaryDisk => '磁碟';

  @override
  String get summarySoftware => '附加軟體';

  @override
  String get summaryNoSoftware => '無';

  @override
  String get change => '變更';

  @override
  String get untouchedTitle => '保持不變的內容';

  @override
  String untouchedDisk(String disk) {
    return '$disk：安裝期間防寫';
  }

  @override
  String get untouchedFirmware => '這台電腦韌體中的開機項目：不會變更';

  @override
  String untouchedPartitions(String partitions) {
    return '保留在這顆磁碟上：$partitions';
  }

  @override
  String get untouchedNothing => '這台電腦中沒有其他磁碟。';

  @override
  String get confirmTitle => '請確認';

  @override
  String confirmErase(String disk) {
    return '清除 $disk 上的所有內容';
  }

  @override
  String get confirmWindowsThisDisk => '這會刪除這顆磁碟上安裝的 Windows';

  @override
  String get confirmWindowsBootFiles =>
      '這顆磁碟上有一個 EFI 系統分割區，其他磁碟上的 Windows 可能從它開機。清除它可能導致那個 Windows 無法開機';

  @override
  String confirmPartition(String partition) {
    return '清除分割區 $partition';
  }

  @override
  String get confirmRecoveryKey => '我手邊有 Windows 的 BitLocker 復原金鑰';

  @override
  String get notesTitle => '注意事項';

  @override
  String get noteBitlockerPresent =>
      '請準備好您的 BitLocker 復原金鑰。當安全開機等韌體設定改變時，Windows 會要求輸入它。';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows 不會出現在 $distro 的開機選單中，因為只有韌體直接啟動 Windows 時 BitLocker 才會解鎖。請從電腦的開機選單啟動 Windows。';
  }

  @override
  String get noteBitlockerKeyUnconfirmed => '請確認您有 BitLocker 復原金鑰。';

  @override
  String get noteEraseNotConfirmed => '請確認可以清除這顆磁碟。';

  @override
  String get noteWindowsWouldBeDestroyed => '請確認可以刪除這顆磁碟上的 Windows。';

  @override
  String get noteWindowsBootAtRisk =>
      '其他磁碟上的 Windows 可能從這顆磁碟的 EFI 系統分割區開機。清除這顆磁碟可能導致那個 Windows 無法開機；請確認這沒有問題。';

  @override
  String get noteTargetMounted => '桌面已開啟這顆磁碟。寫入任何內容之前會將其關閉。';

  @override
  String get noteBiosDualboot => '使用這台電腦的傳統 BIOS 無法與 Windows 並存安裝。';

  @override
  String get noteTargetChanged => '這顆磁碟已不是所選的那顆：現在另一個磁碟機使用了它的名稱。請重新檢視磁碟。';

  @override
  String noteTargetTooSmall(String distro) {
    return '這顆磁碟對 $distro 來說太小了。';
  }

  @override
  String get noteTableNotGpt => '這顆磁碟使用 MBR 分割表。與現有系統並存安裝需要 GPT。';

  @override
  String get noteExternalIsolated => '在外接磁碟上只能獨立安裝，不會變更這台電腦。';

  @override
  String get noteTargetInUse => '這顆磁碟正被執行中的系統使用。';

  @override
  String noteOther(String detail) {
    return '安裝無法繼續：$detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return '有些設定需要再看一下：請返回「$page」。';
  }

  @override
  String get installButton => '安裝';

  @override
  String get eraseAndInstallButton => '清除並安裝';

  @override
  String installingTitle(String distro) {
    return '正在安裝 $distro';
  }

  @override
  String get installingSubtitle => '這需要一些時間。您可以繼續使用這台電腦，但請不要關機。';

  @override
  String get phasePrepare => '正在準備磁碟';

  @override
  String get phaseCopy => '正在複製系統';

  @override
  String get phaseMount => '正在準備複製的系統';

  @override
  String get phaseConfigure => '正在設定語言、鍵盤與您的帳號';

  @override
  String get phaseExtras => '正在安裝附加軟體';

  @override
  String get phaseBootloader => '正在安裝開機載入程式';

  @override
  String get phaseVerify => '正在檢查已安裝的設定';

  @override
  String get phaseFinish => '正在確認其他系統未受影響';

  @override
  String get phaseHelper => '正在與磁碟通訊';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: '大約還剩 $minutes 分鐘',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => '還剩不到一分鐘';

  @override
  String get estimating => '正在估算剩餘時間…';

  @override
  String get cannotClose => '安裝期間無法關閉安裝程式。';

  @override
  String get slideDockTitle => '屬於您的 Dock';

  @override
  String get slideDockBody => 'GDX Dock 讓常用的應用程式隨手可得。可以釘選、重新排列，或在「擴充功能」中關閉它。';

  @override
  String get slideFlathubTitle => '來自 Flathub 的數千款應用程式';

  @override
  String get slideFlathubBody => '「軟體」應用程式從 Flathub 安裝，每個應用程式都在自己的沙盒中執行。';

  @override
  String get slidePackagesTitle => '來自其他發行版的軟體';

  @override
  String get slidePackagesBody => '可以開啟 .deb 與 .rpm 檔案。不適合本系統的軟體會在獨立的容器中執行。';

  @override
  String get slideUpdatesTitle => '可以復原的更新';

  @override
  String get slideUpdatesBody => '每次更新都從還原點開始，因停電而中斷的更新會自行完成。';

  @override
  String get slideSafetyTitle => '對現有內容安全';

  @override
  String get slideSafetyBody => '安裝期間，其他所有磁碟都處於防寫狀態；安裝結束後，安裝程式會確認它們與之前完全一樣。';

  @override
  String doneTitle(String distro) {
    return '$distro 已安裝';
  }

  @override
  String get doneBody => '請將電腦關機。關機後，取出安裝媒體（USB 隨身碟或 DVD），然後再開機，您的新系統就會啟動。';

  @override
  String get doneTpm => '首次開機時會再詢問一次磁碟密碼。之後，這台電腦的 TPM 會自動解鎖系統。';

  @override
  String get doneIsolatedBody =>
      '請將電腦關機。關機後，取出您用來開機的安裝媒體（USB 隨身碟或 DVD），但不要取出這顆磁碟。若要使用新系統，請在電腦的開機選單中選擇這顆磁碟來開機。這台電腦的內建磁碟沒有任何變更。';

  @override
  String get doneVerified => '每項設定都已檢查，其他所有磁碟與之前完全一樣。';

  @override
  String get summarySecureBoot => '安全開機';

  @override
  String summarySecureBootOn(String distro) {
    return '保持開啟。首次開機時，以安裝結束時顯示的代碼允許 $distro 一次。';
  }

  @override
  String summarySecureBootOff(String distro) {
    return '已關閉。$distro 不需要它也能開機。若日後開啟，最後一頁會說明該怎麼做。';
  }

  @override
  String get secureBootTitle => '只需一次，在首次開機時';

  @override
  String secureBootQueued(String distro) {
    return '安全開機保持開啟，因此 Windows 照常開機。首次開機時，藍色畫面會要求一次登錄 $distro 的金鑰：';
  }

  @override
  String get secureBootStepKey =>
      '出現「Press any key to perform MOK management」時，按任意鍵。';

  @override
  String get secureBootStepEnroll => '選擇「Enroll MOK」，再選擇「Continue」和「Yes」。';

  @override
  String get secureBootStepCode => '輸入此代碼並按 Enter 鍵：';

  @override
  String get secureBootStepReboot => '選擇「Reboot」。';

  @override
  String get secureBootWriteDown => '關機前請記下此代碼。它只在這裡顯示。';

  @override
  String get secureBootMissed =>
      '如果電腦改為顯示「Verification failed」，請按 Enter 鍵，再從「Enroll MOK」繼續。';

  @override
  String get secureBootFromDisk =>
      '安全開機已開啟。首次開機時電腦會顯示「Verification failed」。按 Enter 鍵，然後：';

  @override
  String secureBootStepFromDisk(String file) {
    return '選擇「Enroll key from disk」，再選擇磁碟和檔案 $file。';
  }

  @override
  String get secureBootStepConfirm => '選擇「Continue」和「Yes」，再選擇「Reboot」。';

  @override
  String secureBootIsolated(String file) {
    return '在開啟安全開機的電腦上，此磁碟首次開機時會要求一次登錄其金鑰：出現「Verification failed」後按 Enter 鍵，選擇「Enroll key from disk」以及磁碟最上層的檔案 $file。';
  }

  @override
  String secureBootElsewhere(String file) {
    return '在其他任何開啟安全開機的電腦上，此磁碟首次開機時會要求一次登錄其金鑰：出現「Verification failed」後按 Enter 鍵，選擇「Enroll key from disk」以及磁碟最上層的檔案 $file。';
  }

  @override
  String secureBootVolume(String volume) {
    return '在 MokManager 的清單中，它是名為 $volume 的項目。';
  }

  @override
  String secureBootOff(String distro, String file) {
    return '此電腦的安全開機已關閉，$distro 不需要它也能開機。若日後開啟，下次開機時會出現一次「Verification failed」：按 Enter 鍵，選擇「Enroll key from disk」以及檔案 $file，然後選擇「Continue」和「Yes」。';
  }

  @override
  String get shutDownNow => '立即關機';

  @override
  String get keepExploring => '繼續體驗';

  @override
  String get failedTitle => '安裝未完成';

  @override
  String failedBody(String step) {
    return '安裝停在這一步：$step。現在沒有任何掛載，其他磁碟的防寫也已解除。';
  }

  @override
  String get failedHelperGone => '安裝程式中負責處理磁碟的部分意外停止了。';

  @override
  String get failedDetails => '發生了什麼事';

  @override
  String get showLog => '顯示記錄';

  @override
  String get hideLog => '隱藏記錄';

  @override
  String logPath(String path) {
    return '完整記錄位於 $path。';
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
  String get listSeparator => '、';

  @override
  String diskLabel(String model, String size) {
    return '$model（$size）';
  }

  @override
  String get diskUnnamed => '磁碟';
}
