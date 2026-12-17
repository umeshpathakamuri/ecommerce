import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from sqlalchemy import select

from app.core.security import get_password_hash
from app.database.session import async_session, create_db_tables
from app.models.category import Category
from app.models.coupon import Coupon, DiscountType
from app.models.order import Order, OrderEvent, OrderItem, OrderStatus, PaymentStatus
from app.models.payment import Payment, PaymentMethod
from app.models.product import Product, ProductImage, ProductVariant
from app.models.review import Review
from app.models.user import Address, User, UserRole

async def seed():
    print("Initializing database tables...")
    await create_db_tables()

    async with async_session() as session:
        # Check if already seeded
        existing_admin = await session.scalar(
            select(User).where(User.email == "admin@shopsphere.io")
        )
        if existing_admin:
            print("Database already contains ShopSphere seed data. Skipping duplicate seed.")
            return

        print("Seeding Users...")
        # 1. Users
        admin = User(
            email="admin@shopsphere.io",
            hashed_password=get_password_hash("AdminPass123!"),
            full_name="Alex Vance (Admin)",
            phone_number="+1-555-0100",
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True,
            avatar_url="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=256&q=80",
        )
        seller = User(
            email="techstore@shopsphere.io",
            hashed_password=get_password_hash("SellerPass123!"),
            full_name="Apex Electronics Store",
            phone_number="+1-555-0150",
            role=UserRole.SELLER,
            is_active=True,
            is_verified=True,
            avatar_url="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=256&q=80",
        )
        customer = User(
            email="customer@shopsphere.io",
            hashed_password=get_password_hash("CustomerPass123!"),
            full_name="Sarah Jenkins",
            phone_number="+1-555-0199",
            role=UserRole.CUSTOMER,
            is_active=True,
            is_verified=True,
            avatar_url="https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=256&q=80",
        )
        session.add_all([admin, seller, customer])
        await session.flush()

        # Customer Address
        customer_address = Address(
            user_id=customer.id,
            full_name="Sarah Jenkins",
            phone_number="+1-555-0199",
            address_line1="742 Evergreen Terrace",
            address_line2="Apt 4B",
            city="Springfield",
            state="Oregon",
            postal_code="97477",
            country="United States",
            is_default=True,
        )
        session.add(customer_address)

        print("Seeding Categories...")
        # 2. Categories
        cat_electronics = Category(
            name="Electronics",
            slug="electronics",
            description="Laptops, smartphones, audio devices, and smart wearables",
            image_url="https://images.unsplash.com/photo-1498049794561-7780e7231661?auto=format&fit=crop&w=600&q=80",
        )
        cat_fashion = Category(
            name="Fashion & Apparel",
            slug="fashion",
            description="Men's and women's clothing, footwear, and accessories",
            image_url="https://images.unsplash.com/photo-1445205170230-053b83016050?auto=format&fit=crop&w=600&q=80",
        )
        cat_home = Category(
            name="Home & Living",
            slug="home-living",
            description="Smart home equipment, kitchen appliances, and interior decor",
            image_url="https://images.unsplash.com/photo-1513694203232-719a280e022f?auto=format&fit=crop&w=600&q=80",
        )
        session.add_all([cat_electronics, cat_fashion, cat_home])
        await session.flush()

        # Subcategories
        sub_mobiles = Category(name="Smartphones", slug="smartphones", parent_id=cat_electronics.id)
        sub_laptops = Category(name="Laptops", slug="laptops", parent_id=cat_electronics.id)
        sub_audio = Category(name="Audio & Headphones", slug="audio", parent_id=cat_electronics.id)
        sub_shoes = Category(name="Footwear & Sneakers", slug="shoes", parent_id=cat_fashion.id)
        session.add_all([sub_mobiles, sub_laptops, sub_audio, sub_shoes])
        await session.flush()

        print("Seeding Products, Variants & Images...")
        # 3. Products
        # Product 1: Flagship Smartphone
        p1 = Product(
            title="AuraPhone 15 Pro Max - Titanium Edition",
            slug="auraphone-15-pro-max",
            description="Aerospace-grade titanium design with ultra-fast 3nm processor, 48MP computational camera system, and all-day battery life. Features Ceramic Shield front glass and Always-On Super Retina XDR display.",
            brand="AuraTech",
            base_price=1199.99,
            discount_percentage=10.0,
            rating_average=4.8,
            review_count=124,
            is_featured=True,
            category_id=sub_mobiles.id,
            seller_id=seller.id,
        )
        session.add(p1)
        await session.flush()

        # P1 Variants
        p1_v1 = ProductVariant(
            product_id=p1.id,
            sku="AURA-15P-256-BLK",
            title="256GB - Space Black",
            price=1079.99,
            compare_at_price=1199.99,
            stock_quantity=45,
            attributes={"storage": "256GB", "color": "Space Black"},
        )
        p1_v2 = ProductVariant(
            product_id=p1.id,
            sku="AURA-15P-512-NAT",
            title="512GB - Natural Titanium",
            price=1279.99,
            compare_at_price=1399.99,
            stock_quantity=28,
            attributes={"storage": "512GB", "color": "Natural Titanium"},
        )
        session.add_all([p1_v1, p1_v2])

        # P1 Images
        p1_img1 = ProductImage(
            product_id=p1.id,
            image_url="https://images.unsplash.com/photo-1592750475338-74b7b21085ab?auto=format&fit=crop&w=800&q=80",
            alt_text="AuraPhone 15 Pro Max Front View",
            is_primary=True,
            display_order=0,
        )
        p1_img2 = ProductImage(
            product_id=p1.id,
            image_url="https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?auto=format&fit=crop&w=800&q=80",
            alt_text="AuraPhone 15 Pro Max Back Profile",
            is_primary=False,
            display_order=1,
        )
        session.add_all([p1_img1, p1_img2])

        # Product 2: High Performance Laptop
        p2 = Product(
            title="NovaBook Ultra 16 M-Pro Creator Laptop",
            slug="novabook-ultra-16-pro",
            description="Stunning Liquid Retina XDR display with up to 22 hours of battery life. Powered by revolutionary 16-core silicon with hardware-accelerated ray tracing and 32GB unified memory.",
            brand="NovaCore",
            base_price=2499.00,
            discount_percentage=8.0,
            rating_average=4.9,
            review_count=88,
            is_featured=True,
            category_id=sub_laptops.id,
            seller_id=seller.id,
        )
        session.add(p2)
        await session.flush()

        p2_v1 = ProductVariant(
            product_id=p2.id,
            sku="NOVA-16-32-1TB",
            title="32GB RAM / 1TB SSD - Space Gray",
            price=2299.00,
            compare_at_price=2499.00,
            stock_quantity=20,
            attributes={"ram": "32GB", "storage": "1TB", "color": "Space Gray"},
        )
        session.add(p2_v1)

        p2_img1 = ProductImage(
            product_id=p2.id,
            image_url="https://images.unsplash.com/photo-1517336714731-489689fd1ca8?auto=format&fit=crop&w=800&q=80",
            alt_text="NovaBook Ultra Display",
            is_primary=True,
            display_order=0,
        )
        session.add(p2_img1)

        # Product 3: Noise Cancelling Headphones
        p3 = Product(
            title="SoundScape ANC Elite Wireless Headphones",
            slug="soundscape-anc-elite-wireless",
            description="Industry-leading active noise cancellation with 40mm beryllium drivers, spatial audio tracking, and 45-hour quick-charge battery life. Memory foam ear cushions for sublime all-day comfort.",
            brand="SoundScape",
            base_price=349.99,
            discount_percentage=15.0,
            rating_average=4.7,
            review_count=312,
            is_featured=True,
            category_id=sub_audio.id,
            seller_id=seller.id,
        )
        session.add(p3)
        await session.flush()

        p3_v1 = ProductVariant(
            product_id=p3.id,
            sku="SND-ELITE-MATTE-BLK",
            title="Matte Midnight Black",
            price=297.49,
            compare_at_price=349.99,
            stock_quantity=60,
            attributes={"color": "Matte Black"},
        )
        p3_v2 = ProductVariant(
            product_id=p3.id,
            sku="SND-ELITE-SILVER",
            title="Platinum Silver",
            price=297.49,
            compare_at_price=349.99,
            stock_quantity=35,
            attributes={"color": "Platinum Silver"},
        )
        session.add_all([p3_v1, p3_v2])

        p3_img1 = ProductImage(
            product_id=p3.id,
            image_url="https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=800&q=80",
            alt_text="SoundScape ANC Elite Headphones",
            is_primary=True,
            display_order=0,
        )
        session.add(p3_img1)

        # Product 4: Designer Runner Sneakers
        p4 = Product(
            title="AeroPulse V2 Carbon Sprint Running Shoes",
            slug="aeropulse-v2-carbon-sprint",
            description="Engineered breathable mesh upper with responsive carbon fiber propulsion plate and high-rebound nitrogen-infused foam midsole. Designed for elite marathon runners and daily fitness enthusiasts.",
            brand="AeroPulse",
            base_price=189.95,
            discount_percentage=0.0,
            rating_average=4.6,
            review_count=94,
            is_featured=False,
            category_id=sub_shoes.id,
            seller_id=seller.id,
        )
        session.add(p4)
        await session.flush()

        p4_v1 = ProductVariant(
            product_id=p4.id,
            sku="AERO-V2-SZ10-WHT",
            title="Size 10 US - Cloud White / Solar Orange",
            price=189.95,
            stock_quantity=22,
            attributes={"size": "10", "color": "White/Orange"},
        )
        session.add(p4_v1)

        p4_img1 = ProductImage(
            product_id=p4.id,
            image_url="https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=800&q=80",
            alt_text="AeroPulse Sprint Sneakers",
            is_primary=True,
            display_order=0,
        )
        session.add(p4_img1)

        print("Seeding Coupons...")
        # 4. Coupons
        now = datetime.now(timezone.utc)
        coupon_welcome = Coupon(
            code="WELCOME10",
            discount_type=DiscountType.PERCENTAGE,
            discount_value=10.0,
            min_order_amount=50.0,
            max_discount_amount=50.0,
            usage_limit=1000,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=90),
            is_active=True,
        )
        coupon_flat = Coupon(
            code="SAVE50",
            discount_type=DiscountType.FIXED,
            discount_value=50.0,
            min_order_amount=250.0,
            max_discount_amount=50.0,
            usage_limit=500,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=60),
            is_active=True,
        )
        session.add_all([coupon_welcome, coupon_flat])
        await session.flush()

        print("Seeding Sample Completed Order with Tracking Events...")
        # 5. Sample Order
        order_num = "SP-DEMO-99001"
        sample_order = Order(
            order_number=order_num,
            customer_id=customer.id,
            coupon_id=coupon_welcome.id,
            shipping_address_snapshot={
                "full_name": customer_address.full_name,
                "phone_number": customer_address.phone_number,
                "address_line1": customer_address.address_line1,
                "city": customer_address.city,
                "state": customer_address.state,
                "postal_code": customer_address.postal_code,
                "country": customer_address.country,
            },
            subtotal=297.49,
            discount_amount=29.75,
            shipping_fee=0.0,
            tax_amount=21.42,
            total_amount=289.16,
            order_status=OrderStatus.DELIVERED,
            payment_status=PaymentStatus.SUCCESS,
            notes="Please leave at the front porch if not home.",
        )
        session.add(sample_order)
        await session.flush()

        order_item = OrderItem(
            order_id=sample_order.id,
            product_id=p3.id,
            variant_id=p3_v1.id,
            product_title=p3.title,
            variant_title=p3_v1.title,
            sku=p3_v1.sku,
            image_url=p3_img1.image_url,
            unit_price=297.49,
            quantity=1,
            subtotal=297.49,
        )
        session.add(order_item)

        # Order Tracking Events
        event1 = OrderEvent(
            order_id=sample_order.id,
            status=OrderStatus.PLACED,
            description="Order placed and verified",
            location="San Francisco, CA (E-Commerce Gateway)",
            created_at=now - timedelta(days=3),
        )
        event2 = OrderEvent(
            order_id=sample_order.id,
            status=OrderStatus.CONFIRMED,
            description="Payment settled and inventory reserved",
            location="Distribution Center, Reno NV",
            created_at=now - timedelta(days=3, hours=-2),
        )
        event3 = OrderEvent(
            order_id=sample_order.id,
            status=OrderStatus.PACKED,
            description="Parcel securely packaged and quality-checked",
            location="Distribution Center, Reno NV",
            created_at=now - timedelta(days=2),
        )
        event4 = OrderEvent(
            order_id=sample_order.id,
            status=OrderStatus.SHIPPED,
            description="In transit with express logistics",
            location="Regional Sorting Facility, Portland OR",
            created_at=now - timedelta(days=1),
        )
        event5 = OrderEvent(
            order_id=sample_order.id,
            status=OrderStatus.OUT_FOR_DELIVERY,
            description="Out for delivery with courier driver",
            location="Springfield Depot",
            created_at=now - timedelta(hours=4),
        )
        event6 = OrderEvent(
            order_id=sample_order.id,
            status=OrderStatus.DELIVERED,
            description="Delivered to front porch. Signature verified.",
            location="Springfield, OR",
            created_at=now - timedelta(hours=1),
        )
        session.add_all([event1, event2, event3, event4, event5, event6])

        # Payment record
        payment = Payment(
            order_id=sample_order.id,
            payment_method=PaymentMethod.MOCK_CARD,
            transaction_id="tx_sbx_demo_success_8849",
            amount=289.16,
            currency="USD",
            status=PaymentStatus.SUCCESS,
            gateway_response={"status": "CAPTURED", "mode": "TEST_CARD"},
        )
        session.add(payment)

        # Verified Customer Review for Product 3
        review = Review(
            product_id=p3.id,
            user_id=customer.id,
            order_id=sample_order.id,
            rating=5,
            title="Exceptional ANC and pristine soundstage!",
            comment="I work in noisy coffee shops every day and these headphones completely isolate ambient chatter. The battery life is unbelievable, only have to charge once a week. Absolutely recommend!",
            is_verified_purchase=True,
            is_approved=True,
        )
        session.add(review)

        await session.commit()
        print("\n==========================================")
        print(" SHOPSPHERE DATABASE SEEDED SUCCESSFULLY! ")
        print("==========================================")
        print("Demo Credentials:")
        print("  Admin:    admin@shopsphere.io    / AdminPass123!")
        print("  Seller:   techstore@shopsphere.io / SellerPass123!")
        print("  Customer: customer@shopsphere.io / CustomerPass123!")
        print("==========================================\n")

if __name__ == "__main__":
    asyncio.run(seed())
