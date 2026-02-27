package handlers

import (
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
	"github.com/helpnet/backend/internal/middleware"
	"github.com/helpnet/backend/internal/models"
	"github.com/helpnet/backend/internal/services"
)

type UserHandler struct {
	userService *services.UserService
}

func NewUserHandler(userService *services.UserService) *UserHandler {
	return &UserHandler{
		userService: userService,
	}
}

// Register handles user registration
// @Summary User registration
// @Description Register a new user with phone and SMS code
// @Tags auth
// @Accept json
// @Produce json
// @Param input body services.RegisterInput true "Registration input"
// @Success 200 {object} middleware.Response
// @Router /auth/register [post]
func (h *UserHandler) Register(c *gin.Context) {
	var input services.RegisterInput
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	user, token, err := h.userService.Register(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 20001, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"user":          user,
		"token":         token,
		"is_new_user":   true,
		"need_profile":  true,
	})
}

// Login handles user login with SMS code
// @Summary User login
// @Description Login with phone number and SMS code
// @Tags auth
// @Accept json
// @Produce json
// @Param input body services.LoginInput true "Login input"
// @Success 200 {object} middleware.Response
// @Router /auth/login [post]
func (h *UserHandler) Login(c *gin.Context) {
	var input services.LoginInput
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	user, token, isNewUser, err := h.userService.LoginWithSMS(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 20002, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"user":         user,
		"token":        token,
		"is_new_user":  isNewUser,
		"need_profile": isNewUser,
	})
}

// GetProfile handles getting user profile
// @Summary Get user profile
// @Description Get current user's profile information
// @Tags user
// @Accept json
// @Produce json
// @Security Bearer
// @Success 200 {object} middleware.Response
// @Router /user/profile [get]
func (h *UserHandler) GetProfile(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	user, err := h.userService.GetUserByID(c.Request.Context(), userID)
	if err != nil {
		middleware.ErrorResponse(c, 10004, err.Error())
		return
	}

	middleware.SuccessResponse(c, user)
}

// UpdateProfile handles updating user profile
// @Summary Update user profile
// @Description Update current user's profile information
// @Tags user
// @Accept json
// @Produce json
// @Security Bearer
// @Param input body map[string]interface{} true "Profile updates"
// @Success 200 {object} middleware.Response
// @Router /user/profile [put]
func (h *UserHandler) UpdateProfile(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	var updates map[string]interface{}
	if err := c.ShouldBindJSON(&updates); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	if err := h.userService.UpdateProfile(c.Request.Context(), userID, updates); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "更新成功")
}

// VerifyIdentity handles identity verification
// @Summary Verify user identity
// @Description Submit identity verification with real name and ID card
// @Tags user
// @Accept json
// @Produce json
// @Security Bearer
// @Param input body map[string]string true "Verification data"
// @Success 200 {object} middleware.Response
// @Router /user/verify [post]
func (h *UserHandler) VerifyIdentity(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	var input struct {
		RealName string `json:"real_name" binding:"required"`
		IDCard   string `json:"id_card" binding:"required"`
	}
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	if err := h.userService.VerifyIdentity(c.Request.Context(), userID, input.RealName, input.IDCard); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"is_verified": true,
	})
}

// Logout handles user logout
// @Summary Logout
// @Description Logout current user and invalidate token
// @Tags auth
// @Accept json
// @Produce json
// @Security Bearer
// @Success 200 {object} middleware.Response
// @Router /auth/logout [post]
func (h *UserHandler) Logout(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)
	token := c.GetHeader("Authorization")
	if len(token) > 7 {
		token = token[7:] // Remove "Bearer " prefix
	}

	if err := h.userService.Logout(c.Request.Context(), userID, token); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "退出成功")
}

// GetCreditScore handles getting user credit score
// @Summary Get credit score
// @Description Get current user's credit score information
// @Tags user
// @Accept json
// @Produce json
// @Security Bearer
// @Success 200 {object} middleware.Response
// @Router /user/credit [get]
func (h *UserHandler) GetCreditScore(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	user, err := h.userService.GetUserByID(c.Request.Context(), userID)
	if err != nil {
		middleware.ErrorResponse(c, 10004, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"credit_score": user.CreditScore,
		"level":       getCreditLevel(user.CreditScore),
	})
}

// GetOtherUserProfile handles getting another user's profile
// @Summary Get other user profile
// @Description Get public profile information of another user
// @Tags user
// @Accept json
// @Produce json
// @Security Bearer
// @Param id path int true "User ID"
// @Success 200 {object} middleware.Response
// @Router /user/{id} [get]
func (h *UserHandler) GetOtherUserProfile(c *gin.Context) {
	idStr := c.Param("id")
	userID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid user ID")
		return
	}

	user, err := h.userService.GetUserByID(c.Request.Context(), uint(userID))
	if err != nil {
		middleware.ErrorResponse(c, 10004, "用户不存在")
		return
	}

	// Return only public information
	publicProfile := gin.H{
		"id":           user.ID,
		"nickname":     user.Nickname,
		"avatar":       user.Avatar,
		"is_verified":  user.IsVerified,
		"credit_score": user.CreditScore,
		"province":     user.Province,
		"city":         user.City,
	}

	middleware.SuccessResponse(c, publicProfile)
}

func getCreditLevel(score int) string {
	switch {
	case score >= 90:
		return "excellent"
	case score >= 75:
		return "good"
	case score >= 60:
		return "fair"
	default:
		return "poor"
	}
}

// RegisterRoutes registers user routes
func (h *UserHandler) RegisterRoutes(r *gin.RouterGroup) {
	auth := r.Group("/auth")
	{
		auth.POST("/register", h.Register)
		auth.POST("/login", h.Login)
		auth.POST("/logout", h.Logout)
	}

	user := r.Group("/user")
	user.Use(middleware.AuthMiddleware())
	{
		user.GET("/profile", h.GetProfile)
		user.PUT("/profile", h.UpdateProfile)
		user.POST("/verify", h.VerifyIdentity)
		user.GET("/credit", h.GetCreditScore)
		user.GET("/:id", h.GetOtherUserProfile)
	}
}
