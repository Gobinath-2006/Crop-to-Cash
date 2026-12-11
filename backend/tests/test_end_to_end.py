import hashlib
import hmac
from io import BytesIO
from datetime import date

from PIL import Image


def _make_test_jpeg_bytes(color=(120, 85, 45)) -> bytes:
    img = Image.new("RGB", (320, 240), color=color)
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _demo_login(client, phone: str) -> dict:
    res = client.post("/api/v1/auth/demo-login", json={"phone": phone})
    assert res.status_code == 200, res.text
    return res.json()


def test_health_and_openapi_docs(client):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    docs = client.get("/docs")
    assert docs.status_code == 200

    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    assert "/api/v1/scan" in schema.json()["paths"]


def test_01_farmer_otp_signup_profile_and_admin_approval(client):
    phone = "+919900112233"
    otp_req = client.post("/api/v1/auth/request-otp", json={"phone": phone})
    assert otp_req.status_code == 200
    otp_data = otp_req.json()
    assert otp_data["is_demo_fallback"] is True
    code = otp_data["dev_otp_preview"]
    assert code

    # Wrong OTP increments attempts and fails
    bad_verify = client.post("/api/v1/auth/verify-otp", json={"phone": phone, "code": "000000"})
    assert bad_verify.status_code == 400

    # Valid OTP succeeds and creates farmer
    verify = client.post(
        "/api/v1/auth/verify-otp",
        json={"phone": phone, "code": code, "role": "farmer"},
    )
    assert verify.status_code == 200
    farmer_token = verify.json()["access_token"]
    farmer_id = verify.json()["user"]["id"]

    # Farmer completes profile and submits for verification
    prof = client.put(
        "/api/v1/profiles/me",
        headers=_auth_header(farmer_token),
        json={
            "full_name": "Muruganandam S.",
            "village": "Alangudi",
            "district": "Thanjavur",
            "farm_size": "5 acres",
            "main_crops": "Paddy, Coconut",
            "submit_for_verification": True,
        },
    )
    assert prof.status_code == 200
    assert prof.json()["profile"]["verification_status"] == "pending"
    assert prof.json()["is_verified"] is False

    # Unauthorized non-admin cannot approve verification
    unauth_review = client.post(
        f"/api/v1/verifications/{farmer_id}/review",
        headers=_auth_header(farmer_token),
        json={"decision": "verified"},
    )
    assert unauth_review.status_code == 403

    # Admin approves verification
    admin_auth = _demo_login(client, "+919000000001")
    admin_token = admin_auth["access_token"]

    pending_list = client.get("/api/v1/verifications/pending", headers=_auth_header(admin_token))
    assert pending_list.status_code == 200
    assert any(u["id"] == farmer_id for u in pending_list.json())

    approved = client.post(
        f"/api/v1/verifications/{farmer_id}/review",
        headers=_auth_header(admin_token),
        json={"decision": "verified", "review_notes": "Farm details verified"},
    )
    assert approved.status_code == 200
    assert approved.json()["is_verified"] is True
    assert approved.json()["profile"]["verification_status"] == "verified"


def test_02_to_08_full_circular_supply_chain_and_traceability(client):
    farmer_token = _demo_login(client, "+919840000101")["access_token"]
    mfg_token = _demo_login(client, "+919840000301")["access_token"]
    customer_token = _demo_login(client, "+919840000501")["access_token"]

    # TEST 2: Farmer uploads coconut husk image -> AI scan -> creates listing
    img_bytes = _make_test_jpeg_bytes()
    scan_res = client.post(
        "/api/v1/scan",
        headers=_auth_header(farmer_token),
        files={"file": ("coconut_husk_sample.jpg", img_bytes, "image/jpeg")},
    )
    assert scan_res.status_code == 200, scan_res.text
    scan = scan_res.json()
    assert scan["material_key"] == "coconut_husk"
    assert scan["name_ta"] == "தேங்காய் நார் மட்டை"
    assert scan["recommendation_disclaimer"]
    assert scan["is_demo_fallback"] is True

    listing_res = client.post(
        "/api/v1/listings",
        headers=_auth_header(farmer_token),
        json={
            "category_id": scan["category_id"],
            "ai_scan_id": scan["scan_id"],
            "title": "E2E Pollachi Dry Coconut Husk",
            "description": "Sun-dried coconut husks scanned via AI",
            "quantity": 1000,
            "unit": "kg",
            "expected_price": 8.0,
            "quality": "Grade A",
            "village": "Alampalayam",
            "district": "Coimbatore",
            "availability_date": date.today().isoformat(),
            "image_keys": [scan["image_url"]],
        },
    )
    assert listing_res.status_code == 200, listing_res.text
    listing_id = listing_res.json()["id"]

    # TEST 3: Buyer/Manufacturer searches coconut husk, filters by district, sends enquiry + quotation
    search_res = client.get(
        "/api/v1/listings",
        params={"category_key": "coconut_husk", "district": "Coimbatore", "search": "E2E Pollachi"},
    )
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1

    enq_res = client.post(
        "/api/v1/enquiries",
        headers=_auth_header(mfg_token),
        json={"listing_id": listing_id, "message": "Is moisture below 15%?"},
    )
    assert enq_res.status_code == 200

    quote_res = client.post(
        "/api/v1/quotations",
        headers=_auth_header(mfg_token),
        json={
            "listing_id": listing_id,
            "quantity": 400,
            "proposed_price": 7.75,
            "notes": "Pickup from Pollachi",
        },
    )
    assert quote_res.status_code == 200
    quotation_id = quote_res.json()["id"]

    # TEST 4: Farmer accepts quotation -> raw material order created -> delivered -> inventory lot
    accept_res = client.post(
        f"/api/v1/quotations/{quotation_id}/accept",
        headers=_auth_header(farmer_token),
    )
    assert accept_res.status_code == 200, accept_res.text
    raw_order = accept_res.json()
    assert float(raw_order["total_amount"]) == 3100.0
    raw_order_id = raw_order["id"]

    # Listing available_quantity reduced from 1000 to 600
    updated_listing = client.get(f"/api/v1/listings/{listing_id}").json()
    assert float(updated_listing["available_quantity"]) == 600.0

    # Deliver raw order -> automatically creates Manufacturer InventoryLot
    deliver_res = client.patch(
        f"/api/v1/raw-orders/{raw_order_id}/status",
        headers=_auth_header(farmer_token),
        json={"order_status": "delivered"},
    )
    assert deliver_res.status_code == 200
    assert deliver_res.json()["order_status"] == "delivered"

    # TEST 5: Manufacturer checks inventory, fails if over-consuming, succeeds on valid batch
    inv_res = client.get("/api/v1/inventory", headers=_auth_header(mfg_token))
    assert inv_res.status_code == 200
    lot = next(l for l in inv_res.json() if l["source_order_id"] == raw_order_id)
    assert float(lot["available_quantity"]) == 400.0

    over_consume = client.post(
        "/api/v1/batches",
        headers=_auth_header(mfg_token),
        json={
            "production_date": date.today().isoformat(),
            "output_description": "Should fail over-consumption",
            "output_quantity": 50,
            "consumptions": [{"inventory_lot_id": lot["id"], "consumed_quantity": 999}],
        },
    )
    assert over_consume.status_code == 400

    batch_res = client.post(
        "/api/v1/batches",
        headers=_auth_header(mfg_token),
        json={
            "production_date": date.today().isoformat(),
            "output_description": "E2E Coir Grow Mats",
            "output_quantity": 80,
            "waste_quantity": 15,
            "consumptions": [{"inventory_lot_id": lot["id"], "consumed_quantity": 250}],
        },
    )
    assert batch_res.status_code == 200, batch_res.text
    batch = batch_res.json()
    assert batch["batch_number"].startswith("BATCH-C2C-2026-")

    # Inventory updated to 150
    inv_after = client.get("/api/v1/inventory", headers=_auth_header(mfg_token)).json()
    lot_after = next(l for l in inv_after if l["id"] == lot["id"])
    assert float(lot_after["available_quantity"]) == 150.0

    # TEST 6: Create Finished Product linked to production batch
    prod_res = client.post(
        "/api/v1/products",
        headers=_auth_header(mfg_token),
        json={
            "batch_id": batch["id"],
            "name": "E2E Natural Coir Garden Mat",
            "name_ta": "இயற்கை தென்னை நார் பாய்",
            "description": "Made from Pollachi coconut husk",
            "category": "Coir Products",
            "price": 399.00,
            "stock": 20,
        },
    )
    assert prod_res.status_code == 200, prod_res.text
    product_id = prod_res.json()["id"]

    # TEST 7: Customer searches, wishlists, adds to cart, checks out, verifies Razorpay test payment
    p_search = client.get("/api/v1/products", params={"search": "E2E Natural Coir"})
    assert p_search.status_code == 200
    assert p_search.json()["total"] == 1

    wish = client.post(f"/api/v1/wishlist/{product_id}", headers=_auth_header(customer_token))
    assert wish.status_code == 200

    cart_add = client.post(
        "/api/v1/cart/items",
        headers=_auth_header(customer_token),
        json={"product_id": product_id, "quantity": 2},
    )
    assert cart_add.status_code == 200
    assert float(cart_add.json()["subtotal"]) == 798.0

    chk = client.post(
        "/api/v1/checkout",
        headers=_auth_header(customer_token),
        json={
            "full_name": "Priya Dharshini",
            "phone": "+919840000501",
            "address_line": "12 DB Road, RS Puram",
            "city": "Coimbatore",
            "district": "Coimbatore",
            "pincode": "641002",
        },
    )
    assert chk.status_code == 200, chk.text
    order_data = chk.json()
    rzp_order_id = order_data["razorpay_order_id"]
    rzp_payment_id = "pay_demo_e2e_001"

    # Bad signature must fail
    bad_pay = client.post(
        "/api/v1/payments/verify",
        headers=_auth_header(customer_token),
        json={
            "order_id": order_data["order_id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": rzp_payment_id,
            "razorpay_signature": "invalid_signature",
        },
    )
    assert bad_pay.status_code == 400

    # Valid HMAC signature verifies payment
    sig = hmac.new(
        b"dev_demo_razorpay_secret",
        f"{rzp_order_id}|{rzp_payment_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    good_pay = client.post(
        "/api/v1/payments/verify",
        headers=_auth_header(customer_token),
        json={
            "order_id": order_data["order_id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": rzp_payment_id,
            "razorpay_signature": sig,
        },
    )
    assert good_pay.status_code == 200
    assert good_pay.json()["payment_status"] == "paid"

    # Duplicate payment callback is idempotent and does not double-deduct stock
    dup_pay = client.post(
        "/api/v1/payments/verify",
        headers=_auth_header(customer_token),
        json={
            "order_id": order_data["order_id"],
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": rzp_payment_id,
            "razorpay_signature": sig,
        },
    )
    assert dup_pay.status_code == 200
    product_after = client.get(f"/api/v1/products/{product_id}").json()
    assert product_after["stock"] == 18

    # TEST 8: Public traceability without auth token, zero PII leaked, QR PNG works
    trace = client.get(f"/api/v1/traceability/product/{product_id}")
    assert trace.status_code == 200, trace.text
    trace_json = trace.json()
    step_names = [s["step"] for s in trace_json["steps"]]
    assert "FARM_AND_FARMER" in step_names
    assert "PRODUCTION_BATCH" in step_names
    assert "FINISHED_PRODUCT" in step_names
    assert "CUSTOMER_ORDER_DELIVERY" in step_names
    assert "+919840000101" not in str(trace_json)
    assert "12 DB Road" not in str(trace_json)

    qr_res = client.get(f"/api/v1/traceability/batch/{batch['batch_number']}/qr")
    assert qr_res.status_code == 200
    assert qr_res.headers["content-type"] == "image/png"


def test_09_and_10_security_refresh_rotation_and_rbac(client):
    farmer_auth = _demo_login(client, "+919840000101")
    customer_auth = _demo_login(client, "+919840000501")

    # Refresh token rotation revokes old refresh token
    ref_res = client.post("/api/v1/auth/refresh", json={"refresh_token": farmer_auth["refresh_token"]})
    assert ref_res.status_code == 200
    replay_res = client.post("/api/v1/auth/refresh", json={"refresh_token": farmer_auth["refresh_token"]})
    assert replay_res.status_code == 401

    # Customer cannot create farmer listings or access admin overview
    forbidden_listing = client.post(
        "/api/v1/listings",
        headers=_auth_header(customer_auth["access_token"]),
        json={
            "category_id": client.get("/api/v1/categories").json()[0]["id"],
            "title": "Forbidden Listing",
            "quantity": 100,
            "expected_price": 5,
            "village": "Test",
            "district": "Madurai",
            "availability_date": date.today().isoformat(),
        },
    )
    assert forbidden_listing.status_code == 403

    forbidden_admin = client.get(
        "/api/v1/admin/overview",
        headers=_auth_header(customer_auth["access_token"]),
    )
    assert forbidden_admin.status_code == 403

    # Self-role selection rejects 'admin'
    admin_escalate = client.post(
        "/api/v1/users/me/role",
        headers=_auth_header(customer_auth["access_token"]),
        json={"role": "admin"},
    )
    assert admin_escalate.status_code == 422

    # Invalid image upload rejected
    bad_upload = client.post(
        "/api/v1/scan",
        headers=_auth_header(farmer_auth["access_token"]),
        files={"file": ("not_an_image.txt", b"plain text", "text/plain")},
    )
    assert bad_upload.status_code == 400

    # Empty search returns clean pagination
    empty_search = client.get("/api/v1/listings", params={"search": "NON_EXISTENT_XYZ_999"})
    assert empty_search.status_code == 200
    assert empty_search.json()["total"] == 0
    assert empty_search.json()["items"] == []

    # Price estimator & analytics endpoints work
    cats = client.get("/api/v1/categories").json()
    est = client.get(
        "/api/v1/categories/price-estimate",
        params={"category_id": cats[0]["id"], "quantity_kg": 500, "district": "Coimbatore"},
    )
    assert est.status_code == 200
    assert est.json()["estimated_total_inr"]["average"] > 0

    impact = client.get("/api/v1/analytics/impact")
    assert impact.status_code == 200
    assert impact.json()["farmers_connected"] >= 10

    village = client.get("/api/v1/analytics/village-impact")
    assert village.status_code == 200
    assert len(village.json()["districts"]) > 0
