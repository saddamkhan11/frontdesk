# SocietyDesk Android app (Flutter WebView)

A thin Android app that opens the live site **https://frontdesk.atomtechsolution.com** full screen.

**Why a WebView and not a second native app?** The website is already mobile responsive, so the app reuses it:
- One codebase, so every web feature appears in the app immediately.
- Security stays in the backend (Supabase login, role checks, RLS).

What the app adds on top of a browser (all in [`lib/main.dart`](lib/main.dart)):

| Feature | Why |
|---|---|
| Full screen, own name + icon | Feels like an app, no address bar |
| WhatsApp / phone / email links open the real apps | Reminder cards use `wa.me` links |
| Android back button goes back a page | Instead of closing the app |
| Offline screen with **Retry** | Clear message when there is no internet |
| File picker for `<input type="file">` | Admins can upload bylaws/minutes PDFs from the phone |

## Install the ready APK
After a build, the APK is at `build/app/outputs/flutter-apk/app-release.apk`.
Copy it to the phone (USB, Google Drive or WhatsApp to yourself), open it, and allow "Install unknown apps" when Android asks.

## Build it yourself
```powershell
cd mobile
flutter pub get
flutter build apk --release
```
Run on a connected phone or emulator while developing: `flutter run`.

To point the app at another server, change `kAppUrl` at the top of `lib/main.dart`.

> This release APK is signed with the debug key, which is fine for testing and demos.
> Publishing on Google Play needs your own upload key (see Flutter's "Build and release an Android app" guide).
