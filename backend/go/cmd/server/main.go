package main

import (
	"context"
	"fmt"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/gin-gonic/gin"
	"github.com/helpnet/backend/internal/config"
	"github.com/helpnet/backend/internal/database"
	"github.com/helpnet/backend/internal/handlers"
	"github.com/helpnet/backend/internal/middleware"
	"github.com/helpnet/backend/internal/services"
	"github.com/helpnet/backend/pkg/jwt"
	"github.com/helpnet/backend/pkg/redis"
	"go.uber.org/zap"
	"go.uber.org/zap/zapcore"
)

func main() {
	// Load configuration
	cfg, err := config.Load("config/config.yaml")
	if err != nil {
		log.Fatalf("Failed to load config: %v", err)
	}

	// Initialize logger
	logger := initLogger(cfg)
	middleware.InitLogger(logger)
	defer logger.Sync()

	logger.Info("Starting HelpNet backend server",
		zap.String("version", "1.0.0"),
		zap.String("mode", cfg.Server.Mode),
	)

	// Initialize database
	db, err := database.Initialize(&cfg.Database)
	if err != nil {
		logger.Fatal("Failed to initialize database", zap.Error(err))
	}

	// Auto migrate
	if err := database.AutoMigrate(db); err != nil {
		logger.Warn("Auto migration failed", zap.Error(err))
	} else {
		logger.Info("Database migration completed")
	}

	// Initialize Redis
	redisClient, err := redis.Initialize(&cfg.Redis)
	if err != nil {
		logger.Fatal("Failed to initialize Redis", zap.Error(err))
	}
	logger.Info("Redis connected", zap.String("addr", cfg.Redis.GetRedisAddr()))

	// Initialize JWT
	jwt.Initialize(&cfg.JWT)

	// Initialize services
	userService := services.NewUserService(db)
	productService := services.NewProductService(db)
	orderService := services.NewOrderService(db)
	jobService := services.NewJobService(db)
	chatService := services.NewChatService(db)

	// Initialize handlers
	userHandler := handlers.NewUserHandler(userService)
	productHandler := handlers.NewProductHandler(productService)
	orderHandler := handlers.NewOrderHandler(orderService)
	jobHandler := handlers.NewJobHandler(jobService)
	chatHandler := handlers.NewChatHandler(chatService)

	// Create Gin engine
	if cfg.Server.Mode == "release" {
		gin.SetMode(gin.ReleaseMode)
	}

	router := gin.New()

	// Global middleware
	router.Use(middleware.LoggerMiddleware())
	router.Use(gin.Recovery())
	router.Use(middleware.CORSMiddleware(cfg.Server.AllowOrigins))

	// Health check
	router.GET("/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{
			"status":  "ok",
			"service": "helpnet-backend",
			"version": "1.0.0",
		})
	})

	// API v1 routes
	v1 := router.Group("/v1")
	{
		// Register module routes
		userHandler.RegisterRoutes(v1)
		productHandler.RegisterRoutes(v1)
		orderHandler.RegisterRoutes(v1)
		jobHandler.RegisterRoutes(v1)
		chatHandler.RegisterRoutes(v1)
	}

	// Start server
	addr := fmt.Sprintf(":%d", cfg.Server.Port)
	srv := &http.Server{
		Addr:         addr,
		Handler:      router,
		ReadTimeout:  cfg.Server.ReadTimeout,
		WriteTimeout: cfg.Server.WriteTimeout,
	}

	// Graceful shutdown
	go func() {
		logger.Info("Server started", zap.String("addr", addr))
		if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			logger.Fatal("Failed to start server", zap.Error(err))
		}
	}()

	// Wait for interrupt signal
	quit := make(chan os.Signal, 1)
	signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
	<-quit

	logger.Info("Shutting down server...")

	// Graceful shutdown with timeout
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()

	if err := srv.Shutdown(ctx); err != nil {
		logger.Error("Server forced to shutdown", zap.Error(err))
	}

	// Close Redis connection
	redisClient.Close()

	// Close database connection
	sqlDB, _ := db.DB()
	if sqlDB != nil {
		sqlDB.Close()
	}

	logger.Info("Server exited")
}

func initLogger(cfg *config.Config) *zap.Logger {
	var zapConfig zap.Config

	if cfg.Server.Mode == "release" {
		zapConfig = zap.NewProductionConfig()
	} else {
		zapConfig = zap.NewDevelopmentConfig()
	}

	zapConfig.EncoderConfig.TimeKey = "timestamp"
	zapConfig.EncoderConfig.EncodeTime = zapcore.ISO8601TimeEncoder

	logger, err := zapConfig.Build()
	if err != nil {
		log.Fatalf("Failed to create logger: %v", err)
	}

	return logger
}
