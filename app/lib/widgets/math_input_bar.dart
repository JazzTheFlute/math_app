import 'package:flutter/material.dart';

import 'math_renderer.dart';

class MathInputField extends StatefulWidget {
  const MathInputField({
    super.key,
    required this.controller,
    this.onSubmit,
    this.enabled = true,
    this.hintText = 'Enter answer (e.g. 3/4, (x-2)(x+3), x >= -3)',
  });

  final TextEditingController controller;
  final VoidCallback? onSubmit;
  final bool enabled;
  final String hintText;

  @override
  State<MathInputField> createState() => _MathInputFieldState();
}

class _MathInputFieldState extends State<MathInputField> {
  static const _symbols = <(String label, String insert)>[
    ('^', '^'),
    ('/', '/'),
    ('√', 'sqrt('),
    ('(', '('),
    (')', ')'),
    ('≤', '<='),
    ('≥', '>='),
    ('π', 'pi'),
    (',', ', '),
    ('-', '-'),
  ];

  void _insertToken(String token) {
    final ctrl = widget.controller;
    final text = ctrl.text;
    final sel = ctrl.selection;
    final start = sel.isValid ? sel.start : text.length;
    final end = sel.isValid ? sel.end : text.length;
    final nextText = text.replaceRange(start, end, token);
    ctrl.value = TextEditingValue(
      text: nextText,
      selection: TextSelection.collapsed(offset: start + token.length),
    );
  }

  String _previewLatex(String raw) {
    var out = raw.trim();
    if (out.isEmpty) return '';
    out = out.replaceAll('<=', r'\le ');
    out = out.replaceAll('>=', r'\ge ');
    out = out.replaceAll('pi', r'\pi ');
    out = out.replaceAll('*', r'\cdot ');
    out = out.replaceAllMapped(RegExp(r'sqrt\(([^)]+)\)'), (m) => '\\sqrt{${m.group(1) ?? ''}}');
    return out;
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: _symbols.map((pair) {
              return Padding(
                padding: const EdgeInsets.only(right: 6, bottom: 8),
                child: ActionChip(
                  label: Text(
                    pair.$1,
                    style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
                  ),
                  onPressed: widget.enabled ? () => _insertToken(pair.$2) : null,
                ),
              );
            }).toList(),
          ),
        ),
        TextField(
          controller: widget.controller,
          enabled: widget.enabled,
          textInputAction: TextInputAction.done,
          onSubmitted: (_) => widget.onSubmit?.call(),
          style: const TextStyle(fontSize: 17, fontFamily: 'monospace'),
          decoration: InputDecoration(
            hintText: widget.hintText,
            border: const OutlineInputBorder(),
            suffixIcon: IconButton(
              tooltip: 'Clear',
              icon: const Icon(Icons.clear),
              onPressed: widget.enabled ? () => widget.controller.clear() : null,
            ),
          ),
        ),
        ValueListenableBuilder<TextEditingValue>(
          valueListenable: widget.controller,
          builder: (context, value, _) {
            final preview = _previewLatex(value.text);
            if (preview.isEmpty) return const SizedBox.shrink();
            return Container(
              margin: const EdgeInsets.only(top: 8),
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: Theme.of(context).colorScheme.surfaceContainerHighest.withValues(alpha: 0.45),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Row(
                children: [
                  Text(
                    'Preview: ',
                    style: Theme.of(context).textTheme.labelMedium,
                  ),
                  Expanded(
                    child: MathLatexView(latex: preview, fontSize: 16),
                  ),
                ],
              ),
            );
          },
        ),
      ],
    );
  }
}
