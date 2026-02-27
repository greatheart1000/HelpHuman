package middleware

import (
	"time"

	"github.com/gin-gonic/gin"
	"github.com/google/uuid"
	"go.uber.org/zap"
)

var logger *zap.Logger

// InitLogger initializes the logger
func InitLogger(l *zap.Logger) {
	logger = l
}

// LoggerMiddleware logs HTTP requests
func LoggerMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		start := time.Now()
		path := c.Request.URL.Path
		query := c.Request.URL.RawQuery

		// Generate request ID
		requestID := c.GetHeader("X-Request-ID")
		if requestID == "" {
			requestID = uuid.New().String()
		}
		c.Set("request_id", requestID)
		c.Set("timestamp", time.Now().Unix())
		c.Header("X-Request-ID", requestID)

		// Process request
		c.Next()

		// Log after processing
		latency := time.Since(start)
		statusCode := c.Writer.Status()
		clientIP := c.ClientIP()
		method := c.Request.Method

		if logger != nil {
			fields := []zap.Field{
				zap.String("request_id", requestID),
				zap.String("client_ip", clientIP),
				zap.String("method", method),
				zap.String("path", path),
				zap.Int("status", statusCode),
				zap.Duration("latency", latency),
			}

			if query != "" {
				fields = append(fields, zap.String("query", query))
			}

			if userID, exists := c.Get("user_id"); exists {
				fields = append(fields, zap.Any("user_id", userID))
			}

			if len(c.Errors) > 0 {
				// Log errors
				for _, e := range c.Errors {
					logger.Error(e.Error(), fields...)
				}
			} else {
				logger.Info("HTTP request", fields...)
			}
		}
	}
}
