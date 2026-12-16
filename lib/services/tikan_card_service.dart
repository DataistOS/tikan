// lib/services/tikan_card_service.dart
import 'package:upupa_dart/upupa_dart.dart';
import '../models/tikan_card.dart';

class TikanCardService {
  final UpupaClient _client;
  final String collectionName;

  TikanCardService({
    required String baseUrl,
    this.collectionName = 'tikan',
    AuthStore? authStore,
  }) : _client = UpupaClient(baseUrl, authStore: authStore);

  Future<List<TikanCard>> fetchCards({int page = 1, int perPage = 30}) async {
    final records = await _client.records.getList(
      collectionName,
      page: page,
      perPage: perPage,
    );

    return records
        .map((record) => TikanCard.fromMap(record.data, id: record.id))
        .toList();
  }

  void dispose() {
    _client.dispose();
  }
}
