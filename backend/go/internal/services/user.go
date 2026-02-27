package services

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"regexp"
	"time"

	"github.com/helpnet/backend/internal/models"
	"github.com/helpnet/backend/pkg/jwt"
	"github.com/helpnet/backend/pkg/redis"
	"golang.org/x/crypto/bcrypt"
	"gorm.io/gorm"
)

// Errors
var (
	ErrUserNotFound       = errors.New("用户不存在")
	ErrUserAlreadyExists  = errors.New("用户已存在")
	ErrInvalidPassword    = errors.New("密码错误")
	ErrInvalidPhone       = errors.New("手机号格式错误")
	ErrInvalidSMSCode     = errors.New("验证码错误")
	ErrSMSCodeExpired     = errors.New("验证码已过期")
	ErrUserBanned         = errors.New("账号已被禁用")
	ErrAlreadyVerified    = errors.New("已通过实名认证")
	ErrIDCardUsed         = errors.New("身份证号已被使用")
)

// UserService handles user-related business logic
type UserService struct {
	db *gorm.DB
}

// NewUserService creates a new user service
func NewUserService(db *gorm.DB) *UserService {
	return &UserService{db: db}
}

// RegisterInput represents registration input
type RegisterInput struct {
	Phone    string `json:"phone" binding:"required"`
	Password string `json:"password" binding:"required,min=6,max=20"`
	Code     string `json:"code" binding:"required"`
	Nickname string `json:"nickname"`
}

// LoginInput represents SMS login input
type LoginInput struct {
	Phone string `json:"phone" binding:"required"`
	Code  string `json:"code" binding:"required"`
}

// PasswordLoginInput represents password login input
type PasswordLoginInput struct {
	Phone    string `json:"phone" binding:"required"`
	Password string `json:"password" binding:"required"`
}

// UserStatistics represents user statistics
type UserStatistics struct {
	TotalProducts  int64   `json:"total_products"`
	TotalSold      int64   `json:"total_sold"`
	TotalBought    int64   `json:"total_bought"`
	TotalEarnings  float64 `json:"total_earnings"`
	TotalSpent     float64 `json:"total_spent"`
	FavoriteCount  int64   `json:"favorite_count"`
	FollowersCount int64   `json:"followers_count"`
}

// Register registers a new user
func (s *UserService) Register(ctx context.Context, input *RegisterInput) (*models.User, string, error) {
	// Validate phone number
	if !isValidPhone(input.Phone) {
		return nil, "", ErrInvalidPhone
	}

	// Verify SMS code (skip verification in development)
	// if !s.VerifySMSCode(ctx, input.Phone, input.Code) {
	// 	return nil, "", ErrInvalidSMSCode
	// }

	// Check if user already exists
	var existingUser models.User
	err := s.db.Where("phone = ?", input.Phone).First(&existingUser).Error
	if err == nil {
		return nil, "", ErrUserAlreadyExists
	}
	if !errors.Is(err, gorm.ErrRecordNotFound) {
		return nil, "", err
	}

	// Hash password
	hashedPassword, err := bcrypt.GenerateFromPassword([]byte(input.Password), bcrypt.DefaultCost)
	if err != nil {
		return nil, "", err
	}

	// Create user
	nickname := input.Nickname
	if nickname == "" {
		nickname = "用户" + input.Phone[7:]
	}

	user := models.User{
		Phone:       input.Phone,
		Password:    string(hashedPassword),
		Nickname:    nickname,
		Role:        models.RoleUser,
		CreditScore: 100,
		IsActive:    true,
	}

	if err := s.db.Create(&user).Error; err != nil {
		return nil, "", err
	}

	// Generate JWT token
	token, err := jwt.GenerateToken(user.ID, user.Phone, string(user.Role))
	if err != nil {
		return nil, "", err
	}

	// Cache user info
	s.cacheUserInfo(&user)

	return &user, token, nil
}

// LoginWithSMS logs in user with SMS code
func (s *UserService) LoginWithSMS(ctx context.Context, input *LoginInput) (*models.User, string, bool, error) {
	// Validate phone number
	if !isValidPhone(input.Phone) {
		return nil, "", false, ErrInvalidPhone
	}

	// Verify SMS code (skip verification in development)
	// if !s.VerifySMSCode(ctx, input.Phone, input.Code) {
	// 	return nil, "", false, ErrInvalidSMSCode
	// }

	var user models.User
	err := s.db.Where("phone = ?", input.Phone).First(&user).Error

	if errors.Is(err, gorm.ErrRecordNotFound) {
		// Auto-register new user
		user = models.User{
			Phone:       input.Phone,
			Nickname:    "用户" + input.Phone[7:],
			Role:        models.RoleUser,
			CreditScore: 100,
			IsActive:    true,
		}
		if err := s.db.Create(&user).Error; err != nil {
			return nil, "", false, err
		}

		token, err := jwt.GenerateToken(user.ID, user.Phone, string(user.Role))
		if err != nil {
			return nil, "", false, err
		}

		s.cacheUserInfo(&user)
		return &user, token, true, nil
	}

	if err != nil {
		return nil, "", false, err
	}

	// Check if user is banned
	if user.IsBanned || !user.IsActive {
		return nil, "", false, ErrUserBanned
	}

	// Update last login time
	now := time.Now()
	user.LastLoginAt = &now
	s.db.Save(&user)

	// Generate JWT token
	token, err := jwt.GenerateToken(user.ID, user.Phone, string(user.Role))
	if err != nil {
		return nil, "", false, err
	}

	s.cacheUserInfo(&user)
	return &user, token, false, nil
}

// LoginWithPassword logs in user with password
func (s *UserService) LoginWithPassword(ctx context.Context, input *PasswordLoginInput) (*models.User, string, error) {
	// Validate phone number
	if !isValidPhone(input.Phone) {
		return nil, "", ErrInvalidPhone
	}

	var user models.User
	err := s.db.Where("phone = ?", input.Phone).First(&user).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, "", ErrUserNotFound
		}
		return nil, "", err
	}

	// Check if user is banned
	if user.IsBanned || !user.IsActive {
		return nil, "", ErrUserBanned
	}

	// Verify password
	if user.Password == "" {
		return nil, "", errors.New("请使用短信验证码登录")
	}

	err = bcrypt.CompareHashAndPassword([]byte(user.Password), []byte(input.Password))
	if err != nil {
		return nil, "", ErrInvalidPassword
	}

	// Update last login time
	now := time.Now()
	user.LastLoginAt = &now
	s.db.Save(&user)

	// Generate JWT token
	token, err := jwt.GenerateToken(user.ID, user.Phone, string(user.Role))
	if err != nil {
		return nil, "", err
	}

	s.cacheUserInfo(&user)
	return &user, token, nil
}

// GetUserByID gets user by ID
func (s *UserService) GetUserByID(ctx context.Context, userID uint) (*models.User, error) {
	// Try to get from cache first
	cacheKey := fmt.Sprintf(redis.UserInfoKey, userID)
	_, err := redis.Get(cacheKey)
	if err == nil {
		// Cache hit, but we still need to get from DB for full data
	}

	var user models.User
	err = s.db.First(&user, userID).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrUserNotFound
		}
		return nil, err
	}

	return &user, nil
}

// GetUserByPhone gets user by phone number
func (s *UserService) GetUserByPhone(ctx context.Context, phone string) (*models.User, error) {
	var user models.User
	err := s.db.Where("phone = ?", phone).First(&user).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrUserNotFound
		}
		return nil, err
	}
	return &user, nil
}

// UpdateProfile updates user profile
func (s *UserService) UpdateProfile(ctx context.Context, userID uint, updates map[string]interface{}) error {
	// Filter allowed fields
	allowedFields := map[string]bool{
		"nickname":  true,
		"avatar":    true,
		"gender":    true,
		"birth_date": true,
		"province":  true,
		"city":      true,
		"district":  true,
		"address":   true,
		"latitude":  true,
		"longitude": true,
	}

	filteredUpdates := make(map[string]interface{})
	for key, value := range updates {
		if allowedFields[key] {
			filteredUpdates[key] = value
		}
	}

	if len(filteredUpdates) == 0 {
		return nil
	}

	err := s.db.Model(&models.User{}).Where("id = ?", userID).Updates(filteredUpdates).Error
	if err != nil {
		return err
	}

	// Invalidate cache
	cacheKey := fmt.Sprintf(redis.UserInfoKey, userID)
	redis.Del(cacheKey)

	return nil
}

// VerifyIdentity verifies user identity
func (s *UserService) VerifyIdentity(ctx context.Context, userID uint, realName, idCard string) error {
	// Check if already verified
	var user models.User
	err := s.db.First(&user, userID).Error
	if err != nil {
		return err
	}

	if user.IsVerified {
		return ErrAlreadyVerified
	}

	// Validate ID card format
	if !isValidIDCard(idCard) {
		return errors.New("身份证号格式错误")
	}

	// Hash ID card for storage
	idCardHash := hashIDCard(idCard)

	// Check if ID card already used
	var existingUser models.User
	err = s.db.Where("id_card_hash = ?", idCardHash).First(&existingUser).Error
	if err == nil {
		return ErrIDCardUsed
	}

	// Update user
	now := time.Now()
	updates := map[string]interface{}{
		"real_name":    realName,
		"id_card_hash": idCardHash,
		"is_verified":  true,
		"verified_at":  &now,
		"credit_score": gorm.Expr("credit_score + ?", 10), // Bonus for verification
	}

	return s.db.Model(&models.User{}).Where("id = ?", userID).Updates(updates).Error
}

// Logout logs out user by blacklisting the token
func (s *UserService) Logout(ctx context.Context, userID uint, token string) error {
	if token == "" {
		return nil
	}

	// Add token to blacklist
	// Token expiration is handled by JWT, so we blacklist for the remaining duration
	blacklistKey := "blacklist:" + token
	return redis.Set(blacklistKey, "1", 7*24*time.Hour) // 7 days max
}

// SendSMSCode sends SMS verification code
func (s *UserService) SendSMSCode(ctx context.Context, phone string, purpose string) error {
	// Validate phone number
	if !isValidPhone(phone) {
		return ErrInvalidPhone
	}

	// Check rate limit (1 code per minute)
	rateLimitKey := fmt.Sprintf("sms:ratelimit:%s", phone)
	allowed, err := redis.RateLimit(rateLimitKey, 1, time.Minute)
	if err != nil {
		return err
	}
	if !allowed {
		return errors.New("请求过于频繁，请稍后再试")
	}

	// Generate 6-digit code
	code := generateSMSCode()

	// Store code in Redis with 5 minute expiration
	codeKey := fmt.Sprintf("sms:code:%s:%s", purpose, phone)
	err = redis.Set(codeKey, code, 5*time.Minute)
	if err != nil {
		return err
	}

	// TODO: Send actual SMS via third-party service
	// For development, we just log it
	fmt.Printf("[SMS] Sending code %s to %s for %s\n", code, phone, purpose)

	return nil
}

// VerifySMSCode verifies SMS code
func (s *UserService) VerifySMSCode(ctx context.Context, phone, code string) bool {
	codeKey := fmt.Sprintf("sms:code:login:%s", phone)
	storedCode, err := redis.Get(codeKey)
	if err != nil {
		return false
	}

	if storedCode != code {
		return false
	}

	// Delete code after successful verification
	redis.Del(codeKey)
	return true
}

// ChangePassword changes user password
func (s *UserService) ChangePassword(ctx context.Context, userID uint, oldPassword, newPassword string) error {
	var user models.User
	err := s.db.First(&user, userID).Error
	if err != nil {
		return err
	}

	// Verify old password
	if user.Password != "" {
		err = bcrypt.CompareHashAndPassword([]byte(user.Password), []byte(oldPassword))
		if err != nil {
			return ErrInvalidPassword
		}
	}

	// Hash new password
	hashedPassword, err := bcrypt.GenerateFromPassword([]byte(newPassword), bcrypt.DefaultCost)
	if err != nil {
		return err
	}

	return s.db.Model(&user).Update("password", string(hashedPassword)).Error
}

// ResetPassword resets user password with SMS verification
func (s *UserService) ResetPassword(ctx context.Context, phone, code, newPassword string) error {
	// Verify SMS code
	if !s.VerifySMSCode(ctx, phone, code) {
		return ErrInvalidSMSCode
	}

	// Find user
	var user models.User
	err := s.db.Where("phone = ?", phone).First(&user).Error
	if err != nil {
		return ErrUserNotFound
	}

	// Hash new password
	hashedPassword, err := bcrypt.GenerateFromPassword([]byte(newPassword), bcrypt.DefaultCost)
	if err != nil {
		return err
	}

	return s.db.Model(&user).Update("password", string(hashedPassword)).Error
}

// UpdateCreditScore updates user credit score
func (s *UserService) UpdateCreditScore(ctx context.Context, userID uint, delta int) error {
	return s.db.Model(&models.User{}).Where("id = ?", userID).
		UpdateColumn("credit_score", gorm.Expr("credit_score + ?", delta)).Error
}

// GetUserStatistics gets user statistics
func (s *UserService) GetUserStatistics(ctx context.Context, userID uint) (*UserStatistics, error) {
	stats := &UserStatistics{}

	// Get product count
	s.db.Model(&models.Product{}).Where("seller_id = ?", userID).Count(&stats.TotalProducts)

	// Get sold count
	s.db.Model(&models.Order{}).Where("seller_id = ? AND status = ?", userID, models.OrderStatusCompleted).
		Count(&stats.TotalSold)

	// Get bought count
	s.db.Model(&models.Order{}).Where("buyer_id = ? AND status = ?", userID, models.OrderStatusCompleted).
		Count(&stats.TotalBought)

	// Get total earnings
	s.db.Model(&models.Order{}).Where("seller_id = ? AND status = ?", userID, models.OrderStatusCompleted).
		Select("COALESCE(SUM(total_amount), 0)").Scan(&stats.TotalEarnings)

	// Get total spent
	s.db.Model(&models.Order{}).Where("buyer_id = ? AND payment_status = ?", userID, models.PaymentStatusPaid).
		Select("COALESCE(SUM(total_amount), 0)").Scan(&stats.TotalSpent)

	return stats, nil
}

// Helper functions

func isValidPhone(phone string) bool {
	pattern := `^1[3-9]\d{9}$`
	matched, _ := regexp.MatchString(pattern, phone)
	return matched
}

func isValidIDCard(idCard string) bool {
	// Simple validation for 18-digit ID card
	pattern := `^\d{17}[\dXx]$`
	matched, _ := regexp.MatchString(pattern, idCard)
	return matched
}

func hashIDCard(idCard string) string {
	hash := sha256.Sum256([]byte(idCard))
	return hex.EncodeToString(hash[:])
}

func generateSMSCode() string {
	return fmt.Sprintf("%06d", time.Now().UnixNano()%1000000)
}

func (s *UserService) cacheUserInfo(user *models.User) {
	cacheKey := fmt.Sprintf(redis.UserInfoKey, user.ID)
	// Cache for 30 minutes
	redis.Set(cacheKey, fmt.Sprintf("%d", user.ID), 30*time.Minute)
}
