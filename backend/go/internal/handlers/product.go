package handlers

import (
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
	"github.com/helpnet/backend/internal/middleware"
	"github.com/helpnet/backend/internal/services"
)

type ProductHandler struct {
	productService *services.ProductService
}

func NewProductHandler(productService *services.ProductService) *ProductHandler {
	return &ProductHandler{
		productService: productService,
	}
}

// CreateProduct handles creating a new product
// @Summary Create product
// @Description Create a new agricultural product with AI assistance
// @Tags products
// @Accept json
// @Produce json
// @Security Bearer
// @Param input body services.CreateProductInput true "Product data"
// @Success 200 {object} middleware.Response
// @Router /products [post]
func (h *ProductHandler) CreateProduct(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	var input services.CreateProductInput
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	input.SellerID = userID

	product, err := h.productService.CreateProduct(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"product_id": product.ID,
		"status":     product.Status,
	})
}

// ListProducts handles listing products with filters
// @Summary List products
// @Description Get paginated list of products with filters
// @Tags products
// @Accept json
// @Produce json
// @Param page query int false "Page number" default(1)
// @Param page_size query int false "Page size" default(20)
// @Param category_id query int false "Category ID"
// @Param province query string false "Province"
// @Param city query string false "City"
// @Param keyword query string false "Search keyword"
// @Param sort_by query string false "Sort by" Enums(price_asc, price_desc, distance, hot)
// @Param min_price query number false "Minimum price"
// @Param max_price query number false "Maximum price"
// @Success 200 {object} middleware.Response
// @Router /products [get]
func (h *ProductHandler) ListProducts(c *gin.Context) {
	var input services.ListProductsInput
	if err := c.ShouldBindQuery(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	products, total, err := h.productService.ListProducts(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessPaginatedResponse(c, total, input.Page, input.PageSize, products)
}

// GetProduct handles getting a product by ID
// @Summary Get product details
// @Description Get detailed information about a product
// @Tags products
// @Accept json
// @Produce json
// @Param id path int true "Product ID"
// @Success 200 {object} middleware.Response
// @Router /products/{id} [get]
func (h *ProductHandler) GetProduct(c *gin.Context) {
	idStr := c.Param("id")
	productID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid product ID")
		return
	}

	product, err := h.productService.GetProductByID(c.Request.Context(), uint(productID))
	if err != nil {
		middleware.ErrorResponse(c, 10004, err.Error())
		return
	}

	middleware.SuccessResponse(c, product)
}

// UpdateProduct handles updating a product
// @Summary Update product
// @Description Update product information (only for pending products)
// @Tags products
// @Accept json
// @Produce json
// @Security Bearer
// @Param id path int true "Product ID"
// @Param input body map[string]interface{} true "Product updates"
// @Success 200 {object} middleware.Response
// @Router /products/{id} [put]
func (h *ProductHandler) UpdateProduct(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	idStr := c.Param("id")
	productID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid product ID")
		return
	}

	var updates map[string]interface{}
	if err := c.ShouldBindJSON(&updates); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	if err := h.productService.UpdateProduct(c.Request.Context(), uint(productID), userID, updates); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "更新成功")
}

// DeleteProduct handles deleting a product
// @Summary Delete product
// @Description Soft delete a product (only for seller)
// @Tags products
// @Accept json
// @Produce json
// @Security Bearer
// @Param id path int true "Product ID"
// @Success 200 {object} middleware.Response
// @Router /products/{id} [delete]
func (h *ProductHandler) DeleteProduct(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	idStr := c.Param("id")
	productID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid product ID")
		return
	}

	if err := h.productService.DeleteProduct(c.Request.Context(), uint(productID), userID); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "删除成功")
}

// GetCategories handles getting product categories
// @Summary Get product categories
// @Description Get list of product categories
// @Tags products
// @Accept json
// @Produce json
// @Success 200 {object} middleware.Response
// @Router /products/categories [get]
func (h *ProductHandler) GetCategories(c *gin.Context) {
	categories, err := h.productService.GetProductCategories(c.Request.Context())
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessResponse(c, categories)
}

// GetMyProducts handles getting current user's products
// @Summary Get my products
// @Description Get list of current user's products
// @Tags products
// @Accept json
// @Produce json
// @Security Bearer
// @Param status query string false "Filter by status"
// @Param page query int false "Page number" default(1)
// @Param page_size query int false "Page size" default(20)
// @Success 200 {object} middleware.Response
// @Router /products/my [get]
func (h *ProductHandler) GetMyProducts(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	var input services.ListProductsInput
	if err := c.ShouldBindQuery(&input); err != nil {
		input.Page = 1
		input.PageSize = 20
	}

	input.SellerID = userID

	products, total, err := h.productService.ListProducts(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessPaginatedResponse(c, total, input.Page, input.PageSize, products)
}

// RegisterRoutes registers product routes
func (h *ProductHandler) RegisterRoutes(r *gin.RouterGroup) {
	products := r.Group("/products")
	{
		products.GET("", h.ListProducts)
		products.GET("/categories", h.GetCategories)

		// Authenticated routes
		auth := products.Group("")
		auth.Use(middleware.AuthMiddleware())
		{
			auth.POST("", h.CreateProduct)
			auth.GET("/my", h.GetMyProducts)
			auth.GET("/:id", h.GetProduct)
			auth.PUT("/:id", h.UpdateProduct)
			auth.DELETE("/:id", h.DeleteProduct)
		}

		// Public product detail (optional auth)
		products.GET("/:id", middleware.OptionalAuthMiddleware(), h.GetProduct)
	}
}
