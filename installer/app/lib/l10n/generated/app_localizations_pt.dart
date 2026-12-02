// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Portuguese (`pt`).
class AppLocalizationsPt extends AppLocalizations {
  AppLocalizationsPt([String locale = 'pt']) : super(locale);

  @override
  String appTitle(String distro) {
    return 'Instalar o $distro';
  }

  @override
  String get sidebarSafe =>
      'Nada muda nos seus discos até confirmar na última página.';

  @override
  String get tryLive => 'Experimentar o sistema live';

  @override
  String get tryLiveHint =>
      'Tudo o que escolheu é mantido. O instalador na doca traz de volta até aqui.';

  @override
  String get stepLanguage => 'Idioma';

  @override
  String get stepKeyboard => 'Teclado';

  @override
  String get stepTimezone => 'Fuso horário';

  @override
  String get stepDisk => 'Disco';

  @override
  String get stepEncryption => 'Encriptação';

  @override
  String get encryptionSubtitle =>
      'Escolha se os seus ficheiros são encriptados e como o sistema é aberto em cada arranque.';

  @override
  String get stepSoftware => 'Software';

  @override
  String get stepAccount => 'Conta';

  @override
  String get stepSummary => 'Resumo';

  @override
  String get stepInstall => 'Instalação';

  @override
  String get back => 'Voltar';

  @override
  String get next => 'Avançar';

  @override
  String get close => 'Fechar';

  @override
  String get retry => 'Tentar de novo';

  @override
  String get searchClear => 'Limpar a pesquisa';

  @override
  String get loadingTitle => 'A preparar…';

  @override
  String get loadingBody => 'A examinar os discos deste computador.';

  @override
  String get alreadyRunningTitle => 'O instalador já está em execução';

  @override
  String get alreadyRunningBody =>
      'Está a decorrer uma instalação noutra janela. Um segundo instalador iria perturbá-la, por isso não foi iniciado nenhum. Se não encontrar essa janela, aguarde alguns minutos; se nada mudar, reinicie o computador.';

  @override
  String get helperFailedTitle => 'Não foi possível iniciar o instalador';

  @override
  String get helperFailedBody =>
      'A parte do instalador que trabalha com os discos não respondeu. Nada foi alterado neste computador.';

  @override
  String welcomeTitle(String distro) {
    return 'Bem-vindo ao $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Escolha o seu idioma. É usado neste instalador e no sistema instalado.';

  @override
  String get languageSearchHint => 'Pesquisar idiomas';

  @override
  String languageNotTranslated(String language) {
    return 'Este instalador ainda não está traduzido para $language, por isso é mostrado em inglês. O sistema instalado vai usar $language.';
  }

  @override
  String noMatch(String query) {
    return 'Nada corresponde a “$query”.';
  }

  @override
  String get keyboardTitle => 'Esquema do teclado';

  @override
  String get keyboardSubtitle =>
      'Escolha o esquema do seu teclado. Tem efeito imediato, por isso pode experimentá-lo abaixo.';

  @override
  String get keyboardSearchHint => 'Pesquisar esquemas de teclado';

  @override
  String get keyboardVariants => 'Variantes';

  @override
  String get keyboardStandard => 'Padrão';

  @override
  String get keyboardTestLabel => 'Experimente o teclado';

  @override
  String get keyboardTestHint =>
      'Escreva algumas letras, algarismos e caracteres especiais';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'É adicionado o inglês (EUA) ao lado de $layout, para que possa escrever nomes de utilizador e comandos. Alterne entre eles com Super+Espaço.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Para escrever em $language, é também configurado o método de introdução $engine. Alterne entre ele e o esquema com Super+Espaço.';
  }

  @override
  String get timezoneTitle => 'Fuso horário';

  @override
  String get timezoneSubtitle =>
      'Escolha onde está, para que o relógio mostre a hora certa.';

  @override
  String get timezoneSearchHint => 'Pesquisar cidades e países';

  @override
  String get timezoneUtc => 'Tempo Universal Coordenado';

  @override
  String get diskTitle => 'Disco de instalação';

  @override
  String diskSubtitle(String distro) {
    return 'Escolha onde o $distro será instalado.';
  }

  @override
  String get diskInternal => 'Interno';

  @override
  String get diskExternal => 'Externo';

  @override
  String get diskEmpty => 'Vazio';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows com BitLocker';

  @override
  String get diskData => 'Contém dados';

  @override
  String get diskLiveMedium => 'Este é o suporte de instalação';

  @override
  String get diskInUse => 'Em uso pelo sistema em execução';

  @override
  String diskTooSmall(String size) {
    return 'Demasiado pequeno: são precisos pelo menos $size';
  }

  @override
  String get diskReadOnly => 'Protegido contra escrita';

  @override
  String get diskMbr =>
      'Tabela de partições MBR: o seu espaço livre não pode ser usado';

  @override
  String get diskMounted =>
      'Aberto no ambiente de trabalho; será fechado antes da instalação';

  @override
  String get diskNoneTitle => 'Nenhum disco adequado foi encontrado';

  @override
  String diskNoneBody(String distro, String size) {
    return 'Este computador não tem nenhum disco onde o $distro possa ser instalado. Ligue um disco com pelo menos $size e procure de novo.';
  }

  @override
  String get diskRescan => 'Procurar de novo';

  @override
  String get methodTitle => 'Como este disco deve ser usado?';

  @override
  String get choiceIsolatedTitle => 'Usar este disco externo';

  @override
  String get choiceIsolatedEraseTitle => 'Apagar este disco externo e usá-lo';

  @override
  String get choiceIsolatedDetail =>
      'O sistema e o seu gestor de arranque vão apenas para este disco. Os discos internos deste computador e as definições do firmware não são alterados, e o disco também arranca noutros computadores.';

  @override
  String get choiceFreeSpaceTitle => 'Instalar ao lado do que já existe';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Usa os $size de espaço não alocado deste disco. Todas as partições existentes continuam como estão.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'Substituir $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Esta partição é apagada; todas as outras são mantidas.';
  }

  @override
  String get choiceUnknownContents => 'Conteúdo desconhecido';

  @override
  String get choiceExternalKept =>
      'Nada fora deste disco é alterado. Para arrancar o sistema, escolha este disco no menu de arranque do computador; também funciona noutros computadores.';

  @override
  String get choiceExternalEsp =>
      'Também é criada aí uma pequena partição de sistema EFI, a partir da qual os computadores arrancam.';

  @override
  String get choiceEraseTitle => 'Apagar o disco inteiro';

  @override
  String choiceEraseDetail(String distro) {
    return 'Tudo o que há neste disco é removido, e o disco é usado para o $distro.';
  }

  @override
  String get choiceUseTitle => 'Usar o disco inteiro';

  @override
  String get choiceUseDetail => 'O disco está vazio e será usado por completo.';

  @override
  String makeRoomHint(String size) {
    return 'Para instalar ao lado do Windows, liberte primeiro pelo menos $size: reduza a partição do Windows com a Gestão de Discos do Windows e procure de novo.';
  }

  @override
  String get encryptTitle => 'Encriptar o sistema';

  @override
  String get encryptBody =>
      'Os seus ficheiros só poderão ser lidos com uma palavra-passe, pedida em cada arranque. Ficam protegidos se o computador for perdido ou roubado.';

  @override
  String get encryptionNoneTitle => 'Não encriptar';

  @override
  String get encryptionNoneBody =>
      'Quem tiver o disco pode ler os seus ficheiros, por exemplo depois de o retirar do computador.';

  @override
  String get encryptionPasswordTitle => 'Com palavra-passe em cada arranque';

  @override
  String get encryptNoRoom =>
      'Não há espaço aqui para um sistema encriptado: precisa de mais 2 GiB para uma partição de arranque própria.';

  @override
  String get encryptPassword => 'Palavra-passe do disco';

  @override
  String get encryptRepeat => 'Repita a palavra-passe do disco';

  @override
  String get encryptWarning =>
      'Sem esta palavra-passe ninguém poderá voltar a ler os ficheiros, nem mesmo o utilizador. Anote-a e guarde-a num lugar seguro.';

  @override
  String get passphraseGenerate =>
      'Criar uma palavra-passe de cinco palavras ao acaso';

  @override
  String get passphraseGenerateAgain => 'Criar outras cinco palavras';

  @override
  String get passphraseGenerateFailed =>
      'Não foi possível criar aqui uma palavra-passe. Escreva uma sua.';

  @override
  String get passphraseGeneratedTitle => 'Cinco palavras escolhidas ao acaso';

  @override
  String get passphraseGeneratedBody =>
      'São agora a palavra-passe do disco, exatamente como mostradas: cada palavra começa com maiúscula, com hífenes entre elas e um algarismo. Anote-as e guarde-as num lugar seguro.';

  @override
  String get passphraseQrBody =>
      'Ou leia este código com um telemóvel e guarde lá as palavras, por exemplo num gestor de palavras-passe. Se o leitor propuser procurá-las na Web, copie-as em vez disso.';

  @override
  String passphraseQrApps(String android) {
    return 'Um leitor de código aberto que não precisa de Internet: $android para Android. A câmara de um iPhone também lê o código.';
  }

  @override
  String get passphraseQrLabel => 'Código QR das cinco palavras';

  @override
  String get tpmUnlockTitle => 'Desbloquear com o TPM deste computador';

  @override
  String get tpmUnlockBody =>
      'O sistema arranca então sem a palavra-passe, enquanto o Secure Boot continuar ativado e nada mudar no arranque. A palavra-passe volta a ser pedida se o disco passar para outro computador ou se algo mudar no arranque. Quem tiver o computador chega até ao início de sessão: dê uma boa palavra-passe à sua conta.';

  @override
  String get tpmUnlockExternal =>
      'Num disco externo, só um computador de cada vez o abre assim: noutro é pedida a palavra-passe e, a partir daí, é esse computador que o abre.';

  @override
  String get tpmUnlockAutologin =>
      'O início de sessão automático fica desativado.';

  @override
  String get errorPassphraseEmpty =>
      'Introduza uma palavra-passe para o disco.';

  @override
  String errorPassphraseShort(int count) {
    return 'Use pelo menos $count caracteres.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Use apenas letras latinas, algarismos e símbolos: no arranque, o teclado escreve letras latinas.';

  @override
  String get errorPassphraseInvalid =>
      'A palavra-passe contém caracteres que não podem ser escritos.';

  @override
  String get errorPassphraseMismatch =>
      'As duas palavras-passe não são iguais.';

  @override
  String get summaryEncryption => 'Encriptação';

  @override
  String get summaryEncryptionOn =>
      'Ativa: a palavra-passe do disco é pedida em cada arranque';

  @override
  String get summaryEncryptionTpm =>
      'Ativa: desbloqueada pelo TPM deste computador; a palavra-passe só é pedida uma vez, no primeiro arranque';

  @override
  String get recommended => 'Recomendado';

  @override
  String choiceShrinkTitle(String name) {
    return 'Instalar ao lado de $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name mantém todos os ficheiros e fica mais pequeno; o $distro recebe o espaço libertado. Mova a linha para dividir o espaço.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name fica com $size';
  }

  @override
  String shareNew(String distro, String size) {
    return 'O $distro recebe $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Sugestão: metade para cada um, desde que $name fique com espaço para crescer.';
  }

  @override
  String get shareUseSuggested => 'Usar a sugestão';

  @override
  String shareSlider(String name, String distro) {
    return 'Espaço para $name e para o $distro';
  }

  @override
  String sizeFree(String size) {
    return 'Ficam livres $size';
  }

  @override
  String sizeSlider(String distro) {
    return 'Espaço para o $distro';
  }

  @override
  String get sizeUseAll => 'Usar tudo';

  @override
  String get sizeHint =>
      'O resto fica livre, para uma partição sua mais tarde.';

  @override
  String confirmBackup(String partition) {
    return 'Os meus ficheiros importantes em $partition têm cópia de segurança';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'O Windows em $partition não foi completamente encerrado (hibernação ou arranque rápido) e não pode ser reduzido agora. Inicie o Windows, desative o arranque rápido, encerre-o e procure de novo.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'O Windows quer verificar $partition primeiro. Inicie o Windows duas vezes e procure de novo.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition está demasiado cheia para dar espaço ao $distro.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition não pode ser reduzida.';
  }

  @override
  String a11yDisk(String parts) {
    return 'O disco do início ao fim: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, fica como está';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, novo';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Passo $number de $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Passo $number de $count: $title, concluído';
  }

  @override
  String get slidesPause => 'Pausar as imagens';

  @override
  String get slidesPlay => 'Reproduzir as imagens';

  @override
  String get diskNow => 'Agora';

  @override
  String get diskAfter => 'Depois da instalação';

  @override
  String get segFree => 'Espaço livre';

  @override
  String get segEsp => 'Partição de sistema EFI';

  @override
  String get segMsr => 'Reservada da Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Recuperação do Windows';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Swap';

  @override
  String get segData => 'Dados';

  @override
  String get segUnknown => 'Desconhecido';

  @override
  String get segNewEsp => 'Nova partição de sistema EFI';

  @override
  String get softwareTitle => 'Software adicional';

  @override
  String get softwareSubtitle =>
      'Instalado a partir deste suporte, sem ligação à Internet. Estes componentes não são de código aberto ou estão protegidos por patentes.';

  @override
  String get extraMultimediaTitle => 'Formatos multimédia adicionais';

  @override
  String get extraMultimediaBody =>
      'Reproduz H.264, H.265 e outros formatos de vídeo patenteados no reprodutor de vídeo integrado, e abre ficheiros RAR. Se estes formatos podem ser usados sem licença depende de onde vive.';

  @override
  String get extraNvidiaCurrentTitle => 'Controlador gráfico da NVIDIA';

  @override
  String get extraNvidiaCurrentBody =>
      'O controlador próprio da NVIDIA. Não é de código aberto.';

  @override
  String get extraNvidia580Title => 'Controlador gráfico da NVIDIA (série 580)';

  @override
  String get extraNvidia580Body =>
      'O controlador próprio da NVIDIA na última série que suporta esta placa gráfica mais antiga. Não é de código aberto.';

  @override
  String driverDetected(String device) {
    return '$device: detetada neste computador.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: esta placa não está na lista de placas suportadas pela NVIDIA, por isso é usado o controlador de código aberto.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: a NVIDIA só suporta esta placa na série de controladores $series, que não está incluída, por isso é usado o controlador de código aberto.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: o controlador adequado não está neste suporte de instalação, por isso é usado o controlador de código aberto.';
  }

  @override
  String get accountTitle => 'A sua conta';

  @override
  String get accountSubtitle =>
      'Esta conta é de administrador: pode instalar software e alterar definições, confirmando com a sua palavra-passe.';

  @override
  String get fullNameLabel => 'Nome completo';

  @override
  String get usernameLabel => 'Nome de utilizador';

  @override
  String get usernameHelp => 'Para iniciar sessão e para a sua pasta pessoal.';

  @override
  String get hostnameLabel => 'Nome do computador';

  @override
  String get hostnameHelp =>
      'Como este computador aparece para outros na rede.';

  @override
  String get passwordLabel => 'Palavra-passe';

  @override
  String get passwordRepeatLabel => 'Repita a palavra-passe';

  @override
  String get passwordShow => 'Mostrar a palavra-passe';

  @override
  String get passwordHide => 'Ocultar a palavra-passe';

  @override
  String get passwordWeak => 'Fraca';

  @override
  String get passwordFair => 'Razoável';

  @override
  String get passwordGood => 'Boa';

  @override
  String get passwordStrong => 'Forte';

  @override
  String get passwordWeakHint =>
      'Uma palavra-passe mais longa, ou com algarismos e símbolos, é mais difícil de adivinhar.';

  @override
  String get capsLockOn => 'O Caps Lock está ativo.';

  @override
  String typingWith(String layout) {
    return 'Está a escrever com $layout.';
  }

  @override
  String get autologinLabel => 'Iniciar sessão automaticamente';

  @override
  String get autologinHelp =>
      'Abre o ambiente de trabalho sem pedir a palavra-passe. Qualquer pessoa com acesso a este computador poderá usá-lo.';

  @override
  String get autologinTpmOff =>
      'Desativado enquanto o TPM desbloquear o disco: caso contrário, quem ligasse o computador chegaria aos seus ficheiros.';

  @override
  String get errorUsernameEmpty => 'Introduza um nome de utilizador.';

  @override
  String get errorUsernameInvalid =>
      'Comece por uma letra minúscula e use apenas minúsculas, algarismos, “-” e “_”, no máximo 32.';

  @override
  String get errorUsernameTaken =>
      'Este nome já é usado pelo sistema. Escolha outro.';

  @override
  String get errorHostnameInvalid =>
      'Use minúsculas, algarismos e “-”, no máximo 63, sem “-” no início ou no fim.';

  @override
  String get errorFullnameInvalid =>
      'O nome completo não pode conter “:” nem “,”.';

  @override
  String get errorPasswordEmpty => 'Introduza uma palavra-passe.';

  @override
  String get errorPasswordMismatch => 'As palavras-passe não coincidem.';

  @override
  String get summaryTitle => 'Pronto para instalar';

  @override
  String get summarySubtitle =>
      'Verifique tudo mais uma vez. Ainda nada foi alterado.';

  @override
  String get summaryRegion => 'Idioma e região';

  @override
  String get summaryLanguage => 'Idioma';

  @override
  String get summaryKeyboard => 'Teclado';

  @override
  String get summaryTimezone => 'Fuso horário';

  @override
  String get summaryAccount => 'Conta';

  @override
  String get summaryUser => 'Utilizador';

  @override
  String get summaryComputer => 'Nome do computador';

  @override
  String get summaryAutologin => 'Início de sessão automático';

  @override
  String get on => 'Ativado';

  @override
  String get off => 'Desativado';

  @override
  String get summaryDisk => 'Disco';

  @override
  String get summarySoftware => 'Software adicional';

  @override
  String get summaryNoSoftware => 'Nenhum';

  @override
  String get change => 'Alterar';

  @override
  String get untouchedTitle => 'O que fica intacto';

  @override
  String untouchedDisk(String disk) {
    return '$disk: protegido contra escrita durante a instalação';
  }

  @override
  String get untouchedFirmware =>
      'As entradas de arranque no firmware deste computador: não alteradas';

  @override
  String untouchedPartitions(String partitions) {
    return 'Mantidas neste disco: $partitions';
  }

  @override
  String get untouchedNothing => 'Não há outro disco neste computador.';

  @override
  String get confirmTitle => 'Confirme';

  @override
  String confirmErase(String disk) {
    return 'Apagar tudo em $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Isso apaga a instalação do Windows neste disco';

  @override
  String get confirmWindowsBootFiles =>
      'Este disco tem uma partição de sistema EFI a partir da qual um Windows noutro disco pode arrancar. Apagá-la pode impedir esse Windows de arrancar';

  @override
  String confirmPartition(String partition) {
    return 'Apagar a partição $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'Tenho à mão a chave de recuperação do BitLocker do Windows';

  @override
  String get notesTitle => 'É bom saber';

  @override
  String get noteBitlockerPresent =>
      'Tenha a sua chave de recuperação do BitLocker à mão. O Windows pede-a quando definições do firmware, como o Arranque Seguro, são alteradas.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'O Windows não vai aparecer no menu de arranque do $distro, porque o BitLocker só desbloqueia quando o firmware arranca o Windows diretamente. Arranque o Windows a partir do menu de arranque do computador.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Confirme que tem a chave de recuperação do BitLocker.';

  @override
  String get noteEraseNotConfirmed =>
      'Confirme que este disco pode ser apagado.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Confirme que o Windows deste disco pode ser apagado.';

  @override
  String get noteWindowsBootAtRisk =>
      'Um Windows noutro disco pode arrancar a partir da partição de sistema EFI deste disco. Apagar este disco pode impedir esse Windows de arrancar; confirme que concorda.';

  @override
  String get noteTargetMounted =>
      'O ambiente de trabalho abriu este disco. Será fechado antes de qualquer escrita.';

  @override
  String get noteBiosDualboot =>
      'Não é possível instalar ao lado do Windows com a BIOS tradicional deste computador.';

  @override
  String get noteTargetChanged =>
      'O disco já não é o que foi escolhido: outra unidade tem agora o seu nome. Examine os discos de novo.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Este disco é pequeno demais para o $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'Este disco usa uma tabela de partições MBR. Instalar ao lado do que já existe exige GPT.';

  @override
  String get noteExternalIsolated =>
      'Num disco externo só é possível instalar de forma independente, sem alterar este computador.';

  @override
  String get noteTargetInUse =>
      'Este disco está em uso pelo sistema em execução.';

  @override
  String noteOther(String detail) {
    return 'A instalação não pode continuar: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Algumas definições precisam de atenção: volte a “$page”.';
  }

  @override
  String get installButton => 'Instalar';

  @override
  String get eraseAndInstallButton => 'Apagar e instalar';

  @override
  String installingTitle(String distro) {
    return 'A instalar o $distro';
  }

  @override
  String get installingSubtitle =>
      'Isto demora algum tempo. Pode continuar a usar o computador, mas não o desligue.';

  @override
  String get phasePrepare => 'A preparar o disco';

  @override
  String get phaseCopy => 'A copiar o sistema';

  @override
  String get phaseMount => 'A preparar o sistema copiado';

  @override
  String get phaseConfigure => 'A configurar o idioma, o teclado e a sua conta';

  @override
  String get phaseExtras => 'A instalar o software adicional';

  @override
  String get phaseBootloader => 'A instalar o gestor de arranque';

  @override
  String get phaseVerify => 'A verificar as definições instaladas';

  @override
  String get phaseFinish => 'A verificar que os outros sistemas estão intactos';

  @override
  String get phaseHelper => 'A comunicar com os discos';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Faltam cerca de $minutes minutos',
      one: 'Falta cerca de $minutes minuto',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Falta menos de um minuto';

  @override
  String get estimating => 'A calcular o tempo restante…';

  @override
  String get cannotClose =>
      'O instalador não pode ser fechado durante a instalação.';

  @override
  String get slideDockTitle => 'Um dock que é seu';

  @override
  String get slideDockBody =>
      'O GDX Dock mantém as suas aplicações favoritas à mão. Fixe, reorganize ou desative-o em Extensões.';

  @override
  String get slideFlathubTitle => 'Milhares de aplicações do Flathub';

  @override
  String get slideFlathubBody =>
      'A aplicação Software instala a partir do Flathub, e cada aplicação corre na sua própria área isolada.';

  @override
  String get slidePackagesTitle => 'Software de outras distribuições';

  @override
  String get slidePackagesBody =>
      'Abre ficheiros .deb e .rpm. O que não se adequa ao sistema corre num contentor próprio.';

  @override
  String get slideUpdatesTitle => 'Atualizações que se podem desfazer';

  @override
  String get slideUpdatesBody =>
      'Cada atualização começa com um ponto de restauro, e uma atualização interrompida por uma falha de energia termina sozinha.';

  @override
  String get slideSafetyTitle => 'Seguro para o que já existe';

  @override
  String get slideSafetyBody =>
      'Durante a instalação, todos os outros discos ficam protegidos contra escrita, e no fim o instalador verifica que estão exatamente como antes.';

  @override
  String doneTitle(String distro) {
    return 'O $distro está instalado';
  }

  @override
  String get doneBody =>
      'Desligue o computador. Quando estiver desligado, retire o suporte de instalação (pen USB ou DVD). Depois ligue-o: o seu novo sistema arranca.';

  @override
  String get doneTpm =>
      'No primeiro arranque, a palavra-passe do disco é pedida mais uma vez. Depois disso, o TPM deste computador desbloqueia o sistema sozinho.';

  @override
  String get doneIsolatedBody =>
      'Desligue o computador. Quando estiver desligado, retire o suporte de instalação a partir do qual arrancou (pen USB ou DVD), mas não este disco. Para usar o novo sistema, arranque um computador a partir deste disco, escolhendo-o no menu de arranque do computador. Os discos internos deste computador não foram alterados.';

  @override
  String get doneVerified =>
      'Cada configuração foi verificada, e todos os outros discos estão exatamente como antes.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Continua ativado. No primeiro arranque autoriza o $distro uma única vez, com um código mostrado no fim.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Desativado. O $distro arranca sem ele. A última página diz o que fazer se um dia o ativar.';
  }

  @override
  String get secureBootTitle => 'Uma vez, no primeiro arranque';

  @override
  String secureBootQueued(String distro) {
    return 'O Secure Boot continua ativado, por isso o Windows arranca como antes. No primeiro arranque, um ecrã azul pede uma vez para registar a chave do $distro:';
  }

  @override
  String get secureBootStepKey =>
      'Quando aparecer “Press any key to perform MOK management”, prima uma tecla.';

  @override
  String get secureBootStepEnroll =>
      'Escolha “Enroll MOK”, depois “Continue” e “Yes”.';

  @override
  String get secureBootStepCode => 'Escreva este código e prima Enter:';

  @override
  String get secureBootStepReboot => 'Escolha “Reboot”.';

  @override
  String get secureBootWriteDown =>
      'Anote o código antes de desligar. Só é mostrado aqui.';

  @override
  String get secureBootMissed =>
      'Se o computador mostrar antes “Verification failed”, prima Enter e continue em “Enroll MOK”.';

  @override
  String get secureBootFromDisk =>
      'O Secure Boot está ativado. No primeiro arranque o computador mostra “Verification failed”. Prima Enter e depois:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Escolha “Enroll key from disk”, depois o disco e o ficheiro $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Escolha “Continue” e “Yes”, depois “Reboot”.';

  @override
  String secureBootIsolated(String file) {
    return 'Num computador com Secure Boot, este disco pede uma vez, no primeiro arranque, para registar a sua chave: depois de “Verification failed”, prima Enter, escolha “Enroll key from disk” e o ficheiro $file na raiz do disco.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'Em qualquer outro computador com Secure Boot, este disco pede uma vez, no primeiro arranque, para registar a sua chave: depois de “Verification failed”, prima Enter, escolha “Enroll key from disk” e o ficheiro $file na raiz do disco.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'Na lista do MokManager é a entrada chamada $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'O Secure Boot está desativado neste computador e o $distro arranca sem ele. Se um dia o ativar, o arranque seguinte mostra uma vez “Verification failed”: prima Enter, escolha “Enroll key from disk” e o ficheiro $file, depois “Continue” e “Yes”.';
  }

  @override
  String get shutDownNow => 'Desligar agora';

  @override
  String get keepExploring => 'Continuar a explorar';

  @override
  String get failedTitle => 'A instalação não foi concluída';

  @override
  String failedBody(String step) {
    return 'Parou neste passo: $step. Já nada está montado, e a proteção contra escrita dos outros discos foi retirada.';
  }

  @override
  String get failedHelperGone =>
      'A parte do instalador que trabalha com os discos parou inesperadamente.';

  @override
  String get failedDetails => 'O que aconteceu';

  @override
  String get showLog => 'Mostrar o registo';

  @override
  String get hideLog => 'Ocultar o registo';

  @override
  String logPath(String path) {
    return 'O registo completo está em $path.';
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

/// The translations for Portuguese, as used in Brazil (`pt_BR`).
class AppLocalizationsPtBr extends AppLocalizationsPt {
  AppLocalizationsPtBr() : super('pt_BR');

  @override
  String appTitle(String distro) {
    return 'Instalar o $distro';
  }

  @override
  String get sidebarSafe =>
      'Nada muda nos seus discos até você confirmar na última página.';

  @override
  String get tryLive => 'Experimentar o sistema live';

  @override
  String get tryLiveHint =>
      'Tudo o que você escolheu é mantido. O instalador no dock traz você de volta.';

  @override
  String get stepLanguage => 'Idioma';

  @override
  String get stepKeyboard => 'Teclado';

  @override
  String get stepTimezone => 'Fuso horário';

  @override
  String get stepDisk => 'Disco';

  @override
  String get stepEncryption => 'Criptografia';

  @override
  String get encryptionSubtitle =>
      'Escolha se os seus arquivos serão criptografados e como o sistema será aberto a cada inicialização.';

  @override
  String get stepSoftware => 'Programas';

  @override
  String get stepAccount => 'Conta';

  @override
  String get stepSummary => 'Resumo';

  @override
  String get stepInstall => 'Instalação';

  @override
  String get back => 'Voltar';

  @override
  String get next => 'Avançar';

  @override
  String get close => 'Fechar';

  @override
  String get retry => 'Tentar novamente';

  @override
  String get searchClear => 'Limpar a pesquisa';

  @override
  String get loadingTitle => 'Preparando…';

  @override
  String get loadingBody => 'Examinando os discos deste computador.';

  @override
  String get alreadyRunningTitle => 'O instalador já está em execução';

  @override
  String get alreadyRunningBody =>
      'Há uma instalação em andamento em outra janela. Um segundo instalador iria atrapalhá-la, por isso nenhum foi iniciado. Se você não encontrar essa janela, aguarde alguns minutos; se nada mudar, reinicie o computador.';

  @override
  String get helperFailedTitle => 'Não foi possível iniciar o instalador';

  @override
  String get helperFailedBody =>
      'A parte do instalador que trabalha com os discos não respondeu. Nada foi alterado neste computador.';

  @override
  String welcomeTitle(String distro) {
    return 'Boas-vindas ao $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Escolha o seu idioma. Ele vale para este instalador e para o sistema instalado.';

  @override
  String get languageSearchHint => 'Pesquisar idiomas';

  @override
  String languageNotTranslated(String language) {
    return 'Este instalador ainda não foi traduzido para $language, por isso aparece em inglês. O sistema instalado vai usar $language.';
  }

  @override
  String noMatch(String query) {
    return 'Nada corresponde a “$query”.';
  }

  @override
  String get keyboardTitle => 'Layout do teclado';

  @override
  String get keyboardSubtitle =>
      'Escolha o layout do seu teclado. Ele vale na hora, então você pode testá-lo abaixo.';

  @override
  String get keyboardSearchHint => 'Pesquisar layouts de teclado';

  @override
  String get keyboardVariants => 'Variantes';

  @override
  String get keyboardStandard => 'Padrão';

  @override
  String get keyboardTestLabel => 'Teste o seu teclado';

  @override
  String get keyboardTestHint =>
      'Digite algumas letras, números e caracteres especiais';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'O inglês (EUA) é adicionado ao lado de $layout, para que você possa digitar nomes de usuário e comandos. Alterne entre eles com Super+Espaço.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Para digitar em $language, o método de entrada $engine também é configurado. Alterne entre ele e o layout com Super+Espaço.';
  }

  @override
  String get timezoneTitle => 'Fuso horário';

  @override
  String get timezoneSubtitle =>
      'Escolha onde você está, para que o relógio mostre a hora certa.';

  @override
  String get timezoneSearchHint => 'Pesquisar cidades e países';

  @override
  String get timezoneUtc => 'Tempo Universal Coordenado';

  @override
  String get diskTitle => 'Disco de instalação';

  @override
  String diskSubtitle(String distro) {
    return 'Escolha onde o $distro será instalado.';
  }

  @override
  String get diskInternal => 'Interno';

  @override
  String get diskExternal => 'Externo';

  @override
  String get diskEmpty => 'Vazio';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows com BitLocker';

  @override
  String get diskData => 'Contém dados';

  @override
  String get diskLiveMedium => 'Esta é a mídia de instalação';

  @override
  String get diskInUse => 'Em uso pelo sistema em execução';

  @override
  String diskTooSmall(String size) {
    return 'Pequeno demais: são necessários pelo menos $size';
  }

  @override
  String get diskReadOnly => 'Protegido contra gravação';

  @override
  String get diskMbr =>
      'Tabela de partições MBR: o seu espaço livre não pode ser usado';

  @override
  String get diskMounted =>
      'Aberto na área de trabalho; será fechado antes da instalação';

  @override
  String get diskNoneTitle => 'Nenhum disco adequado foi encontrado';

  @override
  String diskNoneBody(String distro, String size) {
    return 'Não há neste computador nenhum disco em que o $distro possa ser instalado. Conecte um disco de pelo menos $size e procure novamente.';
  }

  @override
  String get diskRescan => 'Procurar novamente';

  @override
  String get methodTitle => 'Como este disco deve ser usado?';

  @override
  String get choiceIsolatedTitle => 'Usar este disco externo';

  @override
  String get choiceIsolatedEraseTitle => 'Apagar este disco externo e usá-lo';

  @override
  String get choiceIsolatedDetail =>
      'O sistema e o seu carregador de inicialização vão apenas para este disco. Os discos internos deste computador e as configurações do firmware não são alterados, e o disco também inicia em outros computadores.';

  @override
  String get choiceFreeSpaceTitle => 'Instalar ao lado do que já existe';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Usa os $size de espaço não alocado deste disco. Todas as partições existentes continuam como estão.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'Substituir $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Esta partição é apagada; todas as outras são mantidas.';
  }

  @override
  String get choiceUnknownContents => 'Conteúdo desconhecido';

  @override
  String get choiceExternalKept =>
      'Nada fora deste disco é alterado. Para iniciar o sistema, escolha este disco no menu de inicialização do computador; isso também funciona em outros computadores.';

  @override
  String get choiceExternalEsp =>
      'Também é criada ali uma pequena partição de sistema EFI, a partir da qual os computadores iniciam.';

  @override
  String get choiceEraseTitle => 'Apagar o disco inteiro';

  @override
  String choiceEraseDetail(String distro) {
    return 'Tudo o que há neste disco é removido, e o disco é usado para o $distro.';
  }

  @override
  String get choiceUseTitle => 'Usar o disco inteiro';

  @override
  String get choiceUseDetail => 'O disco está vazio e será usado por completo.';

  @override
  String makeRoomHint(String size) {
    return 'Para instalar ao lado do Windows, libere antes pelo menos $size: reduza a partição do Windows com o Gerenciamento de Disco do Windows e procure novamente.';
  }

  @override
  String get encryptTitle => 'Criptografar o sistema';

  @override
  String get encryptBody =>
      'Seus arquivos só poderão ser lidos com uma senha, pedida a cada inicialização. Eles continuam protegidos se o computador for perdido ou roubado.';

  @override
  String get encryptionNoneTitle => 'Não criptografar';

  @override
  String get encryptionNoneBody =>
      'Quem tiver o disco pode ler seus arquivos, por exemplo depois de tirá-lo do computador.';

  @override
  String get encryptionPasswordTitle => 'Com senha a cada inicialização';

  @override
  String get encryptNoRoom =>
      'Não há espaço aqui para um sistema criptografado: ele precisa de mais 2 GiB para uma partição de inicialização própria.';

  @override
  String get encryptPassword => 'Senha do disco';

  @override
  String get encryptRepeat => 'Repita a senha do disco';

  @override
  String get encryptWarning =>
      'Sem esta senha ninguém poderá ler os arquivos de novo, nem você. Anote-a e guarde-a em um lugar seguro.';

  @override
  String get passphraseGenerate =>
      'Criar uma senha de cinco palavras aleatórias';

  @override
  String get passphraseGenerateAgain => 'Criar outras cinco palavras';

  @override
  String get passphraseGenerateFailed =>
      'Não foi possível criar uma senha aqui. Digite uma sua.';

  @override
  String get passphraseGeneratedTitle => 'Cinco palavras escolhidas ao acaso';

  @override
  String get passphraseGeneratedBody =>
      'Agora elas são a senha do disco, exatamente como mostradas: cada palavra começa com maiúscula, com hifens entre elas e um dígito. Anote-as e guarde-as em um lugar seguro.';

  @override
  String get passphraseQrBody =>
      'Ou escaneie este código com um celular e guarde as palavras lá, por exemplo em um gerenciador de senhas. Se o leitor oferecer pesquisá-las na web, copie-as em vez disso.';

  @override
  String passphraseQrApps(String android) {
    return 'Um leitor de código aberto que não precisa de internet: $android para Android. A câmera de um iPhone também lê o código.';
  }

  @override
  String get passphraseQrLabel => 'Código QR das cinco palavras';

  @override
  String get tpmUnlockTitle => 'Desbloquear com o TPM deste computador';

  @override
  String get tpmUnlockBody =>
      'O sistema passa a iniciar sem a senha, enquanto o Secure Boot continuar ativado e nada mudar na inicialização. A senha volta a ser pedida se o disco for para outro computador ou se algo mudar na inicialização. Quem estiver com o computador chega até o login: dê uma boa senha à sua conta.';

  @override
  String get tpmUnlockExternal =>
      'Em um disco externo, só um computador por vez o abre assim: em outro, a senha é pedida e, a partir daí, é esse computador que o abre.';

  @override
  String get tpmUnlockAutologin => 'O login automático continua desativado.';

  @override
  String get errorPassphraseEmpty => 'Digite uma senha para o disco.';

  @override
  String errorPassphraseShort(int count) {
    return 'Use pelo menos $count caracteres.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Use apenas letras latinas, números e símbolos: na inicialização, o teclado digita letras latinas.';

  @override
  String get errorPassphraseInvalid =>
      'A senha contém caracteres que não podem ser digitados.';

  @override
  String get errorPassphraseMismatch => 'As duas senhas não são iguais.';

  @override
  String get summaryEncryption => 'Criptografia';

  @override
  String get summaryEncryptionOn =>
      'Ativada: a senha do disco é pedida a cada inicialização';

  @override
  String get summaryEncryptionTpm =>
      'Ativada: desbloqueada pelo TPM deste computador; a senha só é pedida uma vez, na primeira inicialização';

  @override
  String get recommended => 'Recomendado';

  @override
  String choiceShrinkTitle(String name) {
    return 'Instalar ao lado de $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name mantém todos os arquivos e fica menor; o $distro recebe o espaço liberado. Mova a linha para dividir o espaço.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name fica com $size';
  }

  @override
  String shareNew(String distro, String size) {
    return 'O $distro recebe $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Sugestão: metade para cada um, desde que $name fique com espaço para crescer.';
  }

  @override
  String get shareUseSuggested => 'Usar a sugestão';

  @override
  String shareSlider(String name, String distro) {
    return 'Espaço para $name e para o $distro';
  }

  @override
  String sizeFree(String size) {
    return 'Ficam livres $size';
  }

  @override
  String sizeSlider(String distro) {
    return 'Espaço para o $distro';
  }

  @override
  String get sizeUseAll => 'Usar tudo';

  @override
  String get sizeHint =>
      'O resto fica livre, para uma partição sua mais tarde.';

  @override
  String confirmBackup(String partition) {
    return 'Meus arquivos importantes em $partition têm backup';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'O Windows em $partition não foi desligado por completo (hibernação ou inicialização rápida) e não pode ser reduzido agora. Inicie o Windows, desative a inicialização rápida, desligue-o e procure de novo.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'O Windows quer verificar $partition primeiro. Inicie o Windows duas vezes e procure de novo.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition está cheia demais para dar espaço ao $distro.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition não pode ser reduzida.';
  }

  @override
  String a11yDisk(String parts) {
    return 'O disco do começo ao fim: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, fica como está';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, novo';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Etapa $number de $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Etapa $number de $count: $title, concluída';
  }

  @override
  String get slidesPause => 'Pausar as imagens';

  @override
  String get slidesPlay => 'Reproduzir as imagens';

  @override
  String get diskNow => 'Agora';

  @override
  String get diskAfter => 'Depois da instalação';

  @override
  String get segFree => 'Espaço livre';

  @override
  String get segEsp => 'Partição de sistema EFI';

  @override
  String get segMsr => 'Reservada da Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Recuperação do Windows';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Swap';

  @override
  String get segData => 'Dados';

  @override
  String get segUnknown => 'Desconhecido';

  @override
  String get segNewEsp => 'Nova partição de sistema EFI';

  @override
  String get softwareTitle => 'Programas adicionais';

  @override
  String get softwareSubtitle =>
      'Instalados a partir desta mídia, sem conexão com a internet. Estes componentes não são de código aberto ou são protegidos por patentes.';

  @override
  String get extraMultimediaTitle => 'Formatos de mídia adicionais';

  @override
  String get extraMultimediaBody =>
      'Reproduz H.264, H.265 e outros formatos de vídeo patenteados no reprodutor de vídeo embutido, e abre arquivos RAR. Se esses formatos podem ser usados sem licença depende de onde você mora.';

  @override
  String get extraNvidiaCurrentTitle => 'Driver gráfico da NVIDIA';

  @override
  String get extraNvidiaCurrentBody =>
      'O driver próprio da NVIDIA. Ele não é de código aberto.';

  @override
  String get extraNvidia580Title => 'Driver gráfico da NVIDIA (série 580)';

  @override
  String get extraNvidia580Body =>
      'O driver próprio da NVIDIA na última série compatível com esta placa de vídeo mais antiga. Ele não é de código aberto.';

  @override
  String driverDetected(String device) {
    return '$device: encontrada neste computador.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: esta placa não está na lista de placas compatíveis da NVIDIA, por isso é usado o driver de código aberto.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: a NVIDIA só oferece suporte a esta placa na série de drivers $series, que não está incluída, por isso é usado o driver de código aberto.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: o driver adequado não está nesta mídia de instalação, por isso é usado o driver de código aberto.';
  }

  @override
  String get accountTitle => 'Sua conta';

  @override
  String get accountSubtitle =>
      'Esta conta é de administrador: ela pode instalar programas e alterar configurações, confirmando com a sua senha.';

  @override
  String get fullNameLabel => 'Nome completo';

  @override
  String get usernameLabel => 'Nome de usuário';

  @override
  String get usernameHelp => 'Para entrar e para a sua pasta pessoal.';

  @override
  String get hostnameLabel => 'Nome do computador';

  @override
  String get hostnameHelp =>
      'Como este computador aparece para outros na rede.';

  @override
  String get passwordLabel => 'Senha';

  @override
  String get passwordRepeatLabel => 'Repita a senha';

  @override
  String get passwordShow => 'Mostrar a senha';

  @override
  String get passwordHide => 'Ocultar a senha';

  @override
  String get passwordWeak => 'Fraca';

  @override
  String get passwordFair => 'Razoável';

  @override
  String get passwordGood => 'Boa';

  @override
  String get passwordStrong => 'Forte';

  @override
  String get passwordWeakHint =>
      'Uma senha mais longa, ou com números e símbolos, é mais difícil de adivinhar.';

  @override
  String get capsLockOn => 'O Caps Lock está ativado.';

  @override
  String typingWith(String layout) {
    return 'Você está digitando com $layout.';
  }

  @override
  String get autologinLabel => 'Entrar automaticamente';

  @override
  String get autologinHelp =>
      'Abre a área de trabalho sem pedir a senha. Qualquer pessoa com acesso a este computador poderá usá-lo.';

  @override
  String get autologinTpmOff =>
      'Desativado enquanto o TPM desbloquear o disco: caso contrário, qualquer pessoa que ligasse o computador chegaria aos seus arquivos.';

  @override
  String get errorUsernameEmpty => 'Digite um nome de usuário.';

  @override
  String get errorUsernameInvalid =>
      'Comece com uma letra minúscula e use apenas minúsculas, números, “-” e “_”, no máximo 32.';

  @override
  String get errorUsernameTaken =>
      'Este nome já é usado pelo sistema. Escolha outro.';

  @override
  String get errorHostnameInvalid =>
      'Use minúsculas, números e “-”, no máximo 63, sem “-” no início ou no fim.';

  @override
  String get errorFullnameInvalid =>
      'O nome completo não pode conter “:” nem “,”.';

  @override
  String get errorPasswordEmpty => 'Digite uma senha.';

  @override
  String get errorPasswordMismatch => 'As senhas não coincidem.';

  @override
  String get summaryTitle => 'Pronto para instalar';

  @override
  String get summarySubtitle =>
      'Confira tudo mais uma vez. Nada foi alterado ainda.';

  @override
  String get summaryRegion => 'Idioma e região';

  @override
  String get summaryLanguage => 'Idioma';

  @override
  String get summaryKeyboard => 'Teclado';

  @override
  String get summaryTimezone => 'Fuso horário';

  @override
  String get summaryAccount => 'Conta';

  @override
  String get summaryUser => 'Usuário';

  @override
  String get summaryComputer => 'Nome do computador';

  @override
  String get summaryAutologin => 'Entrada automática';

  @override
  String get on => 'Ativada';

  @override
  String get off => 'Desativada';

  @override
  String get summaryDisk => 'Disco';

  @override
  String get summarySoftware => 'Programas adicionais';

  @override
  String get summaryNoSoftware => 'Nenhum';

  @override
  String get change => 'Alterar';

  @override
  String get untouchedTitle => 'O que fica intacto';

  @override
  String untouchedDisk(String disk) {
    return '$disk: protegido contra gravação durante a instalação';
  }

  @override
  String get untouchedFirmware =>
      'As entradas de inicialização no firmware deste computador: não alteradas';

  @override
  String untouchedPartitions(String partitions) {
    return 'Mantidas neste disco: $partitions';
  }

  @override
  String get untouchedNothing => 'Não há outro disco neste computador.';

  @override
  String get confirmTitle => 'Confirme';

  @override
  String confirmErase(String disk) {
    return 'Apagar tudo em $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Isso apaga a instalação do Windows neste disco';

  @override
  String get confirmWindowsBootFiles =>
      'Este disco tem uma partição de sistema EFI a partir da qual um Windows em outro disco pode iniciar. Apagá-la pode impedir esse Windows de iniciar';

  @override
  String confirmPartition(String partition) {
    return 'Apagar a partição $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'Tenho à mão a chave de recuperação do BitLocker do Windows';

  @override
  String get notesTitle => 'É bom saber';

  @override
  String get noteBitlockerPresent =>
      'Tenha a sua chave de recuperação do BitLocker à mão. O Windows pede por ela quando configurações do firmware, como a Inicialização Segura, são alteradas.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'O Windows não vai aparecer no menu de inicialização do $distro, porque o BitLocker só desbloqueia quando o firmware inicia o Windows diretamente. Inicie o Windows pelo menu de inicialização do seu computador.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Confirme que você tem a chave de recuperação do BitLocker.';

  @override
  String get noteEraseNotConfirmed =>
      'Confirme que este disco pode ser apagado.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Confirme que o Windows deste disco pode ser apagado.';

  @override
  String get noteWindowsBootAtRisk =>
      'Um Windows em outro disco pode iniciar a partir da partição de sistema EFI deste disco. Apagar este disco pode impedir esse Windows de iniciar; confirme que está tudo bem.';

  @override
  String get noteTargetMounted =>
      'A área de trabalho abriu este disco. Ele será fechado antes de qualquer gravação.';

  @override
  String get noteBiosDualboot =>
      'Não é possível instalar ao lado do Windows com a BIOS tradicional deste computador.';

  @override
  String get noteTargetChanged =>
      'O disco não é mais o que foi escolhido: outra unidade agora tem o nome dele. Examine os discos novamente.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Este disco é pequeno demais para o $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'Este disco usa uma tabela de partições MBR. Instalar ao lado do que já existe exige GPT.';

  @override
  String get noteExternalIsolated =>
      'Em um disco externo só é possível instalar de forma independente, sem alterar este computador.';

  @override
  String get noteTargetInUse =>
      'Este disco está em uso pelo sistema em execução.';

  @override
  String noteOther(String detail) {
    return 'A instalação não pode continuar: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Algumas configurações precisam de atenção: volte para “$page”.';
  }

  @override
  String get installButton => 'Instalar';

  @override
  String get eraseAndInstallButton => 'Apagar e instalar';

  @override
  String installingTitle(String distro) {
    return 'Instalando o $distro';
  }

  @override
  String get installingSubtitle =>
      'Isso leva um tempo. Você pode continuar usando o computador, mas não o desligue.';

  @override
  String get phasePrepare => 'Preparando o disco';

  @override
  String get phaseCopy => 'Copiando o sistema';

  @override
  String get phaseMount => 'Preparando o sistema copiado';

  @override
  String get phaseConfigure => 'Configurando o idioma, o teclado e a sua conta';

  @override
  String get phaseExtras => 'Instalando os programas adicionais';

  @override
  String get phaseBootloader => 'Instalando o carregador de inicialização';

  @override
  String get phaseVerify => 'Verificando as configurações instaladas';

  @override
  String get phaseFinish => 'Verificando que os outros sistemas estão intactos';

  @override
  String get phaseHelper => 'Comunicando com os discos';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Faltam cerca de $minutes minutos',
      one: 'Falta cerca de $minutes minuto',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Falta menos de um minuto';

  @override
  String get estimating => 'Calculando o tempo restante…';

  @override
  String get cannotClose =>
      'O instalador não pode ser fechado durante a instalação.';

  @override
  String get slideDockTitle => 'Um dock que é seu';

  @override
  String get slideDockBody =>
      'O GDX Dock deixa os seus aplicativos favoritos à mão. Fixe, reorganize ou desative-o em Extensões.';

  @override
  String get slideFlathubTitle => 'Milhares de aplicativos do Flathub';

  @override
  String get slideFlathubBody =>
      'O aplicativo Programas instala a partir do Flathub, e cada aplicativo roda na sua própria área isolada.';

  @override
  String get slidePackagesTitle => 'Programas de outras distribuições';

  @override
  String get slidePackagesBody =>
      'Abre arquivos .deb e .rpm. O que não se encaixa no sistema roda em um contêiner próprio.';

  @override
  String get slideUpdatesTitle => 'Atualizações que podem ser desfeitas';

  @override
  String get slideUpdatesBody =>
      'Cada atualização começa com um ponto de restauração, e uma atualização interrompida por falta de energia termina sozinha.';

  @override
  String get slideSafetyTitle => 'Seguro para o que já existe';

  @override
  String get slideSafetyBody =>
      'Durante a instalação, todos os outros discos ficam protegidos contra gravação, e depois o instalador verifica se estão exatamente como antes.';

  @override
  String doneTitle(String distro) {
    return 'O $distro está instalado';
  }

  @override
  String get doneBody =>
      'Desligue o computador. Quando ele estiver desligado, remova a mídia de instalação (pendrive ou DVD). Depois ligue-o: o seu novo sistema será iniciado.';

  @override
  String get doneTpm =>
      'Na primeira inicialização, a senha do disco é pedida mais uma vez. Depois disso, o TPM deste computador desbloqueia o sistema sozinho.';

  @override
  String get doneIsolatedBody =>
      'Desligue o computador. Quando ele estiver desligado, remova a mídia de instalação a partir da qual você o iniciou (pendrive ou DVD), mas não este disco. Para usar o novo sistema, inicie um computador a partir deste disco, escolhendo-o no menu de inicialização do computador. Os discos internos deste computador não foram alterados.';

  @override
  String get doneVerified =>
      'Cada configuração foi verificada, e todos os outros discos estão exatamente como antes.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Continua ativado. Na primeira inicialização você autoriza o $distro uma única vez, com um código mostrado no final.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Desativado. O $distro inicia sem ele. A última página diz o que fazer se um dia você ativá-lo.';
  }

  @override
  String get secureBootTitle => 'Uma vez, na primeira inicialização';

  @override
  String secureBootQueued(String distro) {
    return 'O Secure Boot continua ativado, então o Windows inicia como antes. Na primeira inicialização, uma tela azul pede uma vez para registrar a chave do $distro:';
  }

  @override
  String get secureBootStepKey =>
      'Quando aparecer “Press any key to perform MOK management”, pressione uma tecla.';

  @override
  String get secureBootStepEnroll =>
      'Escolha “Enroll MOK”, depois “Continue” e “Yes”.';

  @override
  String get secureBootStepCode => 'Digite este código e pressione Enter:';

  @override
  String get secureBootStepReboot => 'Escolha “Reboot”.';

  @override
  String get secureBootWriteDown =>
      'Anote o código antes de desligar. Ele só é mostrado aqui.';

  @override
  String get secureBootMissed =>
      'Se o computador mostrar “Verification failed” em vez disso, pressione Enter e continue em “Enroll MOK”.';

  @override
  String get secureBootFromDisk =>
      'O Secure Boot está ativado. Na primeira inicialização o computador mostra “Verification failed”. Pressione Enter e depois:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Escolha “Enroll key from disk”, depois o disco e o arquivo $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Escolha “Continue” e “Yes”, depois “Reboot”.';

  @override
  String secureBootIsolated(String file) {
    return 'Em um computador com Secure Boot, este disco pede uma vez, na primeira inicialização, para registrar a chave dele: depois de “Verification failed”, pressione Enter, escolha “Enroll key from disk” e o arquivo $file na raiz do disco.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'Em qualquer outro computador com Secure Boot, este disco pede uma vez, na primeira inicialização, para registrar a chave dele: depois de “Verification failed”, pressione Enter, escolha “Enroll key from disk” e o arquivo $file na raiz do disco.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'Na lista do MokManager é a entrada chamada $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'O Secure Boot está desativado neste computador, e o $distro inicia sem ele. Se um dia você ativá-lo, a próxima inicialização mostrará uma vez “Verification failed”: pressione Enter, escolha “Enroll key from disk” e o arquivo $file, depois “Continue” e “Yes”.';
  }

  @override
  String get shutDownNow => 'Desligar agora';

  @override
  String get keepExploring => 'Continuar explorando';

  @override
  String get failedTitle => 'A instalação não foi concluída';

  @override
  String failedBody(String step) {
    return 'Ela parou nesta etapa: $step. Nada mais está montado, e a proteção contra gravação dos outros discos foi removida.';
  }

  @override
  String get failedHelperGone =>
      'A parte do instalador que trabalha com os discos parou inesperadamente.';

  @override
  String get failedDetails => 'O que aconteceu';

  @override
  String get showLog => 'Mostrar o registro';

  @override
  String get hideLog => 'Ocultar o registro';

  @override
  String logPath(String path) {
    return 'O registro completo está em $path.';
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
