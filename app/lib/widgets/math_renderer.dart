import 'package:flutter/material.dart';
import 'package:flutter_math_fork/flutter_math.dart';

class MathLatexView extends StatelessWidget {
  const MathLatexView({
    super.key,
    required this.latex,
    this.fontSize = 20,
    this.color,
    this.mathStyle = MathStyle.display,
  });

  final String latex;
  final double fontSize;
  final Color? color;
  final MathStyle mathStyle;

  @override
  Widget build(BuildContext context) {
    final effectiveColor = color ?? Theme.of(context).colorScheme.onSurface;
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Math.tex(
        latex,
        mathStyle: mathStyle,
        textStyle: TextStyle(fontSize: fontSize, color: effectiveColor),
        onErrorFallback: (err) => SelectableText(
          latex,
          style: TextStyle(fontSize: fontSize * 0.85, color: effectiveColor, fontFamily: 'monospace'),
        ),
      ),
    );
  }
}

/// Renders text containing inline `$...$` LaTeX fragments cleanly.
class MixedMathText extends StatelessWidget {
  const MixedMathText({
    super.key,
    required this.text,
    this.style,
  });

  final String text;
  final TextStyle? style;

  @override
  Widget build(BuildContext context) {
    final baseStyle = style ?? Theme.of(context).textTheme.bodyLarge!;
    final spans = <InlineSpan>[];
    final regex = RegExp(r'\$([^$]+)\$');
    var lastEnd = 0;

    for (final match in regex.allMatches(text)) {
      if (match.start > lastEnd) {
        spans.add(TextSpan(text: text.substring(lastEnd, match.start)));
      }
      final tex = match.group(1) ?? '';
      spans.add(
        WidgetSpan(
          alignment: PlaceholderAlignment.middle,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 2),
            child: Math.tex(
              tex,
              mathStyle: MathStyle.text,
              textStyle: baseStyle,
              onErrorFallback: (_) => Text(tex, style: baseStyle),
            ),
          ),
        ),
      );
      lastEnd = match.end;
    }
    if (lastEnd < text.length) {
      spans.add(TextSpan(text: text.substring(lastEnd)));
    }

    return Text.rich(
      TextSpan(style: baseStyle, children: spans),
    );
  }
}
