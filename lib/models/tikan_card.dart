// lib/models/tikan_card.dart
class TikanCard {
  final String id;
  final String cardNumber;
  final String holderName;
  final String cardTitle;
  final double balance;
  final String currency;
  final String status;

  const TikanCard({
    required this.id,
    required this.cardNumber,
    required this.holderName,
    required this.cardTitle,
    required this.balance,
    required this.currency,
    required this.status,
  });

  factory TikanCard.fromMap(Map<String, dynamic> map, {String id = ''}) {
    final rawBalance = map['balance'];
    final parsedBalance = switch (rawBalance) {
      num n => n.toDouble(),
      String s => double.tryParse(s) ?? 0.0,
      _ => 0.0,
    };

    return TikanCard(
      id: id,
      cardNumber: (map['card_number'] ?? '').toString(),
      holderName: (map['holder_name'] ?? '').toString(),
      cardTitle: (map['card_title'] ?? 'Tikan Card').toString(),
      balance: parsedBalance,
      currency: (map['currency'] ?? '').toString(),
      status: (map['status'] ?? 'active').toString(),
    );
  }

  static const List<TikanCard> sampleCards = [
    TikanCard(
      id: 'sample-1',
      cardNumber: '6037 •••• •••• 1428',
      holderName: 'Customer Name',
      cardTitle: 'Tikan Standard',
      balance: 1250000,
      currency: 'IRR',
      status: 'active',
    ),
    TikanCard(
      id: 'sample-2',
      cardNumber: '6037 •••• •••• 9084',
      holderName: 'Customer Name',
      cardTitle: 'Tikan Plus',
      balance: 4800000,
      currency: 'IRR',
      status: 'active',
    ),
  ];
}
