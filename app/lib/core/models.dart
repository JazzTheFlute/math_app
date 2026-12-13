class TierStatus {
  const TierStatus({
    required this.tier,
    required this.tierIndex,
    required this.subLevel,
    required this.progressInTier,
    required this.rating,
    required this.academicEquivalent,
    this.nextTier,
    this.nextTierRating,
  });

  final String tier;
  final int tierIndex;
  final String subLevel;
  final double progressInTier;
  final double rating;
  final String academicEquivalent;
  final String? nextTier;
  final double? nextTierRating;

  factory TierStatus.fromJson(Map<String, dynamic> json) {
    return TierStatus(
      tier: json['tier'] as String,
      tierIndex: json['tier_index'] as int,
      subLevel: json['sub_level'] as String,
      progressInTier: (json['progress_in_tier'] as num).toDouble(),
      rating: (json['rating'] as num).toDouble(),
      academicEquivalent: json['academic_equivalent'] as String,
      nextTier: json['next_tier'] as String?,
      nextTierRating: (json['next_tier_rating'] as num?)?.toDouble(),
    );
  }
}

class Profile {
  const Profile({
    required this.id,
    required this.displayName,
    required this.rating,
    required this.tierStatus,
    required this.isOnboarded,
    this.activeTopicId,
    required this.streakResetMode,
    required this.dailyStreak,
    this.lastQotdDate,
  });

  final int id;
  final String displayName;
  final double rating;
  final TierStatus tierStatus;
  final bool isOnboarded;
  final String? activeTopicId;
  final String streakResetMode; // "soft" or "strict"
  final int dailyStreak;
  final String? lastQotdDate;

  factory Profile.fromJson(Map<String, dynamic> json) {
    return Profile(
      id: json['id'] as int,
      displayName: json['display_name'] as String,
      rating: (json['rating'] as num).toDouble(),
      tierStatus: TierStatus.fromJson(json['tier_status'] as Map<String, dynamic>),
      isOnboarded: json['is_onboarded'] as bool,
      activeTopicId: json['active_topic_id'] as String?,
      streakResetMode: json['streak_reset_mode'] as String,
      dailyStreak: json['daily_streak'] as int,
      lastQotdDate: json['last_qotd_date'] as String?,
    );
  }
}

class TopicProgressModel {
  const TopicProgressModel({
    required this.topicId,
    required this.title,
    required this.branch,
    required this.tier,
    required this.difficultyWeight,
    required this.prerequisites,
    required this.streak,
    required this.streakTarget,
    required this.mastered,
    required this.placedCleared,
    required this.unlocked,
    required this.attemptsCount,
    required this.correctCount,
  });

  final String topicId;
  final String title;
  final String branch;
  final String tier;
  final int difficultyWeight;
  final List<String> prerequisites;
  final int streak;
  final int streakTarget;
  final bool mastered;
  final bool placedCleared;
  final bool unlocked;
  final int attemptsCount;
  final int correctCount;

  factory TopicProgressModel.fromJson(Map<String, dynamic> json) {
    return TopicProgressModel(
      topicId: json['topic_id'] as String,
      title: json['title'] as String,
      branch: json['branch'] as String,
      tier: json['tier'] as String,
      difficultyWeight: json['difficulty_weight'] as int,
      prerequisites: List<String>.from(json['prerequisites'] as List),
      streak: json['streak'] as int,
      streakTarget: json['streak_target'] as int,
      mastered: json['mastered'] as bool,
      placedCleared: json['placed_cleared'] as bool,
      unlocked: json['unlocked'] as bool,
      attemptsCount: json['attempts_count'] as int,
      correctCount: json['correct_count'] as int,
    );
  }
}

class WorkedExampleStepModel {
  const WorkedExampleStepModel({
    required this.explanation,
    required this.mathLatex,
  });

  final String explanation;
  final String mathLatex;

  factory WorkedExampleStepModel.fromJson(Map<String, dynamic> json) {
    return WorkedExampleStepModel(
      explanation: json['explanation'] as String,
      mathLatex: json['math_latex'] as String,
    );
  }
}

class ConceptGuideModel {
  const ConceptGuideModel({
    required this.topicId,
    required this.title,
    required this.tier,
    required this.branch,
    required this.difficultyWeight,
    required this.intuition,
    required this.rulesLatex,
    required this.workedExampleProblem,
    required this.workedExampleSteps,
    required this.commonPitfalls,
    required this.sandboxExamples,
  });

  final String topicId;
  final String title;
  final String tier;
  final String branch;
  final int difficultyWeight;
  final String intuition;
  final List<String> rulesLatex;
  final String workedExampleProblem;
  final List<WorkedExampleStepModel> workedExampleSteps;
  final List<String> commonPitfalls;
  final List<String> sandboxExamples;

  factory ConceptGuideModel.fromJson(Map<String, dynamic> json) {
    return ConceptGuideModel(
      topicId: json['topic_id'] as String,
      title: json['title'] as String,
      tier: json['tier'] as String,
      branch: json['branch'] as String,
      difficultyWeight: json['difficulty_weight'] as int,
      intuition: json['intuition'] as String,
      rulesLatex: List<String>.from(json['rules_latex'] as List),
      workedExampleProblem: json['worked_example_problem'] as String,
      workedExampleSteps: (json['worked_example_steps'] as List)
          .map((e) => WorkedExampleStepModel.fromJson(e as Map<String, dynamic>))
          .toList(),
      commonPitfalls: List<String>.from(json['common_pitfalls'] as List),
      sandboxExamples: List<String>.from(json['sandbox_examples'] as List),
    );
  }
}

class TopicDetailModel {
  const TopicDetailModel({
    required this.progress,
    required this.conceptGuide,
  });

  final TopicProgressModel progress;
  final ConceptGuideModel conceptGuide;

  factory TopicDetailModel.fromJson(Map<String, dynamic> json) {
    return TopicDetailModel(
      progress: TopicProgressModel.fromJson(json['progress'] as Map<String, dynamic>),
      conceptGuide: ConceptGuideModel.fromJson(json['concept_guide'] as Map<String, dynamic>),
    );
  }
}

class QuestionModel {
  const QuestionModel({
    required this.topicId,
    required this.topicTitle,
    required this.branch,
    required this.tier,
    required this.difficultyWeight,
    required this.complexity,
    required this.promptText,
    required this.promptLatex,
    required this.answerType,
    this.hint,
    this.streak,
    this.streakTarget,
    this.forfeitedStreak = false,
  });

  final String topicId;
  final String topicTitle;
  final String branch;
  final String tier;
  final int difficultyWeight;
  final double complexity;
  final String promptText;
  final String promptLatex;
  final String answerType;
  final String? hint;
  final int? streak;
  final int? streakTarget;
  final bool forfeitedStreak;

  factory QuestionModel.fromJson(Map<String, dynamic> json) {
    return QuestionModel(
      topicId: json['topic_id'] as String,
      topicTitle: json['topic_title'] as String,
      branch: json['branch'] as String,
      tier: json['tier'] as String,
      difficultyWeight: json['difficulty_weight'] as int,
      complexity: (json['complexity'] as num).toDouble(),
      promptText: json['prompt_text'] as String,
      promptLatex: json['prompt_latex'] as String,
      answerType: json['answer_type'] as String,
      hint: json['hint'] as String?,
      streak: json['streak'] as int?,
      streakTarget: json['streak_target'] as int?,
      forfeitedStreak: (json['forfeited_streak'] as bool?) ?? false,
    );
  }
}

class AnswerFeedbackModel {
  const AnswerFeedbackModel({
    required this.isCorrect,
    required this.submittedAnswer,
    required this.expectedAnswer,
    required this.expectedLatex,
    required this.feedbackMessage,
    required this.solutionSteps,
    required this.ratingBefore,
    required this.ratingAfter,
    required this.tierStatus,
    required this.topicId,
    required this.topicStreak,
    required this.streakTarget,
    required this.topicMastered,
    this.advancedToTopicId,
    this.nextTopicTitle,
    this.dailyStreak,
  });

  final bool isCorrect;
  final String submittedAnswer;
  final String expectedAnswer;
  final String expectedLatex;
  final String feedbackMessage;
  final List<String> solutionSteps;
  final double ratingBefore;
  final double ratingAfter;
  final TierStatus tierStatus;
  final String topicId;
  final int topicStreak;
  final int streakTarget;
  final bool topicMastered;
  final String? advancedToTopicId;
  final String? nextTopicTitle;
  final int? dailyStreak;

  factory AnswerFeedbackModel.fromJson(Map<String, dynamic> json) {
    return AnswerFeedbackModel(
      isCorrect: json['is_correct'] as bool,
      submittedAnswer: json['submitted_answer'] as String,
      expectedAnswer: json['expected_answer'] as String,
      expectedLatex: json['expected_latex'] as String,
      feedbackMessage: json['feedback_message'] as String,
      solutionSteps: List<String>.from(json['solution_steps'] as List),
      ratingBefore: (json['rating_before'] as num).toDouble(),
      ratingAfter: (json['rating_after'] as num).toDouble(),
      tierStatus: TierStatus.fromJson(json['tier_status'] as Map<String, dynamic>),
      topicId: json['topic_id'] as String,
      topicStreak: json['topic_streak'] as int,
      streakTarget: json['streak_target'] as int,
      topicMastered: json['topic_mastered'] as bool,
      advancedToTopicId: json['advanced_to_topic_id'] as String?,
      nextTopicTitle: json['next_topic_title'] as String?,
      dailyStreak: json['daily_streak'] as int?,
    );
  }
}

class PlacementStartModel {
  const PlacementStartModel({
    required this.sessionId,
    required this.step,
    required this.maxSteps,
    required this.estimatedRating,
    required this.tierStatus,
    required this.question,
  });

  final int sessionId;
  final int step;
  final int maxSteps;
  final double estimatedRating;
  final TierStatus tierStatus;
  final QuestionModel question;

  factory PlacementStartModel.fromJson(Map<String, dynamic> json) {
    return PlacementStartModel(
      sessionId: json['session_id'] as int,
      step: json['step'] as int,
      maxSteps: json['max_steps'] as int,
      estimatedRating: (json['estimated_rating'] as num).toDouble(),
      tierStatus: TierStatus.fromJson(json['tier_status'] as Map<String, dynamic>),
      question: QuestionModel.fromJson(json['question'] as Map<String, dynamic>),
    );
  }
}

class PlacementStepModel {
  const PlacementStepModel({
    required this.sessionId,
    required this.completed,
    required this.step,
    required this.maxSteps,
    required this.estimatedRating,
    required this.tierStatus,
    this.lastIsCorrect,
    this.lastFeedback,
    this.question,
    this.placedTopicId,
    required this.clearedTopicIds,
  });

  final int sessionId;
  final bool completed;
  final int step;
  final int maxSteps;
  final double estimatedRating;
  final TierStatus tierStatus;
  final bool? lastIsCorrect;
  final String? lastFeedback;
  final QuestionModel? question;
  final String? placedTopicId;
  final List<String> clearedTopicIds;

  factory PlacementStepModel.fromJson(Map<String, dynamic> json) {
    return PlacementStepModel(
      sessionId: json['session_id'] as int,
      completed: json['completed'] as bool,
      step: json['step'] as int,
      maxSteps: json['max_steps'] as int,
      estimatedRating: (json['estimated_rating'] as num).toDouble(),
      tierStatus: TierStatus.fromJson(json['tier_status'] as Map<String, dynamic>),
      lastIsCorrect: json['last_is_correct'] as bool?,
      lastFeedback: json['last_feedback'] as String?,
      question: json['question'] != null
          ? QuestionModel.fromJson(json['question'] as Map<String, dynamic>)
          : null,
      placedTopicId: json['placed_topic_id'] as String?,
      clearedTopicIds: List<String>.from((json['cleared_topic_ids'] as List?) ?? const []),
    );
  }
}

class QotdModel {
  const QotdModel({
    required this.quizDate,
    required this.completed,
    this.isCorrect,
    required this.dailyStreak,
    required this.question,
    this.submittedAnswer,
    this.expectedAnswer,
    this.expectedLatex,
    required this.solutionSteps,
  });

  final String quizDate;
  final bool completed;
  final bool? isCorrect;
  final int dailyStreak;
  final QuestionModel question;
  final String? submittedAnswer;
  final String? expectedAnswer;
  final String? expectedLatex;
  final List<String> solutionSteps;

  factory QotdModel.fromJson(Map<String, dynamic> json) {
    return QotdModel(
      quizDate: json['quiz_date'] as String,
      completed: json['completed'] as bool,
      isCorrect: json['is_correct'] as bool?,
      dailyStreak: json['daily_streak'] as int,
      question: QuestionModel.fromJson(json['question'] as Map<String, dynamic>),
      submittedAnswer: json['submitted_answer'] as String?,
      expectedAnswer: json['expected_answer'] as String?,
      expectedLatex: json['expected_latex'] as String?,
      solutionSteps: List<String>.from((json['solution_steps'] as List?) ?? const []),
    );
  }
}

class SandboxResultModel {
  const SandboxResultModel({
    required this.input,
    required this.operation,
    required this.result,
    required this.resultLatex,
  });

  final String input;
  final String operation;
  final String result;
  final String resultLatex;

  factory SandboxResultModel.fromJson(Map<String, dynamic> json) {
    return SandboxResultModel(
      input: json['input'] as String,
      operation: json['operation'] as String,
      result: json['result'] as String,
      resultLatex: json['result_latex'] as String,
    );
  }
}

class ForfeitSolutionModel {
  const ForfeitSolutionModel({
    required this.expectedAnswer,
    required this.expectedLatex,
    required this.solutionSteps,
  });

  final String expectedAnswer;
  final String expectedLatex;
  final List<String> solutionSteps;

  factory ForfeitSolutionModel.fromJson(Map<String, dynamic> json) {
    return ForfeitSolutionModel(
      expectedAnswer: json['expected_answer'] as String,
      expectedLatex: json['expected_latex'] as String,
      solutionSteps: List<String>.from(json['solution_steps'] as List),
    );
  }
}

class ReviewDueModel {
  const ReviewDueModel({
    required this.topicId,
    required this.title,
    required this.branch,
    required this.tier,
    required this.difficultyWeight,
    required this.reviewIntervalDays,
    this.nextReviewAt,
  });

  final String topicId;
  final String title;
  final String branch;
  final String tier;
  final int difficultyWeight;
  final int reviewIntervalDays;
  final String? nextReviewAt;

  factory ReviewDueModel.fromJson(Map<String, dynamic> json) {
    return ReviewDueModel(
      topicId: json['topic_id'] as String,
      title: json['title'] as String,
      branch: json['branch'] as String,
      tier: json['tier'] as String,
      difficultyWeight: json['difficulty_weight'] as int,
      reviewIntervalDays: json['review_interval_days'] as int,
      nextReviewAt: json['next_review_at'] as String?,
    );
  }
}

class DriveBackupModel {
  const DriveBackupModel({
    required this.uploaded,
    required this.folderId,
    required this.filename,
    required this.message,
  });

  final bool uploaded;
  final String folderId;
  final String filename;
  final String message;

  factory DriveBackupModel.fromJson(Map<String, dynamic> json) {
    return DriveBackupModel(
      uploaded: json['uploaded'] as bool,
      folderId: json['folder_id'] as String,
      filename: json['filename'] as String,
      message: json['message'] as String,
    );
  }
}
