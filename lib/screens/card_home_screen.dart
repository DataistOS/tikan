// lib/screens/card_home_screen.dart
import 'package:flutter/material.dart';
import '../models/tikan_card.dart';
import '../services/tikan_card_service.dart';
import '../widgets/customer_card_view.dart';

class CardHomeScreen extends StatefulWidget {
  final String baseUrl;
  final List<TikanCard> fallbackCards;

  const CardHomeScreen({
    super.key,
    this.baseUrl = 'http://127.0.0.1:8090',
    this.fallbackCards = TikanCard.sampleCards,
  });

  @override
  State<CardHomeScreen> createState() => _CardHomeScreenState();
}

class _CardHomeScreenState extends State<CardHomeScreen> {
  late final TikanCardService _cardService;
  late List<TikanCard> _cards;
  bool _isLoading = true;
  int _selectedIndex = 0;

  @override
  void initState() {
    super.initState();
    _cards = widget.fallbackCards;
    _cardService = TikanCardService(baseUrl: widget.baseUrl);
    _loadCards();
  }

  Future<void> _loadCards() async {
    setState(() {
      _isLoading = true;
    });

    try {
      final fetched = await _cardService.fetchCards();
      if (!mounted) return;
      setState(() {
        _cards = fetched.isNotEmpty ? fetched : widget.fallbackCards;
        _selectedIndex = 0;
        _isLoading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _cards = widget.fallbackCards;
        _selectedIndex = 0;
        _isLoading = false;
      });
    }
  }

  @override
  void dispose() {
    _cardService.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final activeCard = _cards.isNotEmpty ? _cards[_selectedIndex] : null;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Tikan'),
        actions: [
          IconButton(
            onPressed: _isLoading ? null : _loadCards,
            icon: const Icon(Icons.refresh),
            tooltip: 'Refresh',
          ),
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : activeCard == null
          ? const Center(child: Text('No card found'))
          : Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  CustomerCardView(card: activeCard),
                  if (_cards.length > 1) ...[
                    const SizedBox(height: 20),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      alignment: WrapAlignment.center,
                      children: List.generate(_cards.length, (index) {
                        final item = _cards[index];
                        return ChoiceChip(
                          label: Text(item.cardTitle),
                          selected: _selectedIndex == index,
                          onSelected: (_) {
                            setState(() {
                              _selectedIndex = index;
                            });
                          },
                        );
                      }),
                    ),
                  ],
                ],
              ),
            ),
    );
  }
}
