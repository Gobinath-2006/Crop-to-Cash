class UserProfileModel {
  final String id;
  final String fullName;
  final String? businessName;
  final String? village;
  final String? district;
  final String state;
  final String? farmSize;
  final String? mainCrops;
  final String verificationStatus;
  final String preferredLanguage;

  UserProfileModel({
    required this.id,
    required this.fullName,
    this.businessName,
    this.village,
    this.district,
    required this.state,
    this.farmSize,
    this.mainCrops,
    required this.verificationStatus,
    required this.preferredLanguage,
  });

  factory UserProfileModel.fromJson(Map<String, dynamic> json) => UserProfileModel(
        id: json['id']?.toString() ?? '',
        fullName: json['full_name']?.toString() ?? '',
        businessName: json['business_name']?.toString(),
        village: json['village']?.toString(),
        district: json['district']?.toString(),
        state: json['state']?.toString() ?? 'Tamil Nadu',
        farmSize: json['farm_size']?.toString(),
        mainCrops: json['main_crops']?.toString(),
        verificationStatus: json['verification_status']?.toString() ?? 'unsubmitted',
        preferredLanguage: json['preferred_language']?.toString() ?? 'ta',
      );
}

class UserModel {
  final String id;
  final String phone;
  final String role;
  final bool isVerified;
  final bool isDemo;
  final UserProfileModel? profile;

  UserModel({
    required this.id,
    required this.phone,
    required this.role,
    required this.isVerified,
    required this.isDemo,
    this.profile,
  });

  factory UserModel.fromJson(Map<String, dynamic> json) => UserModel(
        id: json['id'].toString(),
        phone: json['phone'].toString(),
        role: json['role'].toString(),
        isVerified: json['is_verified'] == true,
        isDemo: json['is_demo'] == true,
        profile: json['profile'] != null
            ? UserProfileModel.fromJson(json['profile'] as Map<String, dynamic>)
            : null,
      );
}

class MaterialCategoryModel {
  final String id;
  final String categoryKey;
  final String nameEn;
  final String nameTa;
  final List<String> possibleUses;
  final double indicativeMinPrice;
  final double indicativeMaxPrice;

  MaterialCategoryModel({
    required this.id,
    required this.categoryKey,
    required this.nameEn,
    required this.nameTa,
    required this.possibleUses,
    required this.indicativeMinPrice,
    required this.indicativeMaxPrice,
  });

  factory MaterialCategoryModel.fromJson(Map<String, dynamic> json) => MaterialCategoryModel(
        id: json['id'].toString(),
        categoryKey: json['category_key'].toString(),
        nameEn: json['name_en'].toString(),
        nameTa: json['name_ta'].toString(),
        possibleUses: List<String>.from(json['possible_uses_json'] ?? []),
        indicativeMinPrice: double.tryParse(json['indicative_min_price'].toString()) ?? 0,
        indicativeMaxPrice: double.tryParse(json['indicative_max_price'].toString()) ?? 0,
      );
}

class RawListingModel {
  final String id;
  final String categoryId;
  final String title;
  final String description;
  final double quantity;
  final double availableQuantity;
  final String unit;
  final double expectedPrice;
  final String quality;
  final String village;
  final String district;
  final String availabilityDate;
  final String status;
  final String? categoryNameEn;
  final String? categoryNameTa;
  final String? farmerName;
  final bool farmerVerified;

  RawListingModel({
    required this.id,
    required this.categoryId,
    required this.title,
    required this.description,
    required this.quantity,
    required this.availableQuantity,
    required this.unit,
    required this.expectedPrice,
    required this.quality,
    required this.village,
    required this.district,
    required this.availabilityDate,
    required this.status,
    this.categoryNameEn,
    this.categoryNameTa,
    this.farmerName,
    required this.farmerVerified,
  });

  factory RawListingModel.fromJson(Map<String, dynamic> json) => RawListingModel(
        id: json['id'].toString(),
        categoryId: json['category_id'].toString(),
        title: json['title'].toString(),
        description: json['description']?.toString() ?? '',
        quantity: double.tryParse(json['quantity'].toString()) ?? 0,
        availableQuantity: double.tryParse(json['available_quantity'].toString()) ?? 0,
        unit: json['unit']?.toString() ?? 'kg',
        expectedPrice: double.tryParse(json['expected_price'].toString()) ?? 0,
        quality: json['quality']?.toString() ?? 'Grade A',
        village: json['village']?.toString() ?? '',
        district: json['district']?.toString() ?? '',
        availabilityDate: json['availability_date']?.toString() ?? '',
        status: json['status']?.toString() ?? 'active',
        categoryNameEn: json['category_name_en']?.toString(),
        categoryNameTa: json['category_name_ta']?.toString(),
        farmerName: json['farmer_name']?.toString(),
        farmerVerified: json['farmer_verified'] == true,
      );
}

class FinishedProductModel {
  final String id;
  final String batchId;
  final String name;
  final String nameTa;
  final String description;
  final String category;
  final double price;
  final int stock;
  final double rating;
  final int ecoImpactScore;
  final String? batchNumber;
  final String? manufacturerName;
  final String? sellerName;
  final bool verifiedOrigin;

  FinishedProductModel({
    required this.id,
    required this.batchId,
    required this.name,
    required this.nameTa,
    required this.description,
    required this.category,
    required this.price,
    required this.stock,
    required this.rating,
    required this.ecoImpactScore,
    this.batchNumber,
    this.manufacturerName,
    this.sellerName,
    required this.verifiedOrigin,
  });

  factory FinishedProductModel.fromJson(Map<String, dynamic> json) => FinishedProductModel(
        id: json['id'].toString(),
        batchId: json['batch_id'].toString(),
        name: json['name'].toString(),
        nameTa: json['name_ta']?.toString() ?? '',
        description: json['description']?.toString() ?? '',
        category: json['category']?.toString() ?? '',
        price: double.tryParse(json['price'].toString()) ?? 0,
        stock: int.tryParse(json['stock'].toString()) ?? 0,
        rating: double.tryParse(json['rating'].toString()) ?? 4.5,
        ecoImpactScore: int.tryParse(json['eco_impact_score'].toString()) ?? 85,
        batchNumber: json['batch_number']?.toString(),
        manufacturerName: json['manufacturer_name']?.toString(),
        sellerName: json['seller_name']?.toString(),
        verifiedOrigin: json['verified_origin'] == true,
      );
}
