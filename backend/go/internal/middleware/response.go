package middleware

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

// Response represents a standard API response
type Response struct {
	Code      int         `json:"code"`
	Message   string      `json:"message"`
	Data      interface{} `json:"data,omitempty"`
	Details   string      `json:"details,omitempty"`
	Timestamp int64       `json:"timestamp"`
}

// SuccessResponse sends a success response
func SuccessResponse(c *gin.Context, data interface{}) {
	c.JSON(http.StatusOK, Response{
		Code:      0,
		Message:   "success",
		Data:      data,
		Timestamp: c.GetInt64("timestamp"),
	})
}

// SuccessMessage sends a success response with only message
func SuccessMessage(c *gin.Context, message string) {
	c.JSON(http.StatusOK, Response{
		Code:      0,
		Message:   message,
		Timestamp: c.GetInt64("timestamp"),
	})
}

// ErrorResponse sends an error response
func ErrorResponse(c *gin.Context, code int, message string) {
	statusCode := http.StatusOK // Default to 200 for API consistency
	if code >= 50000 {
		statusCode = http.StatusInternalServerError
	}

	c.JSON(statusCode, Response{
		Code:      code,
		Message:   message,
		Timestamp: c.GetInt64("timestamp"),
	})
}

// ErrorResponseWithDetails sends an error response with details
func ErrorResponseWithDetails(c *gin.Context, code int, message, details string) {
	statusCode := http.StatusOK
	if code >= 50000 {
		statusCode = http.StatusInternalServerError
	}

	c.JSON(statusCode, Response{
		Code:      code,
		Message:   message,
		Details:   details,
		Timestamp: c.GetInt64("timestamp"),
	})
}

// ValidationErrorResponse sends a validation error response
func ValidationErrorResponse(c *gin.Context, details string) {
	ErrorResponseWithDetails(c, 10001, "参数错误", details)
}

// UnauthorizedResponse sends an unauthorized response
func UnauthorizedResponse(c *gin.Context, message string) {
	if message == "" {
		message = "未登录"
	}
	ErrorResponse(c, 10002, message)
}

// ForbiddenResponse sends a forbidden response
func ForbiddenResponse(c *gin.Context, message string) {
	if message == "" {
		message = "无权限"
	}
	ErrorResponse(c, 10003, message)
}

// NotFoundResponse sends a not found response
func NotFoundResponse(c *gin.Context) {
	ErrorResponse(c, 10004, "资源不存在")
}

// ServerErrorResponse sends a server error response
func ServerErrorResponse(c *gin.Context) {
	ErrorResponse(c, 50000, "服务器错误")
}

// PaginatedResponse sends a paginated response
type PaginatedResponse struct {
	Total    int64       `json:"total"`
	Page     int         `json:"page"`
	PageSize int         `json:"page_size"`
	Items    interface{} `json:"items"`
}

func SuccessPaginatedResponse(c *gin.Context, total int64, page, pageSize int, items interface{}) {
	SuccessResponse(c, PaginatedResponse{
		Total:    total,
		Page:     page,
		PageSize: pageSize,
		Items:    items,
	})
}
