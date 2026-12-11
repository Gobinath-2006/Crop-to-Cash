from decimal import Decimal
import json
import uuid

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import bad_request, forbidden, not_found
from app.integrations.notifications import create_notification
from app.integrations.razorpay_client import RazorpayService
from app.models.entities import (
    Cart,
    CartItem,
    CustomerOrder,
    CustomerOrderItem,
    FinishedProduct,
    Payment,
    ProductTraceabilityEvent,
    User,
    Wishlist,
)
from app.schemas.common import MessageResponse
from app.schemas.manufacturing import (
    CartItemAddIn,
    CartItemOut,
    CartItemUpdateIn,
    CartOut,
    CheckoutIn,
    CheckoutOrderOut,
    CustomerOrderItemOut,
    CustomerOrderOut,
    FinishedProductOut,
    PaymentVerifyIn,
    PaymentVerifyOut,
)
from app.api.v1.manufacturing import _serialize_product
from app.security.auth import get_current_user
from app.services.audit import record_audit


cart_router = APIRouter(prefix="/cart", tags=["Cart"])
wishlist_router = APIRouter(prefix="/wishlist", tags=["Wishlist"])
checkout_router = APIRouter(prefix="/checkout", tags=["Checkout & Orders"])
payments_router = APIRouter(prefix="/payments", tags=["Payments (Razorpay)"])


def _get_or_create_cart(db: Session, user_id: uuid.UUID) -> Cart:
    cart = db.query(Cart).filter(Cart.customer_id == user_id).first()
    if not cart:
        cart = Cart(customer_id=user_id)
        db.add(cart)
        db.flush()
    return cart


def _build_cart_out(db: Session, cart: Cart) -> CartOut:
    items_out: list[CartItemOut] = []
    subtotal = Decimal("0.00")
    for ci in cart.items:
        p = db.query(FinishedProduct).filter(FinishedProduct.id == ci.product_id).first()
        if not p or p.is_deleted:
            continue
        line_total = (p.price * ci.quantity).quantize(Decimal("0.01"))
        subtotal += line_total
        img = p.images[0].storage_key if p.images else None
        items_out.append(
            CartItemOut(
                id=ci.id,
                product_id=p.id,
                product_name=p.name,
                product_name_ta=p.name_ta,
                unit_price=p.price,
                quantity=ci.quantity,
                line_total=line_total,
                stock_available=p.stock,
                image_url=img,
            )
        )
    shipping = Decimal("0.00") if (subtotal == 0 or subtotal >= Decimal("999.00")) else Decimal("50.00")
    return CartOut(
        items=items_out,
        subtotal=subtotal,
        shipping_estimate=shipping,
        total=(subtotal + shipping).quantize(Decimal("0.01")),
    )


@cart_router.get("", response_model=CartOut)
def get_cart(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cart = _get_or_create_cart(db, current_user.id)
    db.commit()
    db.refresh(cart)
    return _build_cart_out(db, cart)


@cart_router.post("/items", response_model=CartOut)
def add_to_cart(
    payload: CartItemAddIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = (
        db.query(FinishedProduct)
        .filter(FinishedProduct.id == payload.product_id, FinishedProduct.is_deleted.is_(False))
        .first()
    )
    if not product:
        raise not_found("FinishedProduct")
    if product.stock < payload.quantity:
        raise bad_request("Requested quantity exceeds available product stock.")

    cart = _get_or_create_cart(db, current_user.id)
    existing = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.id, CartItem.product_id == product.id)
        .first()
    )
    if existing:
        new_qty = existing.quantity + payload.quantity
        if new_qty > product.stock:
            raise bad_request("Combined cart quantity exceeds available stock.")
        existing.quantity = new_qty
    else:
        db.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=payload.quantity))

    db.commit()
    db.refresh(cart)
    return _build_cart_out(db, cart)


@cart_router.put("/items/{item_id}", response_model=CartOut)
def update_cart_item(
    item_id: uuid.UUID,
    payload: CartItemUpdateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cart = _get_or_create_cart(db, current_user.id)
    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.cart_id == cart.id).first()
    if not item:
        raise not_found("CartItem")

    if payload.quantity == 0:
        db.delete(item)
    else:
        product = db.query(FinishedProduct).filter(FinishedProduct.id == item.product_id).first()
        if not product or payload.quantity > product.stock:
            raise bad_request("Quantity exceeds available stock.")
        item.quantity = payload.quantity

    db.commit()
    db.refresh(cart)
    return _build_cart_out(db, cart)


@cart_router.delete("/items/{item_id}", response_model=CartOut)
def remove_cart_item(
    item_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cart = _get_or_create_cart(db, current_user.id)
    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.cart_id == cart.id).first()
    if item:
        db.delete(item)
        db.commit()
    db.refresh(cart)
    return _build_cart_out(db, cart)


@wishlist_router.get("", response_model=list[FinishedProductOut])
def get_wishlist(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(FinishedProduct)
        .join(Wishlist, Wishlist.product_id == FinishedProduct.id)
        .filter(Wishlist.customer_id == current_user.id, FinishedProduct.is_deleted.is_(False))
        .all()
    )
    return [_serialize_product(db, p) for p in rows]


@wishlist_router.post("/{product_id}", response_model=MessageResponse)
def toggle_wishlist(
    product_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = (
        db.query(FinishedProduct)
        .filter(FinishedProduct.id == product_id, FinishedProduct.is_deleted.is_(False))
        .first()
    )
    if not product:
        raise not_found("FinishedProduct")

    existing = (
        db.query(Wishlist)
        .filter(Wishlist.customer_id == current_user.id, Wishlist.product_id == product_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return MessageResponse(message="Removed from wishlist", message_ta="விருப்பப் பட்டியலிலிருந்து நீக்கப்பட்டது")

    db.add(Wishlist(customer_id=current_user.id, product_id=product_id))
    db.commit()
    return MessageResponse(message="Added to wishlist", message_ta="விருப்பப் பட்டியலில் சேர்க்கப்பட்டது")


@checkout_router.post("", response_model=CheckoutOrderOut)
async def create_checkout_order(
    payload: CheckoutIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cart = _get_or_create_cart(db, current_user.id)
    if not cart.items:
        raise bad_request("Your cart is empty.", "உங்கள் கூடை காலியாக உள்ளது.")

    subtotal = Decimal("0.00")
    order_items_spec: list[tuple[FinishedProduct, int]] = []
    for ci in cart.items:
        product = (
            db.query(FinishedProduct)
            .filter(FinishedProduct.id == ci.product_id, FinishedProduct.is_deleted.is_(False))
            .with_for_update()
            .first()
        )
        if not product or product.stock < ci.quantity:
            raise bad_request(f"Insufficient stock for {product.name if product else 'product'}.")
        subtotal += (product.price * ci.quantity).quantize(Decimal("0.01"))
        order_items_spec.append((product, ci.quantity))

    shipping = Decimal("0.00") if subtotal >= Decimal("999.00") else Decimal("50.00")
    total_amount = (subtotal + shipping).quantize(Decimal("0.01"))

    order_num = f"ORD-C2C-2026-{uuid.uuid4().hex[:6].upper()}"
    order = CustomerOrder(
        customer_id=current_user.id,
        order_number=order_num,
        subtotal=subtotal,
        shipping_amount=shipping,
        total_amount=total_amount,
        payment_status="pending",
        order_status="pending",
        delivery_address_json=payload.model_dump(),
    )
    db.add(order)
    db.flush()

    for product, qty in order_items_spec:
        db.add(
            CustomerOrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=qty,
                unit_price=product.price,
                batch_id=product.batch_id,
            )
        )

    rzp = RazorpayService()
    rzp_order = await rzp.create_order(amount_inr=total_amount, receipt=order_num)

    payment = Payment(
        order_id=order.id,
        provider="razorpay",
        provider_order_id=rzp_order.provider_order_id,
        amount=total_amount,
        status="created",
        signature_verified=False,
        is_demo_mode=rzp_order.is_demo_mode,
    )
    db.add(payment)
    record_audit(db, current_user.id, "CHECKOUT_ORDER_CREATED", "customer_order", str(order.id))
    db.commit()

    return CheckoutOrderOut(
        order_id=order.id,
        order_number=order.order_number,
        subtotal=order.subtotal,
        shipping_amount=order.shipping_amount,
        total_amount=order.total_amount,
        payment_status=order.payment_status,
        order_status=order.order_status,
        razorpay_order_id=rzp_order.provider_order_id,
        razorpay_key_id=rzp_order.key_id,
        amount_paise=rzp_order.amount_paise,
        currency=rzp_order.currency,
        is_demo_mode=rzp_order.is_demo_mode,
        payment_message=rzp_order.message,
    )


@checkout_router.get("/orders", response_model=list[CustomerOrderOut])
def list_my_customer_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(CustomerOrder)
    if current_user.role != "admin":
        q = q.filter(CustomerOrder.customer_id == current_user.id)
    orders = q.order_by(desc(CustomerOrder.created_at)).all()
    out: list[CustomerOrderOut] = []
    for o in orders:
        items_out = []
        for it in o.items:
            p = db.query(FinishedProduct).filter(FinishedProduct.id == it.product_id).first()
            items_out.append(
                CustomerOrderItemOut(
                    id=it.id,
                    product_id=it.product_id,
                    product_name=p.name if p else "Product",
                    quantity=it.quantity,
                    unit_price=it.unit_price,
                    batch_id=it.batch_id,
                )
            )
        out.append(
            CustomerOrderOut(
                id=o.id,
                order_number=o.order_number,
                subtotal=o.subtotal,
                shipping_amount=o.shipping_amount,
                total_amount=o.total_amount,
                payment_status=o.payment_status,
                order_status=o.order_status,
                delivery_address_json=o.delivery_address_json,
                created_at=o.created_at,
                items=items_out,
            )
        )
    return out


def _finalize_paid_order(db: Session, order: CustomerOrder, payment: Payment, payment_id: str) -> None:
    """Idempotently mark payment captured, deduct stock, clear cart, and log traceability."""
    if payment.status == "captured" and order.payment_status == "paid":
        return

    payment.provider_payment_id = payment_id
    payment.status = "captured"
    payment.signature_verified = True
    order.payment_status = "paid"
    order.order_status = "confirmed"

    # Deduct product stock safely
    for item in order.items:
        product = (
            db.query(FinishedProduct)
            .filter(FinishedProduct.id == item.product_id)
            .with_for_update()
            .first()
        )
        if product:
            if product.stock < item.quantity:
                raise bad_request(f"Stock exhausted for {product.name} during payment capture.")
            product.stock -= item.quantity
            if product.stock == 0:
                product.status = "out_of_stock"
            db.add(
                ProductTraceabilityEvent(
                    product_id=product.id,
                    batch_id=item.batch_id,
                    event_type="CUSTOMER_ORDER",
                    location=order.delivery_address_json.get("district", "Tamil Nadu"),
                    event_data={
                        "order_number": order.order_number,
                        "quantity": item.quantity,
                        "delivery_city": order.delivery_address_json.get("city", ""),
                    },
                )
            )

    # Clear customer cart
    cart = db.query(Cart).filter(Cart.customer_id == order.customer_id).first()
    if cart:
        db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()

    create_notification(
        db,
        order.customer_id,
        "Order Confirmed",
        f"Payment verified for order {order.order_number}.",
        "order",
    )


@payments_router.post("/verify", response_model=PaymentVerifyOut)
def verify_razorpay_payment(
    payload: PaymentVerifyIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(CustomerOrder).filter(CustomerOrder.id == payload.order_id).first()
    if not order:
        raise not_found("CustomerOrder")
    if order.customer_id != current_user.id and current_user.role != "admin":
        raise forbidden()

    payment = (
        db.query(Payment)
        .filter(
            Payment.order_id == order.id,
            Payment.provider_order_id == payload.razorpay_order_id,
        )
        .with_for_update()
        .first()
    )
    if not payment:
        raise not_found("Payment")

    # Prevent duplicate payment processing
    if payment.status == "captured" and order.payment_status == "paid":
        return PaymentVerifyOut(
            order_id=order.id,
            order_number=order.order_number,
            payment_status=order.payment_status,
            order_status=order.order_status,
            signature_verified=True,
            is_demo_mode=payment.is_demo_mode,
            message="Payment already verified (idempotent).",
        )

    rzp = RazorpayService()
    valid = rzp.verify_payment_signature(
        payload.razorpay_order_id,
        payload.razorpay_payment_id,
        payload.razorpay_signature,
        is_demo_mode=payment.is_demo_mode,
    )
    if not valid:
        payment.status = "failed"
        payment.signature_verified = False
        order.payment_status = "failed"
        record_audit(db, current_user.id, "PAYMENT_SIGNATURE_FAILED", "payment", str(payment.id))
        db.commit()
        raise bad_request("Razorpay payment signature verification failed.", "கட்டணச் சரிபார்ப்பு தோல்வியடைந்தது.")

    _finalize_paid_order(db, order, payment, payload.razorpay_payment_id)
    record_audit(db, current_user.id, "PAYMENT_VERIFIED", "payment", str(payment.id))
    db.commit()

    return PaymentVerifyOut(
        order_id=order.id,
        order_number=order.order_number,
        payment_status=order.payment_status,
        order_status=order.order_status,
        signature_verified=True,
        is_demo_mode=payment.is_demo_mode,
        message="Payment verified and order confirmed.",
    )


@payments_router.post("/webhook")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(default=""),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    rzp = RazorpayService()
    if not x_razorpay_signature or not rzp.verify_webhook_signature(raw_body, x_razorpay_signature):
        raise forbidden("Invalid webhook signature.")

    event = json.loads(raw_body.decode("utf-8"))
    event_type = event.get("event", "")
    entity = event.get("payload", {}).get("payment", {}).get("entity", {})
    provider_order_id = entity.get("order_id")
    provider_payment_id = entity.get("id")

    if not provider_order_id:
        return {"status": "ignored"}

    payment = (
        db.query(Payment)
        .filter(Payment.provider_order_id == provider_order_id)
        .with_for_update()
        .first()
    )
    if not payment:
        return {"status": "unknown_order"}

    order = db.query(CustomerOrder).filter(CustomerOrder.id == payment.order_id).first()
    if not order:
        return {"status": "unknown_order"}

    payment.raw_payload = event
    if event_type == "payment.captured" and provider_payment_id:
        _finalize_paid_order(db, order, payment, provider_payment_id)
    elif event_type == "payment.failed":
        if payment.status != "captured":
            payment.status = "failed"
            order.payment_status = "failed"

    db.commit()
    return {"status": "processed"}
