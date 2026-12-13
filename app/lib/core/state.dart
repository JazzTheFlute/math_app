import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api_client.dart';
import 'models.dart';

const _serverUrlPrefKey = 'math_app_server_url';
const _accessCodePrefKey = 'math_app_access_code';

String defaultServerUrl() {
  if (kIsWeb) {
    final origin = Uri.base.origin;
    if (origin.startsWith('http://') || origin.startsWith('https://')) {
      return origin;
    }
    return 'http://127.0.0.1:8000';
  }
  if (defaultTargetPlatform == TargetPlatform.android) {
    // Physical phones need the cloud or PC LAN/Tailscale URL; prompt immediately instead of hanging on 10.0.2.2.
    return '';
  }
  return 'http://127.0.0.1:8000';
}

final initialServerUrlProvider = Provider<String?>((ref) => null);
final initialAccessCodeProvider = Provider<String?>((ref) => null);

class ServerUrlNotifier extends Notifier<String> {
  @override
  String build() {
    final preloaded = ref.watch(initialServerUrlProvider);
    if (preloaded != null && preloaded.trim().isNotEmpty) {
      return MathApiClient.normalizeServerUrl(preloaded);
    }
    _loadSavedUrl();
    return defaultServerUrl();
  }

  Future<void> _loadSavedUrl() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getString(_serverUrlPrefKey);
    if (saved != null && saved.trim().isNotEmpty) {
      state = MathApiClient.normalizeServerUrl(saved);
    }
  }

  Future<void> setUrl(String newUrl) async {
    final cleaned = MathApiClient.normalizeServerUrl(newUrl);
    if (cleaned.isEmpty) return;
    state = cleaned;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_serverUrlPrefKey, cleaned);
  }
}

final serverUrlProvider = NotifierProvider<ServerUrlNotifier, String>(ServerUrlNotifier.new);

class AccessCodeNotifier extends Notifier<String> {
  @override
  String build() {
    final preloaded = ref.watch(initialAccessCodeProvider);
    if (preloaded != null && preloaded.trim().isNotEmpty) {
      return preloaded.trim();
    }
    _loadSavedCode();
    return '';
  }

  Future<void> _loadSavedCode() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getString(_accessCodePrefKey);
    if (saved != null && saved.trim().isNotEmpty) {
      state = saved.trim();
    }
  }

  Future<void> setCode(String newCode) async {
    final cleaned = newCode.trim();
    state = cleaned;
    final prefs = await SharedPreferences.getInstance();
    if (cleaned.isEmpty) {
      await prefs.remove(_accessCodePrefKey);
    } else {
      await prefs.setString(_accessCodePrefKey, cleaned);
    }
  }
}

final accessCodeProvider = NotifierProvider<AccessCodeNotifier, String>(AccessCodeNotifier.new);

final apiClientProvider = Provider<MathApiClient>((ref) {
  final url = ref.watch(serverUrlProvider);
  final code = ref.watch(accessCodeProvider);
  return MathApiClient(
    baseUrl: url.isEmpty ? 'http://10.0.2.2:8000' : url,
    accessCode: code,
  );
});

class ProfileNotifier extends AsyncNotifier<Profile> {
  @override
  Future<Profile> build() async {
    final api = ref.watch(apiClientProvider);
    return api.fetchProfile();
  }

  Future<void> refreshProfile() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(() => ref.read(apiClientProvider).fetchProfile());
  }

  Future<void> updateSettings({String? displayName, String? streakResetMode}) async {
    final updated = await ref.read(apiClientProvider).updateSettings(
          displayName: displayName,
          streakResetMode: streakResetMode,
        );
    state = AsyncData(updated);
  }

  Future<void> startManual({String? tier, String? topicId}) async {
    final updated = await ref.read(apiClientProvider).startManual(tier: tier, topicId: topicId);
    state = AsyncData(updated);
    ref.invalidate(topicsProvider);
    ref.invalidate(qotdProvider);
  }

  Future<void> selectTopic(String topicId) async {
    final updated = await ref.read(apiClientProvider).selectTopic(topicId);
    state = AsyncData(updated);
    ref.invalidate(topicsProvider);
  }
}

final profileProvider = AsyncNotifierProvider<ProfileNotifier, Profile>(ProfileNotifier.new);

class TopicsNotifier extends AsyncNotifier<List<TopicProgressModel>> {
  @override
  Future<List<TopicProgressModel>> build() async {
    final api = ref.watch(apiClientProvider);
    return api.fetchTopics();
  }

  Future<void> refresh() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(() => ref.read(apiClientProvider).fetchTopics());
  }
}

final topicsProvider = AsyncNotifierProvider<TopicsNotifier, List<TopicProgressModel>>(TopicsNotifier.new);

class QotdNotifier extends AsyncNotifier<QotdModel> {
  @override
  Future<QotdModel> build() async {
    final api = ref.watch(apiClientProvider);
    return api.fetchQotd();
  }

  Future<void> refresh() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(() => ref.read(apiClientProvider).fetchQotd());
  }
}

final qotdProvider = AsyncNotifierProvider<QotdNotifier, QotdModel>(QotdNotifier.new);

class DueReviewsNotifier extends AsyncNotifier<List<ReviewDueModel>> {
  @override
  Future<List<ReviewDueModel>> build() async {
    final api = ref.watch(apiClientProvider);
    return api.fetchDueReviews();
  }

  Future<void> refresh() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(() => ref.read(apiClientProvider).fetchDueReviews());
  }
}

final dueReviewsProvider = AsyncNotifierProvider<DueReviewsNotifier, List<ReviewDueModel>>(DueReviewsNotifier.new);

final topicDetailProvider = FutureProvider.family<TopicDetailModel, String>((ref, topicId) async {
  final api = ref.watch(apiClientProvider);
  return api.fetchTopicDetail(topicId);
});
