// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Japanese (`ja`).
class AppLocalizationsJa extends AppLocalizations {
  AppLocalizationsJa([String locale = 'ja']) : super(locale);

  @override
  String appTitle(String distro) {
    return '$distro のインストール';
  }

  @override
  String get sidebarSafe => '最後のページで確認するまで、ディスクの内容は何も変更されません。';

  @override
  String get tryLive => 'ライブシステムを試す';

  @override
  String get tryLiveHint => 'ここまでの選択は保持されます。ドックのインストーラーから戻れます。';

  @override
  String get stepLanguage => '言語';

  @override
  String get stepKeyboard => 'キーボード';

  @override
  String get stepTimezone => 'タイムゾーン';

  @override
  String get stepDisk => 'ディスク';

  @override
  String get stepEncryption => '暗号化';

  @override
  String get encryptionSubtitle => 'ファイルを暗号化するかどうかと、起動のたびにシステムを開く方法を選んでください。';

  @override
  String get stepSoftware => 'ソフトウェア';

  @override
  String get stepAccount => 'アカウント';

  @override
  String get stepSummary => '確認';

  @override
  String get stepInstall => 'インストール';

  @override
  String get back => '戻る';

  @override
  String get next => '次へ';

  @override
  String get close => '閉じる';

  @override
  String get retry => '再試行';

  @override
  String get searchClear => '検索をクリア';

  @override
  String get loadingTitle => '準備しています…';

  @override
  String get loadingBody => 'このコンピューターのディスクを調べています。';

  @override
  String get alreadyRunningTitle => 'インストーラーはすでに実行中です';

  @override
  String get alreadyRunningBody =>
      '別のウィンドウでインストールが進行中です。2 つ目のインストーラーはその妨げになるため、起動していません。そのウィンドウが見つからない場合は数分お待ちください。何も変わらなければ、コンピューターを再起動してください。';

  @override
  String get helperFailedTitle => 'インストーラーを起動できませんでした';

  @override
  String get helperFailedBody =>
      'ディスクを扱うインストーラーの部分が応答しませんでした。このコンピューターには何も変更を加えていません。';

  @override
  String welcomeTitle(String distro) {
    return '$distro へようこそ';
  }

  @override
  String get welcomeSubtitle => '言語を選んでください。このインストーラーとインストールされるシステムで使われます。';

  @override
  String get languageSearchHint => '言語を検索';

  @override
  String languageNotTranslated(String language) {
    return 'このインストーラーはまだ$languageに翻訳されていないため、英語で表示しています。インストールされるシステムは$languageを使います。';
  }

  @override
  String noMatch(String query) {
    return '「$query」に一致するものはありません。';
  }

  @override
  String get keyboardTitle => 'キーボードレイアウト';

  @override
  String get keyboardSubtitle => 'お使いのキーボードのレイアウトを選んでください。すぐに反映されるので、下で試せます。';

  @override
  String get keyboardSearchHint => 'キーボードレイアウトを検索';

  @override
  String get keyboardVariants => 'バリアント';

  @override
  String get keyboardStandard => '標準';

  @override
  String get keyboardTestLabel => 'キーボードを試す';

  @override
  String get keyboardTestHint => '文字、数字、記号をいくつか入力してください';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'ユーザー名やコマンドを入力できるよう、$layoutの横に英語 (US) を追加します。Super+Space で切り替えられます。';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return '$languageを入力できるよう、入力メソッド「$engine」も設定します。キーボードレイアウトとの切り替えは Super+Space です。';
  }

  @override
  String get timezoneTitle => 'タイムゾーン';

  @override
  String get timezoneSubtitle => '時計が正しい時刻を表示するよう、現在地を選んでください。';

  @override
  String get timezoneSearchHint => '都市や国を検索';

  @override
  String get timezoneUtc => '協定世界時';

  @override
  String get diskTitle => 'インストール先のディスク';

  @override
  String diskSubtitle(String distro) {
    return '$distro をインストールする場所を選んでください。';
  }

  @override
  String get diskInternal => '内蔵';

  @override
  String get diskExternal => '外付け';

  @override
  String get diskEmpty => '空';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'BitLocker 付きの Windows';

  @override
  String get diskData => 'データあり';

  @override
  String get diskLiveMedium => 'インストールメディアです';

  @override
  String get diskInUse => '実行中のシステムが使用中';

  @override
  String diskTooSmall(String size) {
    return '容量不足: $size 以上が必要です';
  }

  @override
  String get diskReadOnly => '書き込み禁止';

  @override
  String get diskMbr => 'MBR パーティションテーブル: 空き領域は使えません';

  @override
  String get diskMounted => 'デスクトップで開かれています。インストール前に閉じます';

  @override
  String get diskNoneTitle => '使えるディスクが見つかりません';

  @override
  String diskNoneBody(String distro, String size) {
    return 'このコンピューターには $distro をインストールできるディスクがありません。$size 以上のディスクを接続して、もう一度探してください。';
  }

  @override
  String get diskRescan => 'もう一度探す';

  @override
  String get methodTitle => 'このディスクをどのように使いますか?';

  @override
  String get choiceIsolatedTitle => 'この外付けディスクを使う';

  @override
  String get choiceIsolatedEraseTitle => 'この外付けディスクを消去して使う';

  @override
  String get choiceIsolatedDetail =>
      'システムとブートローダーはこのディスクにだけ書き込まれます。このコンピューターの内蔵ディスクとファームウェアの設定は変更されず、このディスクは他のコンピューターでも起動します。';

  @override
  String get choiceFreeSpaceTitle => '既存のものと並べてインストール';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'このディスクの未割り当て領域 $size を使います。既存のパーティションはすべてそのまま残ります。';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return '$partition を置き換える';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents、$size。このパーティションは消去され、ほかのパーティションはすべて残ります。';
  }

  @override
  String get choiceUnknownContents => '内容不明';

  @override
  String get choiceExternalKept =>
      'このディスク以外は何も変更されません。システムを起動するには、コンピューターの起動メニューでこのディスクを選びます。他のコンピューターでも同じように起動できます。';

  @override
  String get choiceExternalEsp => 'コンピューターの起動に使う小さな EFI システムパーティションもそこに作成されます。';

  @override
  String get choiceEraseTitle => 'ディスク全体を消去';

  @override
  String choiceEraseDetail(String distro) {
    return 'このディスクの内容はすべて削除され、ディスクは $distro 用に使われます。';
  }

  @override
  String get choiceUseTitle => 'ディスク全体を使う';

  @override
  String get choiceUseDetail => 'ディスクは空なので、すべて使われます。';

  @override
  String makeRoomHint(String size) {
    return 'Windows と並べてインストールするには、先に $size 以上を空けてください。Windows の「ディスクの管理」で Windows のパーティションを縮小してから、もう一度探してください。';
  }

  @override
  String get encryptTitle => 'システムを暗号化';

  @override
  String get encryptBody =>
      'ファイルは起動のたびに求められるパスワードがなければ読めなくなります。コンピューターをなくしたり盗まれたりしても守られます。';

  @override
  String get encryptionNoneTitle => '暗号化しない';

  @override
  String get encryptionNoneBody => 'ディスクを手にした人は、たとえばコンピューターから取り外してファイルを読めます。';

  @override
  String get encryptionPasswordTitle => '起動のたびにパスワード';

  @override
  String get encryptNoRoom =>
      'ここには暗号化されたシステムを置く場所がありません。専用の起動パーティションのために、あと 2 GiB 必要です。';

  @override
  String get encryptPassword => 'ディスクのパスワード';

  @override
  String get encryptRepeat => 'ディスクのパスワードをもう一度入力';

  @override
  String get encryptWarning =>
      'このパスワードがないと、あなたも含めて誰もファイルを読めなくなります。書き留めて安全な場所に保管してください。';

  @override
  String get passphraseGenerate => 'ランダムな5つの単語でパスワードを作成';

  @override
  String get passphraseGenerateAgain => '別の5つの単語を作成';

  @override
  String get passphraseGenerateFailed => 'ここではパスワードを作成できませんでした。ご自身で入力してください。';

  @override
  String get passphraseGeneratedTitle => 'ランダムに選ばれた5つの単語';

  @override
  String get passphraseGeneratedBody =>
      'これがディスクのパスワードになりました。表示されているとおりに入力します。各単語の先頭は大文字で、単語の間はハイフン、数字が1つ入っています。書き留めて安全な場所に保管してください。';

  @override
  String get passphraseQrBody =>
      'または、このコードをスマートフォンで読み取り、パスワードマネージャーなどに保存してください。読み取りアプリがウェブ検索を提案しても検索せず、コピーしてください。';

  @override
  String passphraseQrApps(String android) {
    return 'インターネット接続を必要としないオープンソースの読み取りアプリ：Android では $android。iPhone のカメラでも読み取れます。';
  }

  @override
  String get passphraseQrLabel => '5つの単語の QR コード';

  @override
  String get tpmUnlockTitle => 'このコンピューターの TPM でロックを解除';

  @override
  String get tpmUnlockBody =>
      'セキュアブートがオンのままで起動に変化がない限り、システムはパスワードなしで起動します。ディスクを別のコンピューターに移したり、起動に変化があったりすると、再びパスワードを求めます。コンピューターを手にした人はログイン画面まで進めるため、アカウントには強いパスワードを設定してください。';

  @override
  String get tpmUnlockExternal =>
      '外付けディスクの場合、この方法で開けるのは一度に 1 台のコンピューターだけです。別のコンピューターではパスワードを求められ、それ以降はそのコンピューターが代わりに開きます。';

  @override
  String get tpmUnlockAutologin => '自動ログインはオフのままです。';

  @override
  String get errorPassphraseEmpty => 'ディスクのパスワードを入力してください。';

  @override
  String errorPassphraseShort(int count) {
    return '$count 文字以上にしてください。';
  }

  @override
  String get errorPassphraseNotLatin =>
      'ラテン文字、数字、記号だけを使ってください。起動時のキーボードはラテン文字を入力します。';

  @override
  String get errorPassphraseInvalid => 'パスワードに入力できない文字が含まれています。';

  @override
  String get errorPassphraseMismatch => '2 つのパスワードが一致しません。';

  @override
  String get summaryEncryption => '暗号化';

  @override
  String get summaryEncryptionOn => 'オン: 起動のたびにディスクのパスワードを求めます';

  @override
  String get summaryEncryptionTpm =>
      'オン: このコンピューターの TPM がロックを解除します。パスワードは最初の起動時に一度だけ求めます';

  @override
  String get recommended => '推奨';

  @override
  String choiceShrinkTitle(String name) {
    return '$name と並べてインストール';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name はすべてのファイルを残したまま小さくなり、空いた領域を $distro が使います。線を動かして領域を分けてください。';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name に $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro に $size';
  }

  @override
  String shareSuggested(String name) {
    return '提案: $name が大きくなる余地を残せる限り、半分ずつ。';
  }

  @override
  String get shareUseSuggested => '提案を使う';

  @override
  String shareSlider(String name, String distro) {
    return '$name と $distro の領域';
  }

  @override
  String sizeFree(String size) {
    return '$size は空きのまま';
  }

  @override
  String sizeSlider(String distro) {
    return '$distro の領域';
  }

  @override
  String get sizeUseAll => 'すべて使う';

  @override
  String get sizeHint => '残りは空いたままになり、後で自分のパーティションに使えます。';

  @override
  String confirmBackup(String partition) {
    return '$partition の大切なファイルはバックアップ済みです';
  }

  @override
  String shrinkHibernated(String partition) {
    return '$partition の Windows が完全にシャットダウンされていない (休止状態または高速スタートアップ) ため、今は小さくできません。Windows を起動し、高速スタートアップをオフにしてシャットダウンしてから、もう一度検索してください。';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows が先に $partition を確認しようとしています。Windows を 2 回起動してから、もう一度検索してください。';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition は空きが少なすぎて $distro に領域を渡せません。';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition は小さくできません。';
  }

  @override
  String a11yDisk(String parts) {
    return 'ディスクの先頭から末尾まで: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name、$size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name、$size、そのまま残ります';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name、$size、新規';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'ステップ $number/$count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'ステップ $number/$count: $title、完了';
  }

  @override
  String get slidesPause => 'スライドを一時停止';

  @override
  String get slidesPlay => 'スライドを再生';

  @override
  String get diskNow => '現在';

  @override
  String get diskAfter => 'インストール後';

  @override
  String get segFree => '空き領域';

  @override
  String get segEsp => 'EFI システムパーティション';

  @override
  String get segMsr => 'Microsoft 予約';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Windows 回復';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'スワップ';

  @override
  String get segData => 'データ';

  @override
  String get segUnknown => '不明';

  @override
  String get segNewEsp => '新しい EFI システムパーティション';

  @override
  String get softwareTitle => '追加のソフトウェア';

  @override
  String get softwareSubtitle =>
      'インターネットに接続せず、このメディアからインストールします。これらのコンポーネントはオープンソースではないか、特許の対象です。';

  @override
  String get extraMultimediaTitle => '追加のメディア形式';

  @override
  String get extraMultimediaBody =>
      '内蔵のビデオプレーヤーで H.264、H.265 などの特許が関わる動画形式を再生し、RAR アーカイブを開けるようにします。ライセンスなしで使えるかどうかは、お住まいの地域によります。';

  @override
  String get extraNvidiaCurrentTitle => 'NVIDIA グラフィックドライバー';

  @override
  String get extraNvidiaCurrentBody => 'NVIDIA 独自のドライバーです。オープンソースではありません。';

  @override
  String get extraNvidia580Title => 'NVIDIA グラフィックドライバー (580 シリーズ)';

  @override
  String get extraNvidia580Body =>
      'この古いグラフィックカードに対応する最後のシリーズの NVIDIA 独自ドライバーです。オープンソースではありません。';

  @override
  String driverDetected(String device) {
    return '$device: このコンピューターで見つかりました。';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: このカードは NVIDIA の対応カード一覧にないため、オープンソースのドライバーを使います。';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA はこのカードをドライバーの $series シリーズでしかサポートしておらず、それは含まれていないため、オープンソースのドライバーを使います。';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: 対応するドライバーがこのインストールメディアにないため、オープンソースのドライバーを使います。';
  }

  @override
  String get accountTitle => 'あなたのアカウント';

  @override
  String get accountSubtitle =>
      'このアカウントは管理者です。自分のパスワードで確認すれば、ソフトウェアのインストールや設定の変更ができます。';

  @override
  String get fullNameLabel => '氏名';

  @override
  String get usernameLabel => 'ユーザー名';

  @override
  String get usernameHelp => 'ログインとホームフォルダーに使います。';

  @override
  String get hostnameLabel => 'コンピューター名';

  @override
  String get hostnameHelp => 'ネットワーク上でほかの人に表示される、このコンピューターの名前です。';

  @override
  String get passwordLabel => 'パスワード';

  @override
  String get passwordRepeatLabel => 'パスワード (確認)';

  @override
  String get passwordShow => 'パスワードを表示';

  @override
  String get passwordHide => 'パスワードを隠す';

  @override
  String get passwordWeak => '弱い';

  @override
  String get passwordFair => '普通';

  @override
  String get passwordGood => '良い';

  @override
  String get passwordStrong => '強い';

  @override
  String get passwordWeakHint => '長いパスワードや、数字と記号を含むパスワードは推測されにくくなります。';

  @override
  String get capsLockOn => 'Caps Lock がオンです。';

  @override
  String typingWith(String layout) {
    return '$layoutで入力しています。';
  }

  @override
  String get autologinLabel => '自動的にログイン';

  @override
  String get autologinHelp =>
      'パスワードを求めずにデスクトップを起動します。このコンピューターに触れられる人は誰でも使えるようになります。';

  @override
  String get autologinTpmOff =>
      'TPM がディスクのロックを解除する間はオフです。そうしないと、コンピューターの電源を入れた人が誰でもファイルにアクセスできてしまいます。';

  @override
  String get errorUsernameEmpty => 'ユーザー名を入力してください。';

  @override
  String get errorUsernameInvalid =>
      '小文字の英字で始め、小文字の英字、数字、「-」、「_」だけを使ってください (32 文字まで)。';

  @override
  String get errorUsernameTaken => 'この名前はシステムがすでに使っています。別の名前を選んでください。';

  @override
  String get errorHostnameInvalid =>
      '小文字の英字、数字、「-」を使ってください (63 文字まで、先頭と末尾に「-」は使えません)。';

  @override
  String get errorFullnameInvalid => '氏名に「:」や「,」は使えません。';

  @override
  String get errorPasswordEmpty => 'パスワードを入力してください。';

  @override
  String get errorPasswordMismatch => 'パスワードが一致しません。';

  @override
  String get summaryTitle => 'インストールの準備ができました';

  @override
  String get summarySubtitle => 'もう一度すべてを確認してください。まだ何も変更していません。';

  @override
  String get summaryRegion => '言語と地域';

  @override
  String get summaryLanguage => '言語';

  @override
  String get summaryKeyboard => 'キーボード';

  @override
  String get summaryTimezone => 'タイムゾーン';

  @override
  String get summaryAccount => 'アカウント';

  @override
  String get summaryUser => 'ユーザー';

  @override
  String get summaryComputer => 'コンピューター名';

  @override
  String get summaryAutologin => '自動ログイン';

  @override
  String get on => 'オン';

  @override
  String get off => 'オフ';

  @override
  String get summaryDisk => 'ディスク';

  @override
  String get summarySoftware => '追加のソフトウェア';

  @override
  String get summaryNoSoftware => 'なし';

  @override
  String get change => '変更';

  @override
  String get untouchedTitle => '変更されないもの';

  @override
  String untouchedDisk(String disk) {
    return '$disk: インストール中は書き込み禁止';
  }

  @override
  String get untouchedFirmware => 'このコンピューターのファームウェアの起動エントリー: 変更なし';

  @override
  String untouchedPartitions(String partitions) {
    return 'このディスクに残るもの: $partitions';
  }

  @override
  String get untouchedNothing => 'このコンピューターにはほかのディスクがありません。';

  @override
  String get confirmTitle => '確認してください';

  @override
  String confirmErase(String disk) {
    return '$disk の内容をすべて消去する';
  }

  @override
  String get confirmWindowsThisDisk => 'このディスクの Windows が削除されます';

  @override
  String get confirmWindowsBootFiles =>
      'このディスクには、別のディスクの Windows が起動に使う可能性のある EFI システムパーティションがあります。消去すると、その Windows が起動しなくなることがあります';

  @override
  String confirmPartition(String partition) {
    return 'パーティション $partition を消去する';
  }

  @override
  String get confirmRecoveryKey => 'Windows の BitLocker 回復キーを手元に用意しています';

  @override
  String get notesTitle => '知っておくと良いこと';

  @override
  String get noteBitlockerPresent =>
      'BitLocker 回復キーを手元に用意しておいてください。セキュアブートなどファームウェアの設定が変わると、Windows がそれを求めます。';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'BitLocker はファームウェアが Windows を直接起動したときにしか解除されないため、Windows は $distro の起動メニューに表示されません。Windows はコンピューターの起動メニューから起動してください。';
  }

  @override
  String get noteBitlockerKeyUnconfirmed => 'BitLocker 回復キーがあることを確認してください。';

  @override
  String get noteEraseNotConfirmed => 'このディスクを消去してよいか確認してください。';

  @override
  String get noteWindowsWouldBeDestroyed => 'このディスクの Windows を削除してよいか確認してください。';

  @override
  String get noteWindowsBootAtRisk =>
      '別のディスクの Windows が、このディスクの EFI システムパーティションから起動している可能性があります。このディスクを消去するとその Windows が起動しなくなることがあるので、問題ないか確認してください。';

  @override
  String get noteTargetMounted => 'デスクトップがこのディスクを開いています。何かを書き込む前に閉じます。';

  @override
  String get noteBiosDualboot =>
      'このコンピューターの従来の BIOS では、Windows と並べてインストールすることはできません。';

  @override
  String get noteTargetChanged =>
      'ディスクが選んだものではなくなりました。別のドライブが今その名前を使っています。ディスクをもう一度確認してください。';

  @override
  String noteTargetTooSmall(String distro) {
    return 'このディスクは $distro には小さすぎます。';
  }

  @override
  String get noteTableNotGpt =>
      'このディスクは MBR パーティションテーブルを使っています。既存のものと並べてインストールするには GPT が必要です。';

  @override
  String get noteExternalIsolated =>
      '外付けディスクには、このコンピューターを変更せずに単独でのみインストールできます。';

  @override
  String get noteTargetInUse => 'このディスクは実行中のシステムが使用しています。';

  @override
  String noteOther(String detail) {
    return 'インストールを続けられません: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return '見直しが必要な設定があります: 「$page」に戻ってください。';
  }

  @override
  String get installButton => 'インストール';

  @override
  String get eraseAndInstallButton => '消去してインストール';

  @override
  String installingTitle(String distro) {
    return '$distro をインストールしています';
  }

  @override
  String get installingSubtitle => 'しばらくかかります。コンピューターは使い続けられますが、電源は切らないでください。';

  @override
  String get phasePrepare => 'ディスクを準備しています';

  @override
  String get phaseCopy => 'システムをコピーしています';

  @override
  String get phaseMount => 'コピーしたシステムを準備しています';

  @override
  String get phaseConfigure => '言語、キーボード、アカウントを設定しています';

  @override
  String get phaseExtras => '追加のソフトウェアをインストールしています';

  @override
  String get phaseBootloader => 'ブートローダーをインストールしています';

  @override
  String get phaseVerify => 'インストールした設定を確認しています';

  @override
  String get phaseFinish => 'ほかのシステムが変更されていないことを確認しています';

  @override
  String get phaseHelper => 'ディスクと通信しています';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: '残り約 $minutes 分',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => '残り 1 分未満';

  @override
  String get estimating => '残り時間を見積もっています…';

  @override
  String get cannotClose => 'インストール中はインストーラーを閉じられません。';

  @override
  String get slideDockTitle => '自分だけのドック';

  @override
  String get slideDockBody =>
      'GDX Dock でお気に入りのアプリをすぐ手の届くところに。ピン留めや並べ替えができ、「拡張機能」でオフにもできます。';

  @override
  String get slideFlathubTitle => 'Flathub の何千ものアプリ';

  @override
  String get slideFlathubBody =>
      '「ソフトウェア」アプリが Flathub からインストールし、どのアプリも専用のサンドボックスで動きます。';

  @override
  String get slidePackagesTitle => 'ほかのディストリビューションのソフトウェア';

  @override
  String get slidePackagesBody =>
      '.deb と .rpm ファイルを開けます。システムに合わないものは専用のコンテナーで動きます。';

  @override
  String get slideUpdatesTitle => '元に戻せるアップデート';

  @override
  String get slideUpdatesBody =>
      'アップデートはいつも復元ポイントから始まり、停電で中断したアップデートは自動的に完了します。';

  @override
  String get slideSafetyTitle => '既存のものにも安全';

  @override
  String get slideSafetyBody =>
      'インストール中はほかのディスクはすべて書き込み禁止になり、終了後にインストーラーがそれらがまったく変わっていないことを確認します。';

  @override
  String doneTitle(String distro) {
    return '$distro がインストールされました';
  }

  @override
  String get doneBody =>
      'コンピューターをシャットダウンしてください。電源が切れたら、インストールメディア（USB メモリーまたは DVD）を取り外し、もう一度電源を入れると新しいシステムが起動します。';

  @override
  String get doneTpm =>
      '最初の起動時に、ディスクのパスワードをもう一度だけ求めます。その後は、このコンピューターの TPM が自動でシステムのロックを解除します。';

  @override
  String get doneIsolatedBody =>
      'コンピューターをシャットダウンしてください。電源が切れたら、起動に使ったインストールメディア（USB メモリーまたは DVD）を取り外してください。このディスクは取り外さないでください。新しいシステムを使うには、コンピューターの起動メニューでこのディスクを選んで起動してください。このコンピューターの内蔵ディスクは変更されていません。';

  @override
  String get doneVerified => 'すべての設定を確認し、ほかのディスクはすべてまったく変わっていません。';

  @override
  String get summarySecureBoot => 'セキュアブート';

  @override
  String summarySecureBootOn(String distro) {
    return 'オンのままです。初回起動時に一度だけ、最後に表示されるコードで $distro を許可します。';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'オフです。$distro はなくても起動します。将来オンにする場合の手順は最後のページに表示されます。';
  }

  @override
  String get secureBootTitle => '初回起動時に一度だけ';

  @override
  String secureBootQueued(String distro) {
    return 'セキュアブートはオンのままなので、Windows はこれまでどおり起動します。初回起動時に青い画面が一度だけ $distro の鍵の登録を求めます:';
  }

  @override
  String get secureBootStepKey =>
      '「Press any key to perform MOK management」と表示されたら、いずれかのキーを押します。';

  @override
  String get secureBootStepEnroll => '「Enroll MOK」を選び、次に「Continue」と「Yes」を選びます。';

  @override
  String get secureBootStepCode => 'このコードを入力して Enter キーを押します:';

  @override
  String get secureBootStepReboot => '「Reboot」を選びます。';

  @override
  String get secureBootWriteDown =>
      'シャットダウンする前にコードを書き留めてください。コードはここにしか表示されません。';

  @override
  String get secureBootMissed =>
      '代わりに「Verification failed」と表示された場合は、Enter キーを押して「Enroll MOK」から続けます。';

  @override
  String get secureBootFromDisk =>
      'セキュアブートがオンです。初回起動時にコンピューターが「Verification failed」と表示します。Enter キーを押してから:';

  @override
  String secureBootStepFromDisk(String file) {
    return '「Enroll key from disk」を選び、ディスクとファイル $file を選びます。';
  }

  @override
  String get secureBootStepConfirm => '「Continue」と「Yes」を選び、次に「Reboot」を選びます。';

  @override
  String secureBootIsolated(String file) {
    return 'セキュアブートが有効なコンピューターでは、このディスクは初回起動時に一度だけ鍵の登録を求めます: 「Verification failed」のあと Enter キーを押し、「Enroll key from disk」とディスクの最上位にあるファイル $file を選びます。';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'セキュアブートが有効な別のコンピューターでは、このディスクは初回起動時に一度だけ鍵の登録を求めます: 「Verification failed」のあと Enter キーを押し、「Enroll key from disk」とディスクの最上位にあるファイル $file を選びます。';
  }

  @override
  String secureBootVolume(String volume) {
    return 'MokManager の一覧では $volume という名前の項目です。';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'このコンピューターではセキュアブートがオフで、$distro はなくても起動します。将来オンにした場合、次回の起動時に一度だけ「Verification failed」と表示されます: Enter キーを押し、「Enroll key from disk」とファイル $file を選び、続けて「Continue」と「Yes」を選びます。';
  }

  @override
  String get shutDownNow => '今すぐシャットダウン';

  @override
  String get keepExploring => 'このまま試す';

  @override
  String get failedTitle => 'インストールが完了しませんでした';

  @override
  String failedBody(String step) {
    return '次の手順で止まりました: $step。マウントされているものはなく、ほかのディスクの書き込み禁止は解除されています。';
  }

  @override
  String get failedHelperGone => 'ディスクを扱うインストーラーの部分が予期せず終了しました。';

  @override
  String get failedDetails => '発生したこと';

  @override
  String get showLog => 'ログを表示';

  @override
  String get hideLog => 'ログを隠す';

  @override
  String logPath(String path) {
    return 'ログ全体は $path にあります。';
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
    return '$model ($size)';
  }

  @override
  String get diskUnnamed => 'ディスク';
}
