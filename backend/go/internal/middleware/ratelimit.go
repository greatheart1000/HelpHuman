package middleware

import (
	"fmt"
	"net/http"
	"strconv"
	"time"

	"github.com/gin-gonic/gin"
	"github.com/helpnet/backend/pkg/redis"
)

const (
	defaultRateLimit = 100 // requests per minute
	rateLimitWindow  = time.Minute
)

// RateLimitMiddleware implements rate limiting using Redis
func RateLimitMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		userID, exists := GetUserID(c)
		if !exists {
			// Rate limit by IP for unauthenticated requests
			rateLimitByIP(c)
			return
		}

		// Rate limit by user ID
		key := fmt.Sprintf(redis.RateLimitAPIKey, userID)
		allowed, err := redis.RateLimit(key, defaultRateLimit, rateLimitWindow)

		if err != nil || !allowed {
			c.JSON(http.StatusTooManyRequests, gin.H{
				"code":    10005,
				"message": "请求过于频繁，请稍后重试",
				"timestamp": c.GetInt64("timestamp"),
			})
			c.Abort()
			return
		}

		// Set rate limit headers
		c.Header("X-RateLimit-Limit", strconv.Itoa(defaultRateLimit))
		// TODO: Get remaining count from Redis

		c.Next()
	}
}

// AuthRateLimitMiddleware rate limits auth endpoints
func AuthRateLimitMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		// Get IP address
		ip := c.ClientIP()
		key := redis.RateLimitAuthKey + ip

		// Stricter limit for auth endpoints: 10 requests per minute
		allowed, err := redis.RateLimit(key, 10, rateLimitWindow)

		if err != nil || !allowed {
			c.JSON(http.StatusTooManyRequests, gin.H{
				"code":    10005,
				"message": "验证码发送过于频繁，请稍后重试",
				"timestamp": c.GetInt64("timestamp"),
			})
			c.Abort()
			return
		}

		c.Next()
	}
}

func rateLimitByIP(c *gin.Context) {
	ip := c.ClientIP()
	key := "ratelimit:ip:" + ip

	// Lower limit for IP-based limiting: 20 requests per minute
	allowed, err := redis.RateLimit(key, 20, rateLimitWindow)

	if err != nil || !allowed {
		c.JSON(http.StatusTooManyRequests, gin.H{
			"code":    10005,
			"message": "请求过于频繁，请稍后重试",
			"timestamp": c.GetInt64("timestamp"),
		})
		c.Abort()
		return
	}

	c.Next()
}
