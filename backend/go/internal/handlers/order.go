package handlers

import (
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
	"github.com/helpnet/backend/internal/middleware"
	"github.com/helpnet/backend/internal/models"
	"github.com/helpnet/backend/internal/services"
)

type OrderHandler struct {
	orderService *services.OrderService
}

func NewOrderHandler(orderService *services.OrderService) *OrderHandler {
	return &OrderHandler{
		orderService: orderService,
	}
}

// CreateOrder handles creating a new order
// @Summary Create order
// @Description Create a new order for a product
// @Tags orders
// @Accept json
// @Produce json
// @Security Bearer
// @Param input body services.CreateOrderInput true "Order data"
// @Success 200 {object} middleware.Response
// @Router /orders [post]
func (h *OrderHandler) CreateOrder(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	var input services.CreateOrderInput
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	input.BuyerID = userID

	order, err := h.orderService.CreateOrder(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"order_id":       order.ID,
		"order_no":       order.OrderNo,
		"total_amount":   order.TotalAmount,
		"freight_fee":    order.FreightFee,
		"payable_amount": order.TotalAmount,
	})
}

// ListOrders handles listing user's orders
// @Summary List orders
// @Description Get list of user's orders (as buyer or seller)
// @Tags orders
// @Accept json
// @Produce json
// @Security Bearer
// @Param role query string false "Role" Enums(buyer, seller) default(buyer)
// @Param status query string false "Order status"
// @Param page query int false "Page number" default(1)
// @Param page_size query int false "Page size" default(20)
// @Success 200 {object} middleware.Response
// @Router /orders [get]
func (h *OrderHandler) ListOrders(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	role := c.DefaultQuery("role", "buyer")
	statusStr := c.Query("status")
	page, _ := strconv.Atoi(c.DefaultQuery("page", "1"))
	pageSize, _ := strconv.Atoi(c.DefaultQuery("page_size", "20"))

	var status models.OrderStatus
	if statusStr != "" {
		status = models.OrderStatus(statusStr)
	}

	orders, total, err := h.orderService.ListOrders(c.Request.Context(), userID, role, status, page, pageSize)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessPaginatedResponse(c, total, page, pageSize, orders)
}

// GetOrder handles getting an order by ID
// @Summary Get order details
// @Description Get detailed information about an order
// @Tags orders
// @Accept json
// @Produce json
// @Security Bearer
// @Param id path int true "Order ID"
// @Success 200 {object} middleware.Response
// @Router /orders/{id} [get]
func (h *OrderHandler) GetOrder(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	idStr := c.Param("id")
	orderID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid order ID")
		return
	}

	order, err := h.orderService.GetOrderByID(c.Request.Context(), uint(orderID), userID)
	if err != nil {
		middleware.ErrorResponse(c, 10004, err.Error())
		return
	}

	middleware.SuccessResponse(c, order)
}

// ConfirmPayment handles confirming payment for an order (callback)
// @Summary Confirm payment
// @Description Payment callback from payment gateway
// @Tags orders
// @Accept json
// @Produce json
// @Param input body map[string]string true "Payment confirmation"
// @Success 200 {object} middleware.Response
// @Router /orders/payment-callback [post]
func (h *OrderHandler) ConfirmPayment(c *gin.Context) {
	var input struct {
		OrderNo       string `json:"order_no" binding:"required"`
		PaymentMethod string `json:"payment_method" binding:"required"`
		TransactionID string `json:"transaction_id" binding:"required"`
	}
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	if err := h.orderService.ConfirmPayment(c.Request.Context(), input.OrderNo, input.PaymentMethod, input.TransactionID); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "支付成功")
}

// UpdateOrderStatus handles updating order status
// @Summary Update order status
// @Description Update order status (ship, confirm receipt, cancel)
// @Tags orders
// @Accept json
// @Produce json
// @Security Bearer
// @Param id path int true "Order ID"
// @Param input body map[string]string true "Status update"
// @Success 200 {object} middleware.Response
// @Router /orders/{id}/status [put]
func (h *OrderHandler) UpdateOrderStatus(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	idStr := c.Param("id")
	orderID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid order ID")
		return
	}

	var input struct {
		Status string `json:"status" binding:"required"`
	}
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	status := models.OrderStatus(input.Status)
	if err := h.orderService.UpdateOrderStatus(c.Request.Context(), uint(orderID), userID, status); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "更新成功")
}

// UpdateLogistics handles updating logistics information
// @Summary Update logistics
// @Description Update logistics information for an order (seller only)
// @Tags orders
// @Accept json
// @Produce json
// @Security Bearer
// @Param id path int true "Order ID"
// @Param input body map[string]string true "Logistics info"
// @Success 200 {object} middleware.Response
// @Router /orders/{id}/logistics [put]
func (h *OrderHandler) UpdateLogistics(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	idStr := c.Param("id")
	orderID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid order ID")
		return
	}

	var input struct {
		Company        string `json:"company" binding:"required"`
		TrackingNumber string `json:"tracking_number" binding:"required"`
	}
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	if err := h.orderService.UpdateLogistics(c.Request.Context(), uint(orderID), userID, input.Company, input.TrackingNumber); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "物流信息已更新")
}

// RegisterRoutes registers order routes
func (h *OrderHandler) RegisterRoutes(r *gin.RouterGroup) {
	orders := r.Group("/orders")
	orders.Use(middleware.AuthMiddleware())
	{
		orders.POST("", h.CreateOrder)
		orders.GET("", h.ListOrders)
		orders.GET("/:id", h.GetOrder)
		orders.PUT("/:id/status", h.UpdateOrderStatus)
		orders.PUT("/:id/logistics", h.UpdateLogistics)
	}

	// Payment callback (no auth required)
	r.POST("/orders/payment-callback", h.ConfirmPayment)
}
