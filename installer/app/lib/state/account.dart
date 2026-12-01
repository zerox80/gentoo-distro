/// The first user's account as it is being typed, with the same rules the
/// helper applies (installer/oboro_installer/system.py): a name the window
/// accepts is one the helper accepts.
class Account {
  String fullname = '';
  String _username = '';
  String _hostname = 'oboro';
  bool usernameEdited = false;
  bool hostnameEdited = false;
  String password = '';
  String repeat = '';
  bool autologin = false;

  static final _usernamePattern = RegExp(r'^[a-z_][a-z0-9_-]{0,31}$');
  static final _hostnamePattern = RegExp(r'^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$');
  static const maxFullname = 128;

  String get username => _username;
  String get hostname => _hostname;

  void setFullname(String value) {
    fullname = value;
    if (!usernameEdited) _username = usernameFrom(value);
  }

  void setUsername(String value) {
    _username = value;
    usernameEdited = value.isNotEmpty;
    if (value.isEmpty) _username = usernameFrom(fullname);
  }

  void setHostname(String value) {
    _hostname = value;
    hostnameEdited = true;
  }

  void forgetPassword() {
    password = '';
    repeat = '';
  }

  String? fullnameProblem() {
    if (fullname.length > maxFullname || RegExp('[:,\n\r\u0000]').hasMatch(fullname)) return 'fullname-invalid';
    return null;
  }

  String? usernameProblem(Set<String> taken) {
    if (_username.isEmpty) return 'username-empty';
    if (!_usernamePattern.hasMatch(_username)) return 'username-invalid';
    if (taken.contains(_username)) return 'username-taken';
    return null;
  }

  String? hostnameProblem() {
    if (!_hostnamePattern.hasMatch(_hostname) || _hostname == 'localhost') return 'hostname-invalid';
    return null;
  }

  /// [minLength]: with the TPM opening the disk, whoever has the computer
  /// gets as far as the login, and the password is held to the disk
  /// password's length (system.check_password_for_tpm).
  String? passwordProblem({int minLength = 0}) {
    if (password.isEmpty) return 'password-empty';
    if (password.contains('\u0000')) return 'password-invalid';
    if (password.runes.length < minLength) return 'password-short';
    if (password != repeat) return 'password-mismatch';
    return null;
  }

  List<String> problems(Set<String> taken, {int minPassword = 0}) => [
        ?fullnameProblem(),
        ?usernameProblem(taken),
        ?hostnameProblem(),
        ?passwordProblem(minLength: minPassword),
      ];

  /// 0 (weak) to 3 (strong). A hint only: any password that is not empty
  /// may be used.
  static int strength(String password) {
    if (password.isEmpty) return 0;
    final classes = [
      RegExp('[a-z]'), RegExp('[A-Z]'), RegExp('[0-9]'), RegExp(r'[^a-zA-Z0-9]'),
    ].where((r) => r.hasMatch(password)).length;
    final length = password.runes.length;
    var score = 0;
    if (length >= 8) score++;
    if (length >= 12) score++;
    if (classes >= 3 || length >= 16) score++;
    if (length < 6) score = 0;
    if (RegExp(r'^(.)\1*$').hasMatch(password)) score = 0;
    return score.clamp(0, 3);
  }

  /// A user name made from the full name: its first word in lower-case
  /// Latin letters ("Jana Müller" -> "jana", "Иван Петров" -> "ivan").
  static String usernameFrom(String fullname) {
    final first = fullname.trim().split(RegExp(r'\s+')).first.toLowerCase();
    final out = StringBuffer();
    for (final rune in first.runes) {
      final c = String.fromCharCode(rune);
      final folded = _fold[c] ?? c;
      for (final ch in folded.split('')) {
        if (RegExp('[a-z0-9_-]').hasMatch(ch)) out.write(ch);
      }
    }
    var name = out.toString().replaceFirst(RegExp('^[0-9-]+'), '');
    if (name.length > 32) name = name.substring(0, 32);
    return name;
  }

  static const _fold = <String, String>{
    'à': 'a', 'á': 'a', 'â': 'a', 'ã': 'a', 'ä': 'a', 'å': 'a', 'ā': 'a', 'ă': 'a', 'ą': 'a',
    'æ': 'ae', 'ç': 'c', 'ć': 'c', 'č': 'c', 'ď': 'd', 'đ': 'd', 'è': 'e', 'é': 'e', 'ê': 'e',
    'ë': 'e', 'ē': 'e', 'ė': 'e', 'ę': 'e', 'ě': 'e', 'ğ': 'g', 'ì': 'i', 'í': 'i', 'î': 'i',
    'ï': 'i', 'ī': 'i', 'į': 'i', 'ı': 'i', 'ł': 'l', 'ľ': 'l', 'ñ': 'n', 'ń': 'n', 'ň': 'n',
    'ò': 'o', 'ó': 'o', 'ô': 'o', 'õ': 'o', 'ö': 'o', 'ø': 'o', 'ō': 'o', 'ő': 'o', 'œ': 'oe',
    'ŕ': 'r', 'ř': 'r', 'ś': 's', 'š': 's', 'ş': 's', 'ș': 's', 'ß': 'ss', 'ť': 't', 'ţ': 't',
    'ț': 't', 'ù': 'u', 'ú': 'u', 'û': 'u', 'ü': 'u', 'ū': 'u', 'ů': 'u', 'ű': 'u', 'ų': 'u',
    'ý': 'y', 'ÿ': 'y', 'ź': 'z', 'ż': 'z', 'ž': 'z', 'þ': 'th', 'ð': 'd',
    // Cyrillic
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'ґ': 'g', 'д': 'd', 'е': 'e', 'ё': 'e', 'є': 'ye',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'і': 'i', 'ї': 'yi', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'kh',
    'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e',
    'ю': 'yu', 'я': 'ya',
    // Greek
    'α': 'a', 'ά': 'a', 'β': 'v', 'γ': 'g', 'δ': 'd', 'ε': 'e', 'έ': 'e', 'ζ': 'z', 'η': 'i',
    'ή': 'i', 'θ': 'th', 'ι': 'i', 'ί': 'i', 'ϊ': 'i', 'κ': 'k', 'λ': 'l', 'μ': 'm', 'ν': 'n',
    'ξ': 'x', 'ο': 'o', 'ό': 'o', 'π': 'p', 'ρ': 'r', 'σ': 's', 'ς': 's', 'τ': 't', 'υ': 'y',
    'ύ': 'y', 'φ': 'f', 'χ': 'ch', 'ψ': 'ps', 'ω': 'o', 'ώ': 'o',
  };
}
