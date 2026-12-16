# Tikan

Minimalist Flutter app for displaying customer cards and balances backed by the `upupa` BaaS collection (`tikan`).

## Features

- Displays customer card details (`card_number`, `holder_name`, `card_title`, `status`) and formatted `balance` + `currency`.
- Switches between multiple cards and refreshes live data from Upupa via `upupa_dart`.
- Falls back to built-in sample cards when the backend is unreachable or returns no records.

## Configuration & Run

```bash
flutter pub get
dart analyze
flutter test
```