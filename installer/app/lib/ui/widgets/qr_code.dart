import 'package:material_ui/material_ui.dart';

/// A QR code drawn from its rows of '1' (dark) and '0' (light), as the
/// helper makes them. Always dark on white with the white border of four
/// squares a reader needs, whatever the window's colours are: a code drawn
/// light on dark is not read by every phone.
class QrCode extends StatelessWidget {
  const QrCode({super.key, required this.rows, required this.label, this.size = 168});

  final List<String> rows;

  /// What a screen reader says in place of the picture.
  final String label;
  final double size;

  /// The white border around the code, in squares.
  static const quiet = 4;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: label,
      image: true,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(8),
        child: SizedBox.square(
          dimension: size,
          child: CustomPaint(painter: _QrPainter(rows)),
        ),
      ),
    );
  }
}

class _QrPainter extends CustomPainter {
  _QrPainter(this.rows);

  final List<String> rows;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawRect(Offset.zero & size, Paint()..color = const Color(0xFFFFFFFF));
    if (rows.isEmpty) return;
    final squares = rows.length + 2 * QrCode.quiet;
    final square = size.shortestSide / squares;
    final dark = Paint()
      ..color = const Color(0xFF000000)
      ..isAntiAlias = false;
    for (var y = 0; y < rows.length; y++) {
      final row = rows[y];
      var x = 0;
      while (x < row.length) {
        if (row.codeUnitAt(x) != 0x31) {
          x++;
          continue;
        }
        // A run of dark squares as one rectangle: no hairlines between them.
        var end = x;
        while (end < row.length && row.codeUnitAt(end) == 0x31) {
          end++;
        }
        canvas.drawRect(
          Rect.fromLTRB(
            ((x + QrCode.quiet) * square).floorToDouble(),
            ((y + QrCode.quiet) * square).floorToDouble(),
            ((end + QrCode.quiet) * square).ceilToDouble(),
            ((y + 1 + QrCode.quiet) * square).ceilToDouble(),
          ),
          dark,
        );
        x = end;
      }
    }
  }

  @override
  bool shouldRepaint(_QrPainter old) => old.rows != rows;
}
