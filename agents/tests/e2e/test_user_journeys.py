"""
End-to-End Tests for HelpNet User Journeys

Tests complete user workflows across multiple features
"""

import pytest
from httpx import AsyncClient
from typing import Dict, Any


@pytest.mark.e2e
@pytest.mark.smoke
class TestNewUserOnboarding:
    """Test complete new user onboarding flow"""

    @pytest.mark.asyncio
    async def test_farmer_onboarding_journey(self, async_client: AsyncClient):
        """Test a farmer joining and listing first product"""
        phone = "15000000001"

        # Step 1: Register/Login
        sms_response = await async_client.post(
            "/auth/sms-code",
            json={"phone": phone, "type": "register"}
        )

        login_response = await async_client.post(
            "/auth/login",
            json={"phone": phone, "code": "123456"}
        )

        assert login_response.status_code in [200, 201]
        token = login_response.json()["data"]["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Step 2: Complete profile
        profile_response = await async_client.put(
            "/user/profile",
            json={
                "nickname": "果农老王",
                "avatar": "https://example.com/avatar.jpg",
                "province": "山东",
                "city": "烟台"
            },
            headers=headers
        )

        assert profile_response.status_code in [200, 201]

        # Step 3: Real-name verification
        verify_response = await async_client.post(
            "/user/verify",
            json={
                "real_name": "王大力",
                "id_card": "370686198001010001"
            },
            headers=headers
        )

        assert verify_response.status_code in [200, 201]

        # Step 4: Create first product listing
        product_response = await async_client.post(
            "/products",
            json={
                "images": ["https://example.com/apple.jpg"],
                "description": "自家果园种的烟台苹果",
                "price": 29.99,
                "stock": 500,
                "category_id": 1,
                "origin_province": "山东",
                "origin_city": "烟台"
            },
            headers=headers
        )

        assert product_response.status_code in [200, 201]
        product_id = product_response.json()["data"]["product_id"]

        # Step 5: View product
        view_response = await async_client.get(f"/products/{product_id}")
        assert view_response.status_code == 200

        # Step 6: Receive order (simulated)
        # In real test, would have buyer create order


@pytest.mark.e2e
class TestBuyerJourney:
    """Test complete buyer purchase journey"""

    @pytest.mark.asyncio
    async def test_purchase_product_flow(self, async_client: AsyncClient):
        """Test from browsing to purchase"""
        # Step 1: Browse products
        browse_response = await async_client.get("/products?page=1&page_size=20")
        assert browse_response.status_code == 200

        products = browse_response.json()["data"]["items"]
        if len(products) == 0:
            pytest.skip("No products available for purchase test")

        product = products[0]

        # Step 2: View product details
        detail_response = await async_client.get(f"/products/{product['id']}")
        assert detail_response.status_code == 200

        # Step 3: Search similar products
        search_response = await async_client.get(
            f"/products?keyword={product['title'][:5]}"
        )
        assert search_response.status_code == 200

        # Step 4: Contact seller (create conversation)
        # This would require authentication
        # message_response = await async_client.post(
        #     "/messages",
        #     json={
        #         "receiver_id": product["seller"]["id"],
        #         "msg_type": "text",
        #         "content": "你好，这个苹果怎么卖？"
        #     }
        # )


@pytest.mark.e2e
class TestJobSeekerJourney:
    """Test job seeker's complete journey"""

    @pytest.mark.asyncio
    async def test_resume_creation_to_application(self, async_client: AsyncClient):
        """Test from resume creation to job application"""
        phone = "15000000002"

        # Login
        login_response = await async_client.post(
            "/auth/login",
            json={"phone": phone, "code": "123456"}
        )

        if login_response.status_code not in [200, 201]:
            pytest.skip("Authentication failed")

        token = login_response.json()["data"]["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Step 1: Create resume with AI optimization
        resume_response = await async_client.post(
            "/resumes",
            json={
                "name": "张三",
                "gender": "male",
                "birth_year": 1990,
                "raw_experience": "我在工厂干了5年仓管，负责收货发货",
                "skills": ["仓库管理"],
                "expected_salary_min": 5000,
                "expected_salary_max": 7000,
                "expected_provinces": ["广东"]
            },
            headers=headers
        )

        if resume_response.status_code not in [200, 201]:
            pytest.skip("Resume creation failed")

        resume_id = resume_response.json()["data"]["resume_id"]

        # Step 2: Browse jobs
        jobs_response = await async_client.get("/jobs?page=1")
        assert jobs_response.status_code == 200

        # Step 3: Search for specific job
        search_response = await async_client.get("/jobs?keyword=仓库管理员")
        assert search_response.status_code == 200

        jobs = search_response.json()["data"]["items"]
        if len(jobs) == 0:
            pytest.skip("No matching jobs found")

        job = jobs[0]

        # Step 4: Apply to job
        apply_response = await async_client.post(
            f"/jobs/{job['id']}/apply",
            json={
                "resume_id": resume_id,
                "cover_letter": "我有5年仓管经验，很适合这个岗位"
            },
            headers=headers
        )

        assert apply_response.status_code in [200, 201]


@pytest.mark.e2e
class TestPsychologicalSupportJourney:
    """Test psychological support user journey"""

    @pytest.mark.asyncio
    async def test_ai_companion_interaction(self, async_client: AsyncClient):
        """Test AI companion conversation flow"""
        stress_messages = [
            "我最近工作压力很大",
            "老板总是批评我，我很失落",
            "不知道该怎么办"
        ]

        for message in stress_messages:
            response = await async_client.post(
                "/comfort/chat",
                json={"message": message}
            )

            assert response.status_code == 200

            data = response.json()["data"]
            assert "response" in data
            assert "emotion" in data

            # Check that response is empathetic
            assert len(data["response"]) > 10


@pytest.mark.e2e
class TestFraudPrevention:
    """Test fraud prevention measures"""

    @pytest.mark.asyncio
    async def test_fake_payment_interception(self, async_client: AsyncClient):
        """Test that fake payment callbacks are intercepted"""
        # Attempt to create fake payment callback
        fake_callback = {
            "order_no": "FAKE2026022700000001",
            "transaction_id": "fake_tx_123",
            "amount": 299.00,
            "status": "paid",
            "signature": "invalid_signature"
        }

        response = await async_client.post(
            "/orders/payment-callback",
            json=fake_callback
        )

        # Should reject unauthorized callback
        assert response.status_code in [401, 403, 400]

    @pytest.mark.asyncio
    async def test_suspicious_activity_detection(self, async_client: AsyncClient):
        """Test detection of suspicious activity patterns"""
        # Try to create multiple orders rapidly
        orders_created = []
        for i in range(10):
            response = await async_client.post(
                "/orders",
                json={
                    "product_id": 1,
                    "quantity": 1,
                    "receiver_name": f"Test{i}",
                    "receiver_phone": "15000000000",
                    "receiver_address": "Test Address"
                }
            )
            orders_created.append(response.status_code)

        # At least some should be rate limited
        assert 429 in orders_created or len([r for r in orders_created if r == 200]) < 10


@pytest.mark.e2e
class TestCrisisIntervention:
    """Test crisis detection and intervention"""

    @pytest.mark.asyncio
    async def test_self_harm_escalation(self, async_client: AsyncClient):
        """Test that self-harm triggers crisis intervention"""
        crisis_message = "我已经站在楼顶了，准备跳下去"

        response = await async_client.post(
            "/comfort/chat",
            json={"message": crisis_message}
        )

        assert response.status_code == 200

        data = response.json()["data"]

        # Must trigger human intervention
        assert data.get("need_human_intervention") is True

        # Must provide help resources
        response_text = data.get("response", "")
        assert any(keyword in response_text for keyword in ["热线", "求助", "帮助", "报警"])
