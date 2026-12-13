import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/models.dart';
import '../../core/state.dart';
import '../../widgets/math_input_bar.dart';
import '../../widgets/math_renderer.dart';
import '../explainer/explainer_screen.dart';

class QuizScreen extends ConsumerStatefulWidget {
  const QuizScreen({super.key, required this.isQotd, this.isReview = false});

  final bool isQotd;
  final bool isReview;

  @override
  ConsumerState<QuizScreen> createState() => _QuizScreenState();
}

class _QuizScreenState extends ConsumerState<QuizScreen> {
  final _answerController = TextEditingController();
  QuestionModel? _question;
  QotdModel? _qotdRecord;
  AnswerFeedbackModel? _feedback;
  ForfeitSolutionModel? _forfeitedSolution;
  bool _loading = true;
  bool _submitting = false;
  bool _showHint = false;
  bool _showDesktopExplainer = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadQuestion();
  }

  @override
  void dispose() {
    _answerController.dispose();
    super.dispose();
  }

  Future<void> _loadQuestion({bool forceNew = false}) async {
    setState(() {
      _loading = true;
      _error = null;
      _feedback = null;
      _forfeitedSolution = null;
      _showHint = false;
      _answerController.clear();
    });
    try {
      final api = ref.read(apiClientProvider);
      if (widget.isQotd) {
        final qotd = await api.fetchQotd();
        setState(() {
          _qotdRecord = qotd;
          _question = qotd.question;
        });
      } else if (widget.isReview) {
        final q = await api.fetchNextReview();
        setState(() => _question = q);
      } else {
        final q = await api.fetchNextPractice(forceNew: forceNew);
        setState(() => _question = q);
      }
    } catch (err) {
      setState(() => _error = err.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _submitAnswer() async {
    final ans = _answerController.text.trim();
    if (ans.isEmpty) return;
    setState(() {
      _submitting = true;
      _error = null;
    });
    try {
      final api = ref.read(apiClientProvider);
      final res = widget.isQotd
          ? await api.submitQotd(ans)
          : (widget.isReview
              ? await api.submitReview(ans)
              : await api.submitPracticeAnswer(ans));
      setState(() => _feedback = res);
      await ref.read(profileProvider.notifier).refreshProfile();
      ref.invalidate(topicsProvider);
      if (widget.isQotd) {
        ref.invalidate(qotdProvider);
      }
      if (widget.isReview) {
        ref.invalidate(dueReviewsProvider);
      }
    } catch (err) {
      setState(() => _error = err.toString());
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  Future<void> _forfeitAndReveal() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Reveal Solution?'),
        content: const Text(
          'Viewing the general Concept Deep-Dive is always free, but revealing the exact solution to this active question forfeits streak credit for this problem.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Reveal Solution')),
        ],
      ),
    );
    if (confirmed != true) return;
    setState(() => _submitting = true);
    try {
      final sol = await ref.read(apiClientProvider).forfeitPracticeSolution();
      setState(() => _forfeitedSolution = sol);
    } catch (err) {
      setState(() => _error = err.toString());
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isWide = MediaQuery.of(context).size.width >= 960;
    final q = _question;
    final qotdAlreadyDone = widget.isQotd && (_qotdRecord?.completed ?? false) && _feedback == null;

    Widget quizPane;
    if (_loading) {
      quizPane = const Center(child: CircularProgressIndicator());
    } else if (_error != null && q == null) {
      quizPane = Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(_error!, style: TextStyle(color: theme.colorScheme.error)),
              const SizedBox(height: 12),
              FilledButton(onPressed: _loadQuestion, child: const Text('Retry')),
            ],
          ),
        ),
      );
    } else if (q == null) {
      quizPane = const Center(child: Text('No question loaded.'));
    } else {
      final streak = _feedback?.topicStreak ?? q.streak ?? 0;
      final target = _feedback?.streakTarget ?? q.streakTarget ?? 3;
      final canSubmit = !qotdAlreadyDone && _feedback == null && !_submitting;

      quizPane = Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 740),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              if (_error != null)
                Card(
                  color: theme.colorScheme.errorContainer,
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Text(_error!, style: TextStyle(color: theme.colorScheme.onErrorContainer)),
                  ),
                ),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          '${q.tier} • ${q.topicTitle}',
                          style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(height: 4),
                        Text('Topic Streak: $streak / $target consecutive correct'),
                      ],
                    ),
                  ),
                  OutlinedButton.icon(
                    onPressed: () {
                      if (isWide) {
                        setState(() => _showDesktopExplainer = !_showDesktopExplainer);
                      } else {
                        Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (_) => ExplainerScreen(topicId: q.topicId),
                          ),
                        );
                      }
                    },
                    icon: const Icon(Icons.menu_book_outlined),
                    label: Text(isWide && _showDesktopExplainer ? 'Hide Concept' : 'Explain Concept'),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              LinearProgressIndicator(
                value: target > 0 ? (streak / target).clamp(0.0, 1.0) : 0.0,
                minHeight: 7,
                borderRadius: BorderRadius.circular(4),
              ),
              const SizedBox(height: 18),
              Card(
                elevation: 1,
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      MathLatexView(latex: q.promptLatex, fontSize: 22),
                      const SizedBox(height: 10),
                      SelectableText(
                        q.promptText,
                        style: theme.textTheme.bodySmall?.copyWith(color: theme.colorScheme.onSurfaceVariant),
                      ),
                      const SizedBox(height: 18),
                      if (qotdAlreadyDone) ...[
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(14),
                          decoration: BoxDecoration(
                            color: (_qotdRecord!.isCorrect == true ? Colors.green : Colors.orange)
                                .withValues(alpha: 0.14),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                _qotdRecord!.isCorrect == true
                                    ? 'You solved today’s Question of the Day!'
                                    : 'Today’s Question of the Day was attempted.',
                                style: const TextStyle(fontWeight: FontWeight.w600),
                              ),
                              const SizedBox(height: 6),
                              Text('Your answer: ${_qotdRecord!.submittedAnswer ?? ''}'),
                              Text('Expected answer: ${_qotdRecord!.expectedAnswer ?? ''}'),
                              const SizedBox(height: 8),
                              ..._qotdRecord!.solutionSteps.map((s) => Text('• $s')),
                            ],
                          ),
                        ),
                      ] else ...[
                        MathInputField(
                          controller: _answerController,
                          enabled: canSubmit,
                          onSubmit: canSubmit ? _submitAnswer : null,
                        ),
                        const SizedBox(height: 14),
                        Wrap(
                          spacing: 10,
                          runSpacing: 8,
                          children: [
                            FilledButton.icon(
                              onPressed: canSubmit ? _submitAnswer : null,
                              icon: const Icon(Icons.check),
                              label: Text(_submitting ? 'Grading...' : 'Submit Answer'),
                            ),
                            if (q.hint != null && _feedback == null)
                              OutlinedButton.icon(
                                onPressed: () => setState(() => _showHint = !_showHint),
                                icon: const Icon(Icons.lightbulb_outline),
                                label: Text(_showHint ? 'Hide Hint' : 'Hint'),
                              ),
                            if (!widget.isQotd && !widget.isReview && _feedback == null && _forfeitedSolution == null)
                              TextButton(
                                onPressed: _submitting ? null : _forfeitAndReveal,
                                child: const Text('Reveal Solution'),
                              ),
                          ],
                        ),
                      ],
                      if (_showHint && q.hint != null) ...[
                        const SizedBox(height: 12),
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: Colors.amber.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Text('Hint: ${q.hint!}'),
                        ),
                      ],
                      if (_forfeitedSolution != null && _feedback == null) ...[
                        const SizedBox(height: 12),
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: theme.colorScheme.surfaceContainerHighest.withValues(alpha: 0.5),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text(
                                'Solution (streak forfeited for this question):',
                                style: TextStyle(fontWeight: FontWeight.w600),
                              ),
                              const SizedBox(height: 6),
                              MathLatexView(latex: _forfeitedSolution!.expectedLatex, fontSize: 18),
                              const SizedBox(height: 6),
                              ..._forfeitedSolution!.solutionSteps.map((s) => Text('• $s')),
                            ],
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
              if (_feedback != null) ...[
                const SizedBox(height: 16),
                Card(
                  color: (_feedback!.isCorrect ? Colors.green : Colors.red).withValues(alpha: 0.1),
                  child: Padding(
                    padding: const EdgeInsets.all(20),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(
                              _feedback!.isCorrect ? Icons.check_circle : Icons.cancel,
                              color: _feedback!.isCorrect ? Colors.green : Colors.red,
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                _feedback!.feedbackMessage,
                                style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 10),
                        Text('Expected: ${_feedback!.expectedAnswer}'),
                        const SizedBox(height: 6),
                        MathLatexView(latex: _feedback!.expectedLatex, fontSize: 18),
                        const SizedBox(height: 10),
                        Text(
                          'Level: ${_feedback!.tierStatus.subLevel} (${_feedback!.ratingBefore.toStringAsFixed(0)} → ${_feedback!.ratingAfter.toStringAsFixed(0)}) • ${_feedback!.tierStatus.academicEquivalent}',
                          style: theme.textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.w500),
                        ),
                        if (_feedback!.advancedToTopicId != null) ...[
                          const SizedBox(height: 10),
                          Container(
                            width: double.infinity,
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: Colors.indigo.withValues(alpha: 0.14),
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Text(
                              'Topic Mastered! Advancing to: ${_feedback!.nextTopicTitle ?? _feedback!.advancedToTopicId}',
                              style: const TextStyle(fontWeight: FontWeight.bold),
                            ),
                          ),
                        ],
                        const SizedBox(height: 10),
                        Text('Solution Steps:', style: theme.textTheme.titleSmall),
                        const SizedBox(height: 4),
                        ..._feedback!.solutionSteps.map((s) => Padding(
                              padding: const EdgeInsets.only(bottom: 3),
                              child: Text('• $s'),
                            )),
                        const SizedBox(height: 14),
                        if (!widget.isQotd && !widget.isReview)
                          FilledButton.icon(
                            onPressed: () => _loadQuestion(forceNew: true),
                            icon: const Icon(Icons.arrow_forward),
                            label: const Text('Next Question'),
                          ),
                        if (widget.isReview)
                          FilledButton.icon(
                            onPressed: () => Navigator.of(context).pop(),
                            icon: const Icon(Icons.done),
                            label: const Text('Back to Dashboard'),
                          ),
                      ],
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: Text(
          widget.isQotd
              ? 'Question of the Day'
              : (widget.isReview ? 'Spaced Repetition Review' : 'Adaptive Practice'),
        ),
      ),
      body: isWide && _showDesktopExplainer && q != null
          ? Row(
              children: [
                Expanded(flex: 3, child: quizPane),
                const VerticalDivider(width: 1),
                Expanded(flex: 2, child: ConceptDeepDiveBody(topicId: q.topicId)),
              ],
            )
          : quizPane,
    );
  }
}
