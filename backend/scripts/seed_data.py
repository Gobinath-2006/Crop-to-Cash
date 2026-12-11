"""Idempotent database seed script for Crop to Cash (Tamil Nadu agricultural circular economy).

Clearly labels all sample accounts and demo transactions.
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import uuid

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.models.entities import (
    BatchMaterialConsumption,
    CustomerOrder,
    CustomerOrderItem,
    FinishedProduct,
    InventoryLot,
    ListingImage,
    MaterialCategory,
    Notification,
    Payment,
    ProductImage,
    ProductTraceabilityEvent,
    ProductionBatch,
    Quotation,
    RawMaterialListing,
    RawMaterialOrder,
    User,
    UserProfile,
)
from app.security.auth import hash_password


CATEGORIES_SEED = [
    {
        "category_key": "coconut_husk",
        "name_en": "Coconut Husk",
        "name_ta": "தேங்காய் நார் மட்டை",
        "description_en": "Fibrous outer husk of mature coconuts, rich in coir fibre and cocopeat.",
        "description_ta": "நார் மற்றும் கோகோபீட் நிறைந்த முதிர்ந்த தேங்காயின் வெளிப்புற மட்டை.",
        "possible_uses_json": ["Coir Fibre", "Cocopeat Grow Blocks", "Coir Mats & Ropes", "Erosion Control Blankets"],
        "quality_tips_en": "Keep husks sun-dried and free from mold for higher fibre yield.",
        "quality_tips_ta": "அதிக நார் தரத்திற்கு மட்டைகளை வெயிலில் உலர்த்தி பூஞ்சை இல்லாமல் வைக்கவும்.",
        "image_url": "assets/images/materials/coconut_husk.jpg",
        "indicative_min_price": Decimal("4.50"),
        "indicative_max_price": Decimal("11.00"),
    },
    {
        "category_key": "coconut_shell",
        "name_en": "Coconut Shell",
        "name_ta": "தேங்காய் சிரட்டை",
        "description_en": "Hard inner endocarp shells ideal for activated carbon, charcoal, and eco handicrafts.",
        "description_ta": "செயல்படுத்தப்பட்ட கரி, எரிபொருள் மற்றும் கைவினைப் பொருட்களுக்கு ஏற்ற கடினமான சிரட்டை.",
        "possible_uses_json": ["Activated Carbon", "Shell Charcoal Briquettes", "Eco Bowls & Handicrafts"],
        "quality_tips_en": "Remove residual copra meat and dry thoroughly before packing.",
        "quality_tips_ta": "உள்ளே உள்ள தேங்காய் எச்சங்களை அகற்றி நன்கு உலர்த்தவும்.",
        "image_url": "assets/images/materials/coconut_shell.jpg",
        "indicative_min_price": Decimal("10.00"),
        "indicative_max_price": Decimal("22.00"),
    },
    {
        "category_key": "rice_husk",
        "name_en": "Rice Husk",
        "name_ta": "நெல் உமி",
        "description_en": "Silica-rich outer hull separated during paddy milling in Cauvery delta belts.",
        "description_ta": "நெல் அரைக்கும் போது கிடைக்கும் சிலிக்கா நிறைந்த உமி.",
        "possible_uses_json": ["Biomass Pellets", "Rice Husk Ash Silica", "Particle Boards", "Biochar"],
        "quality_tips_en": "Store in dry sacks away from rain to preserve calorific value.",
        "quality_tips_ta": "மழை ஈரப்பதம் படாமல் உலர்ந்த சாக்குகளில் சேமிக்கவும்.",
        "image_url": "assets/images/materials/rice_husk.jpg",
        "indicative_min_price": Decimal("3.50"),
        "indicative_max_price": Decimal("8.00"),
    },
    {
        "category_key": "sugarcane_bagasse",
        "name_en": "Sugarcane Bagasse",
        "name_ta": "கரும்பு சக்கை",
        "description_en": "Dry pulpy fibrous residue remaining after sugarcane juice extraction.",
        "description_ta": "கரும்பு சாறு பிழிந்த பின் கிடைக்கும் நார்ச்சத்துள்ள சக்கை.",
        "possible_uses_json": ["Biodegradable Tableware", "Eco Paper Pulp", "Cogeneration Biomass"],
        "quality_tips_en": "Bale within 48 hours after partial sun drying to avoid fermentation.",
        "quality_tips_ta": "புளிப்பு ஏற்படாமல் இருக்க வெயிலில் சிறிது உலர்த்தி கட்டுகளாக்கவும்.",
        "image_url": "assets/images/materials/sugarcane_bagasse.jpg",
        "indicative_min_price": Decimal("2.50"),
        "indicative_max_price": Decimal("6.50"),
    },
    {
        "category_key": "banana_stem",
        "name_en": "Banana Stem",
        "name_ta": "வாழைத் தண்டு நார்",
        "description_en": "Post-harvest pseudostems from banana plantations ideal for natural fibre extraction.",
        "description_ta": "அறுவடைக்குப் பின் கிடைக்கும் வாழைத் தண்டு — இயற்கை நார் மற்றும் காகிதத்திற்கு ஏற்றது.",
        "possible_uses_json": ["Banana Fibre Yarn", "Biodegradable Packaging", "Liquid Organic Fertilizer"],
        "quality_tips_en": "Harvest fresh stems cleanly without soil contamination.",
        "quality_tips_ta": "மண் ஒட்டாமல் சுத்தமாக வெட்டி சேகரிக்கவும்.",
        "image_url": "assets/images/materials/banana_stem.jpg",
        "indicative_min_price": Decimal("3.00"),
        "indicative_max_price": Decimal("9.00"),
    },
    {
        "category_key": "groundnut_shell",
        "name_en": "Groundnut Shell",
        "name_ta": "நிலக்கடலை தோல்",
        "description_en": "Lightweight lignocellulosic shells from decortication units.",
        "description_ta": "நிலக்கடலை உரித்த பின் கிடைக்கும் எடை குறைந்த ஓடுகள்.",
        "possible_uses_json": ["Biomass Briquettes", "Organic Mulch & Compost", "Composite Boards"],
        "quality_tips_en": "Keep free from stones and soil for direct briquette pressing.",
        "quality_tips_ta": "கல் மற்றும் மண் கலப்பில்லாமல் சுத்தமாக சேமிக்கவும்.",
        "image_url": "assets/images/materials/groundnut_shell.jpg",
        "indicative_min_price": Decimal("4.00"),
        "indicative_max_price": Decimal("9.50"),
    },
    {
        "category_key": "maize_cob",
        "name_en": "Maize Cob",
        "name_ta": "மக்காச்சோள தட்டை",
        "description_en": "Shelled corn cobs suitable for industrial absorbents, mushroom substrate, and pellets.",
        "description_ta": "மக்காச்சோளம் உதிர்த்த பின் கிடைக்கும் மையத் தட்டை.",
        "possible_uses_json": ["Mushroom Substrate", "Biofuel Pellets", "Industrial Abrasive Grit"],
        "quality_tips_en": "Sun-dry cobs to below 14% moisture to prevent fungal growth.",
        "quality_tips_ta": "பூஞ்சை தவிர்க்க ஈரப்பதம் 14% கீழ் குறையுமாறு உலர்த்தவும்.",
        "image_url": "assets/images/materials/maize_cob.jpg",
        "indicative_min_price": Decimal("3.50"),
        "indicative_max_price": Decimal("7.50"),
    },
    {
        "category_key": "paddy_straw",
        "name_en": "Paddy Straw",
        "name_ta": "நெல் வைக்கோல்",
        "description_en": "Harvested rice stalks bundled as sustainable pulp, mushroom bed, and mulch input.",
        "description_ta": "நெல் அறுவடைக்குப் பின் கிடைக்கும் வைக்கோல்.",
        "possible_uses_json": ["Mushroom Cultivation Beds", "Straw Pulp Paper", "Organic Compost", "Eco Packaging"],
        "quality_tips_en": "Dry golden straw bales fetch premium rates over wet heaps.",
        "quality_tips_ta": "ஈரமில்லாத பொன்னிற வைக்கோல் கட்டுகளுக்கு அதிக விலை கிடைக்கும்.",
        "image_url": "assets/images/materials/paddy_straw.jpg",
        "indicative_min_price": Decimal("2.50"),
        "indicative_max_price": Decimal("6.00"),
    },
]

TN_DISTRICTS = [
    ("Pollachi", "Coimbatore"),
    ("Udumalpet", "Tiruppur" if False else "Coimbatore"),
    ("Melur", "Madurai"),
    ("Periyakulam", "Theni"),
    ("Oddanchatram", "Dindigul"),
    ("Rajapalayam", "Virudhunagar"),
    ("Gobichettipalayam", "Erode"),
    ("Pattukkottai", "Thanjavur"),
    ("Ambasamudram", "Tirunelveli"),
    ("Attur", "Salem"),
    ("Paramakudi", "Ramanathapuram"),
]

FARMERS_SEED = [
    ("+919840000101", "Muthukumaravel S.", "Alampalayam", "Coimbatore", "6.5 acres", "Coconut, Banana"),
    ("+919840000102", "Karthikeyan P.", "Melur", "Madurai", "4.0 acres", "Paddy, Coconut"),
    ("+919840000103", "Selvamani R.", "Periyakulam", "Theni", "5.5 acres", "Banana, Sugarcane"),
    ("+919840000104", "Arulmozhi V.", "Oddanchatram", "Dindigul", "7.0 acres", "Maize, Groundnut"),
    ("+919840000105", "Palanisamy K.", "Rajapalayam", "Virudhunagar", "8.0 acres", "Coconut, Paddy"),
    ("+919840000106", "Natarajan M.", "Gobichettipalayam", "Erode", "5.0 acres", "Sugarcane, Banana"),
    ("+919840000107", "Senthilkumar T.", "Pattukkottai", "Thanjavur", "9.5 acres", "Paddy, Coconut"),
    ("+919840000108", "Murugesan A.", "Ambasamudram", "Tirunelveli", "4.5 acres", "Paddy, Banana"),
    ("+919840000109", "Subramanian D.", "Attur", "Salem", "6.0 acres", "Maize, Sugarcane"),
    ("+919840000110", "Velmurugan N.", "Paramakudi", "Ramanathapuram", "5.0 acres", "Groundnut, Coconut"),
]

BUYERS_SEED = [
    ("+919840000201", "Anandhakumar R.", "Cauvery Agro Fibres Pvt Ltd", "Coimbatore", "Coir & Natural Fibre Trading"),
    ("+919840000202", "Lakshmi Narayanan", "Madurai BioMass Aggregators", "Madurai", "Biomass & Pellets"),
    ("+919840000203", "Prakash Velu", "Delta Agri Inputs LLP", "Thanjavur", "Paddy & Husk Trading"),
]

MANUFACTURERS_SEED = [
    ("+919840000301", "Rajeshwari K.", "Pollachi Green Coir Works", "Coimbatore", "Coir & Cocopeat Manufacturing"),
    ("+919840000302", "Vigneshwaran B.", "Vaigai Eco Shell Crafts", "Madurai", "Coconut Shell & Charcoal"),
    ("+919840000303", "Sundararajan G.", "Erode Bagasse Moldings", "Erode", "Biodegradable Tableware"),
    ("+919840000304", "Meenakshi S.", "Cauvery Bio-Board Industries", "Thanjavur", "Rice Husk & Straw Boards"),
    ("+919840000305", "Tamilselvan M.", "Theni Banana Fibre Studio", "Theni", "Banana Fibre Textiles & Paper"),
]

SELLERS_SEED = [
    ("+919840000401", "Divya Bharathi", "Pasumai Eco Store", "Coimbatore", "Eco Home & Garden Retail"),
    ("+919840000402", "Harish Kumar", "Madurai GreenMart", "Madurai", "Sustainable Packaging & Crafts"),
]

CUSTOMERS_SEED = [
    ("+919840000501", "Priya Dharshini", "RS Puram", "Coimbatore"),
    ("+919840000502", "Aravind Krishnan", "KK Nagar", "Madurai"),
]


def _get_or_create_user(
    db: Session,
    phone: str,
    role: str,
    full_name: str,
    district: str,
    village: str | None = None,
    business_name: str | None = None,
    business_category: str | None = None,
    farm_size: str | None = None,
    main_crops: str | None = None,
    is_verified: bool = True,
    verification_status: str = "verified",
    is_demo: bool = True,
) -> User:
    user = db.query(User).filter(User.phone == phone).first()
    if user:
        return user

    user = User(
        phone=phone,
        role=role,
        password_hash=hash_password("DemoPass@2026") if is_demo else None,
        is_active=True,
        is_verified=is_verified,
        is_demo=is_demo,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        full_name=full_name,
        business_name=business_name,
        business_category=business_category,
        contact_person=full_name if business_name else None,
        village=village,
        district=district,
        state="Tamil Nadu",
        farm_size=farm_size,
        main_crops=main_crops,
        address=f"{village or district}, {district}, Tamil Nadu",
        verification_status=verification_status,
        preferred_language="ta",
    )
    db.add(profile)
    db.flush()
    return user


def seed_database(db: Session) -> dict:
    settings = get_settings()

    # 1. Material Categories (8)
    cat_map: dict[str, MaterialCategory] = {}
    for c in CATEGORIES_SEED:
        existing = db.query(MaterialCategory).filter(MaterialCategory.category_key == c["category_key"]).first()
        if not existing:
            existing = MaterialCategory(**c, is_active=True)
            db.add(existing)
            db.flush()
        cat_map[c["category_key"]] = existing

    # 2. Admin account (only seeded in development/testing environments)
    if settings.is_development:
        _get_or_create_user(
            db,
            phone=settings.BOOTSTRAP_ADMIN_PHONE,
            role="admin",
            full_name="Platform Admin (Dev)",
            district="Chennai",
            village="Guindy",
            business_name="Crop to Cash Operations",
            is_verified=True,
            verification_status="verified",
            is_demo=True,
        )

    # 3. 10 Farmers
    farmers: list[User] = []
    for phone, name, village, district, farm_size, crops in FARMERS_SEED:
        farmers.append(
            _get_or_create_user(
                db,
                phone=phone,
                role="farmer",
                full_name=name,
                district=district,
                village=village,
                farm_size=farm_size,
                main_crops=crops,
                is_verified=True,
                verification_status="verified",
            )
        )

    # Add 1 pending-verification farmer for Admin verification workflow testing
    _get_or_create_user(
        db,
        phone="+919840000199",
        role="farmer",
        full_name="Kandasamy R. (Pending Verification)",
        district="Salem",
        village="Omalur",
        farm_size="3.5 acres",
        main_crops="Groundnut, Maize",
        is_verified=False,
        verification_status="pending",
    )

    # 4. Buyers, Manufacturers, Sellers, Customers
    buyers = [
        _get_or_create_user(
            db,
            phone=p,
            role="raw_material_buyer",
            full_name=n,
            district=d,
            business_name=b,
            business_category=bc,
        )
        for p, n, b, d, bc in BUYERS_SEED
    ]
    manufacturers = [
        _get_or_create_user(
            db,
            phone=p,
            role="manufacturer",
            full_name=n,
            district=d,
            business_name=b,
            business_category=bc,
        )
        for p, n, b, d, bc in MANUFACTURERS_SEED
    ]
    sellers = [
        _get_or_create_user(
            db,
            phone=p,
            role="seller",
            full_name=n,
            district=d,
            business_name=b,
            business_category=bc,
        )
        for p, n, b, d, bc in SELLERS_SEED
    ]
    customers = [
        _get_or_create_user(
            db,
            phone=p,
            role="customer",
            full_name=n,
            district=d,
            village=v,
        )
        for p, n, v, d in CUSTOMERS_SEED
    ]

    # 5. 20 Raw Material Listings (idempotent check)
    existing_listings = db.query(RawMaterialListing).count()
    listings: list[RawMaterialListing] = []
    if existing_listings == 0:
        cat_keys = list(cat_map.keys())
        listing_templates = [
            ("Sun-Dried Pollachi Coconut Husk Lot", "coconut_husk", 1800, "7.50", "Grade A"),
            ("Clean Mature Coconut Shells (Dry)", "coconut_shell", 950, "16.00", "Grade A"),
            ("Cauvery Delta Fresh Rice Husk", "rice_husk", 2500, "5.20", "Grade A"),
            ("Baled Sugarcane Bagasse - Dry", "sugarcane_bagasse", 3200, "4.10", "Grade B"),
            ("Fresh Banana Pseudostems for Fibre", "banana_stem", 1400, "6.00", "Grade A"),
            ("Decorticated Groundnut Shells", "groundnut_shell", 1600, "6.80", "Grade A"),
            ("Shelled Maize Cobs (Low Moisture)", "maize_cob", 1200, "5.00", "Grade A"),
            ("Golden Paddy Straw Bales", "paddy_straw", 2800, "4.25", "Grade A"),
            ("Organic Farm Coconut Husk Bulk", "coconut_husk", 2200, "7.00", "Grade B"),
            ("Bulk Coconut Shell for Carbonizing", "coconut_shell", 1500, "15.50", "Grade A"),
            ("Milled Rice Husk - Dry Sacks", "rice_husk", 3000, "5.50", "Grade A"),
            ("Crushed Sugarcane Bagasse Pulp", "sugarcane_bagasse", 2100, "4.40", "Grade A"),
            ("Theni Cavendish Banana Stem Lot", "banana_stem", 1100, "6.50", "Grade A"),
            ("Sorted Groundnut Shell - Briquette Grade", "groundnut_shell", 1900, "7.20", "Grade A"),
            ("Dindigul Maize Cob Clean Lot", "maize_cob", 1350, "5.40", "Grade B"),
            ("Thanjavur Samba Paddy Straw", "paddy_straw", 3500, "4.00", "Grade A"),
            ("Coimbatore Coir-Grade Coconut Husk", "coconut_husk", 2600, "8.20", "Grade A"),
            ("Virudhunagar Dry Coconut Shells", "coconut_shell", 1100, "17.00", "Grade A"),
            ("Erode Mill Rice Husk Bulk", "rice_husk", 2400, "5.10", "Grade B"),
            ("Salem Sugarcane Bagasse Bundles", "sugarcane_bagasse", 2700, "4.30", "Grade A"),
        ]
        for idx, (title, ckey, qty, price, quality) in enumerate(listing_templates):
            farmer = farmers[idx % len(farmers)]
            f_profile = farmer.profile
            cat = cat_map[ckey]
            item = RawMaterialListing(
                farmer_id=farmer.id,
                category_id=cat.id,
                title=title,
                description=f"{title} sourced directly from {f_profile.village}, {f_profile.district}. Sample demo listing.",
                quantity=Decimal(str(qty)),
                available_quantity=Decimal(str(qty)),
                unit="kg",
                expected_price=Decimal(price),
                quality=quality,
                village=f_profile.village or f_profile.district,
                district=f_profile.district or "Coimbatore",
                availability_date=date.today() + timedelta(days=idx % 5),
                status="active",
            )
            db.add(item)
            db.flush()
            db.add(
                ListingImage(
                    listing_id=item.id,
                    storage_key=cat.image_url,
                    thumbnail_key=cat.image_url,
                )
            )
            listings.append(item)
    else:
        listings = db.query(RawMaterialListing).all()

    # 6. Sample Quotation -> Raw Material Order -> Manufacturer Inventory -> Batch -> Finished Products (10)
    if db.query(FinishedProduct).count() == 0 and listings:
        sample_specs = [
            ("Coconut Coir Doormat (Natural)", "இயற்கை தேங்காய் நார் கால்மிதியடி", "Coir Products", "349.00", 45, 0, "coconut_husk"),
            ("Compressed Cocopeat Grow Bag 5kg", "கோகோபீட் வளர்ப்பு பை 5 கிலோ", "Garden & Grow", "299.00", 80, 0, "coconut_husk"),
            ("Handcrafted Coconut Shell Bowl Set", "தேங்காய் சிரட்டை கைவினைப் பாத்திரம்", "Eco Kitchenware", "499.00", 30, 1, "coconut_shell"),
            ("Activated Coconut Shell Charcoal (1kg)", "சிரட்டை கரி (1 கிலோ)", "Eco Fuel & Filter", "240.00", 60, 1, "coconut_shell"),
            ("Rice Husk Eco Composite Board", "நெல் உமி சுற்றுச்சூழல் பலகை", "Eco Building", "780.00", 25, 3, "rice_husk"),
            ("Rice Husk Biodegradable Lunch Box (25 pcs)", "உமி மக்கும் உணவுப் பெட்டி", "Eco Packaging", "320.00", 70, 3, "rice_husk"),
            ("Sugarcane Bagasse Compostable Plates (50 pcs)", "கரும்பு சக்கை மக்கும் தட்டுகள்", "Eco Tableware", "275.00", 120, 2, "sugarcane_bagasse"),
            ("Bagasse Unbleached Kraft Paper Pack", "கரும்பு சக்கை இயற்கை காகிதம்", "Eco Stationery", "210.00", 90, 2, "sugarcane_bagasse"),
            ("Banana Fibre Woven Tote Bag", "வாழை நார் கைப்பை", "Eco Lifestyle", "599.00", 40, 4, "banana_stem"),
            ("Paddy Straw & Groundnut Organic Compost (10kg)", "வைக்கோல் இயற்கை உரம் (10 கிலோ)", "Organic Compost", "390.00", 55, 3, "paddy_straw"),
        ]

        for idx, (name, name_ta, pcat, price, stock, mfg_idx, ckey) in enumerate(sample_specs):
            mfg = manufacturers[mfg_idx % len(manufacturers)]
            seller = sellers[idx % len(sellers)]
            cat = cat_map[ckey]
            source_listing = next((l for l in listings if l.category_id == cat.id), listings[0])
            farmer = db.query(User).filter(User.id == source_listing.farmer_id).first()

            qty_used = Decimal("200.00")
            q = Quotation(
                listing_id=source_listing.id,
                buyer_id=mfg.id,
                farmer_id=farmer.id,
                quantity=qty_used,
                proposed_price=source_listing.expected_price,
                notes="Sample demo quotation for circular supply chain",
                status="accepted",
            )
            db.add(q)
            db.flush()

            raw_order = RawMaterialOrder(
                quotation_id=q.id,
                listing_id=source_listing.id,
                buyer_id=mfg.id,
                farmer_id=farmer.id,
                quantity=qty_used,
                unit_price=source_listing.expected_price,
                total_amount=(qty_used * source_listing.expected_price).quantize(Decimal("0.01")),
                order_status="delivered",
            )
            db.add(raw_order)
            db.flush()

            lot = InventoryLot(
                manufacturer_id=mfg.id,
                source_order_id=raw_order.id,
                material_category_id=cat.id,
                lot_code=f"LOT-C2C-2026-{idx + 1:04d}",
                initial_quantity=qty_used,
                available_quantity=Decimal("50.00"),
                unit="kg",
            )
            db.add(lot)
            db.flush()

            batch = ProductionBatch(
                manufacturer_id=mfg.id,
                batch_number=f"BATCH-C2C-2026-{idx + 1:04d}",
                production_date=date.today() - timedelta(days=3),
                output_description=f"Manufactured {name} from verified {cat.name_en}",
                output_quantity=Decimal(str(stock)),
                waste_quantity=Decimal("12.50"),
                status="completed",
            )
            db.add(batch)
            db.flush()

            db.add(
                BatchMaterialConsumption(
                    batch_id=batch.id,
                    inventory_lot_id=lot.id,
                    consumed_quantity=Decimal("150.00"),
                )
            )

            product = FinishedProduct(
                manufacturer_id=mfg.id,
                seller_id=seller.id,
                batch_id=batch.id,
                name=name,
                name_ta=name_ta,
                description=f"{name} crafted from documented Tamil Nadu agricultural waste ({cat.name_en}). Sample demo product.",
                category=pcat,
                price=Decimal(price),
                stock=stock,
                rating=Decimal("4.70"),
                eco_impact_score=88 + (idx % 10),
                status="active",
            )
            db.add(product)
            db.flush()

            db.add(
                ProductImage(
                    product_id=product.id,
                    storage_key=cat.image_url,
                    thumbnail_key=cat.image_url,
                )
            )

            farmer_loc = f"{farmer.profile.village}, {farmer.profile.district}"
            mfg_loc = f"{mfg.profile.district}, Tamil Nadu"
            events = [
                ("FARM_HARVEST", farmer_loc, {"material": cat.name_en, "material_ta": cat.name_ta, "farmer_alias": farmer.profile.full_name}),
                ("RAW_LISTING", farmer_loc, {"listing_title": source_listing.title, "quantity_kg": float(qty_used)}),
                ("RAW_PURCHASE", mfg_loc, {"buyer_org": mfg.profile.business_name, "order_status": "delivered"}),
                ("PRODUCTION_BATCH", mfg_loc, {"batch_number": batch.batch_number, "consumed_kg": 150.0, "output_units": stock}),
                ("FINISHED_PRODUCT", mfg_loc, {"product_name": name, "seller_org": seller.profile.business_name}),
            ]
            for ev_type, loc, ev_data in events:
                db.add(
                    ProductTraceabilityEvent(
                        product_id=product.id,
                        batch_id=batch.id,
                        event_type=ev_type,
                        location=loc,
                        event_data=ev_data,
                    )
                )

        # Sample Customer Order
        first_product = db.query(FinishedProduct).first()
        if first_product and customers:
            cust = customers[0]
            order = CustomerOrder(
                customer_id=cust.id,
                order_number="ORD-C2C-2026-0001",
                subtotal=first_product.price * 2,
                shipping_amount=Decimal("40.00"),
                total_amount=(first_product.price * 2) + Decimal("40.00"),
                payment_status="paid",
                order_status="delivered",
                delivery_address_json={"city": "Coimbatore", "state": "Tamil Nadu", "pincode": "641002"},
            )
            db.add(order)
            db.flush()
            db.add(
                CustomerOrderItem(
                    order_id=order.id,
                    product_id=first_product.id,
                    quantity=2,
                    unit_price=first_product.price,
                    batch_id=first_product.batch_id,
                )
            )
            db.add(
                Payment(
                    order_id=order.id,
                    provider="razorpay",
                    provider_order_id="order_demo_c2c_0001",
                    provider_payment_id="pay_demo_c2c_0001",
                    amount=order.total_amount,
                    status="captured",
                    signature_verified=True,
                    is_demo_mode=True,
                )
            )
            db.add(
                Notification(
                    user_id=cust.id,
                    title="Demo Order Delivered",
                    message=f"Sample order {order.order_number} has been delivered.",
                    notification_type="order",
                )
            )

    db.commit()
    return {
        "categories": db.query(MaterialCategory).count(),
        "users": db.query(User).count(),
        "raw_listings": db.query(RawMaterialListing).count(),
        "production_batches": db.query(ProductionBatch).count(),
        "finished_products": db.query(FinishedProduct).count(),
        "customer_orders": db.query(CustomerOrder).count(),
    }


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        summary = seed_database(db)
        print("Seed complete:", summary)
    finally:
        db.close()


if __name__ == "__main__":
    main()
