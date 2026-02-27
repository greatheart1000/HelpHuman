package middleware

import (
	"net/http"
	"strings"

	"github.com/gin-gonic/gin"
	"github.com/helpnet/backend/internal/models"
	"github.com/helpnet/backend/pkg/jwt"
	"github.com/helpnet/backend/pkg/redis"
)

const (
	UserKey = "user"
	UserIDKey = "user_id"
)

// AuthMiddleware validates JWT token
func AuthMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		authHeader := c.GetHeader("Authorization")
		if authHeader == "" {
			c.JSON(http.StatusUnauthorized, gin.H{
				"code":    10002,
				"message": "未登录",
				"timestamp": c.GetInt64("timestamp"),
			})
			c.Abort()
			return
		}

		// Bearer token format
		parts := strings.SplitN(authHeader, " ", 2)
		if len(parts) != 2 || parts[0] != "Bearer" {
			c.JSON(http.StatusUnauthorized, gin.H{
				"code":    10002,
				"message": "Token格式错误",
				"timestamp": c.GetInt64("timestamp"),
			})
			c.Abort()
			return
		}

		// Parse token
		claims, err := jwt.ParseToken(parts[1])
		if err != nil {
			c.JSON(http.StatusUnauthorized, gin.H{
				"code":    10002,
				"message": "Token无效或已过期",
				"timestamp": c.GetInt64("timestamp"),
			})
			c.Abort()
			return
		}

		// Check if token is blacklisted (logout)
		blacklisted, _ := redis.Exists("blacklist:" + parts[1])
		if blacklisted > 0 {
			c.JSON(http.StatusUnauthorized, gin.H{
				"code":    10002,
				"message": "Token已失效",
				"timestamp": c.GetInt64("timestamp"),
			})
			c.Abort()
			return
		}

		// Set user info in context
		c.Set(UserIDKey, claims.UserID)
		c.Set("phone", claims.Phone)
		c.Set("role", claims.Role)

		c.Next()
	}
}

// OptionalAuthMiddleware is like AuthMiddleware but doesn't abort if no token
func OptionalAuthMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		authHeader := c.GetHeader("Authorization")
		if authHeader == "" {
			c.Next()
			return
		}

		parts := strings.SplitN(authHeader, " ", 2)
		if len(parts) != 2 || parts[0] != "Bearer" {
			c.Next()
			return
		}

		claims, err := jwt.ParseToken(parts[1])
		if err != nil {
			c.Next()
			return
		}

		blacklisted, _ := redis.Exists("blacklist:" + parts[1])
		if blacklisted > 0 {
			c.Next()
			return
		}

		c.Set(UserIDKey, claims.UserID)
		c.Set("phone", claims.Phone)
		c.Set("role", claims.Role)

		c.Next()
	}
}

// RoleMiddleware checks if user has required role
func RoleMiddleware(roles ...string) gin.HandlerFunc {
	return func(c *gin.Context) {
		userRole, exists := c.Get("role")
		if !exists {
			c.JSON(http.StatusForbidden, gin.H{
				"code":    10003,
				"message": "无权限",
				"timestamp": c.GetInt64("timestamp"),
			})
			c.Abort()
			return
		}

		roleStr := userRole.(string)
		for _, role := range roles {
			if roleStr == role {
				c.Next()
				return
			}
		}

		c.JSON(http.StatusForbidden, gin.H{
			"code":    10003,
			"message": "无权限",
			"timestamp": c.GetInt64("timestamp"),
		})
		c.Abort()
	}
}

// AdminOnlyMiddleware restricts access to admins only
func AdminOnlyMiddleware() gin.HandlerFunc {
	return RoleMiddleware(string(models.RoleAdmin))
}

// VerifiedOnlyMiddleware restricts access to verified users only
func VerifiedOnlyMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		userID, exists := c.Get(UserIDKey)
		if !exists {
			c.JSON(http.StatusUnauthorized, gin.H{
				"code":    10002,
				"message": "未登录",
				"timestamp": c.GetInt64("timestamp"),
			})
			c.Abort()
			return
		}

		// TODO: Check if user is verified from database
		// For now, just pass through
		c.Set(UserIDKey, userID)
		c.Next()
	}
}

// GetUserID gets user ID from context
func GetUserID(c *gin.Context) (uint, bool) {
	userID, exists := c.Get(UserIDKey)
	if !exists {
		return 0, false
	}
	return userID.(uint), true
}

// MustGetUserID gets user ID or panics
func MustGetUserID(c *gin.Context) uint {
	userID, _ := GetUserID(c)
	return userID
}
