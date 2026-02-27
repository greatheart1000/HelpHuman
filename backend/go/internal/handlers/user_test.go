package handlers

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/gin-gonic/gin"
	"github.com/helpnet/backend/internal/middleware"
	"github.com/helpnet/backend/internal/models"
	"github.com/helpnet/backend/internal/services"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/mock"
)

// MockUserService is a mock for UserService
type MockUserService struct {
	mock.Mock
}

func (m *MockUserService) Register(ctx context.Context, input *services.RegisterInput) (*models.User, string, error) {
	args := m.Called(ctx, input)
	if args.Get(0) == nil {
		return nil, "", args.Error(2)
	}
	return args.Get(0).(*models.User), args.String(1), args.Error(2)
}

func (m *MockUserService) LoginWithSMS(ctx context.Context, input *services.LoginInput) (*models.User, string, bool, error) {
	args := m.Called(ctx, input)
	if args.Get(0) == nil {
		return nil, "", false, args.Error(3)
	}
	return args.Get(0).(*models.User), args.String(1), args.Bool(2), args.Error(3)
}

func (m *MockUserService) GetUserByID(ctx context.Context, userID uint) (*models.User, error) {
	args := m.Called(ctx, userID)
	if args.Get(0) == nil {
		return nil, args.Error(1)
	}
	return args.Get(0).(*models.User), args.Error(1)
}

func (m *MockUserService) UpdateProfile(ctx context.Context, userID uint, updates map[string]interface{}) error {
	args := m.Called(ctx, userID, updates)
	return args.Error(0)
}

func (m *MockUserService) Logout(ctx context.Context, userID uint, token string) error {
	args := m.Called(ctx, userID, token)
	return args.Error(0)
}

func setupTestRouter(handler *UserHandler) *gin.Engine {
	gin.SetMode(gin.TestMode)
	router := gin.New()

	// Add middleware for setting timestamp
	router.Use(func(c *gin.Context) {
		c.Set("timestamp", int64(1234567890))
		c.Next()
	})

	v1 := router.Group("/v1")
	handler.RegisterRoutes(v1)

	return router
}

func TestRegister_Success(t *testing.T) {
	mockService := new(MockUserService)
	handler := NewUserHandler(mockService)
	router := setupTestRouter(handler)

	input := services.RegisterInput{
		Phone:    "13800138000",
		Password: "password123",
		Code:     "123456",
	}

	expectedUser := &models.User{
		ID:     1,
		Phone:  input.Phone,
		CreditScore: 100,
	}

	mockService.On("Register", mock.Anything, &input).Return(expectedUser, "jwt_token", nil)

	body, _ := json.Marshal(input)
	req, _ := http.NewRequest("POST", "/v1/auth/register", bytes.NewBuffer(body))
	req.Header.Set("Content-Type", "application/json")

	w := httptest.NewRecorder()
	router.ServeHTTP(w, req)

	assert.Equal(t, http.StatusOK, w.Code)

	var response middleware.Response
	err := json.Unmarshal(w.Body.Bytes(), &response)
	assert.NoError(t, err)
	assert.Equal(t, 0, response.Code)

	mockService.AssertExpectations(t)
}

func TestLogin_Success(t *testing.T) {
	mockService := new(MockUserService)
	handler := NewUserHandler(mockService)
	router := setupTestRouter(handler)

	input := services.LoginInput{
		Phone: "13800138000",
		Code:  "123456",
	}

	expectedUser := &models.User{
		ID:    1,
		Phone: input.Phone,
	}

	mockService.On("LoginWithSMS", mock.Anything, &input).Return(expectedUser, "jwt_token", false, nil)

	body, _ := json.Marshal(input)
	req, _ := http.NewRequest("POST", "/v1/auth/login", bytes.NewBuffer(body))
	req.Header.Set("Content-Type", "application/json")

	w := httptest.NewRecorder()
	router.ServeHTTP(w, req)

	assert.Equal(t, http.StatusOK, w.Code)

	var response middleware.Response
	err := json.Unmarshal(w.Body.Bytes(), &response)
	assert.NoError(t, err)
	assert.Equal(t, 0, response.Code)

	mockService.AssertExpectations(t)
}

func TestGetProfile_Success(t *testing.T) {
	mockService := new(MockUserService)
	handler := NewUserHandler(mockService)
	router := setupTestRouter(handler)

	expectedUser := &models.User{
		ID:    1,
		Phone: "13800138000",
		Name:  "Test User",
	}

	mockService.On("GetUserByID", mock.Anything, uint(1)).Return(expectedUser, nil)

	req, _ := http.NewRequest("GET", "/v1/user/profile", nil)
	req.Header.Set("Authorization", "Bearer valid_token")

	w := httptest.NewRecorder()
	router.ServeHTTP(w, req)

	assert.Equal(t, http.StatusOK, w.Code)

	var response middleware.Response
	err := json.Unmarshal(w.Body.Bytes(), &response)
	assert.NoError(t, err)
	assert.Equal(t, 0, response.Code)

	mockService.AssertExpectations(t)
}

func TestRegister_MissingPhone(t *testing.T) {
	mockService := new(MockUserService)
	handler := NewUserHandler(mockService)
	router := setupTestRouter(handler)

	input := map[string]string{
		"password": "password123",
		"code":     "123456",
	}

	body, _ := json.Marshal(input)
	req, _ := http.NewRequest("POST", "/v1/auth/register", bytes.NewBuffer(body))
	req.Header.Set("Content-Type", "application/json")

	w := httptest.NewRecorder()
	router.ServeHTTP(w, req)

	assert.Equal(t, http.StatusOK, w.Code)

	var response middleware.Response
	err := json.Unmarshal(w.Body.Bytes(), &response)
	assert.NoError(t, err)
	assert.Equal(t, 10001, response.Code) // Validation error
}
