"""
Unit Tests for Product Service

Tests for core business logic in product management including:
- Product CRUD operations
- Stock management
- Pricing logic
- Search and filtering
- Approval workflow
- AI integration
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from decimal import Decimal
from datetime import datetime


class TestProductService:
    """Test product service business logic"""

    @pytest.mark.asyncio
    async def test_create_product_success(self):
        """Test successful product creation"""
        mock_repo = Mock()
        mock_repo.create = AsyncMock(return_value=Mock(id=1, title="Test Product"))

        mock_ai = Mock()
        mock_ai.generate_copy = AsyncMock(return_value={
            "title": "AI Generated Title",
            "description": "AI Generated Description"
        })

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=mock_ai)

        result = await service.create_product(
            seller_id=1,
            images=["image1.jpg"],
            description="Raw description",
            price=Decimal("29.99"),
            stock=100
        )

        assert result.id == 1
        mock_repo.create.assert_called_once()
        mock_ai.generate_copy.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_product_invalid_price(self):
        """Test product creation with invalid price"""
        from app.services.product_service import ProductService
        from app.exceptions import ValidationError

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        with pytest.raises(ValidationError):
            await service.create_product(
                seller_id=1,
                images=["image1.jpg"],
                description="Test",
                price=Decimal("-10"),
                stock=100
            )

    @pytest.mark.asyncio
    async def test_create_product_zero_price(self):
        """Test product creation with zero price"""
        from app.services.product_service import ProductService
        from app.exceptions import ValidationError

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        with pytest.raises(ValidationError):
            await service.create_product(
                seller_id=1,
                images=["image1.jpg"],
                description="Test",
                price=Decimal("0"),
                stock=100
            )

    @pytest.mark.asyncio
    async def test_create_product_negative_stock(self):
        """Test product creation with negative stock"""
        from app.services.product_service import ProductService
        from app.exceptions import ValidationError

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        with pytest.raises(ValidationError):
            await service.create_product(
                seller_id=1,
                images=["image1.jpg"],
                description="Test",
                price=Decimal("29.99"),
                stock=-10
            )

    @pytest.mark.asyncio
    async def test_create_product_missing_images(self):
        """Test product creation without images"""
        from app.services.product_service import ProductService
        from app.exceptions import ValidationError

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        with pytest.raises(ValidationError):
            await service.create_product(
                seller_id=1,
                images=[],
                description="Test",
                price=Decimal("29.99"),
                stock=100
            )

    @pytest.mark.asyncio
    async def test_create_product_excessive_images(self):
        """Test product creation with too many images"""
        from app.services.product_service import ProductService
        from app.exceptions import ValidationError

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        # Most platforms limit to 9 images
        with pytest.raises(ValidationError):
            await service.create_product(
                seller_id=1,
                images=["img{}.jpg".format(i) for i in range(20)],
                description="Test",
                price=Decimal("29.99"),
                stock=100
            )

    @pytest.mark.asyncio
    async def test_update_stock_insufficient(self):
        """Test stock update with insufficient quantity"""
        from app.services.product_service import ProductService
        from app.exceptions import InsufficientStockError

        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=Mock(stock=5))

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        with pytest.raises(InsufficientStockError):
            await service.reduce_stock(product_id=1, quantity=10)

    @pytest.mark.asyncio
    async def test_reduce_stock_success(self):
        """Test successful stock reduction"""
        from app.services.product_service import ProductService

        mock_product = Mock(id=1, stock=100)
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.update = AsyncMock()

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        await service.reduce_stock(product_id=1, quantity=10)

        assert mock_product.stock == 90
        mock_repo.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_increase_stock_success(self):
        """Test successful stock increase (e.g., after order cancellation)"""
        from app.services.product_service import ProductService

        mock_product = Mock(id=1, stock=90)
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.update = AsyncMock()

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        await service.increase_stock(product_id=1, quantity=10)

        assert mock_product.stock == 100
        mock_repo.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_product_approval_workflow(self):
        """Test product approval workflow"""
        from app.services.product_service import ProductService
        from app.models.product import ProductStatus

        mock_repo = Mock()
        mock_product = Mock(id=1, status=ProductStatus.PENDING)
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.update = AsyncMock()

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        await service.approve_product(product_id=1)

        mock_repo.update.assert_called_once()
        assert mock_product.status == ProductStatus.APPROVED

    @pytest.mark.asyncio
    async def test_product_rejection_workflow(self):
        """Test product rejection workflow"""
        from app.services.product_service import ProductService
        from app.models.product import ProductStatus

        mock_repo = Mock()
        mock_product = Mock(id=1, status=ProductStatus.PENDING)
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.update = AsyncMock()

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        await service.reject_product(product_id=1, reason="图片不清晰")

        mock_repo.update.assert_called_once()
        assert mock_product.status == ProductStatus.REJECTED

    @pytest.mark.asyncio
    async def test_update_product_success(self):
        """Test successful product update"""
        from app.services.product_service import ProductService

        mock_product = Mock(
            id=1,
            title="Old Title",
            price=Decimal("29.99"),
            seller_id=1
        )
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.update = AsyncMock()

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        result = await service.update_product(
            product_id=1,
            seller_id=1,
            title="New Title",
            price=Decimal("35.99")
        )

        mock_repo.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_product_unauthorized(self):
        """Test product update by unauthorized user"""
        from app.services.product_service import ProductService
        from app.exceptions import ForbiddenError

        mock_product = Mock(id=1, seller_id=1)
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        with pytest.raises(ForbiddenError):
            await service.update_product(
                product_id=1,
                seller_id=2,  # Different seller
                title="New Title"
            )

    @pytest.mark.asyncio
    async def test_delete_product_success(self):
        """Test successful product deletion (soft delete)"""
        from app.services.product_service import ProductService

        mock_product = Mock(id=1, seller_id=1, is_deleted=False)
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.update = AsyncMock()

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        await service.delete_product(product_id=1, seller_id=1)

        assert mock_product.is_deleted is True
        mock_repo.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_product_with_active_orders(self):
        """Test cannot delete product with active orders"""
        from app.services.product_service import ProductService
        from app.exceptions import ValidationError

        mock_product = Mock(id=1, seller_id=1)
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.has_active_orders = AsyncMock(return_value=True)

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        with pytest.raises(ValidationError):
            await service.delete_product(product_id=1, seller_id=1)

    @pytest.mark.asyncio
    async def test_get_product_by_id(self):
        """Test getting product by ID"""
        from app.services.product_service import ProductService

        mock_product = Mock(id=1, title="Test Product")
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        result = await service.get_product(product_id=1)

        assert result.id == 1
        assert result.title == "Test Product"

    @pytest.mark.asyncio
    async def test_get_product_not_found(self):
        """Test getting non-existent product"""
        from app.services.product_service import ProductService
        from app.exceptions import NotFoundError

        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=None)

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        with pytest.raises(NotFoundError):
            await service.get_product(product_id=999)


class TestProductSearch:
    """Test product search functionality"""

    @pytest.mark.asyncio
    async def test_search_by_keyword(self):
        """Test searching products by keyword"""
        mock_repo = Mock()
        mock_repo.search = AsyncMock(return_value=[
            Mock(id=1, title="Yantai Apple"),
            Mock(id=2, title="Yantai Pear")
        ])

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        results = await service.search_products(keyword="Yantai")

        assert len(results) == 2
        mock_repo.search.assert_called_once()

    @pytest.mark.asyncio
    async def test_search_with_filters(self):
        """Test searching with multiple filters"""
        mock_repo = Mock()
        mock_repo.search = AsyncMock(return_value=[])

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        await service.search_products(
            keyword="apple",
            category_id=1,
            province="Shandong",
            price_min=10,
            price_max=50
        )

        call_args = mock_repo.search.call_args
        assert call_args.kwargs["category_id"] == 1
        assert call_args.kwargs["province"] == "Shandong"

    @pytest.mark.asyncio
    async def test_search_with_pagination(self):
        """Test search with pagination"""
        mock_repo = Mock()
        mock_repo.search = AsyncMock(return_value={
            "items": [Mock(id=i) for i in range(1, 11)],
            "total": 100,
            "page": 1,
            "page_size": 10
        })

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        result = await service.search_products(page=1, page_size=10)

        assert len(result["items"]) == 10
        assert result["total"] == 100

    @pytest.mark.asyncio
    async def test_search_by_category(self):
        """Test searching by category"""
        mock_repo = Mock()
        mock_repo.get_by_category = AsyncMock(return_value=[
            Mock(id=1, category_id=1),
            Mock(id=2, category_id=1)
        ])

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        results = await service.get_products_by_category(category_id=1)

        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_search_by_seller(self):
        """Test searching products by seller"""
        mock_repo = Mock()
        mock_repo.get_by_seller = AsyncMock(return_value=[
            Mock(id=1, seller_id=1),
            Mock(id=2, seller_id=1)
        ])

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        results = await service.get_seller_products(seller_id=1)

        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_search_empty_results(self):
        """Test search with no results"""
        mock_repo = Mock()
        mock_repo.search = AsyncMock(return_value=[])

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        results = await service.search_products(keyword="nonexistent")

        assert len(results) == 0

    @pytest.mark.asyncio
    async def test_search_with_sorting(self):
        """Test search with sorting options"""
        mock_repo = Mock()
        mock_repo.search = AsyncMock(return_value=[
            Mock(id=1, price=Decimal("50.00")),
            Mock(id=2, price=Decimal("30.00")),
            Mock(id=3, price=Decimal("20.00"))
        ])

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        results = await service.search_products(
            keyword="apple",
            sort_by="price",
            sort_order="asc"
        )

        mock_repo.search.assert_called_once()


class TestProductPricing:
    """Test product pricing logic"""

    @pytest.mark.asyncio
    async def test_ai_price_suggestion(self):
        """Test AI price suggestion doesn't override user price significantly"""
        from app.services.product_service import ProductService

        mock_ai = Mock()
        mock_ai.suggest_price = AsyncMock(return_value=Decimal("25.00"))

        service = ProductService(product_repo=Mock(), ai_service=mock_ai)

        user_price = Decimal("29.99")
        suggestion = await service.get_price_suggestion(
            category="fruit",
            user_price=user_price
        )

        assert abs(suggestion - user_price) < user_price * Decimal("0.5")

    @pytest.mark.asyncio
    async def test_freight_calculation(self):
        """Test freight calculation based on location"""
        from app.services.product_service import ProductService

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        freight1 = await service.calculate_freight(
            origin_province="Shandong",
            origin_city="Yantai",
            dest_province="Shandong",
            dest_city="Qingdao"
        )

        freight2 = await service.calculate_freight(
            origin_province="Shandong",
            origin_city="Yantai",
            dest_province="Guangdong",
            dest_city="Shenzhen"
        )

        assert freight2 > freight1

    @pytest.mark.asyncio
    async def test_freight_with_weight(self):
        """Test freight calculation with different weights"""
        from app.services.product_service import ProductService

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        light_freight = await service.calculate_freight(
            origin_province="Shandong",
            dest_province="Beijing",
            weight=1
        )

        heavy_freight = await service.calculate_freight(
            origin_province="Shandong",
            dest_province="Beijing",
            weight=10
        )

        assert heavy_freight > light_freight

    @pytest.mark.asyncio
    async def test_free_shipping_threshold(self):
        """Test free shipping for orders above threshold"""
        from app.services.product_service import ProductService

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        # Below threshold
        freight1 = await service.calculate_freight(
            origin_province="Shandong",
            dest_province="Beijing",
            order_amount=Decimal("50.00")
        )

        # Above threshold (e.g., 99 yuan)
        freight2 = await service.calculate_freight(
            origin_province="Shandong",
            dest_province="Beijing",
            order_amount=Decimal("150.00")
        )

        # Orders above threshold should have free or reduced shipping
        assert freight2 < freight1 or freight2 == 0

    @pytest.mark.asyncio
    async def test_bulk_discount_calculation(self):
        """Test bulk purchase discount"""
        from app.services.product_service import ProductService

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        unit_price = Decimal("29.99")

        # Small quantity - no discount
        total1 = await service.calculate_total(
            unit_price=unit_price,
            quantity=5
        )

        # Large quantity - discount applies
        total2 = await service.calculate_total(
            unit_price=unit_price,
            quantity=100
        )

        # Check that bulk discount is applied
        assert total2 < unit_price * 100


class TestProductImages:
    """Test product image handling"""

    @pytest.mark.asyncio
    async def test_image_upload_validation(self):
        """Test image upload validation"""
        from app.services.product_service import ProductService
        from app.exceptions import ValidationError

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        # Invalid file type
        with pytest.raises(ValidationError):
            await service.validate_image("test.txt")

    @pytest.mark.asyncio
    async def test_image_size_validation(self):
        """Test image size validation"""
        from app.services.product_service import ProductService
        from app.exceptions import ValidationError

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        # Image too large (> 10MB)
        with pytest.raises(ValidationError):
            await service.validate_image_size(15 * 1024 * 1024)  # 15MB

    @pytest.mark.asyncio
    async def test_image_url_validation(self):
        """Test image URL validation"""
        from app.services.product_service import ProductService

        service = ProductService(product_repo=Mock(), ai_service=Mock())

        # Valid URL
        assert await service.validate_image_url("https://example.com/image.jpg")

        # Invalid URL
        assert not await service.validate_image_url("ftp://example.com/image.jpg")


class TestProductCategories:
    """Test product category handling"""

    @pytest.mark.asyncio
    async def test_get_categories(self):
        """Test getting all categories"""
        mock_repo = Mock()
        mock_repo.get_categories = AsyncMock(return_value=[
            Mock(id=1, name="Fruit"),
            Mock(id=2, name="Vegetables")
        ])

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        categories = await service.get_categories()

        assert len(categories) == 2

    @pytest.mark.asyncio
    async def test_category_validation(self):
        """Test category validation during product creation"""
        from app.services.product_service import ProductService
        from app.exceptions import ValidationError

        mock_repo = Mock()
        mock_repo.category_exists = AsyncMock(return_value=False)

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        with pytest.raises(ValidationError):
            await service.validate_category(category_id=999)


class TestProductStats:
    """Test product statistics"""

    @pytest.mark.asyncio
    async def test_product_view_count(self):
        """Test product view count increment"""
        mock_product = Mock(id=1, view_count=0)
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.update = AsyncMock()

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        await service.increment_view_count(product_id=1)

        assert mock_product.view_count == 1

    @pytest.mark.asyncio
    async def test_product_sales_stats(self):
        """Test product sales statistics"""
        mock_repo = Mock()
        mock_repo.get_sales_stats = AsyncMock(return_value={
            "total_sold": 1000,
            "total_revenue": Decimal("29990.00"),
            "monthly_sold": 100,
            "monthly_revenue": Decimal("2999.00")
        })

        from app.services.product_service import ProductService
        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        stats = await service.get_sales_stats(product_id=1)

        assert stats["total_sold"] == 1000


class TestProductInventory:
    """Test product inventory management"""

    @pytest.mark.asyncio
    async def test_low_stock_alert(self):
        """Test low stock alert"""
        from app.services.product_service import ProductService

        mock_product = Mock(id=1, stock=5, low_stock_threshold=10)
        mock_repo = Mock()
        mock_repo.get_low_stock = AsyncMock(return_value=[mock_product])

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        low_stock_products = await service.get_low_stock_products()

        assert len(low_stock_products) == 1

    @pytest.mark.asyncio
    async def test_stock_reservation(self):
        """Test stock reservation for checkout"""
        from app.services.product_service import ProductService

        mock_product = Mock(id=1, stock=100, reserved_stock=0)
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.update = AsyncMock()

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        await service.reserve_stock(product_id=1, quantity=10)

        assert mock_product.reserved_stock == 10

    @pytest.mark.asyncio
    async def test_stock_release(self):
        """Test stock release after checkout timeout"""
        from app.services.product_service import ProductService

        mock_product = Mock(id=1, stock=100, reserved_stock=10)
        mock_repo = Mock()
        mock_repo.get_by_id = AsyncMock(return_value=mock_product)
        mock_repo.update = AsyncMock()

        service = ProductService(product_repo=mock_repo, ai_service=Mock())

        await service.release_stock(product_id=1, quantity=10)

        assert mock_product.reserved_stock == 0
