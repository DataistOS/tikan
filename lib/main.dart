// lib/main.dart
import 'package:flutter/material.dart';
import 'screens/card_home_screen.dart';

void main() {
  const baseUrl = String.fromEnvironment(
    'UPUPA_BASE_URL',
    defaultValue: 'http://127.0.0.1:8090',
  );
  runApp(const TikanApp(baseUrl: baseUrl));
}

class TikanApp extends StatelessWidget {
  final String baseUrl;

  const TikanApp({super.key, required this.baseUrl});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Tikan',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF1F3A5F)),
        useMaterial3: true,
      ),
      home: CardHomeScreen(baseUrl: baseUrl),
    );
  }
}
