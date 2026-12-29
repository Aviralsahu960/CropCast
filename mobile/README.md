# CropCast Mobile App (Flutter Android — 100% Free)

Complete bilingual (**English & Hindi**) Android client covering:
- Sign up / Sign in (phone or email)
- Explicit privacy consent screen (location + photo storage)
- Field plot setup (`wheat`, `corn`, `pulses`)
- Camera capture with client-side JPEG compression (`max 1280px`, quality `80`)
- OpenCV retake feedback card (EN/HI)
- Action card with confidence, weather timestamp, **Yes/No maturity follow-up**, and **offline last-advice cache**
- 5-day weather forecast & threshold alerts
- Dated photo diary with single-photo deletion
- Settings: EN/HI toggle, backend Wi-Fi URL switcher, and one-tap **Delete Account & All Photos**

## Build & Install Free (No Play Store Fee)

1. Install the free **Flutter SDK** on Windows and run `flutter doctor`.
2. Inside `mobile/`, generate platform folders once:
   ```powershell
   flutter create . --platforms=android
   flutter pub get
   ```
3. Run your FastAPI backend on the same Wi-Fi network:
   ```powershell
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
4. Build a release Android `.apk` (free, zero store fees):
   ```powershell
   flutter build apk --release --dart-define=API_BASE_URL=http://<YOUR_BACKEND_URL>
   ```
5. Compute its **SHA-256 checksum** for your download page (`web/index.html`):
   ```powershell
   certutil -hashfile build\app\outputs\flutter-apk\app-release.apk SHA256
   ```
6. Upload `app-release.apk` to **GitHub Releases** so users can download it directly from your CropCast web page.
