// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Turkish (`tr`).
class AppLocalizationsTr extends AppLocalizations {
  AppLocalizationsTr([String locale = 'tr']) : super(locale);

  @override
  String appTitle(String distro) {
    return '$distro Kurulumu';
  }

  @override
  String get sidebarSafe =>
      'Son sayfada onaylayana kadar disklerinizde hiçbir şey değişmez.';

  @override
  String get tryLive => 'Canlı sistemi dene';

  @override
  String get tryLiveHint =>
      'Şimdiye kadar seçtikleriniz korunur. Rıhtımdaki kurulum programı sizi geri getirir.';

  @override
  String get stepLanguage => 'Dil';

  @override
  String get stepKeyboard => 'Klavye';

  @override
  String get stepTimezone => 'Saat Dilimi';

  @override
  String get stepDisk => 'Disk';

  @override
  String get stepEncryption => 'Şifreleme';

  @override
  String get encryptionSubtitle =>
      'Dosyalarınızın şifrelenip şifrelenmeyeceğini ve sistemin her açılışta nasıl açılacağını seçin.';

  @override
  String get stepSoftware => 'Yazılım';

  @override
  String get stepAccount => 'Hesap';

  @override
  String get stepSummary => 'Özet';

  @override
  String get stepInstall => 'Kurulum';

  @override
  String get back => 'Geri';

  @override
  String get next => 'İleri';

  @override
  String get close => 'Kapat';

  @override
  String get retry => 'Yeniden Dene';

  @override
  String get searchClear => 'Aramayı temizle';

  @override
  String get loadingTitle => 'Hazırlanıyor…';

  @override
  String get loadingBody => 'Bu bilgisayarın diskleri inceleniyor.';

  @override
  String get alreadyRunningTitle => 'Kurulum programı zaten çalışıyor';

  @override
  String get alreadyRunningBody =>
      'Başka bir pencerede bir kurulum sürüyor. İkinci bir kurulum programı onu bozacağı için başlatılmadı. O pencereyi bulamıyorsanız birkaç dakika bekleyin; hiçbir şey değişmezse bilgisayarı yeniden başlatın.';

  @override
  String get helperFailedTitle => 'Kurulum programı başlatılamadı';

  @override
  String get helperFailedBody =>
      'Kurulum programının disklerle çalışan bölümü yanıt vermedi. Bu bilgisayarda hiçbir şey değiştirilmedi.';

  @override
  String welcomeTitle(String distro) {
    return '$distro sistemine hoş geldiniz';
  }

  @override
  String get welcomeSubtitle =>
      'Dilinizi seçin. Bu dil hem kurulum programında hem de kurulan sistemde kullanılır.';

  @override
  String get languageSearchHint => 'Dil ara';

  @override
  String languageNotTranslated(String language) {
    return 'Bu kurulum programı henüz şu dile çevrilmedi: $language. Bu yüzden İngilizce gösteriliyor. Kurulan sistem şu dili kullanacak: $language.';
  }

  @override
  String noMatch(String query) {
    return '“$query” ile eşleşen bir şey yok.';
  }

  @override
  String get keyboardTitle => 'Klavye Düzeni';

  @override
  String get keyboardSubtitle =>
      'Klavyenizin düzenini seçin. Hemen etkin olur, aşağıda deneyebilirsiniz.';

  @override
  String get keyboardSearchHint => 'Klavye düzeni ara';

  @override
  String get keyboardVariants => 'Çeşitler';

  @override
  String get keyboardStandard => 'Standart';

  @override
  String get keyboardTestLabel => 'Klavyenizi deneyin';

  @override
  String get keyboardTestHint => 'Birkaç harf, rakam ve özel karakter yazın';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'Kullanıcı adlarını ve komutları yazabilmeniz için $layout düzeninin yanına İngilizce (ABD) eklenir. İkisi arasında Super+Boşluk ile geçiş yapın.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return '$language yazabilmeniz için $engine giriş yöntemi de kurulur. Onunla klavye düzeni arasında Super+Boşluk ile geçiş yapın.';
  }

  @override
  String get timezoneTitle => 'Saat Dilimi';

  @override
  String get timezoneSubtitle =>
      'Saatin doğru zamanı göstermesi için nerede olduğunuzu seçin.';

  @override
  String get timezoneSearchHint => 'Şehir ve ülke ara';

  @override
  String get timezoneUtc => 'Eşgüdümlü Evrensel Zaman';

  @override
  String get diskTitle => 'Kurulum Diski';

  @override
  String diskSubtitle(String distro) {
    return '$distro sisteminin nereye kurulacağını seçin.';
  }

  @override
  String get diskInternal => 'Dahili';

  @override
  String get diskExternal => 'Harici';

  @override
  String get diskEmpty => 'Boş';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'BitLocker’lı Windows';

  @override
  String get diskData => 'Veri içeriyor';

  @override
  String get diskLiveMedium => 'Bu, kurulum ortamı';

  @override
  String get diskInUse => 'Çalışan sistem tarafından kullanılıyor';

  @override
  String diskTooSmall(String size) {
    return 'Çok küçük: en az $size gerekiyor';
  }

  @override
  String get diskReadOnly => 'Yazmaya karşı korumalı';

  @override
  String get diskMbr => 'MBR bölüm tablosu: boş alanı kullanılamaz';

  @override
  String get diskMounted => 'Masaüstünde açık; kurulumdan önce kapatılır';

  @override
  String get diskNoneTitle => 'Uygun disk bulunamadı';

  @override
  String diskNoneBody(String distro, String size) {
    return 'Bu bilgisayarda $distro kurulabilecek bir disk yok. En az $size boyutunda bir disk bağlayıp yeniden arayın.';
  }

  @override
  String get diskRescan => 'Yeniden Ara';

  @override
  String get methodTitle => 'Bu disk nasıl kullanılsın?';

  @override
  String get choiceIsolatedTitle => 'Bu harici diski kullan';

  @override
  String get choiceIsolatedEraseTitle => 'Bu harici diski sil ve kullan';

  @override
  String get choiceIsolatedDetail =>
      'Sistem ve önyükleyicisi yalnızca bu diske gider. Bu bilgisayarın içindeki diskler ve ürün yazılımı ayarları değişmez; disk başka bilgisayarlarda da açılır.';

  @override
  String get choiceFreeSpaceTitle => 'Mevcut olanın yanına kur';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Bu diskteki $size ayrılmamış alanı kullanır. Mevcut her bölüm olduğu gibi kalır.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return '$partition bölümünü değiştir';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Bu bölüm silinir; diğer tüm bölümler korunur.';
  }

  @override
  String get choiceUnknownContents => 'Bilinmeyen içerik';

  @override
  String get choiceExternalKept =>
      'Bu diskin dışında hiçbir şey değişmez. Sistemi başlatmak için bilgisayarın önyükleme menüsünde bu diski seçin; bu başka bilgisayarlarda da çalışır.';

  @override
  String get choiceExternalEsp =>
      'Oraya, bilgisayarların açıldığı küçük bir EFI sistem bölümü de oluşturulur.';

  @override
  String get choiceEraseTitle => 'Tüm diski sil';

  @override
  String choiceEraseDetail(String distro) {
    return 'Bu diskteki her şey kaldırılır ve disk $distro için kullanılır.';
  }

  @override
  String get choiceUseTitle => 'Tüm diski kullan';

  @override
  String get choiceUseDetail => 'Disk boş ve tamamen kullanılacak.';

  @override
  String makeRoomHint(String size) {
    return 'Windows’un yanına kurmak için önce en az $size alan açın: Windows bölümünü Windows’un Disk Yönetimi ile küçültün, sonra yeniden arayın.';
  }

  @override
  String get encryptTitle => 'Sistemi şifrele';

  @override
  String get encryptBody =>
      'Dosyalarınız bundan sonra yalnızca her açılışta sorulan bir parolayla okunabilir. Bilgisayar kaybolsa ya da çalınsa da korunurlar.';

  @override
  String get encryptionNoneTitle => 'Şifreleme yok';

  @override
  String get encryptionNoneBody =>
      'Diski eline geçiren, örneğin bilgisayardan söktükten sonra, dosyalarınızı okuyabilir.';

  @override
  String get encryptionPasswordTitle => 'Her açılışta parolayla';

  @override
  String get encryptNoRoom =>
      'Burada şifreli bir sistem için yer yok: kendine ait bir başlangıç bölümü için 2 GiB daha gerekiyor.';

  @override
  String get encryptPassword => 'Disk parolası';

  @override
  String get encryptRepeat => 'Disk parolasını yineleyin';

  @override
  String get encryptWarning =>
      'Bu parola olmadan dosyaları kimse, siz bile, bir daha okuyamaz. Parolayı bir yere yazın ve güvenli bir yerde saklayın.';

  @override
  String get passphraseGenerate => 'Rastgele beş sözcükten parola oluştur';

  @override
  String get passphraseGenerateAgain => 'Başka beş sözcük oluştur';

  @override
  String get passphraseGenerateFailed =>
      'Burada parola oluşturulamadı. Kendi parolanızı yazın.';

  @override
  String get passphraseGeneratedTitle => 'Rastgele seçilmiş beş sözcük';

  @override
  String get passphraseGeneratedBody =>
      'Artık disk parolası bunlar, tam olarak göründüğü gibi: her sözcük büyük harfle başlar, aralarında kısa çizgi ve bir rakam vardır. Bunları bir yere yazın ve güvenli bir yerde saklayın.';

  @override
  String get passphraseQrBody =>
      'Ya da bu kodu bir telefonla tarayıp sözcükleri orada, örneğin bir parola yöneticisinde saklayın. Tarayıcı uygulama bunları internette aramayı önerirse aramayın, kopyalayın.';

  @override
  String passphraseQrApps(String android) {
    return 'İnternet gerektirmeyen açık kaynaklı bir tarayıcı: Android için $android. iPhone’un kamerası da kodu okur.';
  }

  @override
  String get passphraseQrLabel => 'Beş sözcüğün QR kodu';

  @override
  String get tpmUnlockTitle => 'Bu bilgisayarın TPM’siyle kilidi aç';

  @override
  String get tpmUnlockBody =>
      'Secure Boot açık kaldığı ve başlangıçta hiçbir şey değişmediği sürece sistem parola sorulmadan açılır. Disk başka bir bilgisayara takılırsa ya da başlangıçta bir şey değişirse parola yeniden sorulur. Bilgisayarı eline geçiren oturum açma ekranına kadar gelebilir; bu yüzden hesabınıza iyi bir parola verin.';

  @override
  String get tpmUnlockExternal =>
      'Harici bir disk bu şekilde aynı anda yalnızca bir bilgisayarda açılır: başka bir bilgisayarda parola sorulur ve o andan itibaren onu o bilgisayar açar.';

  @override
  String get tpmUnlockAutologin => 'Otomatik oturum açma kapalı kalır.';

  @override
  String get errorPassphraseEmpty => 'Disk için bir parola girin.';

  @override
  String errorPassphraseShort(int count) {
    return 'En az $count karakter kullanın.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Yalnızca Latin harfleri, rakamlar ve simgeler kullanın: açılışta klavye Latin harfleriyle yazar.';

  @override
  String get errorPassphraseInvalid =>
      'Parola yazılamayan karakterler içeriyor.';

  @override
  String get errorPassphraseMismatch => 'İki parola aynı değil.';

  @override
  String get summaryEncryption => 'Şifreleme';

  @override
  String get summaryEncryptionOn => 'Açık: disk parolası her açılışta sorulur';

  @override
  String get summaryEncryptionTpm =>
      'Açık: kilidi bu bilgisayarın TPM’si açar; parola yalnızca ilk açılışta bir kez sorulur';

  @override
  String get recommended => 'Önerilen';

  @override
  String choiceShrinkTitle(String name) {
    return '$name yanına kur';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name tüm dosyalarını korur ve küçülür; $distro açılan alanı alır. Alanı paylaştırmak için çizgiyi kaydırın.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name $size tutar';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro $size alır';
  }

  @override
  String shareSuggested(String name) {
    return 'Öneri: $name büyümek için yer tuttuğu sürece yarı yarıya.';
  }

  @override
  String get shareUseSuggested => 'Öneriyi kullan';

  @override
  String shareSlider(String name, String distro) {
    return '$name ve $distro için alan';
  }

  @override
  String sizeFree(String size) {
    return '$size boş kalır';
  }

  @override
  String sizeSlider(String distro) {
    return '$distro için alan';
  }

  @override
  String get sizeUseAll => 'Tamamını kullan';

  @override
  String get sizeHint =>
      'Kalan alan, daha sonra kendi bölümünüz için boş kalır.';

  @override
  String confirmBackup(String partition) {
    return '$partition üzerindeki önemli dosyalarımın yedeği var';
  }

  @override
  String shrinkHibernated(String partition) {
    return '$partition üzerindeki Windows tamamen kapatılmadı (hazırda bekletme ya da hızlı başlatma) ve şimdi küçültülemez. Windows’u başlatın, hızlı başlatmayı kapatın, Windows’u kapatın ve yeniden arayın.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows önce $partition bölümünü denetlemek istiyor. Windows’u iki kez başlatın ve yeniden arayın.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition, $distro için yer açamayacak kadar dolu.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition küçültülemez.';
  }

  @override
  String a11yDisk(String parts) {
    return 'Disk baştan sona: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, olduğu gibi kalır';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, yeni';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Adım $number/$count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Adım $number/$count: $title, tamamlandı';
  }

  @override
  String get slidesPause => 'Görselleri duraklat';

  @override
  String get slidesPlay => 'Görselleri oynat';

  @override
  String get diskNow => 'Şimdi';

  @override
  String get diskAfter => 'Kurulumdan sonra';

  @override
  String get segFree => 'Boş alan';

  @override
  String get segEsp => 'EFI sistem bölümü';

  @override
  String get segMsr => 'Microsoft’a ayrılmış';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Windows kurtarma';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Takas';

  @override
  String get segData => 'Veri';

  @override
  String get segUnknown => 'Bilinmiyor';

  @override
  String get segNewEsp => 'Yeni EFI sistem bölümü';

  @override
  String get softwareTitle => 'Ek Yazılımlar';

  @override
  String get softwareSubtitle =>
      'İnternet bağlantısı olmadan bu ortamdan kurulur. Bu bileşenler açık kaynak değildir ya da patentlerle korunur.';

  @override
  String get extraMultimediaTitle => 'Ek ortam biçimleri';

  @override
  String get extraMultimediaBody =>
      'Yerleşik video oynatıcıda H.264, H.265 ve patentli diğer video biçimlerini oynatır, RAR arşivlerini açar. Bu biçimlerin lisanssız kullanılıp kullanılamayacağı yaşadığınız yere bağlıdır.';

  @override
  String get extraNvidiaCurrentTitle => 'NVIDIA grafik sürücüsü';

  @override
  String get extraNvidiaCurrentBody =>
      'NVIDIA’nın kendi sürücüsü. Açık kaynak değildir.';

  @override
  String get extraNvidia580Title => 'NVIDIA grafik sürücüsü (580 serisi)';

  @override
  String get extraNvidia580Body =>
      'Bu eski grafik kartını destekleyen son serideki NVIDIA sürücüsü. Açık kaynak değildir.';

  @override
  String driverDetected(String device) {
    return '$device: bu bilgisayarda bulundu.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: bu kart NVIDIA’nın desteklenen kartlar listesinde yok, bu yüzden açık kaynak sürücü kullanılıyor.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA bu kartı yalnızca $series sürücü serisinde destekliyor ve bu seri dahil değil, bu yüzden açık kaynak sürücü kullanılıyor.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: uygun sürücü bu kurulum ortamında yok, bu yüzden açık kaynak sürücü kullanılıyor.';
  }

  @override
  String get accountTitle => 'Hesabınız';

  @override
  String get accountSubtitle =>
      'Bu hesap bir yöneticidir: kendi parolasıyla onaylayarak yazılım kurabilir ve ayarları değiştirebilir.';

  @override
  String get fullNameLabel => 'Ad soyad';

  @override
  String get usernameLabel => 'Kullanıcı adı';

  @override
  String get usernameHelp => 'Oturum açmak ve ev klasörünüz için.';

  @override
  String get hostnameLabel => 'Bilgisayar adı';

  @override
  String get hostnameHelp => 'Bu bilgisayarın ağdaki diğerlerine görünen adı.';

  @override
  String get passwordLabel => 'Parola';

  @override
  String get passwordRepeatLabel => 'Parolayı yineleyin';

  @override
  String get passwordShow => 'Parolayı göster';

  @override
  String get passwordHide => 'Parolayı gizle';

  @override
  String get passwordWeak => 'Zayıf';

  @override
  String get passwordFair => 'Orta';

  @override
  String get passwordGood => 'İyi';

  @override
  String get passwordStrong => 'Güçlü';

  @override
  String get passwordWeakHint =>
      'Daha uzun ya da rakam ve simge içeren bir parolayı tahmin etmek daha zordur.';

  @override
  String get capsLockOn => 'Caps Lock açık.';

  @override
  String typingWith(String layout) {
    return '$layout ile yazıyorsunuz.';
  }

  @override
  String get autologinLabel => 'Otomatik oturum aç';

  @override
  String get autologinHelp =>
      'Masaüstünü parola sormadan başlatır. Bu bilgisayara erişen herkes onu kullanabilir.';

  @override
  String get autologinTpmOff =>
      'TPM diskin kilidini açtığı sürece kapalı: aksi halde bilgisayarı açan herkes dosyalarınıza ulaşırdı.';

  @override
  String get errorUsernameEmpty => 'Bir kullanıcı adı girin.';

  @override
  String get errorUsernameInvalid =>
      'Küçük harfle başlayın; yalnızca küçük harf, rakam, “-” ve “_” kullanın, en fazla 32.';

  @override
  String get errorUsernameTaken =>
      'Bu ad sistem tarafından zaten kullanılıyor. Başka bir ad seçin.';

  @override
  String get errorHostnameInvalid =>
      'Küçük harf, rakam ve “-” kullanın, en fazla 63; başta ya da sonda “-” olmasın.';

  @override
  String get errorFullnameInvalid => 'Ad soyad “:” ya da “,” içeremez.';

  @override
  String get errorPasswordEmpty => 'Bir parola girin.';

  @override
  String get errorPasswordMismatch => 'Parolalar eşleşmiyor.';

  @override
  String get summaryTitle => 'Kuruluma Hazır';

  @override
  String get summarySubtitle =>
      'Her şeyi bir kez daha gözden geçirin. Henüz hiçbir şey değiştirilmedi.';

  @override
  String get summaryRegion => 'Dil ve bölge';

  @override
  String get summaryLanguage => 'Dil';

  @override
  String get summaryKeyboard => 'Klavye';

  @override
  String get summaryTimezone => 'Saat dilimi';

  @override
  String get summaryAccount => 'Hesap';

  @override
  String get summaryUser => 'Kullanıcı';

  @override
  String get summaryComputer => 'Bilgisayar adı';

  @override
  String get summaryAutologin => 'Otomatik oturum açma';

  @override
  String get on => 'Açık';

  @override
  String get off => 'Kapalı';

  @override
  String get summaryDisk => 'Disk';

  @override
  String get summarySoftware => 'Ek yazılımlar';

  @override
  String get summaryNoSoftware => 'Yok';

  @override
  String get change => 'Değiştir';

  @override
  String get untouchedTitle => 'Dokunulmadan kalanlar';

  @override
  String untouchedDisk(String disk) {
    return '$disk: kurulum boyunca yazmaya karşı korumalı';
  }

  @override
  String get untouchedFirmware =>
      'Bu bilgisayarın ürün yazılımındaki önyükleme girdileri: değişmez';

  @override
  String untouchedPartitions(String partitions) {
    return 'Bu diskte korunanlar: $partitions';
  }

  @override
  String get untouchedNothing => 'Bu bilgisayarda başka disk yok.';

  @override
  String get confirmTitle => 'Lütfen onaylayın';

  @override
  String confirmErase(String disk) {
    return '$disk üzerindeki her şeyi sil';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Bu, bu diskteki Windows kurulumunu siler';

  @override
  String get confirmWindowsBootFiles =>
      'Bu diskte, başka bir diskteki Windows’un açılabileceği bir EFI sistem bölümü var. Silinmesi o Windows’un açılmasını engelleyebilir';

  @override
  String confirmPartition(String partition) {
    return '$partition bölümünü sil';
  }

  @override
  String get confirmRecoveryKey =>
      'Windows için BitLocker kurtarma anahtarım elimin altında';

  @override
  String get notesTitle => 'Bilmekte yarar var';

  @override
  String get noteBitlockerPresent =>
      'BitLocker kurtarma anahtarınızı yakınınızda tutun. Güvenli Önyükleme gibi ürün yazılımı ayarları değiştiğinde Windows bunu ister.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows, $distro önyükleme menüsünde görünmez; çünkü BitLocker yalnızca ürün yazılımı Windows’u doğrudan başlattığında kilidini açar. Windows’u bilgisayarınızın önyükleme menüsünden başlatın.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'BitLocker kurtarma anahtarınız olduğunu onaylayın.';

  @override
  String get noteEraseNotConfirmed => 'Bu diskin silinebileceğini onaylayın.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Bu diskteki Windows’un silinebileceğini onaylayın.';

  @override
  String get noteWindowsBootAtRisk =>
      'Başka bir diskteki Windows, bu diskin EFI sistem bölümünden açılıyor olabilir. Bu diski silmek o Windows’un açılmasını engelleyebilir; bunun sorun olmadığını onaylayın.';

  @override
  String get noteTargetMounted =>
      'Masaüstü bu diski açtı. Herhangi bir şey yazılmadan önce kapatılır.';

  @override
  String get noteBiosDualboot =>
      'Bu bilgisayarın eski BIOS’uyla Windows’un yanına kurulum yapılamaz.';

  @override
  String get noteTargetChanged =>
      'Disk artık seçilen disk değil: adını şimdi başka bir sürücü taşıyor. Disklere yeniden bakın.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Bu disk $distro için çok küçük.';
  }

  @override
  String get noteTableNotGpt =>
      'Bu disk MBR bölüm tablosu kullanıyor. Mevcut olanın yanına kurmak GPT gerektirir.';

  @override
  String get noteExternalIsolated =>
      'Harici bir diske yalnızca bu bilgisayarı değiştirmeden, bağımsız olarak kurulum yapılabilir.';

  @override
  String get noteTargetInUse =>
      'Bu disk çalışan sistem tarafından kullanılıyor.';

  @override
  String noteOther(String detail) {
    return 'Kurulum devam edemiyor: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Bazı ayarlara yeniden bakmak gerekiyor: “$page” sayfasına dönün.';
  }

  @override
  String get installButton => 'Kur';

  @override
  String get eraseAndInstallButton => 'Sil ve Kur';

  @override
  String installingTitle(String distro) {
    return '$distro kuruluyor';
  }

  @override
  String get installingSubtitle =>
      'Bu biraz sürer. Bilgisayarı kullanmaya devam edebilirsiniz ama kapatmayın.';

  @override
  String get phasePrepare => 'Disk hazırlanıyor';

  @override
  String get phaseCopy => 'Sistem kopyalanıyor';

  @override
  String get phaseMount => 'Kopyalanan sistem hazırlanıyor';

  @override
  String get phaseConfigure => 'Dil, klavye ve hesabınız ayarlanıyor';

  @override
  String get phaseExtras => 'Ek yazılımlar kuruluyor';

  @override
  String get phaseBootloader => 'Önyükleyici kuruluyor';

  @override
  String get phaseVerify => 'Kurulan ayarlar denetleniyor';

  @override
  String get phaseFinish => 'Diğer sistemlerin dokunulmadığı denetleniyor';

  @override
  String get phaseHelper => 'Disklerle iletişim kuruluyor';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Yaklaşık $minutes dakika kaldı',
      one: 'Yaklaşık $minutes dakika kaldı',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Bir dakikadan az kaldı';

  @override
  String get estimating => 'Kalan süre hesaplanıyor…';

  @override
  String get cannotClose => 'Kurulum programı kurulum sırasında kapatılamaz.';

  @override
  String get slideDockTitle => 'Size ait bir rıhtım';

  @override
  String get slideDockBody =>
      'GDX Dock sevdiğiniz uygulamaları elinizin altında tutar. Sabitleyin, yeniden sıralayın ya da Uzantılar’dan kapatın.';

  @override
  String get slideFlathubTitle => 'Flathub’dan binlerce uygulama';

  @override
  String get slideFlathubBody =>
      'Yazılım uygulaması Flathub’dan kurar ve her uygulama kendi korumalı alanında çalışır.';

  @override
  String get slidePackagesTitle => 'Diğer dağıtımların yazılımları';

  @override
  String get slidePackagesBody =>
      '.deb ve .rpm dosyalarını açar. Sisteme uymayan, kendi kapsayıcısında çalışır.';

  @override
  String get slideUpdatesTitle => 'Geri alınabilen güncellemeler';

  @override
  String get slideUpdatesBody =>
      'Her güncelleme bir geri yükleme noktasıyla başlar; elektrik kesintisiyle yarıda kalan bir güncelleme kendiliğinden tamamlanır.';

  @override
  String get slideSafetyTitle => 'Var olan için güvenli';

  @override
  String get slideSafetyBody =>
      'Kurulum sırasında diğer her disk yazmaya karşı korunur ve ardından kurulum programı hepsinin tam olarak önceki gibi olduğunu denetler.';

  @override
  String doneTitle(String distro) {
    return '$distro kuruldu';
  }

  @override
  String get doneBody =>
      'Bilgisayarı kapatın. Kapandıktan sonra kurulum ortamını (USB bellek veya DVD) çıkarın. Ardından bilgisayarı açın: yeni sisteminiz başlar.';

  @override
  String get doneTpm =>
      'İlk açılışta disk parolası bir kez daha sorulur. Sonrasında sistemin kilidini bu bilgisayarın TPM’si kendisi açar.';

  @override
  String get doneIsolatedBody =>
      'Bilgisayarı kapatın. Kapandıktan sonra bilgisayarı başlattığınız kurulum ortamını (USB bellek veya DVD) çıkarın, ancak bu diski çıkarmayın. Yeni sistemi kullanmak için bir bilgisayarı bu diskten başlatın: bilgisayarın önyükleme menüsünden bu diski seçin. Bu bilgisayarın içindeki diskler değiştirilmedi.';

  @override
  String get doneVerified =>
      'Her ayar denetlendi ve diğer her disk tam olarak önceki gibi.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Açık kalır. İlk açılışta, sonda gösterilen bir kodla $distro sistemine bir kez izin verirsiniz.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Kapalı. $distro onsuz da açılır. Bir gün açarsanız ne yapacağınız son sayfada yazar.';
  }

  @override
  String get secureBootTitle => 'Bir kez, ilk açılışta';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot açık kalır; Windows da eskisi gibi açılır. İlk açılışta mavi bir ekran, $distro anahtarının kaydedilmesini bir kez ister:';
  }

  @override
  String get secureBootStepKey =>
      '“Press any key to perform MOK management” göründüğünde bir tuşa basın.';

  @override
  String get secureBootStepEnroll =>
      '“Enroll MOK”, ardından “Continue” ve “Yes” seçin.';

  @override
  String get secureBootStepCode => 'Bu kodu yazıp Enter’a basın:';

  @override
  String get secureBootStepReboot => '“Reboot” seçin.';

  @override
  String get secureBootWriteDown =>
      'Kapatmadan önce kodu not edin. Kod yalnızca burada gösterilir.';

  @override
  String get secureBootMissed =>
      'Bilgisayar bunun yerine “Verification failed” derse Enter’a basın ve “Enroll MOK” ile devam edin.';

  @override
  String get secureBootFromDisk =>
      'Secure Boot açık. İlk açılışta bilgisayar “Verification failed” der. Enter’a basın, ardından:';

  @override
  String secureBootStepFromDisk(String file) {
    return '“Enroll key from disk”, sonra diski ve $file dosyasını seçin.';
  }

  @override
  String get secureBootStepConfirm =>
      '“Continue” ve “Yes”, ardından “Reboot” seçin.';

  @override
  String secureBootIsolated(String file) {
    return 'Secure Boot açık bir bilgisayarda bu disk, ilk açılışında anahtarının kaydedilmesini bir kez ister: “Verification failed” sonrasında Enter’a basın, “Enroll key from disk” ve diskin en üstündeki $file dosyasını seçin.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'Secure Boot açık başka herhangi bir bilgisayarda bu disk, ilk açılışında anahtarının kaydedilmesini bir kez ister: “Verification failed” sonrasında Enter’a basın, “Enroll key from disk” ve diskin en üstündeki $file dosyasını seçin.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'MokManager listesinde $volume adlı giriştir.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Bu bilgisayarda Secure Boot kapalı ve $distro onsuz da açılır. Bir gün açarsanız, sonraki açılışta bir kez “Verification failed” görünür: Enter’a basın, “Enroll key from disk” ve $file dosyasını, ardından “Continue” ve “Yes” seçeneklerini seçin.';
  }

  @override
  String get shutDownNow => 'Şimdi Kapat';

  @override
  String get keepExploring => 'Keşfetmeye Devam Et';

  @override
  String get failedTitle => 'Kurulum tamamlanamadı';

  @override
  String failedBody(String step) {
    return 'Şu adımda durdu: $step. Artık hiçbir şey bağlı değil ve diğer disklerin yazma koruması kaldırıldı.';
  }

  @override
  String get failedHelperGone =>
      'Kurulum programının disklerle çalışan bölümü beklenmedik biçimde durdu.';

  @override
  String get failedDetails => 'Ne oldu';

  @override
  String get showLog => 'Günlüğü Göster';

  @override
  String get hideLog => 'Günlüğü Gizle';

  @override
  String logPath(String path) {
    return 'Günlüğün tamamı şurada: $path.';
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
