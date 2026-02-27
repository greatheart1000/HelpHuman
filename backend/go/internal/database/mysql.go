package database

import (
	"fmt"
	"time"

	"github.com/helpnet/backend/internal/config"
	"github.com/helpnet/backend/internal/models"
	"gorm.io/driver/mysql"
	"gorm.io/gorm"
	"gorm.io/gorm/logger"
)

var DB *gorm.DB

// Initialize initializes the database connection
func Initialize(cfg *config.DatabaseConfig) (*gorm.DB, error) {
	var logLevel logger.LogLevel
	switch cfg.Charset {
	case "debug":
		logLevel = logger.Info
	default:
		logLevel = logger.Silent
	}

	db, err := gorm.Open(mysql.Open(cfg.GetDSN()), &gorm.Config{
		Logger: logger.Default.LogMode(logLevel),
		NowFunc: func() time.Time {
			return time.Now().Local()
		},
	})
	if err != nil {
		return nil, fmt.Errorf("failed to connect to database: %w", err)
	}

	sqlDB, err := db.DB()
	if err != nil {
		return nil, fmt.Errorf("failed to get database instance: %w", err)
	}

	// Set connection pool settings
	sqlDB.SetMaxIdleConns(cfg.MaxIdleConns)
	sqlDB.SetMaxOpenConns(cfg.MaxOpenConns)
	sqlDB.SetConnMaxLifetime(time.Duration(cfg.ConnMaxLifetime) * time.Second)

	DB = db
	return db, nil
}

// AutoMigrate runs auto migration for all models
func AutoMigrate(db *gorm.DB) error {
	return db.AutoMigrate(
		// User models
		&models.User{},
		&models.UserProfile{},

		// Product models
		&models.Product{},
		&models.ProductCategory{},

		// Order models
		&models.Order{},
		&models.OrderPayment{},
		&models.OrderRefund{},

		// Job models
		&models.JobPosition{},
		&models.Resume{},
		&models.JobApplication{},

		// Chat models
		&models.ChatMessage{},
		&models.Conversation{},
		&models.ConversationParticipant{},
		&models.SystemMessage{},

		// Help models
		&models.HelpRequest{},
		&models.HelpSupport{},
		&models.VolunteerProfile{},
		&models.VolunteerReview{},
	)
}

// GetDB returns the database instance
func GetDB() *gorm.DB {
	return DB
}
