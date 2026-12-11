import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../config/app_config.dart';

class ApiClient {
  final Dio dio;
  final FlutterSecureStorage storage;

  ApiClient({FlutterSecureStorage? secureStorage})
      : storage = secureStorage ?? const FlutterSecureStorage(),
        dio = Dio(
          BaseOptions(
            baseUrl: AppConfig.apiBaseUrl,
            connectTimeout: const Duration(seconds: 12),
            receiveTimeout: const Duration(seconds: 20),
          ),
        ) {
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await storage.read(key: 'access_token');
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
        onError: (err, handler) async {
          if (err.response?.statusCode == 401) {
            final refresh = await storage.read(key: 'refresh_token');
            if (refresh != null && refresh.isNotEmpty) {
              try {
                final refreshDio = Dio(BaseOptions(baseUrl: AppConfig.apiBaseUrl));
                final res = await refreshDio.post('/auth/refresh', data: {'refresh_token': refresh});
                final newAccess = res.data['access_token'] as String;
                final newRefresh = res.data['refresh_token'] as String;
                await storage.write(key: 'access_token', value: newAccess);
                await storage.write(key: 'refresh_token', value: newRefresh);
                err.requestOptions.headers['Authorization'] = 'Bearer $newAccess';
                final retry = await dio.fetch(err.requestOptions);
                return handler.resolve(retry);
              } catch (_) {
                await storage.deleteAll();
              }
            }
          }
          handler.next(err);
        },
      ),
    );
  }

  Future<void> saveTokens(String access, String refresh) async {
    await storage.write(key: 'access_token', value: access);
    await storage.write(key: 'refresh_token', value: refresh);
  }

  Future<void> clearTokens() async {
    await storage.deleteAll();
  }
}
