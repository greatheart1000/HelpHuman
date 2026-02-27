package services

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"sort"
	"strings"
	"time"

	"github.com/helpnet/backend/internal/config"
	"github.com/helpnet/backend/internal/models"
	"github.com/helpnet/backend/pkg/redis"
	"gorm.io/gorm"
)

// Errors
var (
	ErrProductNotFound    = errors.New("商品不存在")
	ErrProductNotOwner    = errors.New("无权操作此商品")
	ErrProductNotApproved = errors.New("商品未审核通过")
	ErrProductOutOfStock  = errors.New("商品库存不足")
	ErrInvalidPrice       = errors.New("价格无效")
	ErrInvalidImages      = errors.New("图片数量无效")
)

// ProductService handles product-related business logic
type ProductService struct {
	db      *gorm.DB
	aiCfg   *config.AIConfig
	httpCli *http.Client
}

// NewProductService creates a new product service
func NewProductService(db *gorm.DB, aiCfg *config.AIConfig) *ProductService {
	if aiCfg == nil {
		aiCfg = &config.AIConfig{}
	}
	return &ProductService{
		db:    db,
		aiCfg: aiCfg,
		httpCli: &http.Client{
			Timeout: 30 * time.Second,
		},
	}
}

// CreateProductInput represents product creation input
type CreateProductInput struct {
	SellerID       uint     `json:"seller_id" binding:"required"`
	CategoryID     int      `json:"category_id" binding:"required"`
	Title          string   `json:"title" binding:"required,min=2,max=100"`
	Description    string   `json:"description" binding:"required,min=10,max=2000"`
	Story          string   `json:"story"`
	Images         []string `json:"images" binding:"required,min=1,max=9"`
	VideoURL       string   `json:"video_url"`
	Price          float64  `json:"price" binding:"required,gt=0"`
	OriginalPrice  float64  `json:"original_price"`
	Stock          int      `json:"stock" binding:"required,min=0"`
	Unit           string   `json:"unit"`
	OriginProvince string   `json:"origin_province" binding:"required"`
	OriginCity     string   `json:"origin_city" binding:"required"`
	OriginAddress  string   `json:"origin_address"`
	Latitude       float64  `json:"latitude"`
	Longitude      float64  `json:"longitude"`
	GenerateAI     bool     `json:"generate_ai"` // Whether to generate AI copy
}

// ListProductsInput represents product list query input
type ListProductsInput struct {
	Page       int     `form:"page" binding:"min=1"`
	PageSize   int     `form:"page_size" binding:"min=1,max=100"`
	CategoryID int     `form:"category_id"`
	Province   string  `form:"province"`
	City       string  `form:"city"`
	Keyword    string  `form:"keyword"`
	SortBy     string  `form:"sort_by"` // price_asc, price_desc, distance, hot, newest
	MinPrice   float64 `form:"min_price"`
	MaxPrice   float64 `form:"max_price"`
	SellerID   uint    `form:"seller_id"`
	Status     string  `form:"status"`
	Latitude   float64 `form:"latitude"`
	Longitude  float64 `form:"longitude"`
}

// AICopyResult represents AI-generated copy result
type AICopyResult struct {
	Title       string   `json:"title"`
	Description string   `json:"description"`
	Story       string   `json:"story"`
	Tags        []string `json:"tags"`
	Highlights  []string `json:"highlights"`
}

// PriceSuggestion represents price suggestion result
type PriceSuggestion struct {
	SuggestedPrice float64 `json:"suggested_price"`
	MinPrice       float64 `json:"min_price"`
	MaxPrice       float64 `json:"max_price"`
	AvgPrice       float64 `json:"avg_price"`
	SampleCount    int     `json:"sample_count"`
}

// CreateProduct creates a new product
func (s *ProductService) CreateProduct(ctx context.Context, input *CreateProductInput) (*models.Product, error) {
	// Validate images
	if len(input.Images) == 0 || len(input.Images) > 9 {
		return nil, ErrInvalidImages
	}

	// Validate price
	if input.Price <= 0 {
		return nil, ErrInvalidPrice
	}

	// Set default unit
	unit := input.Unit
	if unit == "" {
		unit = "斤"
	}

	// Marshal images to JSON
	imagesJSON, _ := json.Marshal(input.Images)

	product := models.Product{
		SellerID:       input.SellerID,
		CategoryID:     input.CategoryID,
		Title:          input.Title,
		Description:    input.Description,
		Story:          input.Story,
		Images:         models.JSON(imagesJSON),
		VideoURL:       input.VideoURL,
		Price:          input.Price,
		OriginalPrice:  input.OriginalPrice,
		Stock:          input.Stock,
		Unit:           unit,
		OriginProvince: input.OriginProvince,
		OriginCity:     input.OriginCity,
		OriginAddress:  input.OriginAddress,
		Latitude:       input.Latitude,
		Longitude:      input.Longitude,
		Status:         models.ProductStatusPending,
	}

	// Generate AI copy if requested
	if input.GenerateAI && s.aiCfg != nil && s.aiCfg.BaseURL != "" {
		aiCopy, err := s.callAIService(ctx, input)
		if err == nil && aiCopy != nil {
			aiCopyJSON, _ := json.Marshal(aiCopy)
			product.AIGeneratedCopy = models.JSON(aiCopyJSON)
		}
	}

	err := s.db.Create(&product).Error
	if err != nil {
		return nil, err
	}

	// Invalidate product list cache
	s.invalidateProductListCache()

	return &product, nil
}

// GetProductByID gets product by ID
func (s *ProductService) GetProductByID(ctx context.Context, productID uint) (*models.Product, error) {
	var product models.Product
	err := s.db.Preload("Seller").Preload("Category").
		Where("id = ?", productID).
		First(&product).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrProductNotFound
		}
		return nil, err
	}
	return &product, nil
}

// GetProductByIDForUpdate gets product with lock for update
func (s *ProductService) GetProductByIDForUpdate(ctx context.Context, productID uint) (*models.Product, error) {
	var product models.Product
	err := s.db.Set("gorm:query_option", "FOR UPDATE").
		Preload("Seller").
		Where("id = ?", productID).
		First(&product).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrProductNotFound
		}
		return nil, err
	}
	return &product, nil
}

// ListProducts lists products with filters
func (s *ProductService) ListProducts(ctx context.Context, input *ListProductsInput) ([]*models.Product, int64, error) {
	// Set defaults
	if input.Page <= 0 {
		input.Page = 1
	}
	if input.PageSize <= 0 || input.PageSize > 100 {
		input.PageSize = 20
	}

	// Build query
	query := s.db.Model(&models.Product{}).Preload("Seller").Preload("Category")

	// Apply filters
	query = s.applyFilters(query, input)

	// Count total
	var total int64
	if err := query.Count(&total).Error; err != nil {
		return nil, 0, err
	}

	// Apply sorting
	query = s.applySorting(query, input)

	// Get paginated results
	var products []*models.Product
	offset := (input.Page - 1) * input.PageSize
	err := query.Offset(offset).Limit(input.PageSize).Find(&products).Error
	if err != nil {
		return nil, 0, err
	}

	return products, total, nil
}

// UpdateProduct updates product
func (s *ProductService) UpdateProduct(ctx context.Context, productID, sellerID uint, updates map[string]interface{}) error {
	// Verify ownership
	var product models.Product
	err := s.db.Where("id = ?", productID).First(&product).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrProductNotFound
		}
		return err
	}

	if product.SellerID != sellerID {
		return ErrProductNotOwner
	}

	// Filter allowed fields
	allowedFields := map[string]bool{
		"title":           true,
		"description":     true,
		"story":           true,
		"images":          true,
		"video_url":       true,
		"price":           true,
		"original_price":  true,
		"stock":           true,
		"unit":            true,
		"origin_province": true,
		"origin_city":     true,
		"origin_address":  true,
		"latitude":        true,
		"longitude":       true,
		"category_id":     true,
	}

	filteredUpdates := make(map[string]interface{})
	for key, value := range updates {
		if allowedFields[key] {
			filteredUpdates[key] = value
		}
	}

	if len(filteredUpdates) == 0 {
		return nil
	}

	// Reset status to pending if content changed
	contentFields := []string{"title", "description", "images", "price"}
	for _, field := range contentFields {
		if _, exists := filteredUpdates[field]; exists {
			filteredUpdates["status"] = models.ProductStatusPending
			break
		}
	}

	err = s.db.Model(&product).Updates(filteredUpdates).Error
	if err != nil {
		return err
	}

	// Invalidate cache
	s.invalidateProductCache(productID)

	return nil
}

// DeleteProduct soft deletes product
func (s *ProductService) DeleteProduct(ctx context.Context, productID, sellerID uint) error {
	result := s.db.Where("id = ? AND seller_id = ?", productID, sellerID).Delete(&models.Product{})
	if result.Error != nil {
		return result.Error
	}
	if result.RowsAffected == 0 {
		return ErrProductNotFound
	}

	// Invalidate cache
	s.invalidateProductCache(productID)
	s.invalidateProductListCache()

	return nil
}

// GetProductCategories gets all active product categories
func (s *ProductService) GetProductCategories(ctx context.Context) ([]*models.ProductCategory, error) {
	var categories []*models.ProductCategory
	err := s.db.Where("is_active = ?", true).
		Order("sort_order ASC, id ASC").
		Find(&categories).Error
	return categories, err
}

// GenerateAICopy generates AI marketing copy for product
func (s *ProductService) GenerateAICopy(ctx context.Context, productID uint) (*AICopyResult, error) {
	product, err := s.GetProductByID(ctx, productID)
	if err != nil {
		return nil, err
	}

	// Call AI service
	result, err := s.callAIService(ctx, &CreateProductInput{
		Title:          product.Title,
		Description:    product.Description,
		Story:          product.Story,
		OriginProvince: product.OriginProvince,
		OriginCity:     product.OriginCity,
		CategoryID:     product.CategoryID,
	})
	if err != nil {
		return nil, err
	}

	// Save to product
	aiCopyJSON, _ := json.Marshal(result)
	s.db.Model(&product).Update("ai_generated_copy", models.JSON(aiCopyJSON))

	return result, nil
}

// SuggestPrice suggests price based on similar products
func (s *ProductService) SuggestPrice(ctx context.Context, categoryID int, province, city string) (*PriceSuggestion, error) {
	query := s.db.Model(&models.Product{}).
		Where("category_id = ? AND status = ?", categoryID, models.ProductStatusApproved)

	if province != "" {
		query = query.Where("origin_province = ?", province)
	}
	if city != "" {
		query = query.Where("origin_city = ?", city)
	}

	var prices []float64
	query.Pluck("price", &prices)

	if len(prices) == 0 {
		return &PriceSuggestion{
			SuggestedPrice: 0,
			SampleCount:    0,
		}, nil
	}

	sort.Float64s(prices)

	min := prices[0]
	max := prices[len(prices)-1]

	var sum float64
	for _, p := range prices {
		sum += p
	}
	avg := sum / float64(len(prices))

	// Suggest median or slightly below average
	suggested := prices[len(prices)/2]
	if len(prices)%2 == 0 {
		suggested = (prices[len(prices)/2-1] + prices[len(prices)/2]) / 2
	}

	return &PriceSuggestion{
		SuggestedPrice: suggested,
		MinPrice:       min,
		MaxPrice:       max,
		AvgPrice:       avg,
		SampleCount:    len(prices),
	}, nil
}

// UpdateStock updates product stock
func (s *ProductService) UpdateStock(ctx context.Context, productID uint, quantity int, isDecrease bool) error {
	expr := gorm.Expr("stock + ?", quantity)
	if isDecrease {
		expr = gorm.Expr("stock - ?", quantity)
	}

	result := s.db.Model(&models.Product{}).
		Where("id = ?", productID).
		Update("stock", expr)

	if result.Error != nil {
		return result.Error
	}

	if result.RowsAffected == 0 {
		return ErrProductNotFound
	}

	return nil
}

// IncrementViewCount increments product view count
func (s *ProductService) IncrementViewCount(ctx context.Context, productID uint) error {
	return s.db.Model(&models.Product{}).
		Where("id = ?", productID).
		UpdateColumn("view_count", gorm.Expr("view_count + 1")).Error
}

// IncrementFavoriteCount increments or decrements favorite count
func (s *ProductService) IncrementFavoriteCount(ctx context.Context, productID uint, isIncrease bool) error {
	expr := gorm.Expr("fav_count + 1")
	if !isIncrease {
		expr = gorm.Expr("GREATEST(fav_count - 1, 0)")
	}

	return s.db.Model(&models.Product{}).
		Where("id = ?", productID).
		UpdateColumn("fav_count", expr).Error
}

// SearchProducts searches products by keyword
func (s *ProductService) SearchProducts(ctx context.Context, keyword string, page, pageSize int) ([]*models.Product, int64, error) {
	if page <= 0 {
		page = 1
	}
	if pageSize <= 0 || pageSize > 100 {
		pageSize = 20
	}

	query := s.db.Model(&models.Product{}).
		Preload("Seller").
		Where("status = ?", models.ProductStatusApproved)

	// Search in title and description
	keywords := strings.Fields(keyword)
	for _, kw := range keywords {
		query = query.Where("title LIKE ? OR description LIKE ? OR origin_province LIKE ? OR origin_city LIKE ?",
			"%"+kw+"%", "%"+kw+"%", "%"+kw+"%", "%"+kw+"%")
	}

	var total int64
	query.Count(&total)

	var products []*models.Product
	offset := (page - 1) * pageSize
	err := query.Order("view_count DESC, created_at DESC").
		Offset(offset).Limit(pageSize).
		Find(&products).Error

	return products, total, err
}

// GetHotProducts gets hot products
func (s *ProductService) GetHotProducts(ctx context.Context, limit int) ([]*models.Product, error) {
	if limit <= 0 {
		limit = 10
	}

	var products []*models.Product
	err := s.db.Model(&models.Product{}).
		Preload("Seller").
		Where("status = ?", models.ProductStatusApproved).
		Order("view_count DESC, sold_count DESC").
		Limit(limit).
		Find(&products).Error

	return products, err
}

// GetNearbyProducts gets products near a location
func (s *ProductService) GetNearbyProducts(ctx context.Context, lat, lng, radius float64, page, pageSize int) ([]*models.Product, int64, error) {
	if page <= 0 {
		page = 1
	}
	if pageSize <= 0 || pageSize > 100 {
		pageSize = 20
	}

	// Simple bounding box calculation (approximate)
	// 1 degree is approximately 111km
	latDelta := radius / 111.0
	lngDelta := radius / (111.0 * cos(lat))

	query := s.db.Model(&models.Product{}).
		Preload("Seller").
		Where("status = ?", models.ProductStatusApproved).
		Where("latitude BETWEEN ? AND ?", lat-latDelta, lat+latDelta).
		Where("longitude BETWEEN ? AND ?", lng-lngDelta, lng+lngDelta)

	var total int64
	query.Count(&total)

	var products []*models.Product
	offset := (page - 1) * pageSize
	err := query.Order("created_at DESC").
		Offset(offset).Limit(pageSize).
		Find(&products).Error

	return products, total, err
}

// Private helper methods

func (s *ProductService) applyFilters(query *gorm.DB, input *ListProductsInput) *gorm.DB {
	// Default status filter for public listing
	if input.Status == "" {
		if input.SellerID == 0 {
			query = query.Where("status = ?", models.ProductStatusApproved)
		}
	} else {
		query = query.Where("status = ?", input.Status)
	}

	if input.CategoryID > 0 {
		query = query.Where("category_id = ?", input.CategoryID)
	}
	if input.Province != "" {
		query = query.Where("origin_province = ?", input.Province)
	}
	if input.City != "" {
		query = query.Where("origin_city = ?", input.City)
	}
	if input.Keyword != "" {
		keyword := "%" + input.Keyword + "%"
		query = query.Where("title LIKE ? OR description LIKE ?", keyword, keyword)
	}
	if input.MinPrice > 0 {
		query = query.Where("price >= ?", input.MinPrice)
	}
	if input.MaxPrice > 0 {
		query = query.Where("price <= ?", input.MaxPrice)
	}
	if input.SellerID > 0 {
		query = query.Where("seller_id = ?", input.SellerID)
	}

	return query
}

func (s *ProductService) applySorting(query *gorm.DB, input *ListProductsInput) *gorm.DB {
	switch input.SortBy {
	case "price_asc":
		query = query.Order("price ASC")
	case "price_desc":
		query = query.Order("price DESC")
	case "hot":
		query = query.Order("view_count DESC, sold_count DESC")
	case "newest":
		query = query.Order("created_at DESC")
	default:
		query = query.Order("created_at DESC")
	}
	return query
}

func (s *ProductService) callAIService(ctx context.Context, input *CreateProductInput) (*AICopyResult, error) {
	if s.aiCfg == nil || s.aiCfg.BaseURL == "" {
		return nil, errors.New("AI service not configured")
	}

	// Prepare request
	reqBody := map[string]interface{}{
		"title":           input.Title,
		"description":     input.Description,
		"story":           input.Story,
		"origin_province": input.OriginProvince,
		"origin_city":     input.OriginCity,
		"category_id":     input.CategoryID,
	}

	bodyBytes, _ := json.Marshal(reqBody)
	req, err := http.NewRequestWithContext(ctx, "POST", s.aiCfg.BaseURL+"/generate-copy", bytes.NewReader(bodyBytes))
	if err != nil {
		return nil, err
	}

	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("Authorization", "Bearer "+s.aiCfg.APIKey)

	// Send request
	resp, err := s.httpCli.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("AI service returned status %d", resp.StatusCode)
	}

	// Parse response
	var result AICopyResult
	respBody, err := io.ReadAll(resp.Body)
	if err != nil {
		return nil, err
	}

	if err := json.Unmarshal(respBody, &result); err != nil {
		return nil, err
	}

	return &result, nil
}

func (s *ProductService) invalidateProductCache(productID uint) {
	cacheKey := fmt.Sprintf(redis.ProductInfoKey, productID)
	redis.Del(cacheKey)
}

func (s *ProductService) invalidateProductListCache() {
	// Delete all product list cache keys
	// In production, you might use Redis SCAN to find matching keys
}

// Simple cosine approximation for latitude
func cos(deg float64) float64 {
	rad := deg * 3.14159265359 / 180
	return 1 - rad*rad/2 + rad*rad*rad*rad/24
}
