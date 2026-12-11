class AppConfig {
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000/api/v1',
  );

  static const String defaultLocale = 'ta';

  static const List<String> tamilNaduDistricts = [
    'Coimbatore',
    'Madurai',
    'Theni',
    'Dindigul',
    'Virudhunagar',
    'Erode',
    'Thanjavur',
    'Tirunelveli',
    'Salem',
    'Ramanathapuram',
  ];
}
