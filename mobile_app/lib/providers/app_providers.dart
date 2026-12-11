import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../localization/strings.dart';
import '../models/models.dart';
import '../services/api_client.dart';
import '../services/offline_cache.dart';

final apiClientProvider = Provider<ApiClient>((ref) => ApiClient());
final offlineCacheProvider = Provider<OfflineCacheService>((ref) => OfflineCacheService());

class LocaleNotifier extends StateNotifier<Locale> {
  LocaleNotifier() : super(const Locale('ta')) {
    _load();
  }

  Future<void> _load() async {
    final prefs = await SharedPreferences.getInstance();
    final code = prefs.getString('app_locale') ?? 'ta';
    state = Locale(code);
  }

  Future<void> toggle() async {
    final next = state.languageCode == 'ta' ? 'en' : 'ta';
    state = Locale(next);
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('app_locale', next);
  }

  Future<void> setLocale(String code) async {
    state = Locale(code);
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('app_locale', code);
  }
}

final localeProvider = StateNotifierProvider<LocaleNotifier, Locale>((ref) => LocaleNotifier());

final stringsProvider = Provider<AppStrings>((ref) {
  final locale = ref.watch(localeProvider);
  return AppStrings(locale.languageCode);
});

class ThemeModeNotifier extends StateNotifier<ThemeMode> {
  ThemeModeNotifier() : super(ThemeMode.light);

  void toggle() {
    state = state == ThemeMode.light ? ThemeMode.dark : ThemeMode.light;
  }
}

final themeModeProvider = StateNotifierProvider<ThemeModeNotifier, ThemeMode>(
  (ref) => ThemeModeNotifier(),
);

class AuthState {
  final UserModel? user;
  final bool loading;
  final String? error;

  const AuthState({this.user, this.loading = false, this.error});

  bool get isAuthenticated => user != null;
}

class AuthNotifier extends StateNotifier<AuthState> {
  final ApiClient api;

  AuthNotifier(this.api) : super(const AuthState());

  Future<bool> demoLogin(String phone) async {
    state = const AuthState(loading: true);
    try {
      final res = await api.dio.post('/auth/demo-login', data: {'phone': phone});
      await api.saveTokens(res.data['access_token'], res.data['refresh_token']);
      final user = UserModel.fromJson(res.data['user']);
      state = AuthState(user: user);
      return true;
    } catch (e) {
      state = AuthState(error: e.toString());
      return false;
    }
  }

  Future<Map<String, dynamic>?> requestOtp(String phone) async {
    final res = await api.dio.post('/auth/request-otp', data: {'phone': phone});
    return Map<String, dynamic>.from(res.data);
  }

  Future<bool> verifyOtp(String phone, String code, {String? role}) async {
    state = const AuthState(loading: true);
    try {
      final res = await api.dio.post('/auth/verify-otp', data: {
        'phone': phone,
        'code': code,
        if (role != null) 'role': role,
      });
      await api.saveTokens(res.data['access_token'], res.data['refresh_token']);
      state = AuthState(user: UserModel.fromJson(res.data['user']));
      return true;
    } catch (e) {
      state = AuthState(error: e.toString());
      return false;
    }
  }

  Future<void> selectRole(String role) async {
    final res = await api.dio.post('/users/me/role', data: {'role': role});
    state = AuthState(user: UserModel.fromJson(res.data));
  }

  Future<void> refreshProfile() async {
    try {
      final res = await api.dio.get('/users/me');
      state = AuthState(user: UserModel.fromJson(res.data));
    } catch (_) {}
  }

  Future<void> logout() async {
    try {
      await api.dio.post('/auth/logout');
    } catch (_) {}
    await api.clearTokens();
    state = const AuthState();
  }
}

final authProvider = StateNotifierProvider<AuthNotifier, AuthState>(
  (ref) => AuthNotifier(ref.watch(apiClientProvider)),
);
