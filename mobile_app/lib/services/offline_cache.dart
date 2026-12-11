import 'package:hive_flutter/hive_flutter.dart';

class OfflineCacheService {
  static const String cacheBoxName = 'c2c_cache_box';
  static const String draftsBoxName = 'c2c_draft_listings_box';

  static Future<void> init() async {
    await Hive.initFlutter();
    await Hive.openBox(cacheBoxName);
    await Hive.openBox(draftsBoxName);
  }

  Box get _cache => Hive.box(cacheBoxName);
  Box get _drafts => Hive.box(draftsBoxName);

  Future<void> cacheListings(List<Map<String, dynamic>> listings) async {
    await _cache.put('last_listings', listings);
  }

  List<Map<String, dynamic>> getCachedListings() {
    final raw = _cache.get('last_listings');
    if (raw is List) {
      return raw.map((e) => Map<String, dynamic>.from(e as Map)).toList();
    }
    return [];
  }

  Future<void> cacheProducts(List<Map<String, dynamic>> products) async {
    await _cache.put('recent_products', products);
  }

  List<Map<String, dynamic>> getCachedProducts() {
    final raw = _cache.get('recent_products');
    if (raw is List) {
      return raw.map((e) => Map<String, dynamic>.from(e as Map)).toList();
    }
    return [];
  }

  Future<void> saveDraftListing(Map<String, dynamic> draft) async {
    final id = draft['local_id'] ?? DateTime.now().millisecondsSinceEpoch.toString();
    draft['local_id'] = id;
    draft['unsynchronized'] = true;
    await _drafts.put(id, draft);
  }

  List<Map<String, dynamic>> getDraftListings() {
    return _drafts.values
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }

  Future<void> removeDraftListing(String localId) async {
    await _drafts.delete(localId);
  }
}
