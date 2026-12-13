import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'core/api_client.dart';
import 'core/state.dart';
import 'features/home/home_screen.dart';
import 'features/onboarding/onboarding_screen.dart';
import 'features/settings/settings_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  String? savedUrl;
  try {
    final prefs = await SharedPreferences.getInstance();
    savedUrl = prefs.getString('math_app_server_url');
  } catch (_) {}

  runApp(
    ProviderScope(
      overrides: [
        initialServerUrlProvider.overrideWithValue(savedUrl),
      ],
      child: const MathAppRoot(),
    ),
  );
}

class MathAppRoot extends ConsumerWidget {
  const MathAppRoot({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final serverUrl = ref.watch(serverUrlProvider);

    return MaterialApp(
      title: 'Math App',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo),
        useMaterial3: true,
      ),
      home: serverUrl.isEmpty
          ? const _ServerSetupScreen()
          : _ConnectedHomeGate(serverUrl: serverUrl),
    );
  }
}

class _ConnectedHomeGate extends ConsumerWidget {
  const _ConnectedHomeGate({required this.serverUrl});

  final String serverUrl;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profileAsync = ref.watch(profileProvider);

    return profileAsync.when(
      loading: () => Scaffold(
        appBar: AppBar(title: const Text('Math App')),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const CircularProgressIndicator(),
                const SizedBox(height: 16),
                Text(
                  'Connecting to $serverUrl...',
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 16),
                OutlinedButton.icon(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(builder: (_) => const SettingsScreen()),
                    );
                  },
                  icon: const Icon(Icons.settings),
                  label: const Text('Change Server URL'),
                ),
              ],
            ),
          ),
        ),
      ),
      error: (err, _) => _ConnectionErrorScreen(
        serverUrl: serverUrl,
        error: err.toString(),
        onRetry: () => ref.read(profileProvider.notifier).refreshProfile(),
      ),
      data: (profile) => profile.isOnboarded
          ? HomeScreen(profile: profile)
          : const OnboardingScreen(),
    );
  }
}

class _ServerSetupScreen extends ConsumerStatefulWidget {
  const _ServerSetupScreen();

  @override
  ConsumerState<_ServerSetupScreen> createState() => _ServerSetupScreenState();
}

class _ServerSetupScreenState extends ConsumerState<_ServerSetupScreen> {
  final _urlController = TextEditingController(text: 'http://192.168.1.');
  bool _testing = false;
  String? _error;

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  Future<void> _connect([String? overrideUrl]) async {
    final raw = (overrideUrl ?? _urlController.text).trim().replaceAll(RegExp(r'/+$'), '');
    if (raw.isEmpty) return;
    setState(() {
      _testing = true;
      _error = null;
    });
    try {
      final ok = await MathApiClient(baseUrl: raw).checkHealth();
      if (!ok) {
        setState(() => _error = 'Server at $raw did not return status ok.');
        return;
      }
      await ref.read(serverUrlProvider.notifier).setUrl(raw);
      ref.invalidate(profileProvider);
    } catch (err) {
      setState(() => _error = err.toString());
    } finally {
      if (mounted) setState(() => _testing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: const Text('Connect to Math App Server')),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 480),
          child: ListView(
            padding: const EdgeInsets.all(24),
            children: [
              const Icon(Icons.lan_outlined, size: 52, color: Colors.indigo),
              const SizedBox(height: 16),
              Text(
                'Enter your Windows PC Server URL',
                style: theme.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 8),
              Text(
                'Start scripts\\start_math_app.bat on your PC and enter the Android (Wi-Fi) or Tailscale URL it prints (for example: http://192.168.1.50:8000 or http://100.x.x.x:8000).',
                style: theme.textTheme.bodyMedium,
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 20),
              TextField(
                controller: _urlController,
                keyboardType: TextInputType.url,
                onSubmitted: (_) => _connect(),
                decoration: const InputDecoration(
                  labelText: 'Server URL',
                  hintText: 'http://192.168.1.50:8000',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  ActionChip(
                    label: const Text('Emulator (10.0.2.2:8000)'),
                    onPressed: _testing ? null : () => _connect('http://10.0.2.2:8000'),
                  ),
                ],
              ),
              if (_error != null) ...[
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: theme.colorScheme.errorContainer,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(_error!, style: TextStyle(color: theme.colorScheme.onErrorContainer)),
                ),
              ],
              const SizedBox(height: 18),
              FilledButton.icon(
                onPressed: _testing ? null : () => _connect(),
                icon: const Icon(Icons.link),
                label: Text(_testing ? 'Connecting...' : 'Connect'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ConnectionErrorScreen extends StatelessWidget {
  const _ConnectionErrorScreen({
    required this.serverUrl,
    required this.error,
    required this.onRetry,
  });

  final String serverUrl;
  final String error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Math App')),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 520),
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.cloud_off, size: 56, color: Colors.indigo),
                const SizedBox(height: 16),
                Text(
                  'Cannot reach backend at $serverUrl',
                  style: Theme.of(context).textTheme.titleLarge,
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 8),
                Text(
                  error,
                  style: Theme.of(context).textTheme.bodySmall,
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 20),
                Wrap(
                  spacing: 12,
                  runSpacing: 8,
                  children: [
                    FilledButton.icon(
                      onPressed: onRetry,
                      icon: const Icon(Icons.refresh),
                      label: const Text('Retry'),
                    ),
                    OutlinedButton.icon(
                      onPressed: () {
                        Navigator.of(context).push(
                          MaterialPageRoute<void>(builder: (_) => const SettingsScreen()),
                        );
                      },
                      icon: const Icon(Icons.settings),
                      label: const Text('Configure Server URL'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
