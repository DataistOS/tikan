# Changelog

## [0.1.1] - 2026-12-16

### Added
- Add Archify architecture specifications and build pipeline under `docs/architecture/archify/` (`01-context`, `02-structure`, `03-flows`, `04-states`, and `tikan`) with generated HTML and delivery artifacts.
- Bump `VERSION` to `0.1.1`.
- 
## [0.1.0] - 2026-12-16

### Added
- Initialize Flutter project structure across target platforms and release workflow (`.github/workflows/release.yml`).
- Add `TikanCard` model (`card_number`, `holder_name`, `card_title`, `balance`, `currency`, `status`) with sample cards fallback.
- Add `CustomerCardView` widget and `CardHomeScreen` with multi-card switching, manual refresh, and `UPUPA_BASE_URL` configuration.
- Add `TikanCardService` using local `upupa_dart` to fetch records from the `tikan` collection.
- Add initial widget test coverage (`test/widget_test.dart`), `README.md`, `VERSION`, and `.gitignore`.