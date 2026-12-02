// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Spanish Castilian (`es`).
class AppLocalizationsEs extends AppLocalizations {
  AppLocalizationsEs([String locale = 'es']) : super(locale);

  @override
  String appTitle(String distro) {
    return 'Instalar $distro';
  }

  @override
  String get sidebarSafe =>
      'Nada cambia en sus discos hasta que confirme en la última página.';

  @override
  String get tryLive => 'Probar el sistema en vivo';

  @override
  String get tryLiveHint =>
      'Todo lo elegido se conserva. El instalador del dock le devuelve aquí.';

  @override
  String get stepLanguage => 'Idioma';

  @override
  String get stepKeyboard => 'Teclado';

  @override
  String get stepTimezone => 'Zona horaria';

  @override
  String get stepDisk => 'Disco';

  @override
  String get stepEncryption => 'Cifrado';

  @override
  String get encryptionSubtitle =>
      'Elija si sus archivos se cifran y cómo se abre el sistema en cada arranque.';

  @override
  String get stepSoftware => 'Software';

  @override
  String get stepAccount => 'Cuenta';

  @override
  String get stepSummary => 'Resumen';

  @override
  String get stepInstall => 'Instalación';

  @override
  String get back => 'Atrás';

  @override
  String get next => 'Siguiente';

  @override
  String get close => 'Cerrar';

  @override
  String get retry => 'Reintentar';

  @override
  String get searchClear => 'Borrar la búsqueda';

  @override
  String get loadingTitle => 'Preparándose…';

  @override
  String get loadingBody => 'Examinando los discos de este equipo.';

  @override
  String get alreadyRunningTitle => 'El instalador ya está en marcha';

  @override
  String get alreadyRunningBody =>
      'Hay una instalación en curso en otra ventana. Un segundo instalador la estorbaría, así que no se ha iniciado. Si no encuentra esa ventana, espere unos minutos; si nada cambia, reinicie el equipo.';

  @override
  String get helperFailedTitle => 'No se pudo iniciar el instalador';

  @override
  String get helperFailedBody =>
      'La parte del instalador que trabaja con los discos no respondió. No se ha cambiado nada en este equipo.';

  @override
  String welcomeTitle(String distro) {
    return 'Bienvenido a $distro';
  }

  @override
  String get welcomeSubtitle =>
      'Elija su idioma. Se usa para este instalador y para el sistema instalado.';

  @override
  String get languageSearchHint => 'Buscar idiomas';

  @override
  String languageNotTranslated(String language) {
    return 'Este instalador aún no está traducido al $language, por eso se muestra en inglés. El sistema instalado usará el $language.';
  }

  @override
  String noMatch(String query) {
    return 'Nada coincide con «$query».';
  }

  @override
  String get keyboardTitle => 'Distribución del teclado';

  @override
  String get keyboardSubtitle =>
      'Elija la distribución de su teclado. Se aplica al momento, así que puede probarla abajo.';

  @override
  String get keyboardSearchHint => 'Buscar distribuciones de teclado';

  @override
  String get keyboardVariants => 'Variantes';

  @override
  String get keyboardStandard => 'Estándar';

  @override
  String get keyboardTestLabel => 'Pruebe su teclado';

  @override
  String get keyboardTestHint =>
      'Escriba algunas letras, números y caracteres especiales';

  @override
  String keyboardLatinCompanion(String layout) {
    return 'Se añade inglés (EE. UU.) junto a $layout para que pueda escribir nombres de usuario y órdenes. Cambie entre ellas con Súper+Espacio.';
  }

  @override
  String keyboardInputMethod(String language, String engine) {
    return 'Para escribir en $language, también se configura el método de entrada $engine. Cambie entre él y la distribución con Súper+Espacio.';
  }

  @override
  String get timezoneTitle => 'Zona horaria';

  @override
  String get timezoneSubtitle =>
      'Elija dónde se encuentra para que el reloj muestre la hora correcta.';

  @override
  String get timezoneSearchHint => 'Buscar ciudades y países';

  @override
  String get timezoneUtc => 'Tiempo universal coordinado';

  @override
  String get diskTitle => 'Disco de instalación';

  @override
  String diskSubtitle(String distro) {
    return 'Elija dónde se instalará $distro.';
  }

  @override
  String get diskInternal => 'Interno';

  @override
  String get diskExternal => 'Externo';

  @override
  String get diskEmpty => 'Vacío';

  @override
  String get diskWindows => 'Windows';

  @override
  String get diskBitlocker => 'Windows con BitLocker';

  @override
  String get diskData => 'Contiene datos';

  @override
  String get diskLiveMedium => 'Es el medio de instalación';

  @override
  String get diskInUse => 'En uso por el sistema en ejecución';

  @override
  String diskTooSmall(String size) {
    return 'Demasiado pequeño: se necesitan al menos $size';
  }

  @override
  String get diskReadOnly => 'Protegido contra escritura';

  @override
  String get diskMbr =>
      'Tabla de particiones MBR: su espacio libre no se puede usar';

  @override
  String get diskMounted =>
      'Abierto en el escritorio; se cerrará antes de instalar';

  @override
  String get diskNoneTitle => 'No se encontró ningún disco adecuado';

  @override
  String diskNoneBody(String distro, String size) {
    return 'Este equipo no tiene ningún disco en el que se pueda instalar $distro. Conecte un disco de al menos $size y vuelva a buscar.';
  }

  @override
  String get diskRescan => 'Volver a buscar';

  @override
  String get methodTitle => '¿Cómo se debe usar este disco?';

  @override
  String get choiceIsolatedTitle => 'Usar este disco externo';

  @override
  String get choiceIsolatedEraseTitle => 'Borrar este disco externo y usarlo';

  @override
  String get choiceIsolatedDetail =>
      'El sistema y su cargador de arranque van solo a este disco. Los discos internos de este equipo y la configuración de su firmware no cambian, y el disco también arranca en otros equipos.';

  @override
  String get choiceFreeSpaceTitle => 'Instalar junto a lo que ya hay';

  @override
  String choiceFreeSpaceDetail(String size) {
    return 'Usa los $size de espacio sin asignar de este disco. Todas las particiones existentes se quedan como están.';
  }

  @override
  String choiceReplaceTitle(String partition) {
    return 'Reemplazar $partition';
  }

  @override
  String choiceReplaceDetail(String contents, String size) {
    return '$contents, $size. Esta partición se borra; todas las demás se conservan.';
  }

  @override
  String get choiceUnknownContents => 'Contenido desconocido';

  @override
  String get choiceExternalKept =>
      'No se cambia nada fuera de este disco. Para arrancar el sistema, elige este disco en el menú de arranque del ordenador; también funciona en otros ordenadores.';

  @override
  String get choiceExternalEsp =>
      'Además se crea ahí una pequeña partición de sistema EFI, desde la que arrancan los ordenadores.';

  @override
  String get choiceEraseTitle => 'Borrar todo el disco';

  @override
  String choiceEraseDetail(String distro) {
    return 'Se elimina todo lo que hay en este disco y se usa para $distro.';
  }

  @override
  String get choiceUseTitle => 'Usar todo el disco';

  @override
  String get choiceUseDetail => 'El disco está vacío y se usará por completo.';

  @override
  String makeRoomHint(String size) {
    return 'Para instalar junto a Windows, libere primero al menos $size: reduzca la partición de Windows con la Administración de discos de Windows y vuelva a buscar.';
  }

  @override
  String get encryptTitle => 'Cifrar el sistema';

  @override
  String get encryptBody =>
      'Así tus archivos solo se pueden leer con una contraseña, que se pide en cada arranque. Siguen protegidos si pierdes el ordenador o te lo roban.';

  @override
  String get encryptionNoneTitle => 'No cifrar';

  @override
  String get encryptionNoneBody =>
      'Quien tenga el disco puede leer tus archivos, por ejemplo tras sacarlo del ordenador.';

  @override
  String get encryptionPasswordTitle => 'Con contraseña en cada arranque';

  @override
  String get encryptNoRoom =>
      'Aquí no hay espacio para un sistema cifrado: necesita 2 GiB más para una partición de arranque propia.';

  @override
  String get encryptPassword => 'Contraseña del disco';

  @override
  String get encryptRepeat => 'Repite la contraseña del disco';

  @override
  String get encryptWarning =>
      'Sin esta contraseña nadie podrá volver a leer los archivos, ni siquiera tú. Apúntala y guárdala en un lugar seguro.';

  @override
  String get passphraseGenerate =>
      'Crear una contraseña de cinco palabras al azar';

  @override
  String get passphraseGenerateAgain => 'Crear otras cinco palabras';

  @override
  String get passphraseGenerateFailed =>
      'Aquí no se pudo crear una contraseña. Escribe una propia.';

  @override
  String get passphraseGeneratedTitle => 'Cinco palabras elegidas al azar';

  @override
  String get passphraseGeneratedBody =>
      'Ahora son la contraseña del disco, tal como se muestran: cada palabra empieza con mayúscula, con guiones entre ellas y una cifra. Apúntalas y guárdalas en un lugar seguro.';

  @override
  String get passphraseQrBody =>
      'O escanea este código con un teléfono y guarda allí las palabras, por ejemplo en un gestor de contraseñas. Si el escáner ofrece buscarlas en la web, cópialas en su lugar.';

  @override
  String passphraseQrApps(String android) {
    return 'Un escáner de código abierto que no necesita internet: $android para Android. La cámara de un iPhone también lee el código.';
  }

  @override
  String get passphraseQrLabel => 'Código QR de las cinco palabras';

  @override
  String get tpmUnlockTitle => 'Desbloquear con el TPM de este ordenador';

  @override
  String get tpmUnlockBody =>
      'El sistema arrancará entonces sin la contraseña, mientras Secure Boot siga activado y no cambie nada en el arranque. La contraseña se vuelve a pedir si el disco pasa a otro ordenador o si cambia algo en el arranque. Quien tenga el ordenador llega hasta el inicio de sesión: pon una buena contraseña a tu cuenta.';

  @override
  String get tpmUnlockExternal =>
      'En un disco externo, solo un ordenador a la vez lo abre así: en otro se pide la contraseña, y desde entonces es ese ordenador el que lo abre.';

  @override
  String get tpmUnlockAutologin =>
      'El inicio de sesión automático queda desactivado.';

  @override
  String get errorPassphraseEmpty => 'Escribe una contraseña para el disco.';

  @override
  String errorPassphraseShort(int count) {
    return 'Usa al menos $count caracteres.';
  }

  @override
  String get errorPassphraseNotLatin =>
      'Usa solo letras latinas, cifras y símbolos: al arrancar, el teclado escribe letras latinas.';

  @override
  String get errorPassphraseInvalid =>
      'La contraseña contiene caracteres que no se pueden escribir.';

  @override
  String get errorPassphraseMismatch => 'Las dos contraseñas no coinciden.';

  @override
  String get summaryEncryption => 'Cifrado';

  @override
  String get summaryEncryptionOn =>
      'Activado: la contraseña del disco se pide en cada arranque';

  @override
  String get summaryEncryptionTpm =>
      'Activado: lo desbloquea el TPM de este ordenador; la contraseña solo se pide una vez, en el primer arranque';

  @override
  String get recommended => 'Recomendado';

  @override
  String choiceShrinkTitle(String name) {
    return 'Instalar junto a $name';
  }

  @override
  String choiceShrinkDetail(String name, String distro) {
    return '$name conserva todos sus archivos y se hace más pequeño; $distro recibe el espacio que deja libre. Mueve la línea para repartir el espacio.';
  }

  @override
  String shareKeep(String name, String size) {
    return '$name conserva $size';
  }

  @override
  String shareNew(String distro, String size) {
    return '$distro recibe $size';
  }

  @override
  String shareSuggested(String name) {
    return 'Sugerencia: mitad y mitad, mientras $name conserve espacio para crecer.';
  }

  @override
  String get shareUseSuggested => 'Usar la sugerencia';

  @override
  String shareSlider(String name, String distro) {
    return 'Espacio para $name y para $distro';
  }

  @override
  String sizeFree(String size) {
    return 'Quedan libres $size';
  }

  @override
  String sizeSlider(String distro) {
    return 'Espacio para $distro';
  }

  @override
  String get sizeUseAll => 'Usar todo';

  @override
  String get sizeHint =>
      'El resto queda libre, para una partición propia más adelante.';

  @override
  String confirmBackup(String partition) {
    return 'Mis archivos importantes de $partition tienen copia de seguridad';
  }

  @override
  String shrinkHibernated(String partition) {
    return 'Windows en $partition no se apagó del todo (hibernación o inicio rápido) y ahora no se puede reducir. Inicia Windows, desactiva el inicio rápido, apágalo y vuelve a buscar.';
  }

  @override
  String shrinkNeedsCheck(String partition) {
    return 'Windows quiere comprobar $partition primero. Inicia Windows dos veces y vuelve a buscar.';
  }

  @override
  String shrinkNoRoom(String partition, String distro) {
    return '$partition está demasiado lleno para dejar sitio a $distro.';
  }

  @override
  String shrinkUnreadable(String partition) {
    return '$partition no se puede reducir.';
  }

  @override
  String a11yDisk(String parts) {
    return 'El disco de principio a fin: $parts';
  }

  @override
  String a11yPart(String name, String size) {
    return '$name, $size';
  }

  @override
  String a11yPartKept(String name, String size) {
    return '$name, $size, se queda como está';
  }

  @override
  String a11yPartNew(String name, String size) {
    return '$name, $size, nuevo';
  }

  @override
  String a11yStep(int number, int count, String title) {
    return 'Paso $number de $count: $title';
  }

  @override
  String a11yStepDone(int number, int count, String title) {
    return 'Paso $number de $count: $title, hecho';
  }

  @override
  String get slidesPause => 'Pausar las imágenes';

  @override
  String get slidesPlay => 'Reproducir las imágenes';

  @override
  String get diskNow => 'Ahora';

  @override
  String get diskAfter => 'Después de la instalación';

  @override
  String get segFree => 'Espacio libre';

  @override
  String get segEsp => 'Partición del sistema EFI';

  @override
  String get segMsr => 'Reservada de Microsoft';

  @override
  String get segWindows => 'Windows';

  @override
  String get segBitlocker => 'Windows (BitLocker)';

  @override
  String get segRecovery => 'Recuperación de Windows';

  @override
  String get segLinux => 'Linux';

  @override
  String get segSwap => 'Intercambio';

  @override
  String get segData => 'Datos';

  @override
  String get segUnknown => 'Desconocido';

  @override
  String get segNewEsp => 'Nueva partición del sistema EFI';

  @override
  String get softwareTitle => 'Software adicional';

  @override
  String get softwareSubtitle =>
      'Se instala desde este medio, sin conexión a Internet. Estos componentes no son de código abierto o están cubiertos por patentes.';

  @override
  String get extraMultimediaTitle => 'Formatos multimedia adicionales';

  @override
  String get extraMultimediaBody =>
      'Reproduce H.264, H.265 y otros formatos de vídeo con patentes en el reproductor integrado, y abre archivos RAR. Si se pueden usar sin licencia depende de dónde viva.';

  @override
  String get extraNvidiaCurrentTitle => 'Controlador gráfico de NVIDIA';

  @override
  String get extraNvidiaCurrentBody =>
      'El controlador propio de NVIDIA. No es de código abierto.';

  @override
  String get extraNvidia580Title => 'Controlador gráfico de NVIDIA (serie 580)';

  @override
  String get extraNvidia580Body =>
      'El controlador propio de NVIDIA en la última serie compatible con esta tarjeta gráfica más antigua. No es de código abierto.';

  @override
  String driverDetected(String device) {
    return '$device: detectada en este equipo.';
  }

  @override
  String driverUnsupported(String device) {
    return '$device: esta tarjeta no figura en la lista de tarjetas compatibles de NVIDIA, así que se usa el controlador de código abierto.';
  }

  @override
  String driverLegacy(String device, String series) {
    return '$device: NVIDIA solo admite esta tarjeta en su serie de controladores $series, que no se incluye, así que se usa el controlador de código abierto.';
  }

  @override
  String driverNotOnMedium(String device) {
    return '$device: el controlador adecuado no está en este medio de instalación, así que se usa el controlador de código abierto.';
  }

  @override
  String get accountTitle => 'Su cuenta';

  @override
  String get accountSubtitle =>
      'Esta cuenta es de administrador: puede instalar software y cambiar la configuración, confirmándolo con su contraseña.';

  @override
  String get fullNameLabel => 'Nombre completo';

  @override
  String get usernameLabel => 'Nombre de usuario';

  @override
  String get usernameHelp => 'Para iniciar sesión y para su carpeta personal.';

  @override
  String get hostnameLabel => 'Nombre del equipo';

  @override
  String get hostnameHelp => 'Cómo aparece este equipo para otros en la red.';

  @override
  String get passwordLabel => 'Contraseña';

  @override
  String get passwordRepeatLabel => 'Repita la contraseña';

  @override
  String get passwordShow => 'Mostrar la contraseña';

  @override
  String get passwordHide => 'Ocultar la contraseña';

  @override
  String get passwordWeak => 'Débil';

  @override
  String get passwordFair => 'Aceptable';

  @override
  String get passwordGood => 'Buena';

  @override
  String get passwordStrong => 'Fuerte';

  @override
  String get passwordWeakHint =>
      'Una contraseña más larga, o con números y símbolos, es más difícil de adivinar.';

  @override
  String get capsLockOn => 'Bloq Mayús está activado.';

  @override
  String typingWith(String layout) {
    return 'Está escribiendo con $layout.';
  }

  @override
  String get autologinLabel => 'Iniciar sesión automáticamente';

  @override
  String get autologinHelp =>
      'Abre el escritorio sin pedir la contraseña. Cualquiera con acceso a este equipo podrá usarlo.';

  @override
  String get autologinTpmOff =>
      'Desactivado mientras el TPM desbloquee el disco: si no, cualquiera que encienda el ordenador llegaría a tus archivos.';

  @override
  String get errorUsernameEmpty => 'Escriba un nombre de usuario.';

  @override
  String get errorUsernameInvalid =>
      'Empiece por una letra minúscula y use solo minúsculas, números, «-» y «_», como máximo 32.';

  @override
  String get errorUsernameTaken => 'El sistema ya usa este nombre. Elija otro.';

  @override
  String get errorHostnameInvalid =>
      'Use minúsculas, números y «-», como máximo 63, y sin «-» al principio ni al final.';

  @override
  String get errorFullnameInvalid =>
      'El nombre completo no puede contener «:» ni «,».';

  @override
  String get errorPasswordEmpty => 'Escriba una contraseña.';

  @override
  String get errorPasswordMismatch => 'Las contraseñas no coinciden.';

  @override
  String get summaryTitle => 'Listo para instalar';

  @override
  String get summarySubtitle =>
      'Revíselo todo una vez más. Todavía no se ha cambiado nada.';

  @override
  String get summaryRegion => 'Idioma y región';

  @override
  String get summaryLanguage => 'Idioma';

  @override
  String get summaryKeyboard => 'Teclado';

  @override
  String get summaryTimezone => 'Zona horaria';

  @override
  String get summaryAccount => 'Cuenta';

  @override
  String get summaryUser => 'Usuario';

  @override
  String get summaryComputer => 'Nombre del equipo';

  @override
  String get summaryAutologin => 'Inicio de sesión automático';

  @override
  String get on => 'Activado';

  @override
  String get off => 'Desactivado';

  @override
  String get summaryDisk => 'Disco';

  @override
  String get summarySoftware => 'Software adicional';

  @override
  String get summaryNoSoftware => 'Ninguno';

  @override
  String get change => 'Cambiar';

  @override
  String get untouchedTitle => 'Lo que no se toca';

  @override
  String untouchedDisk(String disk) {
    return '$disk: protegido contra escritura durante la instalación';
  }

  @override
  String get untouchedFirmware =>
      'Las entradas de arranque del firmware de este equipo: sin cambios';

  @override
  String untouchedPartitions(String partitions) {
    return 'Se conservan en este disco: $partitions';
  }

  @override
  String get untouchedNothing => 'Este equipo no tiene otro disco.';

  @override
  String get confirmTitle => 'Confirme, por favor';

  @override
  String confirmErase(String disk) {
    return 'Borrar todo lo que hay en $disk';
  }

  @override
  String get confirmWindowsThisDisk =>
      'Esto elimina la instalación de Windows de este disco';

  @override
  String get confirmWindowsBootFiles =>
      'Este disco contiene una partición del sistema EFI desde la que puede arrancar un Windows de otro disco. Borrarla puede impedir que ese Windows arranque';

  @override
  String confirmPartition(String partition) {
    return 'Borrar la partición $partition';
  }

  @override
  String get confirmRecoveryKey =>
      'Tengo a mano la clave de recuperación de BitLocker de Windows';

  @override
  String get notesTitle => 'Conviene saber';

  @override
  String get noteBitlockerPresent =>
      'Tenga a mano su clave de recuperación de BitLocker. Windows la pide cuando cambian ajustes del firmware como el arranque seguro.';

  @override
  String noteBitlockerNoChainload(String distro) {
    return 'Windows no aparecerá en el menú de arranque de $distro, porque BitLocker solo se desbloquea cuando el firmware inicia Windows directamente. Inicie Windows desde el menú de arranque de su equipo.';
  }

  @override
  String get noteBitlockerKeyUnconfirmed =>
      'Confirme que tiene la clave de recuperación de BitLocker.';

  @override
  String get noteEraseNotConfirmed =>
      'Confirme que este disco se puede borrar.';

  @override
  String get noteWindowsWouldBeDestroyed =>
      'Confirme que se puede eliminar el Windows de este disco.';

  @override
  String get noteWindowsBootAtRisk =>
      'Puede que un Windows de otro disco arranque desde la partición del sistema EFI de este disco. Borrarlo puede impedir que ese Windows arranque; confirme que le parece bien.';

  @override
  String get noteTargetMounted =>
      'El escritorio ha abierto este disco. Se cerrará antes de escribir nada.';

  @override
  String get noteBiosDualboot =>
      'No es posible instalar junto a Windows con la BIOS tradicional de este equipo.';

  @override
  String get noteTargetChanged =>
      'El disco ya no es el que se eligió: ahora otra unidad tiene su nombre. Vuelva a examinar los discos.';

  @override
  String noteTargetTooSmall(String distro) {
    return 'Este disco es demasiado pequeño para $distro.';
  }

  @override
  String get noteTableNotGpt =>
      'Este disco usa una tabla de particiones MBR. Para instalar junto a lo que ya hay se necesita GPT.';

  @override
  String get noteExternalIsolated =>
      'En un disco externo solo se puede instalar de forma independiente, sin cambiar este equipo.';

  @override
  String get noteTargetInUse =>
      'El sistema en ejecución está usando este disco.';

  @override
  String noteOther(String detail) {
    return 'La instalación no puede continuar: $detail';
  }

  @override
  String settingsNeedAttention(String page) {
    return 'Hay ajustes que revisar: vuelva a «$page».';
  }

  @override
  String get installButton => 'Instalar';

  @override
  String get eraseAndInstallButton => 'Borrar e instalar';

  @override
  String installingTitle(String distro) {
    return 'Instalando $distro';
  }

  @override
  String get installingSubtitle =>
      'Esto tarda un rato. Puede seguir usando este equipo, pero no lo apague.';

  @override
  String get phasePrepare => 'Preparando el disco';

  @override
  String get phaseCopy => 'Copiando el sistema';

  @override
  String get phaseMount => 'Preparando el sistema copiado';

  @override
  String get phaseConfigure => 'Configurando el idioma, el teclado y su cuenta';

  @override
  String get phaseExtras => 'Instalando el software adicional';

  @override
  String get phaseBootloader => 'Instalando el cargador de arranque';

  @override
  String get phaseVerify => 'Comprobando la configuración instalada';

  @override
  String get phaseFinish =>
      'Comprobando que los demás sistemas siguen intactos';

  @override
  String get phaseHelper => 'Comunicando con los discos';

  @override
  String minutesLeft(int minutes) {
    String _temp0 = intl.Intl.pluralLogic(
      minutes,
      locale: localeName,
      other: 'Quedan alrededor de $minutes minutos',
      one: 'Queda alrededor de $minutes minuto',
    );
    return '$_temp0';
  }

  @override
  String get lessThanAMinute => 'Queda menos de un minuto';

  @override
  String get estimating => 'Calculando el tiempo restante…';

  @override
  String get cannotClose =>
      'El instalador no se puede cerrar mientras instala.';

  @override
  String get slideDockTitle => 'Un dock a su medida';

  @override
  String get slideDockBody =>
      'GDX Dock tiene sus aplicaciones favoritas a mano. Fíjelas, reordénelas o desactívelo en Extensiones.';

  @override
  String get slideFlathubTitle => 'Miles de aplicaciones de Flathub';

  @override
  String get slideFlathubBody =>
      'La aplicación Software instala desde Flathub, y cada aplicación se ejecuta en su propio entorno aislado.';

  @override
  String get slidePackagesTitle => 'Software de otras distribuciones';

  @override
  String get slidePackagesBody =>
      'Abre archivos .deb y .rpm. Lo que no encaja en el sistema se ejecuta en su propio contenedor.';

  @override
  String get slideUpdatesTitle => 'Actualizaciones que se pueden deshacer';

  @override
  String get slideUpdatesBody =>
      'Cada actualización empieza con un punto de restauración, y una actualización cortada por un apagón termina por sí sola.';

  @override
  String get slideSafetyTitle => 'Seguro para lo que ya hay';

  @override
  String get slideSafetyBody =>
      'Durante la instalación todos los demás discos están protegidos contra escritura, y después el instalador comprueba que siguen exactamente igual.';

  @override
  String doneTitle(String distro) {
    return '$distro está instalado';
  }

  @override
  String get doneBody =>
      'Apague el equipo. Cuando esté apagado, retire el medio de instalación (memoria USB o DVD). Después enciéndalo: se iniciará su nuevo sistema.';

  @override
  String get doneTpm =>
      'En el primer arranque se pide una vez más la contraseña del disco. Después, el TPM de este ordenador desbloquea el sistema por sí solo.';

  @override
  String get doneIsolatedBody =>
      'Apague el equipo. Cuando esté apagado, retire el medio de instalación desde el que lo inició (memoria USB o DVD), pero no este disco. Para usar el nuevo sistema, inicie un equipo desde este disco eligiéndolo en el menú de arranque del equipo. Los discos internos de este equipo no han cambiado.';

  @override
  String get doneVerified =>
      'Se ha comprobado cada ajuste, y todos los demás discos siguen exactamente igual.';

  @override
  String get summarySecureBoot => 'Secure Boot';

  @override
  String summarySecureBootOn(String distro) {
    return 'Sigue activado. En el primer arranque autorizas $distro una sola vez, con un código que se muestra al final.';
  }

  @override
  String summarySecureBootOff(String distro) {
    return 'Desactivado. $distro arranca sin él. La última página dice qué hacer si algún día lo activas.';
  }

  @override
  String get secureBootTitle => 'Una vez, en el primer arranque';

  @override
  String secureBootQueued(String distro) {
    return 'Secure Boot sigue activado, así que Windows arranca igual que antes. En el primer arranque, una pantalla azul pide una vez registrar la clave de $distro:';
  }

  @override
  String get secureBootStepKey =>
      'Cuando aparezca «Press any key to perform MOK management», pulsa una tecla.';

  @override
  String get secureBootStepEnroll =>
      'Elige «Enroll MOK» y después «Continue» y «Yes».';

  @override
  String get secureBootStepCode => 'Escribe este código y pulsa Intro:';

  @override
  String get secureBootStepReboot => 'Elige «Reboot».';

  @override
  String get secureBootWriteDown =>
      'Apunta el código antes de apagar. Solo se muestra aquí.';

  @override
  String get secureBootMissed =>
      'Si el ordenador muestra en su lugar «Verification failed», pulsa Intro y sigue con «Enroll MOK».';

  @override
  String get secureBootFromDisk =>
      'Secure Boot está activado. En el primer arranque el ordenador muestra «Verification failed». Pulsa Intro y después:';

  @override
  String secureBootStepFromDisk(String file) {
    return 'Elige «Enroll key from disk», luego el disco y el archivo $file.';
  }

  @override
  String get secureBootStepConfirm =>
      'Elige «Continue» y «Yes», y después «Reboot».';

  @override
  String secureBootIsolated(String file) {
    return 'En un ordenador con Secure Boot, este disco pide una vez, en su primer arranque, registrar su clave: tras «Verification failed», pulsa Intro, elige «Enroll key from disk» y el archivo $file en la raíz del disco.';
  }

  @override
  String secureBootElsewhere(String file) {
    return 'En cualquier otro ordenador con Secure Boot, este disco pide una vez, en su primer arranque, registrar su clave: tras «Verification failed», pulsa Intro, elige «Enroll key from disk» y el archivo $file en la raíz del disco.';
  }

  @override
  String secureBootVolume(String volume) {
    return 'En la lista de MokManager es la entrada llamada $volume.';
  }

  @override
  String secureBootOff(String distro, String file) {
    return 'Secure Boot está desactivado en este ordenador y $distro arranca sin él. Si algún día lo activas, el siguiente arranque mostrará una vez «Verification failed»: pulsa Intro, elige «Enroll key from disk» y el archivo $file, y después «Continue» y «Yes».';
  }

  @override
  String get shutDownNow => 'Apagar ahora';

  @override
  String get keepExploring => 'Seguir explorando';

  @override
  String get failedTitle => 'La instalación no ha terminado';

  @override
  String failedBody(String step) {
    return 'Se detuvo en este paso: $step. Ya no hay nada montado y se ha retirado la protección contra escritura de los demás discos.';
  }

  @override
  String get failedHelperGone =>
      'La parte del instalador que trabaja con los discos se detuvo de forma inesperada.';

  @override
  String get failedDetails => 'Qué ha pasado';

  @override
  String get showLog => 'Mostrar el registro';

  @override
  String get hideLog => 'Ocultar el registro';

  @override
  String logPath(String path) {
    return 'El registro completo está en $path.';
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
