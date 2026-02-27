package services

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"time"

	"github.com/helpnet/backend/internal/models"
	"github.com/helpnet/backend/pkg/redis"
	"gorm.io/gorm"
)

// Errors
var (
	ErrConversationNotFound = errors.New("会话不存在")
	ErrNotParticipant       = errors.New("不是会话参与者")
	ErrCannotMessageSelf    = errors.New("不能给自己发消息")
	ErrUserBlocked          = errors.New("已被对方拉黑")
	ErrInvalidMessageType   = errors.New("消息类型无效")
	ErrMessageTooLong       = errors.New("消息内容过长")
)

// ChatService handles chat-related business logic
type ChatService struct {
	db *gorm.DB
}

// NewChatService creates a new chat service
func NewChatService(db *gorm.DB) *ChatService {
	return &ChatService{db: db}
}

// SendMessageInput represents message sending input
type SendMessageInput struct {
	SenderID   uint               `json:"sender_id" binding:"required"`
	ReceiverID uint               `json:"receiver_id" binding:"required"`
	MsgType    models.MessageType `json:"msg_type" binding:"required"`
	Content    string             `json:"content" binding:"required"`
	MediaURL   string             `json:"media_url"`
	Duration   int                `json:"duration"` // For voice/video in seconds
	ReplyToID  *uint              `json:"reply_to_id"` // Reply to message
}

// ConversationDetail represents conversation with details
type ConversationDetail struct {
	models.Conversation
	OtherUser   *models.User       `json:"other_user"`
	LastMessage *models.ChatMessage `json:"last_message"`
	UnreadCount int                `json:"unread_count"`
	IsMuted     bool               `json:"is_muted"`
	IsPinned    bool               `json:"is_pinned"`
}

// SendMessage sends a message
func (s *ChatService) SendMessage(ctx context.Context, input *SendMessageInput) (*models.ChatMessage, error) {
	// Validate
	if input.SenderID == input.ReceiverID {
		return nil, ErrCannotMessageSelf
	}

	if !s.isValidMessageType(input.MsgType) {
		return nil, ErrInvalidMessageType
	}

	if len(input.Content) > 5000 {
		return nil, ErrMessageTooLong
	}

	// Check if users exist and are not blocked
	// TODO: Implement block list check

	var message *models.ChatMessage
	err := s.db.Transaction(func(tx *gorm.DB) error {
		// Get or create conversation
		conversation, err := s.getOrCreateConversationTx(tx, input.SenderID, input.ReceiverID)
		if err != nil {
			return err
		}

		// Create message
		message = &models.ChatMessage{
			ConversationID: conversation.ID,
			SenderID:       input.SenderID,
			ReceiverID:     input.ReceiverID,
			MsgType:        input.MsgType,
			Content:        input.Content,
			MediaURL:       input.MediaURL,
			Duration:       input.Duration,
			IsRead:         false,
		}

		if err := tx.Create(message).Error; err != nil {
			return err
		}

		// Update conversation
		now := time.Now()
		updates := map[string]interface{}{
			"last_message_id": message.ID,
			"last_message_at": &now,
			"updated_at":      now,
		}

		// Increment unread count for receiver
		if conversation.User1ID == input.ReceiverID {
			updates["user1_unread_count"] = gorm.Expr("user1_unread_count + 1")
		} else {
			updates["user2_unread_count"] = gorm.Expr("user2_unread_count + 1")
		}

		if err := tx.Model(conversation).Updates(updates).Error; err != nil {
			return err
		}

		return nil
	})

	if err != nil {
		return nil, err
	}

	// Invalidate unread count cache
	s.invalidateUnreadCache(input.ReceiverID)

	return message, nil
}

// GetConversations gets user's conversations
func (s *ChatService) GetConversations(ctx context.Context, userID uint, page, pageSize int) ([]*models.Conversation, int64, error) {
	if page <= 0 {
		page = 1
	}
	if pageSize <= 0 || pageSize > 100 {
		pageSize = 20
	}

	// Query conversations
	query := s.db.Model(&models.Conversation{}).
		Preload("User1").
		Preload("User2").
		Preload("LastMessage").
		Where("(user1_id = ? OR user2_id = ?) AND is_active = ?", userID, userID, true)

	var total int64
	if err := query.Count(&total).Error; err != nil {
		return nil, 0, err
	}

	var conversations []*models.Conversation
	offset := (page - 1) * pageSize
	err := query.Order("last_message_at DESC").Offset(offset).Limit(pageSize).Find(&conversations).Error
	if err != nil {
		return nil, 0, err
	}

	return conversations, total, nil
}

// GetMessages gets messages from a conversation
func (s *ChatService) GetMessages(ctx context.Context, conversationID, userID uint, beforeID uint, limit int) ([]*models.ChatMessage, error) {
	// Verify participant
	var conversation models.Conversation
	err := s.db.Where("id = ? AND (user1_id = ? OR user2_id = ?)", conversationID, userID, userID).
		First(&conversation).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrConversationNotFound
		}
		return nil, err
	}

	if limit <= 0 || limit > 100 {
		limit = 20
	}

	// Query messages
	query := s.db.Model(&models.ChatMessage{}).
		Where("conversation_id = ?", conversationID).
		Where("is_deleted = ?", false)

	if beforeID > 0 {
		query = query.Where("id < ?", beforeID)
	}

	var messages []*models.ChatMessage
	err = query.Order("id DESC").Limit(limit).Find(&messages).Error
	if err != nil {
		return nil, err
	}

	return messages, nil
}

// MarkAsRead marks messages as read
func (s *ChatService) MarkAsRead(ctx context.Context, conversationID, userID uint) error {
	// Verify participant
	var conversation models.Conversation
	err := s.db.Where("id = ? AND (user1_id = ? OR user2_id = ?)", conversationID, userID, userID).
		First(&conversation).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrConversationNotFound
		}
		return err
	}

	return s.db.Transaction(func(tx *gorm.DB) error {
		// Mark messages as read
		now := time.Now()
		err := tx.Model(&models.ChatMessage{}).
			Where("conversation_id = ? AND receiver_id = ? AND is_read = ?", conversationID, userID, false).
			Updates(map[string]interface{}{
				"is_read": true,
				"read_at": &now,
			}).Error
		if err != nil {
			return err
		}

		// Reset unread count
		updates := map[string]interface{}{}
		if conversation.User1ID == userID {
			updates["user1_unread_count"] = 0
		} else {
			updates["user2_unread_count"] = 0
		}

		return tx.Model(&conversation).Updates(updates).Error
	})
}

// GetUnreadCount gets total unread count
func (s *ChatService) GetUnreadCount(ctx context.Context, userID uint) (int64, error) {
	// Try cache first
	cacheKey := fmt.Sprintf("chat:unread:%d", userID)
	cached, err := redis.Get(cacheKey)
	if err == nil && cached != "" {
		var count int64
		fmt.Sscanf(cached, "%d", &count)
		return count, nil
	}

	// Count from database
	var count int64
	err = s.db.Model(&models.ChatMessage{}).
		Where("receiver_id = ? AND is_read = ?", userID, false).
		Count(&count).Error
	if err != nil {
		return 0, err
	}

	// Cache for 1 minute
	redis.Set(cacheKey, fmt.Sprintf("%d", count), time.Minute)

	return count, nil
}

// DeleteMessage soft deletes a message (only for sender)
func (s *ChatService) DeleteMessage(ctx context.Context, messageID, userID uint) error {
	result := s.db.Model(&models.ChatMessage{}).
		Where("id = ? AND sender_id = ?", messageID, userID).
		Update("is_deleted", true)

	if result.Error != nil {
		return result.Error
	}
	if result.RowsAffected == 0 {
		return errors.New("消息不存在或无权删除")
	}

	return nil
}

// CreateOrGetConversation creates or gets existing conversation
func (s *ChatService) CreateOrGetConversation(ctx context.Context, user1ID, user2ID uint) (*models.Conversation, error) {
	return s.getOrCreateConversationTx(s.db, user1ID, user2ID)
}

// GetConversation gets conversation by ID
func (s *ChatService) GetConversation(ctx context.Context, conversationID, userID uint) (*models.Conversation, error) {
	var conversation models.Conversation
	err := s.db.Where("id = ? AND (user1_id = ? OR user2_id = ?)", conversationID, userID, userID).
		First(&conversation).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrConversationNotFound
		}
		return nil, err
	}
	return &conversation, nil
}

// MuteConversation mutes or unmutes a conversation
func (s *ChatService) MuteConversation(ctx context.Context, conversationID, userID uint, mute bool) error {
	// Verify participant
	_, err := s.GetConversation(ctx, conversationID, userID)
	if err != nil {
		return err
	}

	// Upsert participant
	return s.db.Exec(`
		INSERT INTO chat_conversation_participants (conversation_id, user_id, is_muted, created_at, updated_at)
		VALUES (?, ?, ?, NOW(), NOW())
		ON DUPLICATE KEY UPDATE is_muted = ?, updated_at = NOW()
	`, conversationID, userID, mute, mute).Error
}

// PinConversation pins or unpins a conversation
func (s *ChatService) PinConversation(ctx context.Context, conversationID, userID uint, pin bool) error {
	// Verify participant
	_, err := s.GetConversation(ctx, conversationID, userID)
	if err != nil {
		return err
	}

	// Upsert participant
	return s.db.Exec(`
		INSERT INTO chat_conversation_participants (conversation_id, user_id, is_pinned, created_at, updated_at)
		VALUES (?, ?, ?, NOW(), NOW())
		ON DUPLICATE KEY UPDATE is_pinned = ?, updated_at = NOW()
	`, conversationID, userID, pin, pin).Error
}

// GetSystemMessages gets system messages for user
func (s *ChatService) GetSystemMessages(ctx context.Context, userID uint, page, pageSize int) ([]*models.SystemMessage, int64, error) {
	if page <= 0 {
		page = 1
	}
	if pageSize <= 0 || pageSize > 100 {
		pageSize = 20
	}

	query := s.db.Model(&models.SystemMessage{}).
		Where("user_id = ? OR user_id IS NULL", userID)

	var total int64
	if err := query.Count(&total).Error; err != nil {
		return nil, 0, err
	}

	var messages []*models.SystemMessage
	offset := (page - 1) * pageSize
	err := query.Order("created_at DESC").Offset(offset).Limit(pageSize).Find(&messages).Error
	if err != nil {
		return nil, 0, err
	}

	return messages, total, nil
}

// SendSystemMessage sends a system message
func (s *ChatService) SendSystemMessage(ctx context.Context, userID *uint, title, content, msgType string, relatedType string, relatedID uint) error {
	message := models.SystemMessage{
		UserID:      userID,
		Title:       title,
		Content:     content,
		Type:        msgType,
		RelatedType: relatedType,
		RelatedID:   relatedID,
		IsRead:      false,
	}

	return s.db.Create(&message).Error
}

// CleanupOldMessages cleans up old deleted messages
func (s *ChatService) CleanupOldMessages(ctx context.Context, days int) error {
	if days <= 0 {
		days = 30
	}

	cutoff := time.Now().AddDate(0, 0, -days)

	// Delete old deleted messages
	return s.db.Where("is_deleted = ? AND updated_at < ?", true, cutoff).
		Delete(&models.ChatMessage{}).Error
}

// Private helper methods

func (s *ChatService) getOrCreateConversationTx(tx *gorm.DB, user1ID, user2ID uint) (*models.Conversation, error) {
	// Ensure user1ID < user2ID for consistency
	if user1ID > user2ID {
		user1ID, user2ID = user2ID, user1ID
	}

	var conversation models.Conversation
	err := tx.Where("user1_id = ? AND user2_id = ?", user1ID, user2ID).First(&conversation).Error

	if err == nil {
		return &conversation, nil
	}

	if !errors.Is(err, gorm.ErrRecordNotFound) {
		return nil, err
	}

	// Create new conversation
	conversation = models.Conversation{
		User1ID:          user1ID,
		User2ID:          user2ID,
		IsActive:         true,
		User1UnreadCount: 0,
		User2UnreadCount: 0,
	}

	if err := tx.Create(&conversation).Error; err != nil {
		return nil, err
	}

	// Create participants
	participants := []models.ConversationParticipant{
		{ConversationID: conversation.ID, UserID: user1ID},
		{ConversationID: conversation.ID, UserID: user2ID},
	}
	for _, p := range participants {
		tx.Create(&p)
	}

	return &conversation, nil
}

func (s *ChatService) isValidMessageType(msgType models.MessageType) bool {
	validTypes := map[models.MessageType]bool{
		models.MessageTypeText:   true,
		models.MessageTypeImage:  true,
		models.MessageTypeVoice:  true,
		models.MessageTypeVideo:  true,
		models.MessageTypeSystem: true,
	}
	return validTypes[msgType]
}

func (s *ChatService) invalidateUnreadCache(userID uint) {
	cacheKey := fmt.Sprintf("chat:unread:%d", userID)
	redis.Del(cacheKey)
}

// NotifyUser sends real-time notification to user
// This would integrate with WebSocket in production
func (s *ChatService) NotifyUser(userID uint, message *models.ChatMessage) {
	// TODO: Implement WebSocket notification
	// For now, just log
	messageJSON, _ := json.Marshal(message)
	fmt.Printf("[WebSocket] Notify user %d: %s\n", userID, string(messageJSON))
}

// GetOnlineStatus gets user online status
func (s *ChatService) GetOnlineStatus(userID uint) (bool, error) {
	// Check Redis for online status
	key := fmt.Sprintf("user:online:%d", userID)
	exists, err := redis.Exists(key)
	if err != nil {
		return false, err
	}
	return exists > 0, nil
}

// SetOnlineStatus sets user online status
func (s *ChatService) SetOnlineStatus(userID uint, online bool) error {
	key := fmt.Sprintf("user:online:%d", userID)
	if online {
		return redis.Set(key, "1", 5*time.Minute)
	}
	return redis.Del(key)
}
