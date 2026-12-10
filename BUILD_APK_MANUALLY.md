# Building the TrueFrame-X APK manually

The app needs the server's API key to talk to the backend. The key is **not** stored in the app's source code; it is
added while the APK is being built. `build_apk.bat` does this for you. If you build by hand, you must pass the key
yourself, or the app will build fine but every request will be rejected (401).

## 1. Find the key

Open `backend\.env` in Notepad. The line looks like:

```
API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

Copy everything after `API_KEY=`. Treat it like a password: don't paste it into chats, screenshots or commits.

## 2. Build

Open a terminal in the `android_app` folder and run (replace `<key>` with the copied value):

```
flutter pub get
flutter build apk --release --dart-define=TFX_API_KEY=<key>
```

For a debug build use `--debug` instead of `--release`, with the same `--dart-define`.

The APK is written to:

```
android_app\build\app\outputs\flutter-apk\app-release.apk
```

Copy it to `release\` and give it the next version name, e.g. `TrueFrame-X_v1.4_Release.apk`.

## 3. Check it works

Install the APK on a phone and run one real check: **Scan → Photo**, pick any photo. If a verdict comes back, the key
is correct. If the scan fails with an error (the server answers 401 / "Invalid or missing API key"), the key was
missing or wrong at build time — rebuild with the correct `--dart-define`.

Note: **Settings → Server → Test connection** only checks that the server is reachable; it passes even with a wrong
key, so it is not enough on its own.

## If the key ever changes

1. Put the new value in `backend\.env` (`API_KEY=...`) and restart the backend.
2. Rebuild the APK with the new key (step 2) and reinstall it on every phone.
3. Reconnect the dashboard: it will ask for the new key automatically.
