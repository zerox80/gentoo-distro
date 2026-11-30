import 'package:material_ui/material_ui.dart';

/// Oboro's colours: the night sky behind a hazy moon (朧月, oborozuki),
/// indigo with a warm glow. The light and dark variants follow the desktop's
/// own setting. The window's title bar (linux/runner) uses [lightBackground]
/// and [darkBackground] too, so that it blends into the page below it.
class OboroColors {
  static const indigo = Color(0xFF5B4FD6);
  static const indigoLight = Color(0xFFA9A0FF);
  static const glow = Color(0xFFF2A97E);
  static const glowDark = Color(0xFFE38F63);
  static const lightBackground = Color(0xFFF7F6FB);
  static const darkBackground = Color(0xFF17161D);
  static const danger = Color(0xFFC3263B);
  static const dangerDark = Color(0xFFFF7A8A);
  static const success = Color(0xFF2E9E6A);
  static const successDark = Color(0xFF5FD19B);
  static const warning = Color(0xFFB7791F);
  static const warningDark = Color(0xFFF2C063);

  // Partitions in the picture of a disk.
  static const windows = Color(0xFF2F80ED);
  static const bitlocker = Color(0xFF1B5FBF);
  static const recovery = Color(0xFF7FB2F0);
  static const esp = Color(0xFF8E8AA3);
  static const msr = Color(0xFFB4B1C4);
  static const linux = Color(0xFFE0A030);
  static const data = Color(0xFF3FAF8E);
  static const unknown = Color(0xFFA7A3B8);
}

/// Colours that are not in Material's scheme.
@immutable
class Palette extends ThemeExtension<Palette> {
  const Palette({
    required this.sidebar,
    required this.card,
    required this.outline,
    required this.muted,
    required this.danger,
    required this.success,
    required this.warning,
    required this.free,
    required this.glow,
  });

  final Color sidebar;
  final Color card;
  final Color outline;
  final Color muted;
  final Color danger;
  final Color success;
  final Color warning;
  final Color free;
  final Color glow;

  static Palette of(BuildContext context) => Theme.of(context).extension<Palette>()!;

  @override
  Palette copyWith() => this;

  @override
  Palette lerp(Palette? other, double t) {
    if (other == null) return this;
    return Palette(
      sidebar: Color.lerp(sidebar, other.sidebar, t)!,
      card: Color.lerp(card, other.card, t)!,
      outline: Color.lerp(outline, other.outline, t)!,
      muted: Color.lerp(muted, other.muted, t)!,
      danger: Color.lerp(danger, other.danger, t)!,
      success: Color.lerp(success, other.success, t)!,
      warning: Color.lerp(warning, other.warning, t)!,
      free: Color.lerp(free, other.free, t)!,
      glow: Color.lerp(glow, other.glow, t)!,
    );
  }
}

/// The desktop's own font first, then Noto for every script it lacks.
const fontFamily = 'Adwaita Sans';
const fontFallback = <String>[
  'Noto Sans', 'Noto Sans CJK SC', 'Noto Sans CJK JP', 'Noto Sans CJK KR', 'Noto Sans CJK TC',
  'Noto Sans Arabic', 'Noto Sans Hebrew', 'Noto Sans Devanagari', 'Noto Sans Thai',
  'Cantarell', 'DejaVu Sans', 'Liberation Sans', 'sans-serif',
];

ThemeData buildTheme(Brightness brightness) {
  final dark = brightness == Brightness.dark;
  final scheme = ColorScheme.fromSeed(
    seedColor: OboroColors.indigo,
    brightness: brightness,
  ).copyWith(
    primary: dark ? OboroColors.indigoLight : OboroColors.indigo,
    onPrimary: dark ? const Color(0xFF14112E) : Colors.white,
    surface: dark ? OboroColors.darkBackground : OboroColors.lightBackground,
    error: dark ? OboroColors.dangerDark : OboroColors.danger,
  );
  final palette = Palette(
    sidebar: dark ? const Color(0xFF1E1C26) : const Color(0xFFEEECF6),
    card: dark ? const Color(0xFF23212C) : Colors.white,
    outline: dark ? const Color(0xFF3A3746) : const Color(0xFFE1DEEC),
    muted: dark ? const Color(0xFFA8A4B8) : const Color(0xFF65617A),
    danger: dark ? OboroColors.dangerDark : OboroColors.danger,
    success: dark ? OboroColors.successDark : OboroColors.success,
    warning: dark ? OboroColors.warningDark : OboroColors.warning,
    free: dark ? const Color(0xFF2E2B39) : const Color(0xFFE9E7F1),
    glow: dark ? OboroColors.glowDark : OboroColors.glow,
  );
  final base = ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    brightness: brightness,
    fontFamily: fontFamily,
    fontFamilyFallback: fontFallback,
    scaffoldBackgroundColor: scheme.surface,
    visualDensity: VisualDensity.standard,
    extensions: [palette],
  );
  final text = base.textTheme;
  return base.copyWith(
    textTheme: text.copyWith(
      headlineMedium: text.headlineMedium?.copyWith(fontWeight: FontWeight.w700, letterSpacing: -0.4),
      headlineSmall: text.headlineSmall?.copyWith(fontWeight: FontWeight.w700, letterSpacing: -0.2),
      titleMedium: text.titleMedium?.copyWith(fontWeight: FontWeight.w600),
      bodyMedium: text.bodyMedium?.copyWith(height: 1.45),
      bodyLarge: text.bodyLarge?.copyWith(height: 1.45),
    ),
    cardTheme: CardThemeData(
      color: palette.card,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: BorderSide(color: palette.outline),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: palette.card,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: palette.outline)),
      enabledBorder:
          OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: palette.outline)),
      focusedBorder:
          OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: scheme.primary, width: 2)),
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(120, 44),
        padding: const EdgeInsets.symmetric(horizontal: 22),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
        textStyle: text.labelLarge?.copyWith(fontWeight: FontWeight.w600, fontSize: 15),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(100, 44),
        padding: const EdgeInsets.symmetric(horizontal: 20),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
        side: BorderSide(color: palette.outline),
        textStyle: text.labelLarge?.copyWith(fontWeight: FontWeight.w600, fontSize: 15),
      ),
    ),
    dividerTheme: DividerThemeData(color: palette.outline, space: 1, thickness: 1),
    checkboxTheme: CheckboxThemeData(shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5))),
    tooltipTheme: const TooltipThemeData(waitDuration: Duration(milliseconds: 600)),
  );
}
