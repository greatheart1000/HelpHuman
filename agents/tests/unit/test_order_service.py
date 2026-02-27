"""
Unit Tests for Order Service

Tests for order creation, payment, fulfillment, and status management including:
- Order CRUD operations
- Payment processing and verification
- Order status transitions
- Refund processing
- Shipping and delivery
- Order statistics
"""

import pytest
from unittest.mock import Mock, AsyncMock, MagicMock
from decimal import Decimal
from datetime import datetime, timedelta


class TestOrderService:
    """Test order service business logic"""

    @pytest.mark.asyncio
    async def test_create_order_success(self):
        """Test successful order creation"""
        mock_repo = Mock()
        mock_repo.create = AsyncMock(return_value=Mock(
            id=1,
            order_no="2026022700000001",
            total_amount=Decimal("299.90"),
            status="pending"
        ))

        mock_product_repo = Mock()
        mock_product_repo.get_by_id = AsyncMock(return_value=Mock(
            id=1,
            seller_id=2,
            price=Decimal("29.99"),
            stock=100
        ))

        from app.services.order_service import OrderService
        service = OrderService(order_repo=mock_repo, product_repo=mock_product_repo)

        result = await service.create_order(
            buyer_id=1,
            product_id=1,
            quantity=10,
            receiver_name="Test User",
            receiver_phone="15000000000",
            receiver_address="Test Address"
        )

        assert result["order_id"] == 1
        assert result["total_amount"] == Decimal("299.90")

    @pytest.mark.asyncio
    async def test_create_order_insufficient_stock(self):
        """Test order creation with insufficient stock"""
        mock_product_repo = Mock()
        mock_product_repo.get_by_id = AsyncMock(return_value=Mock(
            id=1,
            seller_id=2,
            price=Decimal("29.99"),
            stock=5  # Only 5 in stock
        ))

        from app.services.order_service import OrderService
        from app.exceptions import InsufficientStockError

        service = OrderService(order_repo=Mock(), product_repo=mock_product_repo)

        with pytest.raises(InsufficientStockError):
            await service.create_order(
                buyer_id=1,
                product_id=1,
                quantity=10,  # Requesting 10
                receiver_name="Test",
                receiver_phone="15000000000",
                receiver_address="Test"
            )

    @pytest.mark.asyncio
    async def test_create_order_cannot_buy_own_product(self):
        """Test user cannot buy their own product"""
        mock_product_repo = Mock()
        mock_product_repo.get_by_id = AsyncMock(return_value=Mock(
            id=1,
            seller_id=1,  # Same as buyer
            price=Decimal("29.99"),
            stock=100
        ))

        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=Mock(), product_repo=mock_product_repo)

        with pytest.raises(ValidationError):
            await service.create_order(
                buyer_id=1,  # Same as seller_id
                product_id=1,
                quantity=10,
                receiver_name="Test",
                receiver_phone="15000000000",
                receiver_address="Test"
            )

    @pytest.mark.asyncio
    async def test_create_order_invalid_quantity(self):
        """Test order creation with invalid quantity"""
        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=Mock(), product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.create_order(
                buyer_id=1,
                product_id=1,
                quantity=0,  # Invalid quantity
                receiver_name="Test",
                receiver_phone="15000000000",
                receiver_address="Test"
            )

    @pytest.mark.asyncio
    async def test_create_order_negative_quantity(self):
        """Test order creation with negative quantity"""
        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=Mock(), product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.create_order(
                buyer_id=1,
                product_id=1,
                quantity=-5,  # Negative quantity
                receiver_name="Test",
                receiver_phone="15000000000",
                receiver_address="Test"
            )

    @pytest.mark.asyncio
    async def test_create_order_invalid_phone(self):
        """Test order creation with invalid phone number"""
        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=Mock(), product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.create_order(
                buyer_id=1,
                product_id=1,
                quantity=10,
                receiver_name="Test",
                receiver_phone="123",  # Invalid phone
                receiver_address="Test"
            )

    @pytest.mark.asyncio
    async def test_create_order_product_not_found(self):
        """Test order creation with non-existent product"""
        mock_product_repo = Mock()
        mock_product_repo.get_by_id = AsyncMock(return_value=None)

        from app.services.order_service import OrderService
        from app.exceptions import NotFoundError

        service = OrderService(order_repo=Mock(), product_repo=mock_product_repo)

        with pytest.raises(NotFoundError):
            await service.create_order(
                buyer_id=1,
                product_id=999,
                quantity=10,
                receiver_name="Test",
                receiver_phone="15000000000",
                receiver_address="Test"
            )

    @pytest.mark.asyncio
    async def test_create_order_product_offline(self):
        """Test order creation with offline product"""
        mock_product_repo = Mock()
        mock_product_repo.get_by_id = AsyncMock(return_value=Mock(
            id=1,
            seller_id=2,
            price=Decimal("29.99"),
            stock=100,
            status="offline"  # Product is offline
        ))

        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=Mock(), product_repo=mock_product_repo)

        with pytest.raises(ValidationError):
            await service.create_order(
                buyer_id=1,
                product_id=1,
                quantity=10,
                receiver_name="Test",
                receiver_phone="15000000000",
                receiver_address="Test"
            )

    @pytest.mark.asyncio
    async def test_calculate_freight(self):
        """Test freight calculation"""
        from app.services.order_service import OrderService

        service = OrderService(order_repo=Mock(), product_repo=Mock())

        freight1 = await service.calculate_freight(
            origin_province="Shandong",
            origin_city="Yantai",
            dest_province="Shandong",
            dest_city="Qingdao",
            weight=5  # kg
        )

        freight2 = await service.calculate_freight(
            origin_province="Shandong",
            origin_city="Yantai",
            dest_province="Guangdong",
            dest_city="Shenzhen",
            weight=5
        )

        assert freight2 > freight1

    @pytest.mark.asyncio
    async def test_order_total_calculation(self):
        """Test order total amount calculation"""
        from app.services.order_service import OrderService

        service = OrderService(order_repo=Mock(), product_repo=Mock())

        total = await service.calculate_order_total(
            product_price=Decimal("29.99"),
            quantity=10,
            freight=Decimal("10.00"),
            discount=Decimal("5.00")
        )

        assert total == Decimal("304.90")  # 299.90 + 10 - 5

    @pytest.mark.asyncio
    async def test_payment_verification_valid(self):
        """Test valid payment verification"""
        mock_payment = Mock()
        mock_payment.verify_callback = AsyncMock(return_value={
            "is_valid": True,
            "order_no": "2026022700000001",
            "amount": Decimal("299.90"),
            "transaction_id": "wx_123456"
        })

        from app.services.order_service import OrderService
        service = OrderService(
            order_repo=Mock(),
            product_repo=Mock(),
            payment_service=mock_payment
        )

        result = await service.verify_payment_callback({
            "order_no": "2026022700000001",
            "amount": "299.90",
            "signature": "valid_signature"
        })

        assert result["is_valid"] is True

    @pytest.mark.asyncio
    async def test_payment_verification_invalid_signature(self):
        """Test payment verification with invalid signature"""
        mock_payment = Mock()
        mock_payment.verify_callback = AsyncMock(return_value={
            "is_valid": False,
            "error": "Invalid signature"
        })

        from app.services.order_service import OrderService
        from app.exceptions import PaymentError

        service = OrderService(
            order_repo=Mock(),
            product_repo=Mock(),
            payment_service=mock_payment
        )

        with pytest.raises(PaymentError):
            await service.verify_payment_callback({
                "order_no": "2026022700000001",
                "amount": "299.90",
                "signature": "invalid_signature"
            })

    @pytest.mark.asyncio
    async def test_confirm_delivery(self):
        """Test delivery confirmation"""
        mock_order = Mock(
            id=1,
            status="shipped",
            buyer_id=1
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)
        mock_repo.update = AsyncMock()

        from app.services.order_service import OrderService
        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        await service.confirm_delivery(
            order_id=1,
            user_id=1
        )

        assert mock_order.status == "completed"

    @pytest.mark.asyncio
    async def test_confirm_delivery_unauthorized(self):
        """Test unauthorized delivery confirmation"""
        mock_order = Mock(
            id=1,
            status="shipped",
            buyer_id=2  # Different user
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import ForbiddenError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        with pytest.raises(ForbiddenError):
            await service.confirm_delivery(
                order_id=1,
                user_id=1  # Not the buyer
            )

    @pytest.mark.asyncio
    async def test_confirm_delivery_wrong_status(self):
        """Test delivery confirmation with wrong order status"""
        mock_order = Mock(
            id=1,
            status="pending",  # Not shipped yet
            buyer_id=1
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.confirm_delivery(
                order_id=1,
                user_id=1
            )

    @pytest.mark.asyncio
    async def test_order_status_flow(self):
        """Test order status transitions"""
        from app.models.order import OrderStatus

        valid_transitions = [
            ("pending", "paid"),
            ("paid", "shipped"),
            ("shipped", "completed"),
            ("pending", "cancelled"),
            ("paid", "refunded")
        ]

        for from_status, to_status in valid_transitions:
            result = OrderStatus.can_transition(from_status, to_status)
            assert result is True

        invalid_transitions = [
            ("shipped", "pending"),
            ("completed", "paid"),
            ("cancelled", "paid")
        ]

        for from_status, to_status in invalid_transitions:
            result = OrderStatus.can_transition(from_status, to_status)
            assert result is False

    @pytest.mark.asyncio
    async def test_refund_processing(self):
        """Test refund processing"""
        mock_order = Mock(
            id=1,
            status="paid",
            total_amount=Decimal("299.90"),
            buyer_id=1
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)
        mock_repo.update = AsyncMock()

        mock_payment = Mock()
        mock_payment.refund = AsyncMock(return_value={
            "success": True,
            "refund_id": "rf_123456"
        })

        from app.services.order_service import OrderService
        service = OrderService(
            order_repo=mock_repo,
            product_repo=Mock(),
            payment_service=mock_payment
        )

        result = await service.process_refund(
            order_id=1,
            reason="Product has quality issues"
        )

        assert result["success"] is True
        assert mock_order.status == "refunded"

    @pytest.mark.asyncio
    async def test_refund_unpaid_order(self):
        """Test refund of unpaid order"""
        mock_order = Mock(
            id=1,
            status="pending",  # Not paid
            total_amount=Decimal("299.90")
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.process_refund(
                order_id=1,
                reason="Test"
            )

    @pytest.mark.asyncio
    async def test_duplicate_order_prevention(self):
        """Test duplicate order prevention"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value="1")  # Order already exists

        from app.services.order_service import OrderService
        from app.exceptions import DuplicateOrderError

        service = OrderService(
            order_repo=Mock(),
            product_repo=Mock(),
            cache=mock_cache
        )

        with pytest.raises(DuplicateOrderError):
            await service.create_order(
                buyer_id=1,
                product_id=1,
                quantity=10,
                receiver_name="Test",
                receiver_phone="15000000000",
                receiver_address="Test"
            )

    @pytest.mark.asyncio
    async def test_cancel_order_success(self):
        """Test successful order cancellation"""
        mock_order = Mock(
            id=1,
            status="pending",
            buyer_id=1
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)
        mock_repo.update = AsyncMock()

        from app.services.order_service import OrderService
        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        await service.cancel_order(order_id=1, user_id=1, reason="Changed mind")

        assert mock_order.status == "cancelled"

    @pytest.mark.asyncio
    async def test_cancel_shipped_order(self):
        """Test cancellation of shipped order (should fail)"""
        mock_order = Mock(
            id=1,
            status="shipped",  # Already shipped
            buyer_id=1
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.cancel_order(order_id=1, user_id=1, reason="Test")

    @pytest.mark.asyncio
    async def test_order_timeout_auto_cancel(self):
        """Test automatic cancellation of unpaid orders"""
        mock_order = Mock(
            id=1,
            status="pending",
            created_at=datetime.now() - timedelta(minutes=30)
        )
        mock_repo = Mock()
        mock_repo.get_expired_orders = AsyncMock(return_value=[mock_order])
        mock_repo.update = AsyncMock()

        from app.services.order_service import OrderService
        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        await service.cancel_expired_orders()

        assert mock_order.status == "cancelled"


class TestOrderPayment:
    """Test order payment processing"""

    @pytest.mark.asyncio
    async def test_initiate_payment(self):
        """Test payment initiation"""
        mock_order = Mock(
            id=1,
            status="pending",
            total_amount=Decimal("299.90")
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        mock_payment = Mock()
        mock_payment.create_payment = AsyncMock(return_value={
            "payment_url": "https://pay.example.com/wx/123",
            "prepay_id": "wx_prepay_123"
        })

        from app.services.order_service import OrderService
        service = OrderService(
            order_repo=mock_repo,
            product_repo=Mock(),
            payment_service=mock_payment
        )

        result = await service.initiate_payment(
            order_id=1,
            payment_method="wechat"
        )

        assert "payment_url" in result

    @pytest.mark.asyncio
    async def test_payment_already_paid(self):
        """Test payment for already paid order"""
        mock_order = Mock(
            id=1,
            status="paid"  # Already paid
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.initiate_payment(
                order_id=1,
                payment_method="wechat"
            )

    @pytest.mark.asyncio
    async def test_payment_amount_tampering_detection(self):
        """Test detection of payment amount tampering"""
        mock_order = Mock(
            id=1,
            order_no="2026022700000001",
            total_amount=Decimal("299.90")
        )
        mock_repo = Mock()
        mock_repo.get_by_order_no = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import PaymentError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        # Payment amount doesn't match order amount
        with pytest.raises(PaymentError):
            await service.verify_payment_amount(
                order_no="2026022700000001",
                paid_amount=Decimal("99.90")  # Wrong amount
            )


class TestOrderShipping:
    """Test order shipping and delivery"""

    @pytest.mark.asyncio
    async def test_ship_order(self):
        """Test order shipping"""
        mock_order = Mock(
            id=1,
            status="paid",
            seller_id=2
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)
        mock_repo.update = AsyncMock()

        from app.services.order_service import OrderService
        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        await service.ship_order(
            order_id=1,
            seller_id=2,
            tracking_number="SF1234567890",
            courier_company="SF Express"
        )

        assert mock_order.status == "shipped"
        assert mock_order.tracking_number == "SF1234567890"

    @pytest.mark.asyncio
    async def test_ship_order_unauthorized(self):
        """Test shipping by unauthorized seller"""
        mock_order = Mock(
            id=1,
            status="paid",
            seller_id=2
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import ForbiddenError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        with pytest.raises(ForbiddenError):
            await service.ship_order(
                order_id=1,
                seller_id=3,  # Different seller
                tracking_number="SF1234567890",
                courier_company="SF Express"
            )

    @pytest.mark.asyncio
    async def test_ship_unpaid_order(self):
        """Test shipping unpaid order"""
        mock_order = Mock(
            id=1,
            status="pending",  # Not paid
            seller_id=2
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.ship_order(
                order_id=1,
                seller_id=2,
                tracking_number="SF1234567890",
                courier_company="SF Express"
            )

    @pytest.mark.asyncio
    async def test_get_shipping_info(self):
        """Test getting shipping information"""
        mock_order = Mock(
            id=1,
            tracking_number="SF1234567890",
            courier_company="SF Express"
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        mock_logistics = Mock()
        mock_logistics.query = AsyncMock(return_value={
            "status": "in_transit",
            "traces": [
                {"time": "2026-02-27 10:00", "location": "Beijing", "status": "Picked up"},
                {"time": "2026-02-27 14:00", "location": "Beijing Hub", "status": "In transit"}
            ]
        })

        from app.services.order_service import OrderService
        service = OrderService(
            order_repo=mock_repo,
            product_repo=Mock(),
            logistics_service=mock_logistics
        )

        result = await service.get_shipping_info(order_id=1)

        assert "traces" in result


class TestOrderStats:
    """Test order statistics and reporting"""

    @pytest.mark.asyncio
    async def test_seller_daily_stats(self):
        """Test seller daily statistics"""
        mock_repo = Mock()
        mock_repo.get_daily_stats = AsyncMock(return_value={
            "date": "2026-02-27",
            "total_orders": 10,
            "total_amount": Decimal("2999.00"),
            "completed_orders": 8
        })

        from app.services.order_service import OrderService
        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        stats = await service.get_seller_daily_stats(
            seller_id=1,
            date="2026-02-27"
        )

        assert stats["total_orders"] == 10
        assert stats["completed_orders"] == 8

    @pytest.mark.asyncio
    async def test_buyer_order_history(self):
        """Test buyer order history"""
        mock_repo = Mock()
        mock_repo.get_buyer_orders = AsyncMock(return_value=[
            Mock(id=1, status="completed"),
            Mock(id=2, status="shipped"),
        ])

        from app.services.order_service import OrderService
        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        orders = await service.get_buyer_orders(
            buyer_id=1,
            page=1,
            page_size=20
        )

        assert len(orders) == 2

    @pytest.mark.asyncio
    async def test_order_revenue_stats(self):
        """Test order revenue statistics"""
        mock_repo = Mock()
        mock_repo.get_revenue_stats = AsyncMock(return_value={
            "total_revenue": Decimal("99999.00"),
            "monthly_revenue": Decimal("9999.00"),
            "weekly_revenue": Decimal("2500.00"),
            "daily_revenue": Decimal("350.00")
        })

        from app.services.order_service import OrderService
        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        stats = await service.get_revenue_stats(seller_id=1)

        assert stats["total_revenue"] == Decimal("99999.00")

    @pytest.mark.asyncio
    async def test_order_conversion_rate(self):
        """Test order conversion rate calculation"""
        mock_repo = Mock()
        mock_repo.get_conversion_stats = AsyncMock(return_value={
            "views": 1000,
            "orders": 50,
            "conversion_rate": 0.05
        })

        from app.services.order_service import OrderService
        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        stats = await service.get_conversion_stats(product_id=1)

        assert stats["conversion_rate"] == 0.05


class TestOrderReview:
    """Test order review functionality"""

    @pytest.mark.asyncio
    async def test_create_review(self):
        """Test creating order review"""
        mock_order = Mock(
            id=1,
            status="completed",
            buyer_id=1,
            has_review=False
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)
        mock_repo.update = AsyncMock()

        mock_review_repo = Mock()
        mock_review_repo.create = AsyncMock(return_value=Mock(
            id=1,
            rating=5,
            content="Great product!"
        ))

        from app.services.order_service import OrderService
        service = OrderService(
            order_repo=mock_repo,
            product_repo=Mock(),
            review_repo=mock_review_repo
        )

        result = await service.create_review(
            order_id=1,
            buyer_id=1,
            rating=5,
            content="Great product!"
        )

        assert result.id == 1

    @pytest.mark.asyncio
    async def test_create_review_uncompleted_order(self):
        """Test reviewing uncompleted order"""
        mock_order = Mock(
            id=1,
            status="shipped",  # Not completed
            buyer_id=1
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.create_review(
                order_id=1,
                buyer_id=1,
                rating=5,
                content="Test"
            )

    @pytest.mark.asyncio
    async def test_duplicate_review_prevention(self):
        """Test prevention of duplicate reviews"""
        mock_order = Mock(
            id=1,
            status="completed",
            buyer_id=1,
            has_review=True  # Already reviewed
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_order)

        from app.services.order_service import OrderService
        from app.exceptions import ValidationError

        service = OrderService(order_repo=mock_repo, product_repo=Mock())

        with pytest.raises(ValidationError):
            await service.create_review(
                order_id=1,
                buyer_id=1,
                rating=5,
                content="Test"
            )


class TestOrderNotifications:
    """Test order notification functionality"""

    @pytest.mark.asyncio
    async def test_send_order_created_notification(self):
        """Test sending order created notification"""
        mock_notification = Mock()
        mock_notification.send = AsyncMock(return_value=True)

        from app.services.order_service import OrderService
        service = OrderService(
            order_repo=Mock(),
            product_repo=Mock(),
            notification_service=mock_notification
        )

        await service.send_order_notification(
            order_id=1,
            notification_type="order_created"
        )

        mock_notification.send.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_payment_success_notification(self):
        """Test sending payment success notification"""
        mock_notification = Mock()
        mock_notification.send = AsyncMock(return_value=True)

        from app.services.order_service import OrderService
        service = OrderService(
            order_repo=Mock(),
            product_repo=Mock(),
            notification_service=mock_notification
        )

        await service.send_order_notification(
            order_id=1,
            notification_type="payment_success"
        )

        mock_notification.send.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_shipping_notification(self):
        """Test sending shipping notification"""
        mock_notification = Mock()
        mock_notification.send = AsyncMock(return_value=True)

        from app.services.order_service import OrderService
        service = OrderService(
            order_repo=Mock(),
            product_repo=Mock(),
            notification_service=mock_notification
        )

        await service.send_order_notification(
            order_id=1,
            notification_type="order_shipped",
            extra_data={"tracking_number": "SF1234567890"}
        )

        mock_notification.send.assert_called_once()
