class AppStrings {
  final String lang;
  const AppStrings(this.lang);

  bool get isTamil => lang == 'ta';

  String tr(String ta, String en) => isTamil ? ta : en;

  String get appTitle => tr('கிராப் டு கேஷ்', 'Crop to Cash');
  String get tagline => tr(
        'ஒவ்வொரு பயிர் கழிவிலும் ஒரு புதிய வருமானம்.',
        'Turn Every Crop into an Opportunity.',
      );
  String get heroHeading => tr(
        'உங்கள் விவசாயக் கழிவுகள் இனி வருமானமாக மாறட்டும்!',
        'Your Farm Waste Has a Future.',
      );
  String get heroSubheading => tr(
        'விவசாயக் கழிவுகளை மதிப்புமிக்க பசுமைப் பொருட்களாக மாற்றும் நிறுவனங்களுடன் இணையுங்கள்.',
        'Connect agricultural waste with businesses that transform it into valuable products.',
      );
  String get exploreMarketplace => tr('சந்தையைப் பார்க்க', 'Explore Marketplace');
  String get startSelling => tr('விற்பனை தொடங்கு', 'Start Selling');
  String get scanWaste => tr('AI கழிவு ஸ்கேன்', 'Scan Agricultural Waste');
  String get scannerTitle => tr(
        'AI மூலம் விவசாயக் கழிவுகளை அடையாளம் காணுங்கள்.',
        'AI Waste Scanner',
      );
  String get scannerDisclaimer => tr(
        'விலைகள் மற்றும் பரிந்துரைகள் மதிப்பீடுகள் மட்டுமே; உத்தரவாதம் அல்ல.',
        'Prices and recommendations are estimates, not guarantees. Actual values depend on quality, location, demand and market conditions.',
      );
  String get login => tr('உள்நுழைக', 'Login');
  String get getStarted => tr('தொடங்கவும்', 'Get Started');
  String get rawMaterials => tr('மூலப்பொருட்கள்', 'Explore Materials');
  String get ecoProducts => tr('பசுமைப் பொருட்கள்', 'Eco Products');
  String get howItWorks => tr('செயல்முறை', 'How It Works');
  String get aboutUs => tr('எங்களைப் பற்றி', 'About Us');
  String get dashboard => tr('டாஷ்போர்டு', 'Dashboard');
  String get cart => tr('வணிகக் கூடை', 'Cart');
  String get wishlist => tr('விருப்பப் பட்டியல்', 'Wishlist');
  String get traceability => tr('பொருளின் பயணம்', 'Traceability');
  String get offlineBanner => tr(
        'ஆஃப்லைன் பயன்முறை: வரைவுகள் உள்ளூரில் சேமிக்கப்பட்டுள்ளன',
        'Offline Mode: Unsynchronized drafts stored locally',
      );
}
