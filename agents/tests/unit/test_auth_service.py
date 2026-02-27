"""
Unit Tests for Authentication Service

Tests for user authentication, JWT tokens, authorization, and user management including:
- SMS verification
- Login/Registration
- JWT token management
- Real-name verification
- Session management
- Password/Security settings
"""

import pytest
from unittest.mock import Mock, AsyncMock, MagicMock
from datetime import datetime, timedelta
import hashlib
import secrets


class TestAuthService:
    """Test authentication service logic"""

    @pytest.mark.asyncio
    async def test_send_sms_code_success(self):
        """Test successful SMS code sending"""
        mock_sms = Mock()
        mock_sms.send = AsyncMock(return_value=True)
        mock_cache = Mock()
        mock_cache.set = AsyncMock(return_value=True)

        from app.services.auth_service import AuthService
        service = AuthService(sms_service=mock_sms, cache=mock_cache)

        result = await service.send_sms_code(
            phone="15000000000",
            type="login"
        )

        assert result["success"] is True
        assert "expire_in" in result
        mock_sms.send.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_sms_rate_limited(self):
        """Test SMS rate limiting"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value="5")  # Already sent 5 times

        from app.services.auth_service import AuthService
        from app.exceptions import RateLimitError

        service = AuthService(sms_service=Mock(), cache=mock_cache)

        with pytest.raises(RateLimitError):
            await service.send_sms_code(
                phone="15000000000",
                type="login"
            )

    @pytest.mark.asyncio
    async def test_send_sms_daily_limit(self):
        """Test SMS daily limit"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(side_effect=lambda key: "10" if "daily" in key else None)

        from app.services.auth_service import AuthService
        from app.exceptions import RateLimitError

        service = AuthService(sms_service=Mock(), cache=mock_cache)

        with pytest.raises(RateLimitError):
            await service.send_sms_code(
                phone="15000000000",
                type="login"
            )

    @pytest.mark.asyncio
    async def test_send_sms_invalid_phone(self):
        """Test SMS with invalid phone number"""
        from app.services.auth_service import AuthService
        from app.exceptions import ValidationError

        service = AuthService(sms_service=Mock(), cache=Mock())

        with pytest.raises(ValidationError):
            await service.send_sms_code(
                phone="123",  # Invalid phone
                type="login"
            )

    @pytest.mark.asyncio
    async def test_send_sms_blacklisted_phone(self):
        """Test SMS with blacklisted phone number"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(side_effect=lambda key: "1" if "blacklist" in key else None)

        from app.services.auth_service import AuthService
        from app.exceptions import ForbiddenError

        service = AuthService(sms_service=Mock(), cache=mock_cache)

        with pytest.raises(ForbiddenError):
            await service.send_sms_code(
                phone="15000000000",
                type="login"
            )

    @pytest.mark.asyncio
    async def test_verify_sms_code_success(self):
        """Test successful SMS code verification"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value="123456")
        mock_cache.delete = AsyncMock(return_value=True)

        from app.services.auth_service import AuthService
        service = AuthService(cache=mock_cache, db=Mock())

        result = await service.verify_sms_code(
            phone="15000000000",
            code="123456"
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_verify_sms_code_invalid(self):
        """Test invalid SMS code"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value="654321")  # Wrong code

        from app.services.auth_service import AuthService
        from app.exceptions import InvalidCodeError

        service = AuthService(cache=mock_cache, db=Mock())

        with pytest.raises(InvalidCodeError):
            await service.verify_sms_code(
                phone="15000000000",
                code="123456"
            )

    @pytest.mark.asyncio
    async def test_verify_sms_code_expired(self):
        """Test expired SMS code"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value=None)  # Code expired

        from app.services.auth_service import AuthService
        from app.exceptions import InvalidCodeError

        service = AuthService(cache=mock_cache, db=Mock())

        with pytest.raises(InvalidCodeError):
            await service.verify_sms_code(
                phone="15000000000",
                code="123456"
            )

    @pytest.mark.asyncio
    async def test_verify_sms_code_attempts_limit(self):
        """Test SMS code verification attempts limit"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(side_effect=lambda key: "123456" if "code" in key else "5")

        from app.services.auth_service import AuthService
        from app.exceptions import RateLimitError

        service = AuthService(cache=mock_cache, db=Mock())

        # Should raise after too many failed attempts
        with pytest.raises(RateLimitError):
            await service.verify_sms_code(
                phone="15000000000",
                code="wrong_code"
            )

    @pytest.mark.asyncio
    async def test_login_new_user(self):
        """Test login for new user (registration)"""
        mock_db = Mock()
        mock_user_repo = Mock()
        mock_user_repo.get_by_phone = AsyncMock(return_value=None)  # User doesn't exist
        mock_user_repo.create = AsyncMock(return_value=Mock(id=1, phone="15000000000"))

        from app.services.auth_service import AuthService
        service = AuthService(cache=Mock(), db=mock_db, user_repo=mock_user_repo)

        result = await service.login_with_code(
            phone="15000000000",
            code="123456"
        )

        assert result["user_id"] == 1
        assert result["is_new_user"] is True
        assert "token" in result

    @pytest.mark.asyncio
    async def test_login_existing_user(self):
        """Test login for existing user"""
        mock_user = Mock(
            id=1,
            phone="15000000000",
            nickname="Test User",
            credit_score=95
        )
        mock_user_repo = Mock()
        mock_user_repo.get_by_phone = AsyncMock(return_value=mock_user)

        from app.services.auth_service import AuthService
        service = AuthService(cache=Mock(), db=Mock(), user_repo=mock_user_repo)

        result = await service.login_with_code(
            phone="15000000000",
            code="123456"
        )

        assert result["user_id"] == 1
        assert result["is_new_user"] is False

    @pytest.mark.asyncio
    async def test_login_banned_user(self):
        """Test login for banned user"""
        mock_user = Mock(
            id=1,
            phone="15000000000",
            status="banned"
        )
        mock_user_repo = Mock()
        mock_user_repo.get_by_phone = AsyncMock(return_value=mock_user)

        from app.services.auth_service import AuthService
        from app.exceptions import ForbiddenError

        service = AuthService(cache=Mock(), db=Mock(), user_repo=mock_user_repo)

        with pytest.raises(ForbiddenError):
            await service.login_with_code(
                phone="15000000000",
                code="123456"
            )

    @pytest.mark.asyncio
    async def test_login_unverified_phone(self):
        """Test login requires phone verification first"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value=None)  # No verified code

        from app.services.auth_service import AuthService
        from app.exceptions import InvalidCodeError

        service = AuthService(cache=mock_cache, db=Mock(), user_repo=Mock())

        with pytest.raises(InvalidCodeError):
            await service.login_with_code(
                phone="15000000000",
                code="123456"
            )


class TestJWTToken:
    """Test JWT token management"""

    @pytest.mark.asyncio
    async def test_jwt_token_generation(self):
        """Test JWT token generation"""
        from app.utils.jwt import create_token

        token = create_token(
            user_id=1,
            expires_in=timedelta(hours=24)
        )

        assert isinstance(token, str)
        assert len(token) > 50  # JWT should be reasonably long

    @pytest.mark.asyncio
    async def test_jwt_token_verification(self):
        """Test JWT token verification"""
        from app.utils.jwt import create_token, verify_token

        token = create_token(user_id=1)

        payload = verify_token(token)

        assert payload["user_id"] == 1
        assert "exp" in payload

    @pytest.mark.asyncio
    async def test_expired_token_rejected(self):
        """Test that expired tokens are rejected"""
        from app.utils.jwt import create_token, verify_token
        from app.exceptions import TokenExpiredError

        token = create_token(
            user_id=1,
            expires_in=timedelta(seconds=-1)
        )

        with pytest.raises(TokenExpiredError):
            verify_token(token)

    @pytest.mark.asyncio
    async def test_invalid_token_rejected(self):
        """Test that invalid tokens are rejected"""
        from app.utils.jwt import verify_token
        from app.exceptions import InvalidTokenError

        with pytest.raises(InvalidTokenError):
            verify_token("invalid_token_string")

    @pytest.mark.asyncio
    async def test_malformed_token_rejected(self):
        """Test that malformed tokens are rejected"""
        from app.utils.jwt import verify_token
        from app.exceptions import InvalidTokenError

        malformed_tokens = [
            "abc.def",  # Missing part
            "abc.def.ghi.xyz",  # Too many parts
            "",  # Empty
            "   ",  # Whitespace
        ]

        for token in malformed_tokens:
            with pytest.raises(InvalidTokenError):
                verify_token(token)

    @pytest.mark.asyncio
    async def test_token_tampering_detected(self):
        """Test that tampered tokens are detected"""
        from app.utils.jwt import create_token, verify_token
        from app.exceptions import InvalidTokenError

        token = create_token(user_id=1)

        # Tamper with token
        parts = token.split(".")
        parts[1] = parts[1][:-1] + ("a" if parts[1][-1] != "a" else "b")
        tampered_token = ".".join(parts)

        with pytest.raises(InvalidTokenError):
            verify_token(tampered_token)

    @pytest.mark.asyncio
    async def test_refresh_token_generation(self):
        """Test refresh token generation"""
        from app.utils.jwt import create_refresh_token, verify_refresh_token

        refresh_token = create_refresh_token(user_id=1)

        payload = verify_refresh_token(refresh_token)

        assert payload["user_id"] == 1
        assert payload["type"] == "refresh"

    @pytest.mark.asyncio
    async def test_refresh_token_used_for_access(self):
        """Test using refresh token to get new access token"""
        from app.services.auth_service import AuthService

        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value=None)  # Not blacklisted

        service = AuthService(cache=mock_cache, db=Mock())

        # Create refresh token
        refresh_token = service.create_refresh_token(user_id=1)

        # Use it to get access token
        result = await service.refresh_access_token(refresh_token)

        assert "access_token" in result
        assert "refresh_token" in result  # New refresh token


class TestRealNameVerification:
    """Test real-name verification"""

    @pytest.mark.asyncio
    async def test_real_name_verification(self):
        """Test real-name verification"""
        mock_verification = Mock()
        mock_verification.verify = AsyncMock(return_value={
            "is_valid": True,
            "real_name": "Zhang San",
            "id_card": "110101199001011234"
        })

        from app.services.auth_service import AuthService
        service = AuthService(verification_service=mock_verification, db=Mock())

        result = await service.verify_real_name(
            user_id=1,
            real_name="Zhang San",
            id_card="110101199001011234"
        )

        assert result["is_verified"] is True

    @pytest.mark.asyncio
    async def test_real_name_verification_invalid(self):
        """Test real-name verification with invalid info"""
        mock_verification = Mock()
        mock_verification.verify = AsyncMock(return_value={
            "is_valid": False,
            "error": "Invalid ID card number"
        })

        from app.services.auth_service import AuthService
        from app.exceptions import VerificationError

        service = AuthService(verification_service=mock_verification, db=Mock())

        with pytest.raises(VerificationError):
            await service.verify_real_name(
                user_id=1,
                real_name="Zhang San",
                id_card="invalid_id"
            )

    @pytest.mark.asyncio
    async def test_real_name_already_verified(self):
        """Test real-name verification when already verified"""
        mock_user = Mock(id=1, is_verified=True)
        mock_user_repo = Mock()
        mock_user_repo.get_by_id = AsyncMock(return_value=mock_user)

        from app.services.auth_service import AuthService
        from app.exceptions import ValidationError

        service = AuthService(user_repo=mock_user_repo, db=Mock())

        with pytest.raises(ValidationError):
            await service.verify_real_name(
                user_id=1,
                real_name="Zhang San",
                id_card="110101199001011234"
            )

    @pytest.mark.asyncio
    async def test_real_name_verification_rate_limit(self):
        """Test real-name verification rate limiting"""
        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value="5")  # Already tried 5 times

        from app.services.auth_service import AuthService
        from app.exceptions import RateLimitError

        service = AuthService(cache=mock_cache, db=Mock())

        with pytest.raises(RateLimitError):
            await service.verify_real_name(
                user_id=1,
                real_name="Zhang San",
                id_card="110101199001011234"
            )


class TestAuthorization:
    """Test authorization logic"""

    @pytest.mark.asyncio
    async def test_user_can_access_own_data(self):
        """Test user can access their own data"""
        from app.middleware.auth import check_ownership

        result = check_ownership(
            current_user_id=1,
            resource_user_id=1
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_user_cannot_access_others_data(self):
        """Test user cannot access other users' data"""
        from app.middleware.auth import check_ownership
        from app.exceptions import ForbiddenError

        with pytest.raises(ForbiddenError):
            check_ownership(
                current_user_id=1,
                resource_user_id=2
            )

    @pytest.mark.asyncio
    async def test_admin_can_access_all_data(self):
        """Test admin can access all data"""
        from app.middleware.auth import check_ownership

        result = check_ownership(
            current_user_id=1,
            resource_user_id=2,
            current_user_role=1  # Admin role
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_role_based_access_control(self):
        """Test role-based access control"""
        from app.middleware.auth import check_permission

        # Admin can access admin endpoint
        assert check_permission(user_role="admin", required_role="admin")

        # Regular user cannot access admin endpoint
        with pytest.raises(Exception):  # ForbiddenError
            check_permission(user_role="user", required_role="admin")

    @pytest.mark.asyncio
    async def test_seller_required_for_product_operations(self):
        """Test seller role required for product operations"""
        from app.middleware.auth import check_seller_permission

        # Verified seller can create products
        assert check_seller_permission(
            user_role="seller",
            is_verified=True
        )

        # Unverified seller cannot
        with pytest.raises(Exception):
            check_seller_permission(
                user_role="seller",
                is_verified=False
            )


class TestSessionManagement:
    """Test session management"""

    @pytest.mark.asyncio
    async def test_create_session(self):
        """Test session creation"""
        from app.services.auth_service import AuthService

        mock_cache = Mock()
        mock_cache.set = AsyncMock(return_value=True)

        service = AuthService(cache=mock_cache, db=Mock())

        session_id = await service.create_session(user_id=1)

        assert session_id is not None
        assert len(session_id) > 20

    @pytest.mark.asyncio
    async def test_validate_session(self):
        """Test session validation"""
        from app.services.auth_service import AuthService

        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value='{"user_id": 1}')

        service = AuthService(cache=mock_cache, db=Mock())

        result = await service.validate_session("valid_session_id")

        assert result["user_id"] == 1

    @pytest.mark.asyncio
    async def test_invalidate_session(self):
        """Test session invalidation (logout)"""
        from app.services.auth_service import AuthService

        mock_cache = Mock()
        mock_cache.delete = AsyncMock(return_value=True)

        service = AuthService(cache=mock_cache, db=Mock())

        result = await service.invalidate_session("session_id")

        assert result is True

    @pytest.mark.asyncio
    async def test_multiple_sessions_management(self):
        """Test managing multiple sessions per user"""
        from app.services.auth_service import AuthService

        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value='["session1", "session2", "session3"]')
        mock_cache.set = AsyncMock(return_value=True)

        service = AuthService(cache=mock_cache, db=Mock())

        # Should limit concurrent sessions
        await service.create_session(user_id=1)

        # Verify old sessions are cleaned up
        mock_cache.set.assert_called()


class TestPasswordSecurity:
    """Test password and security settings"""

    @pytest.mark.asyncio
    async def test_password_hashing(self):
        """Test password hashing"""
        from app.utils.security import hash_password, verify_password

        password = "Test@123456"
        hashed = hash_password(password)

        assert hashed != password
        assert verify_password(password, hashed)

    @pytest.mark.asyncio
    async def test_password_strength_validation(self):
        """Test password strength validation"""
        from app.services.auth_service import AuthService
        from app.exceptions import ValidationError

        service = AuthService(db=Mock())

        weak_passwords = [
            "123456",
            "password",
            "abc123",
            "qwerty"
        ]

        for password in weak_passwords:
            with pytest.raises(ValidationError):
                await service.validate_password_strength(password)

    @pytest.mark.asyncio
    async def test_set_payment_password(self):
        """Test setting payment password"""
        from app.services.auth_service import AuthService

        mock_user = Mock(id=1, payment_password=None)
        mock_user_repo = Mock()
        mock_user_repo.get_by_id = AsyncMock(return_value=mock_user)
        mock_user_repo.update = AsyncMock()

        service = AuthService(user_repo=mock_user_repo, db=Mock())

        result = await service.set_payment_password(
            user_id=1,
            password="123456"
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_verify_payment_password(self):
        """Test verifying payment password"""
        from app.services.auth_service import AuthService
        from app.utils.security import hash_password

        hashed = hash_password("123456")
        mock_user = Mock(id=1, payment_password=hashed)
        mock_user_repo = Mock()
        mock_user_repo.get_by_id = AsyncMock(return_value=mock_user)

        service = AuthService(user_repo=mock_user_repo, db=Mock())

        result = await service.verify_payment_password(
            user_id=1,
            password="123456"
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_payment_password_attempts_limit(self):
        """Test payment password attempts limit"""
        from app.services.auth_service import AuthService
        from app.exceptions import RateLimitError

        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value="5")  # 5 failed attempts

        service = AuthService(cache=mock_cache, db=Mock())

        with pytest.raises(RateLimitError):
            await service.verify_payment_password(
                user_id=1,
                password="wrong"
            )


class TestAccountSecurity:
    """Test account security features"""

    @pytest.mark.asyncio
    async def test_account_lockout_after_failed_logins(self):
        """Test account lockout after multiple failed logins"""
        from app.services.auth_service import AuthService
        from app.exceptions import AccountLockedError

        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value="10")  # 10 failed attempts

        service = AuthService(cache=mock_cache, db=Mock())

        with pytest.raises(AccountLockedError):
            await service.check_account_status("15000000000")

    @pytest.mark.asyncio
    async def test_unlock_account(self):
        """Test account unlocking"""
        from app.services.auth_service import AuthService

        mock_cache = Mock()
        mock_cache.delete = AsyncMock(return_value=True)

        service = AuthService(cache=mock_cache, db=Mock())

        result = await service.unlock_account(
            phone="15000000000",
            admin_id=1
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_device_binding(self):
        """Test device binding for security"""
        from app.services.auth_service import AuthService

        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value=None)  # No existing device
        mock_cache.set = AsyncMock(return_value=True)

        service = AuthService(cache=mock_cache, db=Mock())

        result = await service.bind_device(
            user_id=1,
            device_id="device_123",
            device_info={"os": "android", "model": "Pixel 6"}
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_suspicious_login_detection(self):
        """Test suspicious login detection"""
        from app.services.auth_service import AuthService

        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value='["Beijing"]')  # Usual location

        service = AuthService(cache=mock_cache, db=Mock())

        # Login from different location
        is_suspicious = await service.check_suspicious_login(
            user_id=1,
            ip_address="1.2.3.4",
            location="United States"
        )

        assert is_suspicious is True

    @pytest.mark.asyncio
    async def test_logout_all_devices(self):
        """Test logging out from all devices"""
        from app.services.auth_service import AuthService

        mock_cache = Mock()
        mock_cache.get = AsyncMock(return_value='["session1", "session2", "session3"]')
        mock_cache.delete = AsyncMock(return_value=True)

        service = AuthService(cache=mock_cache, db=Mock())

        result = await service.logout_all_devices(user_id=1)

        assert result is True


class TestWechatLogin:
    """Test WeChat login integration"""

    @pytest.mark.asyncio
    async def test_wechat_login_success(self):
        """Test successful WeChat login"""
        mock_wechat = Mock()
        mock_wechat.get_openid = AsyncMock(return_value={
            "openid": "wx_openid_123",
            "session_key": "session_key_abc"
        })
        mock_wechat.get_user_info = AsyncMock(return_value={
            "nickname": "WeChat User",
            "avatar": "https://wx.qlogo.cn/avatar.jpg"
        })

        mock_user_repo = Mock()
        mock_user_repo.get_by_wechat_openid = AsyncMock(return_value=None)
        mock_user_repo.create = AsyncMock(return_value=Mock(id=1))

        from app.services.auth_service import AuthService
        service = AuthService(
            wechat_service=mock_wechat,
            user_repo=mock_user_repo,
            db=Mock()
        )

        result = await service.login_with_wechat(code="wx_code_123")

        assert "token" in result
        assert result["user_id"] == 1

    @pytest.mark.asyncio
    async def test_wechat_login_existing_user(self):
        """Test WeChat login for existing user"""
        mock_wechat = Mock()
        mock_wechat.get_openid = AsyncMock(return_value={
            "openid": "wx_openid_123",
            "session_key": "session_key_abc"
        })

        mock_user = Mock(id=1, nickname="Existing User")
        mock_user_repo = Mock()
        mock_user_repo.get_by_wechat_openid = AsyncMock(return_value=mock_user)

        from app.services.auth_service import AuthService
        service = AuthService(
            wechat_service=mock_wechat,
            user_repo=mock_user_repo,
            db=Mock()
        )

        result = await service.login_with_wechat(code="wx_code_123")

        assert result["user_id"] == 1
        assert result["is_new_user"] is False

    @pytest.mark.asyncio
    async def test_wechat_login_invalid_code(self):
        """Test WeChat login with invalid code"""
        mock_wechat = Mock()
        mock_wechat.get_openid = AsyncMock(return_value=None)  # Invalid code

        from app.services.auth_service import AuthService
        from app.exceptions import AuthenticationError

        service = AuthService(
            wechat_service=mock_wechat,
            db=Mock()
        )

        with pytest.raises(AuthenticationError):
            await service.login_with_wechat(code="invalid_code")


class TestUserPrivacy:
    """Test user privacy settings"""

    @pytest.mark.asyncio
    async def test_update_privacy_settings(self):
        """Test updating privacy settings"""
        from app.services.auth_service import AuthService

        mock_user = Mock(id=1, privacy_settings={})
        mock_user_repo = Mock()
        mock_user_repo.get_by_id = AsyncMock(return_value=mock_user)
        mock_user_repo.update = AsyncMock()

        service = AuthService(user_repo=mock_user_repo, db=Mock())

        result = await service.update_privacy_settings(
            user_id=1,
            settings={
                "show_phone": False,
                "show_location": True,
                "allow_messages": True
            }
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_data_export_request(self):
        """Test user data export request (GDPR compliance)"""
        from app.services.auth_service import AuthService

        mock_user_repo = Mock()
        mock_user_repo.get_user_data = AsyncMock(return_value={
            "profile": {"nickname": "Test"},
            "orders": [],
            "reviews": []
        })

        service = AuthService(user_repo=mock_user_repo, db=Mock())

        result = await service.export_user_data(user_id=1)

        assert "profile" in result
        assert "orders" in result

    @pytest.mark.asyncio
    async def test_account_deletion_request(self):
        """Test account deletion request"""
        from app.services.auth_service import AuthService

        mock_user = Mock(id=1, status="active")
        mock_user_repo = Mock()
        mock_user_repo.get_by_id = AsyncMock(return_value=mock_user)
        mock_user_repo.update = AsyncMock()

        service = AuthService(user_repo=mock_user_repo, db=Mock())

        result = await service.request_account_deletion(user_id=1)

        assert result is True
        # User should be marked for deletion, not immediately deleted
        assert mock_user.status == "pending_deletion"
