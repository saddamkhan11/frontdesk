// SocietyDesk mobile app = a thin "WebView" shell around the live website.
//
// WHY a WebView instead of a second, fully native app?
//  * One codebase: every feature (chat, dues, complaints...) is built once in Next.js,
//    and the phone app gets it automatically, with no duplicate UI to maintain.
//  * The website is already mobile responsive, so it looks right on a phone.
//  * Security stays the same: login is Supabase, and the backend + RLS check every request.
//
// What this shell adds on top of a plain browser:
//  1. Full-screen app with its own icon/name (no address bar).
//  2. Links to WhatsApp / phone / email open the real apps (the reminder feature uses wa.me links).
//  3. Android back button goes back a page instead of closing the app.
//  4. Offline screen with a Retry button.
//  5. File picker, so admins can upload bylaws/minutes PDFs from the phone.
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'package:webview_flutter_android/webview_flutter_android.dart';

// The deployed site (AWS EC2 + Caddy HTTPS). Change it here to point the app elsewhere.
const String kAppUrl = 'https://frontdesk.atomtechsolution.com';
const Color kBrand = Color(0xFF047857); // same emerald green as the website

void main() => runApp(const SocietyDeskApp());

class SocietyDeskApp extends StatelessWidget {
  const SocietyDeskApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'SocietyDesk',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: kBrand, useMaterial3: true),
      home: const WebShell(),
    );
  }
}

class WebShell extends StatefulWidget {
  const WebShell({super.key});

  @override
  State<WebShell> createState() => _WebShellState();
}

class _WebShellState extends State<WebShell> {
  late final WebViewController _controller;
  int _progress = 0;      // 0-100, drives the thin loading bar
  bool _failed = false;   // true -> show the offline screen

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted) // Next.js needs JavaScript
      ..setBackgroundColor(Colors.white)
      ..setNavigationDelegate(NavigationDelegate(
        onProgress: (p) => setState(() => _progress = p),
        onPageStarted: (_) => setState(() => _failed = false),
        // Only a failure of the main page means "offline"; a broken image should not.
        onWebResourceError: (e) {
          if (e.isForMainFrame ?? true) setState(() => _failed = true);
        },
        onNavigationRequest: _onNavigation,
      ))
      ..loadRequest(Uri.parse(kAppUrl));

    // Android only: let <input type="file"> open the phone's file picker (PDF upload).
    final platform = _controller.platform;
    if (platform is AndroidWebViewController) {
      platform.setOnShowFileSelector(_pickFiles);
    }
  }

  /// Our own site stays inside the app; everything else (wa.me, tel:, mailto:, other
  /// websites) opens in the matching phone app, e.g. WhatsApp for reminder links.
  NavigationDecision _onNavigation(NavigationRequest request) {
    final uri = Uri.parse(request.url);
    final isOurSite = uri.host == Uri.parse(kAppUrl).host ||
        uri.host.endsWith('.supabase.co'); // login calls go to Supabase
    if (isOurSite && (uri.scheme == 'https' || uri.scheme == 'http')) {
      return NavigationDecision.navigate;
    }
    launchUrl(uri, mode: LaunchMode.externalApplication);
    return NavigationDecision.prevent;
  }

  Future<List<String>> _pickFiles(FileSelectorParams params) async {
    final result = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: const ['pdf', 'csv'], // documents page = PDF, dues upload = CSV
      allowMultiple: params.mode == FileSelectorMode.openMultiple,
    );
    if (result == null) return []; // user cancelled
    return result.files
        .where((f) => f.path != null)
        .map((f) => Uri.file(f.path!).toString())
        .toList();
  }

  void _retry() {
    setState(() => _failed = false);
    _controller.reload();
  }

  @override
  Widget build(BuildContext context) {
    // PopScope: the Android back button goes back inside the website first,
    // and only closes the app when there is no page to go back to.
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) async {
        if (didPop) return;
        if (await _controller.canGoBack()) {
          _controller.goBack();
        } else if (context.mounted) {
          Navigator.of(context).maybePop();
        }
      },
      child: Scaffold(
        backgroundColor: Colors.white,
        body: SafeArea(
          child: Stack(children: [
            if (!_failed) WebViewWidget(controller: _controller),
            if (_failed) _OfflineView(onRetry: _retry),
            if (_progress < 100 && !_failed)
              LinearProgressIndicator(value: _progress / 100, color: kBrand, minHeight: 3),
          ]),
        ),
      ),
    );
  }
}

class _OfflineView extends StatelessWidget {
  const _OfflineView({required this.onRetry});
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          const Icon(Icons.wifi_off_rounded, size: 64, color: kBrand),
          const SizedBox(height: 16),
          const Text('No internet connection',
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.w600)),
          const SizedBox(height: 8),
          const Text('Check your connection and try again.', textAlign: TextAlign.center),
          const SizedBox(height: 24),
          FilledButton.icon(onPressed: onRetry, icon: const Icon(Icons.refresh), label: const Text('Retry')),
        ]),
      ),
    );
  }
}
