import 'dart:convert';
import 'package:http/http.dart' as http;

import 'models.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode});
  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

class MathApiClient {
  MathApiClient({required String baseUrl, String accessCode = '', http.Client? client})
      : baseUrl = normalizeServerUrl(baseUrl),
        accessCode = accessCode.trim(),
        _client = client ?? http.Client();

  final String baseUrl;
  final String accessCode;
  final http.Client _client;

  static String normalizeServerUrl(String raw) {
    var cleaned = raw.trim().replaceAll(RegExp(r'/+$'), '');
    if (cleaned.isEmpty) return '';
    if (!cleaned.startsWith('http://') && !cleaned.startsWith('https://')) {
      final looksLikeIpOrLocal = RegExp(r'^(\d+\.|localhost\b)').hasMatch(cleaned);
      cleaned = '${looksLikeIpOrLocal ? 'http' : 'https'}://$cleaned';
    }
    return cleaned;
  }

  Uri _uri(String path) => Uri.parse('$baseUrl$path');

  Future<dynamic> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
    Duration timeout = const Duration(seconds: 30),
  }) async {
    final uri = _uri(path);
    final headers = <String, String>{
      'Content-Type': 'application/json',
      if (accessCode.isNotEmpty) 'X-Access-Code': accessCode,
    };
    late final http.Response response;
    try {
      switch (method) {
        case 'GET':
          response = await _client.get(uri, headers: headers).timeout(timeout);
          break;
        case 'POST':
          response = await _client
              .post(uri, headers: headers, body: body != null ? jsonEncode(body) : null)
              .timeout(timeout);
          break;
        case 'PATCH':
          response = await _client
              .patch(uri, headers: headers, body: body != null ? jsonEncode(body) : null)
              .timeout(timeout);
          break;
        default:
          throw ApiException('Unsupported HTTP method: $method');
      }
    } catch (err) {
      throw ApiException('Unable to reach server at $baseUrl ($err)');
    }

    if (response.statusCode < 200 || response.statusCode >= 300) {
      String msg = 'Request failed (${response.statusCode})';
      try {
        final decoded = jsonDecode(response.body);
        if (decoded is Map<String, dynamic> && decoded['detail'] != null) {
          msg = decoded['detail'].toString();
        }
      } catch (_) {}
      throw ApiException(msg, statusCode: response.statusCode);
    }

    if (response.body.isEmpty) return null;
    return jsonDecode(response.body);
  }

  Future<bool> checkHealth() async {
    final data = await _request('GET', '/health', timeout: const Duration(seconds: 65)) as Map<String, dynamic>;
    return data['status'] == 'ok';
  }

  Future<Profile> fetchProfile() async {
    final data = await _request('GET', '/api/v1/profile', timeout: const Duration(seconds: 65)) as Map<String, dynamic>;
    return Profile.fromJson(data);
  }

  Future<Profile> updateSettings({String? displayName, String? streakResetMode}) async {
    final body = <String, dynamic>{};
    if (displayName != null) body['display_name'] = displayName;
    if (streakResetMode != null) body['streak_reset_mode'] = streakResetMode;
    final data = await _request('PATCH', '/api/v1/settings', body: body) as Map<String, dynamic>;
    return Profile.fromJson(data);
  }

  Future<Profile> startManual({String? tier, String? topicId}) async {
    final body = <String, dynamic>{};
    if (tier != null) body['tier'] = tier;
    if (topicId != null) body['topic_id'] = topicId;
    final data = await _request('POST', '/api/v1/onboarding/manual', body: body) as Map<String, dynamic>;
    return Profile.fromJson(data);
  }

  Future<PlacementStartModel> startPlacement({int maxSteps = 10}) async {
    final data = await _request('POST', '/api/v1/placement/start?max_steps=$maxSteps') as Map<String, dynamic>;
    return PlacementStartModel.fromJson(data);
  }

  Future<PlacementStepModel> submitPlacementAnswer(
    int sessionId, {
    required String action,
    String? answer,
  }) async {
    final data = await _request(
      'POST',
      '/api/v1/placement/$sessionId/answer',
      body: {'action': action, 'answer': ?answer},
    ) as Map<String, dynamic>;
    return PlacementStepModel.fromJson(data);
  }

  Future<List<TopicProgressModel>> fetchTopics() async {
    final data = await _request('GET', '/api/v1/topics') as List<dynamic>;
    return data.map((e) => TopicProgressModel.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<TopicDetailModel> fetchTopicDetail(String topicId) async {
    final data = await _request('GET', '/api/v1/topics/$topicId') as Map<String, dynamic>;
    return TopicDetailModel.fromJson(data);
  }

  Future<Profile> selectTopic(String topicId) async {
    final data = await _request('POST', '/api/v1/topics/$topicId/select') as Map<String, dynamic>;
    return Profile.fromJson(data);
  }

  Future<SandboxResultModel> evaluateSandbox(String expression, String operation) async {
    final data = await _request(
      'POST',
      '/api/v1/sandbox/evaluate',
      body: {'expression': expression, 'operation': operation},
    ) as Map<String, dynamic>;
    return SandboxResultModel.fromJson(data);
  }

  Future<QuestionModel> fetchNextPractice({bool forceNew = false}) async {
    final data = await _request('GET', '/api/v1/practice/next?force_new=$forceNew') as Map<String, dynamic>;
    return QuestionModel.fromJson(data);
  }

  Future<ForfeitSolutionModel> forfeitPracticeSolution() async {
    final data = await _request('POST', '/api/v1/practice/forfeit-solution') as Map<String, dynamic>;
    return ForfeitSolutionModel.fromJson(data);
  }

  Future<AnswerFeedbackModel> submitPracticeAnswer(String answer) async {
    final data = await _request(
      'POST',
      '/api/v1/practice/submit',
      body: {'answer': answer},
    ) as Map<String, dynamic>;
    return AnswerFeedbackModel.fromJson(data);
  }

  Future<QotdModel> fetchQotd() async {
    final data = await _request('GET', '/api/v1/qotd') as Map<String, dynamic>;
    return QotdModel.fromJson(data);
  }

  Future<AnswerFeedbackModel> submitQotd(String answer) async {
    final data = await _request(
      'POST',
      '/api/v1/qotd/submit',
      body: {'answer': answer},
    ) as Map<String, dynamic>;
    return AnswerFeedbackModel.fromJson(data);
  }

  Future<List<ReviewDueModel>> fetchDueReviews() async {
    final data = await _request('GET', '/api/v1/review/due') as List<dynamic>;
    return data.map((e) => ReviewDueModel.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<QuestionModel> fetchNextReview({String? topicId}) async {
    final query = topicId != null ? '?topic_id=$topicId' : '';
    final data = await _request('GET', '/api/v1/review/next$query') as Map<String, dynamic>;
    return QuestionModel.fromJson(data);
  }

  Future<AnswerFeedbackModel> submitReview(String answer) async {
    final data = await _request(
      'POST',
      '/api/v1/review/submit',
      body: {'answer': answer},
    ) as Map<String, dynamic>;
    return AnswerFeedbackModel.fromJson(data);
  }

  Future<DriveBackupModel> backupToDrive() async {
    final data = await _request('POST', '/api/v1/backup/drive') as Map<String, dynamic>;
    return DriveBackupModel.fromJson(data);
  }
}
