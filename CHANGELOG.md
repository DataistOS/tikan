# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] - 2026-12-16

### Added
- Initialize Flutter project structure across target platforms and release workflow (`.github/workflows/release.yml`).
- Add `TikanCard` model (`card_number`, `holder_name`, `card_title`, `balance`, `currency`, `status`) with sample cards fallback.
- Add `CustomerCardView` widget and `CardHomeScreen` with multi-card switching, manual refresh, and `UPUPA_BASE_URL` configuration.
- Add `TikanCardService` using local `upupa_dart` to fetch records from the `tikan` collection.
- Add initial widget test coverage (`test/widget_test.dart`), `README.md`, `VERSION`, and `.gitignore`.