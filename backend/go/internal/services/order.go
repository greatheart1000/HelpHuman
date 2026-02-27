package services

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"math/rand"
	"strings"
	"time"

	"github.com/helpnet/backend/internal/models"
	"github.com/helpnet/backend/pkg/redis"
	"gorm.io/gorm"
)

// Errors
var (
	ErrOrderNotFound       = errors.New("订单不存在")
	ErrOrderNotOwner       = errors.New("无权操作此订单")
	ErrOrderStatusInvalid  = errors.New("订单状态不允许此操作")
	ErrProductNotAvailable = errors.New("商品已下架或不存在")
	ErrCannotBuyOwnProduct = errors.New("不能购买自己的商品")
	ErrPaymentFailed       = errors.New("支付失败")
	ErrOrderAlreadyPaid    = errors.New("订单已支付")
	ErrOrderCancelled      = errors.New("订单已取消")
)

// OrderService handles order-related business logic
type OrderService struct {
	db *gorm.DB
}

// NewOrderService creates a new order service
func NewOrderService(db *gorm.DB) *OrderService {
	return &OrderService{db: db}
}

// CreateOrderInput represents order creation input
type CreateOrderInput struct {
	BuyerID         uint   `json:"buyer_id" binding:"required"`
	ProductID       uint   `json:"product_id" binding:"required"`
	Quantity        int    `json:"quantity" binding:"required,min=1"`
	ReceiverName    string `json:"receiver_name" binding:"required,min=2,max=50"`
	ReceiverPhone   string `json:"receiver_phone" binding:"required"`
	ReceiverAddress string `json:"receiver_address" binding:"required,min=5,max=255"`
	Remark          string `json:"remark"`
}

// OrderStatistics represents order statistics
type OrderStatistics struct {
	PendingCount   int64   `json:"pending_count"`
	PaidCount      int64   `json:"paid_count"`
	ShippedCount   int64   `json:"shipped_count"`
	CompletedCount int64   `json:"completed_count"`
	CancelledCount int64   `json:"cancelled_count"`
	RefundedCount  int64   `json:"refunded_count"`
	TotalAmount    float64 `json:"total_amount"`
}

// CreateOrder creates a new order
func (s *OrderService) CreateOrder(ctx context.Context, input *CreateOrderInput) (*models.Order, error) {
	// Start transaction
	var order *models.Order
	err := s.db.Transaction(func(tx *gorm.DB) error {
		// Get product with lock
		var product models.Product
		err := tx.Set("gorm:query_option", "FOR UPDATE").
			Where("id = ? AND status = ?", input.ProductID, models.ProductStatusApproved).
			First(&product).Error
		if err != nil {
			if errors.Is(err, gorm.ErrRecordNotFound) {
				return ErrProductNotAvailable
			}
			return err
		}

		// Check if buyer is seller
		if product.SellerID == input.BuyerID {
			return ErrCannotBuyOwnProduct
		}

		// Check stock
		if product.Stock < input.Quantity {
			return ErrProductOutOfStock
		}

		// Calculate amounts
		freightFee := s.calculateFreight(input.ReceiverAddress, product)
		totalAmount := float64(input.Quantity)*product.Price + freightFee

		// Create product snapshot
		snapshot := map[string]interface{}{
			"id":          product.ID,
			"title":       product.Title,
			"description": product.Description,
			"price":       product.Price,
			"images":      product.Images,
			"unit":        product.Unit,
			"seller_id":   product.SellerID,
		}
		snapshotJSON, _ := json.Marshal(snapshot)

		// Generate order number
		orderNo := s.generateOrderNo()

		// Create order
		order = &models.Order{
			OrderNo:         orderNo,
			BuyerID:         input.BuyerID,
			SellerID:        product.SellerID,
			ProductID:       input.ProductID,
			ProductSnapshot: models.JSON(snapshotJSON),
			Quantity:        input.Quantity,
			UnitPrice:       product.Price,
			TotalAmount:     totalAmount,
			FreightFee:      freightFee,
			ReceiverName:    input.ReceiverName,
			ReceiverPhone:   input.ReceiverPhone,
			ReceiverAddress: input.ReceiverAddress,
			Status:          models.OrderStatusPending,
			PaymentStatus:   models.PaymentStatusUnpaid,
		}

		if err := tx.Create(order).Error; err != nil {
			return err
		}

		// Decrease stock
		err = tx.Model(&product).Update("stock", gorm.Expr("stock - ?", input.Quantity)).Error
		if err != nil {
			return err
		}

		// Set auto confirm time (7 days after shipped)
		autoConfirmAt := time.Now().Add(7 * 24 * time.Hour)
		order.AutoConfirmAt = &autoConfirmAt

		return nil
	})

	return order, err
}

// GetOrderByID gets order by ID
func (s *OrderService) GetOrderByID(ctx context.Context, orderID, userID uint) (*models.Order, error) {
	var order models.Order
	err := s.db.Preload("Product").Preload("Buyer").Preload("Seller").
		Where("id = ? AND (buyer_id = ? OR seller_id = ?)", orderID, userID, userID).
		First(&order).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrOrderNotFound
		}
		return nil, err
	}
	return &order, nil
}

// GetOrderByOrderNo gets order by order number
func (s *OrderService) GetOrderByOrderNo(ctx context.Context, orderNo string) (*models.Order, error) {
	var order models.Order
	err := s.db.Where("order_no = ?", orderNo).First(&order).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrOrderNotFound
		}
		return nil, err
	}
	return &order, nil
}

// ListOrders lists orders with filters
func (s *OrderService) ListOrders(ctx context.Context, userID uint, role string, status models.OrderStatus, page, pageSize int) ([]*models.Order, int64, error) {
	if page <= 0 {
		page = 1
	}
	if pageSize <= 0 || pageSize > 100 {
		pageSize = 20
	}

	query := s.db.Model(&models.Order{}).Preload("Product").Preload("Buyer").Preload("Seller")

	// Filter by role
	if role == "seller" {
		query = query.Where("seller_id = ?", userID)
	} else {
		query = query.Where("buyer_id = ?", userID)
	}

	// Filter by status
	if status != "" {
		query = query.Where("status = ?", status)
	}

	// Count total
	var total int64
	if err := query.Count(&total).Error; err != nil {
		return nil, 0, err
	}

	// Get orders
	var orders []*models.Order
	offset := (page - 1) * pageSize
	err := query.Order("created_at DESC").Offset(offset).Limit(pageSize).Find(&orders).Error
	if err != nil {
		return nil, 0, err
	}

	return orders, total, nil
}

// ConfirmPayment confirms payment for order
func (s *OrderService) ConfirmPayment(ctx context.Context, orderNo, paymentMethod, transactionID string) error {
	return s.db.Transaction(func(tx *gorm.DB) error {
		var order models.Order
		err := tx.Where("order_no = ?", orderNo).First(&order).Error
		if err != nil {
			if errors.Is(err, gorm.ErrRecordNotFound) {
				return ErrOrderNotFound
			}
			return err
		}

		// Check status
		if order.Status != models.OrderStatusPending {
			return ErrOrderStatusInvalid
		}
		if order.PaymentStatus == models.PaymentStatusPaid {
			return ErrOrderAlreadyPaid
		}

		now := time.Now()

		// Update order status
		err = tx.Model(&order).Updates(map[string]interface{}{
			"status":         models.OrderStatusPaid,
			"payment_status": models.PaymentStatusPaid,
			"paid_at":        &now,
		}).Error
		if err != nil {
			return err
		}

		// Create payment record
		payment := models.OrderPayment{
			OrderID:       order.ID,
			OrderNo:       order.OrderNo,
			PaymentMethod: paymentMethod,
			TransactionID: transactionID,
			Amount:        order.TotalAmount,
			Status:        "success",
			PaidAt:        &now,
		}
		if err := tx.Create(&payment).Error; err != nil {
			return err
		}

		// Update seller's sold count
		err = tx.Model(&models.Product{}).Where("id = ?", order.ProductID).
			UpdateColumn("sold_count", gorm.Expr("sold_count + ?", order.Quantity)).Error
		if err != nil {
			return err
		}

		// TODO: Send notification to seller

		return nil
	})
}

// UpdateOrderStatus updates order status
func (s *OrderService) UpdateOrderStatus(ctx context.Context, orderID, userID uint, status models.OrderStatus) error {
	return s.db.Transaction(func(tx *gorm.DB) error {
		var order models.Order
		err := tx.Where("id = ? AND (buyer_id = ? OR seller_id = ?)", orderID, userID, userID).
			First(&order).Error
		if err != nil {
			if errors.Is(err, gorm.ErrRecordNotFound) {
				return ErrOrderNotFound
			}
			return err
		}

		// Validate status transition
		if !s.isValidStatusTransition(order.Status, status, order.BuyerID == userID) {
			return ErrOrderStatusInvalid
		}

		updates := map[string]interface{}{
			"status": status,
		}

		now := time.Now()
		switch status {
		case models.OrderStatusShipped:
			updates["shipped_at"] = &now
		case models.OrderStatusCompleted:
			updates["completed_at"] = &now
		case models.OrderStatusCancelled:
			updates["completed_at"] = &now
			// Restore stock
			tx.Model(&models.Product{}).Where("id = ?", order.ProductID).
				UpdateColumn("stock", gorm.Expr("stock + ?", order.Quantity))
		}

		return tx.Model(&order).Updates(updates).Error
	})
}

// UpdateLogistics updates logistics information
func (s *OrderService) UpdateLogistics(ctx context.Context, orderID, sellerID uint, company, trackingNumber string) error {
	return s.db.Transaction(func(tx *gorm.DB) error {
		var order models.Order
		err := tx.Where("id = ? AND seller_id = ?", orderID, sellerID).First(&order).Error
		if err != nil {
			if errors.Is(err, gorm.ErrRecordNotFound) {
				return ErrOrderNotFound
			}
			return err
		}

		// Check if order is paid
		if order.Status != models.OrderStatusPaid {
			return ErrOrderStatusInvalid
		}

		now := time.Now()
		err = tx.Model(&order).Updates(map[string]interface{}{
			"logistics_company": company,
			"tracking_number":   trackingNumber,
			"status":            models.OrderStatusShipped,
			"shipped_at":        &now,
		}).Error

		if err != nil {
			return err
		}

		// Set auto confirm time
		autoConfirmAt := now.Add(7 * 24 * time.Hour)
		return tx.Model(&order).Update("auto_confirm_at", &autoConfirmAt).Error
	})
}

// CancelOrder cancels an order
func (s *OrderService) CancelOrder(ctx context.Context, orderID, userID uint, reason string) error {
	return s.db.Transaction(func(tx *gorm.DB) error {
		var order models.Order
		err := tx.Where("id = ? AND (buyer_id = ? OR seller_id = ?)", orderID, userID, userID).
			First(&order).Error
		if err != nil {
			if errors.Is(err, gorm.ErrRecordNotFound) {
				return ErrOrderNotFound
			}
			return err
		}

		// Only pending or paid orders can be cancelled
		if order.Status != models.OrderStatusPending && order.Status != models.OrderStatusPaid {
			return ErrOrderStatusInvalid
		}

		now := time.Now()

		// Update order
		err = tx.Model(&order).Updates(map[string]interface{}{
			"status":       models.OrderStatusCancelled,
			"completed_at": &now,
		}).Error
		if err != nil {
			return err
		}

		// Restore stock
		err = tx.Model(&models.Product{}).Where("id = ?", order.ProductID).
			UpdateColumn("stock", gorm.Expr("stock + ?", order.Quantity)).Error
		if err != nil {
			return err
		}

		// Update sold count if was paid
		if order.PaymentStatus == models.PaymentStatusPaid {
			tx.Model(&models.Product{}).Where("id = ?", order.ProductID).
				UpdateColumn("sold_count", gorm.Expr("GREATEST(sold_count - ?, 0)", order.Quantity))

			// TODO: Process refund
		}

		return nil
	})
}

// ConfirmReceipt buyer confirms receipt
func (s *OrderService) ConfirmReceipt(ctx context.Context, orderID, buyerID uint) error {
	return s.db.Transaction(func(tx *gorm.DB) error {
		var order models.Order
		err := tx.Where("id = ? AND buyer_id = ?", orderID, buyerID).First(&order).Error
		if err != nil {
			if errors.Is(err, gorm.ErrRecordNotFound) {
				return ErrOrderNotFound
			}
			return err
		}

		if order.Status != models.OrderStatusShipped {
			return ErrOrderStatusInvalid
		}

		now := time.Now()
		return tx.Model(&order).Updates(map[string]interface{}{
			"status":       models.OrderStatusCompleted,
			"completed_at": &now,
		}).Error
	})
}

// ApplyRefund applies for refund
func (s *OrderService) ApplyRefund(ctx context.Context, orderID, buyerID uint, reason string, amount float64) error {
	return s.db.Transaction(func(tx *gorm.DB) error {
		var order models.Order
		err := tx.Where("id = ? AND buyer_id = ?", orderID, buyerID).First(&order).Error
		if err != nil {
			if errors.Is(err, gorm.ErrRecordNotFound) {
				return ErrOrderNotFound
			}
			return err
		}

		// Only paid or shipped orders can be refunded
		if order.Status != models.OrderStatusPaid && order.Status != models.OrderStatusShipped {
			return ErrOrderStatusInvalid
		}

		// Default refund amount is total amount
		if amount <= 0 {
			amount = order.TotalAmount
		}

		// Validate refund amount
		if amount > order.TotalAmount {
			return errors.New("退款金额不能超过订单金额")
		}

		// Create refund record
		refund := models.OrderRefund{
			OrderID: order.ID,
			OrderNo: order.OrderNo,
			Reason:  reason,
			Amount:  amount,
			Status:  "pending",
		}

		if err := tx.Create(&refund).Error; err != nil {
			return err
		}

		// Update order status
		return tx.Model(&order).Update("status", models.OrderStatusRefunded).Error
	})
}

// GetOrderStatistics gets order statistics for user
func (s *OrderService) GetOrderStatistics(ctx context.Context, userID uint, role string) (*OrderStatistics, error) {
	stats := &OrderStatistics{}

	query := s.db.Model(&models.Order{})
	if role == "seller" {
		query = query.Where("seller_id = ?", userID)
	} else {
		query = query.Where("buyer_id = ?", userID)
	}

	// Count by status
	rows, err := query.Select("status, COUNT(*) as count, SUM(total_amount) as total").
		Group("status").Rows()
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	for rows.Next() {
		var status string
		var count int64
		var total float64
		if err := rows.Scan(&status, &count, &total); err != nil {
			continue
		}

		stats.TotalAmount += total
		switch models.OrderStatus(status) {
		case models.OrderStatusPending:
			stats.PendingCount = count
		case models.OrderStatusPaid:
			stats.PaidCount = count
		case models.OrderStatusShipped:
			stats.ShippedCount = count
		case models.OrderStatusCompleted:
			stats.CompletedCount = count
		case models.OrderStatusCancelled:
			stats.CancelledCount = count
		case models.OrderStatusRefunded:
			stats.RefundedCount = count
		}
	}

	return stats, nil
}

// CleanupExpiredOrders cleans up expired unpaid orders
func (s *OrderService) CleanupExpiredOrders(ctx context.Context) error {
	// Orders unpaid for more than 30 minutes are cancelled
	expireTime := time.Now().Add(-30 * time.Minute)

	return s.db.Transaction(func(tx *gorm.DB) error {
		var orders []models.Order
		err := tx.Where("status = ? AND created_at < ?", models.OrderStatusPending, expireTime).
			Find(&orders).Error
		if err != nil {
			return err
		}

		for _, order := range orders {
			// Cancel order
			now := time.Now()
			tx.Model(&order).Updates(map[string]interface{}{
				"status":       models.OrderStatusCancelled,
				"completed_at": &now,
			})

			// Restore stock
			tx.Model(&models.Product{}).Where("id = ?", order.ProductID).
				UpdateColumn("stock", gorm.Expr("stock + ?", order.Quantity))
		}

		return nil
	})
}

// Private helper methods

func (s *OrderService) generateOrderNo() string {
	// Format: yyyyMMddHHmmss + 6 random digits
	now := time.Now()
	prefix := now.Format("20060102150405")
	suffix := rand.Intn(1000000)
	return fmt.Sprintf("%s%06d", prefix, suffix)
}

func (s *OrderService) calculateFreight(address string, product models.Product) float64 {
	// Simple freight calculation
	// In production, this would use a shipping API
	baseFreight := 10.0

	// Free shipping for orders over 99
	if product.Price >= 99 {
		return 0
	}

	// Remote area surcharge
	remoteKeywords := []string{"西藏", "新疆", "内蒙古", "青海", "甘肃", "宁夏"}
	for _, keyword := range remoteKeywords {
		if strings.Contains(address, keyword) {
			return baseFreight + 10
		}
	}

	return baseFreight
}

func (s *OrderService) isValidStatusTransition(current, newStatus models.OrderStatus, isBuyer bool) bool {
	// Define valid transitions
	validTransitions := map[models.OrderStatus][]models.OrderStatus{
		models.OrderStatusPending: {
			models.OrderStatusPaid,
			models.OrderStatusCancelled,
		},
		models.OrderStatusPaid: {
			models.OrderStatusShipped,
			models.OrderStatusCancelled,
			models.OrderStatusRefunded,
		},
		models.OrderStatusShipped: {
			models.OrderStatusCompleted,
			models.OrderStatusRefunded,
		},
		models.OrderStatusRefunded: {
			models.OrderStatusCompleted,
		},
	}

	allowed, exists := validTransitions[current]
	if !exists {
		return false
	}

	for _, s := range allowed {
		if s == newStatus {
			return true
		}
	}

	return false
}

// Lock order for concurrent access
func (s *OrderService) lockOrder(orderID uint) (bool, error) {
	lockKey := fmt.Sprintf(redis.LockKey, "order:"+fmt.Sprint(orderID))
	return redis.RateLimit(lockKey, 1, 30*time.Second)
}

func (s *OrderService) unlockOrder(orderID uint) error {
	lockKey := fmt.Sprintf(redis.LockKey, "order:"+fmt.Sprint(orderID))
	return redis.Del(lockKey)
}
