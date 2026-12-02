// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Korean (`ko`).
class AppLocalizationsKo extends AppLocalizations {
  AppLocalizationsKo([String locale = 'ko']) : super(locale);

  @override
  String appTitle(String distro) {
    return '$distro 설치';
  }

  @override
  String get sidebarSafe => '마지막 페이지에서 확인하기 전에는 디스크의 내용이 바뀌지 않습니다.';

  @override
  String get tryLive => '라이브 시스템 체험하기';

  @override
  String get tryLiveHint => '지금까지 선택한 내용은 유지됩니다. 독의 설치 프로그램으로 돌아올 수 있습니다.';

  @override
  String get stepLanguage => '언어';

  @override
  String get stepKeyboard => '키보드';

  @override
  String get stepTimezone => '시간대';

  @override
  String get stepDisk => '디스크';

  @override
  String get stepEncryption => '암호화';

  @override
  String get encryptionSubtitle => '파일을 암호화할지, 그리고 시작할 때마다 시스템을 어떻게 열지 선택하십시오.';

  @override
  String get stepSoftware => '소프트웨어';

  @override
  String get stepAccount => '계정';

  @override
  String get stepSummary => '요약';

  @override
  String get stepInstall => '설치';

  @override
  String get back => '이전';

  @override
  String get next => '다음';

  @override
  String get close => '닫기';

  @override
  String get retry => '다시 시도';

  @override
  String get searchClear => '검색 지우기';

  @override
  String get loadingTitle => '준비하는 중…';

  @override
  String get loadingBody => '이 컴퓨터의 디스크를 살펴보는 중입니다.';

  @override
  String get alreadyRunningTitle => '설치 프로그램이 이미 실행 중입니다';

  @override
  String get alreadyRunningBody =>
      '다른 창에서 설치가 진행 중입니다. 두 번째 설치 프로그램은 그 설치를 방해하므로 시작하지 않았습니다. 그 창을 찾을 수 없다면 몇 분 기다려 보시고, 그래도 변화가 없으면 컴퓨터를 다시 시작하십시오.';

  @override
  String get helperFailedTitle => '설치 프로그램을 시작할 수 없습니다';

  @override
  String get helperFailedBody =>
      '디스크를 다루는 설치 프로그램의 구성 요소가 응답하지 않았습니다. 이 컴퓨터에서는 아무것도 바뀌지 않았습니다.';

  @override
  String welcomeTitle(String distro) {
    return '$distro에 오신 것을 환영합니다';
  }

  @override
  String get welcomeSubtitle => '언어를 선택하십시오. 이 설치 프로그램과 설치될 시스템에서 사용됩니다.';

  @override
  String get languageSearchHint => '언어 검색';

  @override
  String languageNotTranslated(String language) {
    return '이 설치 프로그램은 아직 $language(으)로 번역되지 않아 영어로 표시됩니다. 설치된 시스템은 $language을(를) 사용합니다.';
  }

  @override
  String noMatch(String query) {
    return '‘$query’에 해당하는 항목이 없습니다.';
  }

  @override
  String get keyboardTitle => '키보드 배치';

  @override
  String get keyboardSubtitle => '키보드 배치를 선택하십시오. 바로 적용되므로 아래에서 시험해 볼 수 있습니다.';

  @override
  String get keyboardSearchHint => '키보드 배치 검색';

  @override
  String get keyboardVariants => '변형';

  @override
  String get keyboardStandard => '표준';

  @override
  String get keyboardTestLabel => '키보드 시험하기';

  @override
  String get keyboardTestHint => '글자, 숫자, 특수 문자를 몇 개 입력해 보십시오';

  @override
  String keyboardLatinCompanion(String layout) {
    return '사용자 이름과 명령을 입력할 수 있도록 $layout 옆에 영어(미국)가 추가됩니다. Super+Space로 전환하십시오.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return '$language을(를) 입력할 수 있도록 입력기 ‘$engine’도 설정합니다. 키보드 배치와 전환하려면 Super+Space를 누르십시오.';
  }

  @override
  String get timezoneTitle => '시간대';

  @override
  String get timezoneSubtitle => '시계가 올바른 시간을 표시하도록 현재 위치를 선택하십시오.';

  @override
  String get timezoneSearchHint => '도시와 국가 검색';

  @override
  String get timezoneUtc => '협정 세계시';

  @override
  String get diskTitle => '설치 디스크';

  @override
  String diskSubtitle(String distro) {
    return '$distro을(를) 설치할 위치를 선택하십시오.';
  }

  @override
  String get diskInternal => '내장';

  @override
  String get diskExternal => '외장';

  @override
  String get diskEmpty => '비어 있음';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'BitLocker를 사용하는 Windows';

  @override
  String get diskData => '데이터 있음';

  @override
  String get diskLiveMedium => '설치 미디어입니다';

  @override
  String get diskInUse => '실행 중인 시스템이 사용 중';

  @override
  String diskTooSmall(String size) {
    return '너무 작음: $size 이상이 필요합니다';
  }

  @override
  String get diskReadOnly => '쓰기 금지';

  @override
  String get diskMbr => 'MBR 파티션 테이블: 남은 공간을 사용할 수 없습니다';

  @override
  String get diskMounted => '데스크톱에서 열려 있음, 설치 전에 닫힘';

  @override
  String get diskNoneTitle => '알맞은 디스크를 찾지 못했습니다';

  @override
  String diskNoneBody(String distro, String size) {
    return '이 컴퓨터에는 $distro을(를) 설치할 수 있는 디스크가 없습니다. $size 이상의 디스크를 연결하고 다시 찾아보십시오.';
  }

  @override
  String get diskRescan => '다시 찾기';

  @override
  String get methodTitle => '이 디스크를 어떻게 사용하시겠습니까?';

  @override
  String get choiceIsolatedTitle => '이 외장 디스크 사용';

  @override
  String get choiceIsolatedEraseTitle => '이 외장 디스크를 지우고 사용';

  @override
  String get choiceIsolatedDetail =>
      '시스템과 부트로더는 이 디스크에만 기록됩니다. 이 컴퓨터의 내장 디스크와 펌웨어 설정은 바뀌지 않으며, 이 디스크는 다른 컴퓨터에서도 부팅됩니다.';

  @override
  String get choiceFreeSpaceTitle => '기존 시스템과 나란히 설치';

  @override
  String choiceFreeSpaceDetail(String size) {
    return '이 디스크의 할당되지 않은 공간 $size을(를) 사용합니다. 기존 파티션은 모두 그대로 남습니다.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return '$partition 바꾸기';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. 이 파티션은 지워지고, 다른 파티션은 모두 유지됩니다.';
  }

  @override
  String get choiceUnknownContents => '알 수 없는 내용';

  @override
  String get choiceExternalKept =>
      '이 디스크 밖에서는 아무것도 바뀌지 않습니다. 시스템을 시작하려면 컴퓨터의 부팅 메뉴에서 이 디스크를 고르세요. 다른 컴퓨터에서도 됩니다.';

  @override
  String get choiceExternalEsp => '컴퓨터가 부팅에 쓰는 작은 EFI 시스템 파티션도 그곳에 만들어집니다.';

  @override
  String get choiceEraseTitle => '디스크 전체 지우기';

  @override
  String choiceEraseDetail(String distro) {
    return '이 디스크의 모든 내용이 삭제되고 디스크는 $distro에 사용됩니다.';
  }

  @override
  String get choiceUseTitle => '디스크 전체 사용';

  @override
  String get choiceUseDetail => '디스크가 비어 있으므로 전부 사용됩니다.';

  @override
  String makeRoomHint(String size) {
    return 'Windows와 나란히 설치하려면 먼저 $size 이상을 비우십시오. Windows의 디스크 관리에서 Windows 파티션을 줄인 다음 다시 찾아보십시오.';
  }

  @override
  String get encryptTitle => '시스템 암호화';

  @override
  String get encryptBody =>
      '이제 파일은 시작할 때마다 묻는 비밀번호가 있어야만 읽을 수 있습니다. 컴퓨터를 잃어버리거나 도난당해도 파일은 보호됩니다.';

  @override
  String get encryptionNoneTitle => '암호화하지 않음';

  @override
  String get encryptionNoneBody =>
      '디스크를 가진 사람은 예를 들어 컴퓨터에서 떼어 낸 뒤 파일을 읽을 수 있습니다.';

  @override
  String get encryptionPasswordTitle => '시작할 때마다 비밀번호';

  @override
  String get encryptNoRoom =>
      '여기에는 암호화된 시스템을 위한 공간이 없습니다. 별도의 시작 파티션을 위해 2 GiB가 더 필요합니다.';

  @override
  String get encryptPassword => '디스크 비밀번호';

  @override
  String get encryptRepeat => '디스크 비밀번호 다시 입력';

  @override
  String get encryptWarning =>
      '이 비밀번호가 없으면 본인을 포함해 누구도 파일을 다시 읽을 수 없습니다. 적어서 안전한 곳에 보관하세요.';

  @override
  String get passphraseGenerate => '무작위 단어 다섯 개로 비밀번호 만들기';

  @override
  String get passphraseGenerateAgain => '다른 단어 다섯 개 만들기';

  @override
  String get passphraseGenerateFailed => '여기서는 비밀번호를 만들 수 없습니다. 직접 입력하세요.';

  @override
  String get passphraseGeneratedTitle => '무작위로 고른 단어 다섯 개';

  @override
  String get passphraseGeneratedBody =>
      '이제 이 단어들이 디스크 비밀번호입니다. 표시된 그대로 입력해야 합니다. 각 단어는 대문자로 시작하고, 단어 사이에는 하이픈이 있으며 숫자가 하나 들어 있습니다. 적어서 안전한 곳에 보관하세요.';

  @override
  String get passphraseQrBody =>
      '또는 휴대전화로 이 코드를 스캔해 비밀번호 관리자 등에 보관하세요. 스캐너가 웹에서 검색하겠다고 하면 검색하지 말고 복사하세요.';

  @override
  String passphraseQrApps(String android) {
    return '인터넷이 필요 없는 오픈 소스 스캐너: Android용 $android. iPhone의 카메라로도 코드를 읽을 수 있습니다.';
  }

  @override
  String get passphraseQrLabel => '단어 다섯 개의 QR 코드';

  @override
  String get tpmUnlockTitle => '이 컴퓨터의 TPM으로 잠금 해제';

  @override
  String get tpmUnlockBody =>
      '보안 부팅이 켜져 있고 시작 과정에 변화가 없는 한, 시스템은 비밀번호 없이 시작됩니다. 디스크를 다른 컴퓨터에 넣거나 시작 과정이 바뀌면 다시 비밀번호를 묻습니다. 컴퓨터를 가진 사람은 로그인 화면까지 갈 수 있으므로 계정에 좋은 비밀번호를 정하세요.';

  @override
  String get tpmUnlockExternal =>
      '외장 디스크는 한 번에 한 컴퓨터만 이렇게 열 수 있습니다. 다른 컴퓨터에서는 비밀번호를 묻고, 그 뒤로는 그 컴퓨터가 대신 엽니다.';

  @override
  String get tpmUnlockAutologin => '자동 로그인은 꺼진 채로 둡니다.';

  @override
  String get errorPassphraseEmpty => '디스크 비밀번호를 입력하세요.';

  @override
  String errorPassphraseShort(int count) {
    return '$count자 이상 사용하세요.';
  }

  @override
  String get errorPassphraseNotLatin =>
      '라틴 문자, 숫자, 기호만 사용하세요. 시작할 때 키보드는 라틴 문자를 입력합니다.';

  @override
  String get errorPassphraseInvalid => '비밀번호에 입력할 수 없는 문자가 있습니다.';

  @override
  String get errorPassphraseMismatch => '두 비밀번호가 같지 않습니다.';

  @override
  String get summaryEncryption => '암호화';

  @override
  String get summaryEncryptionOn => '켜짐: 시작할 때마다 디스크 비밀번호를 묻습니다';

  @override
  String get summaryEncryptionTpm =>
      '켜짐: 이 컴퓨터의 TPM이 잠금을 해제합니다. 비밀번호는 처음 시작할 때 한 번만 묻습니다';

  @override
  String get recommended => '권장';

  @override
  String choiceShrinkTitle(String name) {
    return '$name 옆에 설치';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name은(는) 모든 파일을 유지한 채 작아지고, 비워진 공간은 $distro이(가) 사용합니다. 선을 움직여 공간을 나누세요.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name: $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro: $size';
  }

  @override
  String shareSuggested(String name) {
    return '제안: $name이(가) 커질 공간이 남는 한 절반씩.';
  }

  @override
  String get shareUseSuggested => '제안 사용';

  @override
  String shareSlider(String name, String distro) {
    return '$name과(와) $distro의 공간';
  }

  @override
  String sizeFree(String size) {
    return '남는 공간: $size';
  }

  @override
  String sizeSlider(String distro) {
    return '$distro의 공간';
  }

  @override
  String get sizeUseAll => '모두 사용';

  @override
  String get sizeHint => '남는 공간은 비워 두므로 나중에 직접 파티션을 만들 수 있습니다.';

  @override
  String confirmBackup(String partition) {
    return '$partition의 중요한 파일을 백업했습니다';
  }

  @override
  String shrinkHibernated(String partition) {
    return '$partition의 Windows가 완전히 종료되지 않아(최대 절전 모드 또는 빠른 시작) 지금은 줄일 수 없습니다. Windows를 시작하고 빠른 시작을 끈 다음 종료하고 다시 검색하세요.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows가 먼저 $partition을(를) 검사하려고 합니다. Windows를 두 번 시작한 다음 다시 검색하세요.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition이(가) 너무 가득 차서 $distro에 공간을 내줄 수 없습니다.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition을(를) 줄일 수 없습니다.';
  }

  @override
  String a11yDisk(String parts) {
    return '디스크 처음부터 끝까지: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, 그대로 유지';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, 새로 만듦';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return '$count단계 중 $number단계: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return '$count단계 중 $number단계: $title, 완료';
  }

  @override
  String get slidesPause => '슬라이드 일시 정지';

  @override
  String get slidesPlay => '슬라이드 재생';

  @override
  String get diskNow => '현재';

  @override
  String get diskAfter => '설치 후';

  @override
  String get segFree => '빈 공간';

  @override
  String get segEsp => 'EFI 시스템 파티션';

  @override
  String get segMsr => 'Microsoft 예약';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Windows 복구';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => '스왑';

  @override
  String get segData => '데이터';

  @override
  String get segUnknown => '알 수 없음';

  @override
  String get segNewEsp => '새 EFI 시스템 파티션';

  @override
  String get softwareTitle => '추가 소프트웨어';

  @override
  String get softwareSubtitle =>
      '인터넷 연결 없이 이 미디어에서 설치됩니다. 이 구성 요소는 오픈 소스가 아니거나 특허의 적용을 받습니다.';

  @override
  String get extraMultimediaTitle => '추가 미디어 형식';

  @override
  String get extraMultimediaBody =>
      '내장 동영상 플레이어에서 H.264, H.265 등 특허가 걸린 동영상 형식을 재생하고 RAR 압축 파일을 엽니다. 라이선스 없이 사용할 수 있는지는 거주 지역에 따라 다릅니다.';

  @override
  String get extraNvidiaCurrentTitle => 'NVIDIA 그래픽 드라이버';

  @override
  String get extraNvidiaCurrentBody => 'NVIDIA의 자체 드라이버입니다. 오픈 소스가 아닙니다.';

  @override
  String get extraNvidia580Title => 'NVIDIA 그래픽 드라이버 (580 시리즈)';

  @override
  String get extraNvidia580Body =>
      '이 오래된 그래픽 카드를 지원하는 마지막 시리즈의 NVIDIA 자체 드라이버입니다. 오픈 소스가 아닙니다.';

  @override
  String driverDetected(String device) {
    return '$device: 이 컴퓨터에서 발견했습니다.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: 이 카드는 NVIDIA가 지원하는 카드 목록에 없으므로 오픈 소스 드라이버를 사용합니다.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA는 이 카드를 $series 드라이버 시리즈에서만 지원하는데 그 시리즈가 포함되어 있지 않으므로 오픈 소스 드라이버를 사용합니다.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: 맞는 드라이버가 이 설치 미디어에 없으므로 오픈 소스 드라이버를 사용합니다.';
  }

  @override
  String get accountTitle => '내 계정';

  @override
  String get accountSubtitle =>
      '이 계정은 관리자입니다. 자신의 암호로 확인하면 소프트웨어를 설치하고 설정을 바꿀 수 있습니다.';

  @override
  String get fullNameLabel => '이름';

  @override
  String get usernameLabel => '사용자 이름';

  @override
  String get usernameHelp => '로그인과 홈 폴더에 사용됩니다.';

  @override
  String get hostnameLabel => '컴퓨터 이름';

  @override
  String get hostnameHelp => '네트워크에서 다른 사람에게 보이는 이 컴퓨터의 이름입니다.';

  @override
  String get passwordLabel => '암호';

  @override
  String get passwordRepeatLabel => '암호 다시 입력';

  @override
  String get passwordShow => '암호 표시';

  @override
  String get passwordHide => '암호 숨기기';

  @override
  String get passwordWeak => '약함';

  @override
  String get passwordFair => '보통';

  @override
  String get passwordGood => '좋음';

  @override
  String get passwordStrong => '강함';

  @override
  String get passwordWeakHint => '더 길거나 숫자와 기호가 들어간 암호일수록 추측하기 어렵습니다.';

  @override
  String get capsLockOn => 'Caps Lock이 켜져 있습니다.';

  @override
  String typingWith(String layout) {
    return '$layout(으)로 입력하고 있습니다.';
  }

  @override
  String get autologinLabel => '자동으로 로그인';

  @override
  String get autologinHelp =>
      '암호를 묻지 않고 데스크톱을 시작합니다. 이 컴퓨터에 접근할 수 있는 누구나 사용할 수 있게 됩니다.';

  @override
  String get autologinTpmOff =>
      'TPM이 디스크 잠금을 해제하는 동안에는 꺼집니다. 그렇지 않으면 컴퓨터를 켜는 누구나 파일에 접근할 수 있습니다.';

  @override
  String get errorUsernameEmpty => '사용자 이름을 입력하십시오.';

  @override
  String get errorUsernameInvalid =>
      '영어 소문자로 시작하고 영어 소문자, 숫자, ‘-’, ‘_’만 사용하십시오(최대 32자).';

  @override
  String get errorUsernameTaken => '시스템이 이미 이 이름을 사용하고 있습니다. 다른 이름을 선택하십시오.';

  @override
  String get errorHostnameInvalid =>
      '영어 소문자, 숫자, ‘-’를 사용하십시오(최대 63자, 처음과 끝에는 ‘-’ 불가).';

  @override
  String get errorFullnameInvalid => '이름에는 ‘:’나 ‘,’를 쓸 수 없습니다.';

  @override
  String get errorPasswordEmpty => '암호를 입력하십시오.';

  @override
  String get errorPasswordMismatch => '암호가 일치하지 않습니다.';

  @override
  String get summaryTitle => '설치 준비 완료';

  @override
  String get summarySubtitle => '모든 것을 한 번 더 확인하십시오. 아직 아무것도 바뀌지 않았습니다.';

  @override
  String get summaryRegion => '언어 및 지역';

  @override
  String get summaryLanguage => '언어';

  @override
  String get summaryKeyboard => '키보드';

  @override
  String get summaryTimezone => '시간대';

  @override
  String get summaryAccount => '계정';

  @override
  String get summaryUser => '사용자';

  @override
  String get summaryComputer => '컴퓨터 이름';

  @override
  String get summaryAutologin => '자동 로그인';

  @override
  String get on => '켬';

  @override
  String get off => '끔';

  @override
  String get summaryDisk => '디스크';

  @override
  String get summarySoftware => '추가 소프트웨어';

  @override
  String get summaryNoSoftware => '없음';

  @override
  String get change => '변경';

  @override
  String get untouchedTitle => '그대로 남는 것';

  @override
  String untouchedDisk(String disk) {
    return '$disk: 설치하는 동안 쓰기 금지';
  }

  @override
  String get untouchedFirmware => '이 컴퓨터 펌웨어의 부팅 항목: 바뀌지 않음';

  @override
  String untouchedPartitions(String partitions) {
    return '이 디스크에 남는 것: $partitions';
  }

  @override
  String get untouchedNothing => '이 컴퓨터에는 다른 디스크가 없습니다.';

  @override
  String get confirmTitle => '확인해 주십시오';

  @override
  String confirmErase(String disk) {
    return '$disk의 모든 내용 지우기';
  }

  @override
  String get confirmWindowsThisDisk => '이 디스크에 설치된 Windows가 삭제됩니다';

  @override
  String get confirmWindowsBootFiles =>
      '이 디스크에는 다른 디스크의 Windows가 부팅에 사용할 수 있는 EFI 시스템 파티션이 있습니다. 지우면 그 Windows가 부팅되지 않을 수 있습니다';

  @override
  String confirmPartition(String partition) {
    return '$partition 파티션 지우기';
  }

  @override
  String get confirmRecoveryKey => 'Windows의 BitLocker 복구 키를 준비해 두었습니다';

  @override
  String get notesTitle => '알아 두면 좋은 점';

  @override
  String get noteBitlockerPresent =>
      'BitLocker 복구 키를 가까이 두십시오. 보안 부팅 같은 펌웨어 설정이 바뀌면 Windows가 복구 키를 묻습니다.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'BitLocker는 펌웨어가 Windows를 직접 시작할 때만 잠금이 풀리므로 Windows는 $distro 부팅 메뉴에 나타나지 않습니다. Windows는 컴퓨터의 부팅 메뉴에서 시작하십시오.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed => 'BitLocker 복구 키가 있는지 확인하십시오.';

  @override
  String get noteEraseNotConfirmed => '이 디스크를 지워도 되는지 확인하십시오.';

  @override
  String get noteWindowsWouldBeDestroyed => '이 디스크의 Windows를 삭제해도 되는지 확인하십시오.';

  @override
  String get noteWindowsBootAtRisk =>
      '다른 디스크의 Windows가 이 디스크의 EFI 시스템 파티션에서 부팅될 수 있습니다. 이 디스크를 지우면 그 Windows가 부팅되지 않을 수 있으니 괜찮은지 확인하십시오.';

  @override
  String get noteTargetMounted => '데스크톱이 이 디스크를 열었습니다. 무언가를 기록하기 전에 닫습니다.';

  @override
  String get noteBiosDualboot => '이 컴퓨터의 기존 BIOS로는 Windows와 나란히 설치할 수 없습니다.';

  @override
  String get noteTargetChanged =>
      '디스크가 더 이상 선택한 디스크가 아닙니다. 이제 다른 드라이브가 그 이름을 쓰고 있습니다. 디스크를 다시 살펴보십시오.';

  @override
  String noteTargetTooSmall(String distro) {
    return '이 디스크는 $distro에 너무 작습니다.';
  }

  @override
  String get noteTableNotGpt =>
      '이 디스크는 MBR 파티션 테이블을 사용합니다. 기존 시스템과 나란히 설치하려면 GPT가 필요합니다.';

  @override
  String get noteExternalIsolated => '외장 디스크에는 이 컴퓨터를 바꾸지 않고 단독으로만 설치할 수 있습니다.';

  @override
  String get noteTargetInUse => '실행 중인 시스템이 이 디스크를 사용하고 있습니다.';

  @override
  String noteOther(String detail) {
    return '설치를 계속할 수 없습니다: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return '다시 살펴봐야 할 설정이 있습니다. ‘$page’(으)로 돌아가십시오.';
  }

  @override
  String get installButton => '설치';

  @override
  String get eraseAndInstallButton => '지우고 설치';

  @override
  String installingTitle(String distro) {
    return '$distro 설치 중';
  }

  @override
  String get installingSubtitle => '시간이 조금 걸립니다. 컴퓨터를 계속 사용해도 되지만 전원을 끄지 마십시오.';

  @override
  String get phasePrepare => '디스크 준비 중';

  @override
  String get phaseCopy => '시스템 복사 중';

  @override
  String get phaseMount => '복사한 시스템 준비 중';

  @override
  String get phaseConfigure => '언어, 키보드, 계정 설정 중';

  @override
  String get phaseExtras => '추가 소프트웨어 설치 중';

  @override
  String get phaseBootloader => '부트로더 설치 중';

  @override
  String get phaseVerify => '설치된 설정 확인 중';

  @override
  String get phaseFinish => '다른 시스템이 그대로인지 확인 중';

  @override
  String get phaseHelper => '디스크와 통신 중';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: '약 $minutes분 남음',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => '1분 미만 남음';

  @override
  String get estimating => '남은 시간을 계산하는 중…';

  @override
  String get cannotClose => '설치하는 동안에는 설치 프로그램을 닫을 수 없습니다.';

  @override
  String get slideDockTitle => '나만의 독';

  @override
  String get slideDockBody =>
      'GDX Dock은 자주 쓰는 앱을 가까이 둡니다. 고정하거나 순서를 바꾸고, 확장 기능에서 끌 수도 있습니다.';

  @override
  String get slideFlathubTitle => 'Flathub의 수천 가지 앱';

  @override
  String get slideFlathubBody =>
      '소프트웨어 앱이 Flathub에서 설치하며, 모든 앱은 자체 샌드박스에서 실행됩니다.';

  @override
  String get slidePackagesTitle => '다른 배포판의 소프트웨어';

  @override
  String get slidePackagesBody =>
      '.deb와 .rpm 파일을 엽니다. 시스템에 맞지 않는 것은 별도의 컨테이너에서 실행됩니다.';

  @override
  String get slideUpdatesTitle => '되돌릴 수 있는 업데이트';

  @override
  String get slideUpdatesBody =>
      '모든 업데이트는 복원 지점에서 시작하며, 정전으로 중단된 업데이트는 스스로 마무리됩니다.';

  @override
  String get slideSafetyTitle => '기존 시스템에도 안전';

  @override
  String get slideSafetyBody =>
      '설치하는 동안 다른 모든 디스크는 쓰기 금지 상태이며, 설치가 끝나면 설치 프로그램이 그 디스크들이 이전과 똑같은지 확인합니다.';

  @override
  String doneTitle(String distro) {
    return '$distro 설치 완료';
  }

  @override
  String get doneBody =>
      '컴퓨터의 전원을 끄십시오. 전원이 꺼지면 설치 미디어(USB 메모리 또는 DVD)를 제거한 다음 다시 켜면 새 시스템이 시작됩니다.';

  @override
  String get doneTpm =>
      '처음 시작할 때 디스크 비밀번호를 한 번 더 묻습니다. 그다음부터는 이 컴퓨터의 TPM이 스스로 시스템 잠금을 해제합니다.';

  @override
  String get doneIsolatedBody =>
      '컴퓨터의 전원을 끄십시오. 전원이 꺼지면 부팅에 사용한 설치 미디어(USB 메모리 또는 DVD)를 제거하되 이 디스크는 그대로 두십시오. 새 시스템을 사용하려면 컴퓨터의 부팅 메뉴에서 이 디스크를 선택해 부팅하십시오. 이 컴퓨터의 내장 디스크는 바뀌지 않았습니다.';

  @override
  String get doneVerified => '모든 설정을 확인했으며, 다른 디스크는 모두 이전과 똑같습니다.';

  @override
  String get summarySecureBoot => '보안 부팅';

  @override
  String summarySecureBootOn(String distro) {
    return '켜진 채로 유지됩니다. 처음 시작할 때 마지막에 표시되는 코드로 $distro을(를) 한 번 허용합니다.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return '꺼져 있습니다. $distro은(는) 없이도 시작됩니다. 나중에 켤 경우 할 일은 마지막 페이지에 나옵니다.';
  }

  @override
  String get secureBootTitle => '처음 시작할 때 한 번';

  @override
  String secureBootQueued(String distro) {
    return '보안 부팅이 켜진 채로 유지되므로 Windows는 이전처럼 시작됩니다. 처음 시작할 때 파란 화면이 $distro의 키를 등록할지 한 번 묻습니다:';
  }

  @override
  String get secureBootStepKey =>
      '‘Press any key to perform MOK management’가 나타나면 아무 키나 누르세요.';

  @override
  String get secureBootStepEnroll =>
      '‘Enroll MOK’를 선택한 다음 ‘Continue’와 ‘Yes’를 선택하세요.';

  @override
  String get secureBootStepCode => '이 코드를 입력하고 Enter 키를 누르세요:';

  @override
  String get secureBootStepReboot => '‘Reboot’를 선택하세요.';

  @override
  String get secureBootWriteDown => '전원을 끄기 전에 코드를 적어 두세요. 코드는 여기에서만 표시됩니다.';

  @override
  String get secureBootMissed =>
      '대신 ‘Verification failed’가 표시되면 Enter 키를 누르고 ‘Enroll MOK’부터 계속하세요.';

  @override
  String get secureBootFromDisk =>
      '보안 부팅이 켜져 있습니다. 처음 시작할 때 컴퓨터에 ‘Verification failed’가 표시됩니다. Enter 키를 누른 다음:';

  @override
  String secureBootStepFromDisk(String file) {
    return '‘Enroll key from disk’를 선택하고 디스크와 파일 $file을(를) 선택하세요.';
  }

  @override
  String get secureBootStepConfirm =>
      '‘Continue’와 ‘Yes’를 선택한 다음 ‘Reboot’를 선택하세요.';

  @override
  String secureBootIsolated(String file) {
    return '보안 부팅이 켜진 컴퓨터에서는 이 디스크가 처음 시작할 때 키를 등록할지 한 번 묻습니다. ‘Verification failed’ 뒤에 Enter 키를 누르고 ‘Enroll key from disk’와 디스크 맨 위에 있는 파일 $file을(를) 선택하세요.';
  }

  @override
  String secureBootElsewhere(String file) {
    return '보안 부팅이 켜진 다른 컴퓨터에서는 이 디스크가 처음 시작할 때 키를 등록할지 한 번 묻습니다. ‘Verification failed’ 뒤에 Enter 키를 누르고 ‘Enroll key from disk’와 디스크 맨 위에 있는 파일 $file을(를) 선택하세요.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'MokManager 목록에서는 $volume(이)라는 항목입니다.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return '이 컴퓨터에서는 보안 부팅이 꺼져 있으며 $distro은(는) 없이도 시작됩니다. 나중에 켜면 다음 시작 때 ‘Verification failed’가 한 번 나타납니다. Enter 키를 누르고 ‘Enroll key from disk’와 파일 $file을(를) 선택한 다음 ‘Continue’와 ‘Yes’를 선택하세요.';
  }

  @override
  String get shutDownNow => '지금 전원 끄기';

  @override
  String get keepExploring => '계속 둘러보기';

  @override
  String get failedTitle => '설치를 마치지 못했습니다';

  @override
  String failedBody(String step) {
    return '이 단계에서 멈췄습니다: $step. 이제 마운트된 것은 없으며, 다른 디스크의 쓰기 금지도 해제되었습니다.';
  }

  @override
  String get failedHelperGone => '디스크를 다루는 설치 프로그램의 구성 요소가 예기치 않게 멈췄습니다.';

  @override
  String get failedDetails => '무슨 일이 있었는지';

  @override
  String get showLog => '기록 보기';

  @override
  String get hideLog => '기록 숨기기';

  @override
  String logPath(String path) {
    return '전체 기록은 $path에 있습니다.';
  }

  @override
  String sizeBytes(String size) {
    return '${size}B';
  }

  @override
  String sizeKB(String size) {
    return '${size}kB';
  }

  @override
  String sizeMB(String size) {
    return '${size}MB';
  }

  @override
  String sizeGB(String size) {
    return '${size}GB';
  }

  @override
  String sizeTB(String size) {
    return '${size}TB';
  }

  @override
  String get listSeparator => ', ';

  @override
  String diskLabel(String model, String size) {
    return '$model ($size)';
  }

  @override
  String get diskUnnamed => '디스크';
}
