package handlers

import (
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
	"github.com/helpnet/backend/internal/middleware"
	"github.com/helpnet/backend/internal/models"
	"github.com/helpnet/backend/internal/services"
)

type ChatHandler struct {
	chatService *services.ChatService
}

func NewChatHandler(chatService *services.ChatService) *ChatHandler {
	return &ChatHandler{
		chatService: chatService,
	}
}

// SendMessage handles sending a message
// @Summary Send message
// @Description Send a message to another user
// @Tags chat
// @Accept json
// @Produce json
// @Security Bearer
// @Param input body services.SendMessageInput true "Message data"
// @Success 200 {object} middleware.Response
// @Router /messages [post]
func (h *ChatHandler) SendMessage(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	var input services.SendMessageInput
	if err := c.ShouldBindJSON(&input); err != nil {
		middleware.ValidationErrorResponse(c, err.Error())
		return
	}

	input.SenderID = userID

	message, err := h.chatService.SendMessage(c.Request.Context(), &input)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"message_id":      message.ID,
		"conversation_id": message.ConversationID,
	})
}

// GetConversations handles getting conversation list
// @Summary Get conversations
// @Description Get list of user's conversations
// @Tags chat
// @Accept json
// @Produce json
// @Security Bearer
// @Param page query int false "Page number" default(1)
// @Param page_size query int false "Page size" default(20)
// @Success 200 {object} middleware.Response
// @Router /conversations [get]
func (h *ChatHandler) GetConversations(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	page, _ := strconv.Atoi(c.DefaultQuery("page", "1"))
	pageSize, _ := strconv.Atoi(c.DefaultQuery("page_size", "20"))

	conversations, total, err := h.chatService.GetConversations(c.Request.Context(), userID, page, pageSize)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	// Format response
	items := make([]gin.H, 0, len(conversations))
	for _, conv := range conversations {
		var otherUser *models.User
		if conv.User1ID == userID {
			otherUser = &conv.User2
		} else {
			otherUser = &conv.User1
		}

		var unreadCount int
		if conv.User1ID == userID {
			unreadCount = conv.User1UnreadCount
		} else {
			unreadCount = conv.User2UnreadCount
		}

		item := gin.H{
			"conversation_id": conv.ID,
			"user": gin.H{
				"id":       otherUser.ID,
				"nickname": otherUser.Nickname,
				"avatar":   otherUser.Avatar,
			},
			"last_message": gin.H{
				"content":    getLastMessageContent(conv.LastMessage),
				"created_at": conv.LastMessageAt,
			},
			"unread_count": unreadCount,
		}
		items = append(items, item)
	}

	middleware.SuccessResponse(c, gin.H{
		"total":     total,
		"page":      page,
		"page_size": pageSize,
		"items":     items,
	})
}

// GetMessages handles getting messages from a conversation
// @Summary Get messages
// @Description Get historical messages from a conversation
// @Tags chat
// @Accept json
// @Produce json
// @Security Bearer
// @Param conversation_id path int true "Conversation ID"
// @Param before_id query int false "Get messages before this ID"
// @Param limit query int false "Number of messages" default(20)
// @Success 200 {object} middleware.Response
// @Router /messages/{conversation_id} [get]
func (h *ChatHandler) GetMessages(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	idStr := c.Param("conversation_id")
	conversationID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid conversation ID")
		return
	}

	beforeID, _ := strconv.ParseUint(c.Query("before_id"), 10, 32)
	limit, _ := strconv.Atoi(c.DefaultQuery("limit", "20"))

	messages, err := h.chatService.GetMessages(c.Request.Context(), uint(conversationID), userID, uint(beforeID), limit)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	hasMore := len(messages) == limit

	middleware.SuccessResponse(c, gin.H{
		"messages": messages,
		"has_more": hasMore,
	})
}

// MarkAsRead handles marking messages as read
// @Summary Mark as read
// @Description Mark all messages in a conversation as read
// @Tags chat
// @Accept json
// @Produce json
// @Security Bearer
// @Param conversation_id path int true "Conversation ID"
// @Success 200 {object} middleware.Response
// @Router /conversations/{conversation_id}/read [put]
func (h *ChatHandler) MarkAsRead(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	idStr := c.Param("conversation_id")
	conversationID, err := strconv.ParseUint(idStr, 10, 32)
	if err != nil {
		middleware.ValidationErrorResponse(c, "Invalid conversation ID")
		return
	}

	if err := h.chatService.MarkAsRead(c.Request.Context(), uint(conversationID), userID); err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessMessage(c, "已标记为已读")
}

// GetUnreadCount handles getting unread message count
// @Summary Get unread count
// @Description Get total unread message count for current user
// @Tags chat
// @Accept json
// @Produce json
// @Security Bearer
// @Success 200 {object} middleware.Response
// @Router /messages/unread-count [get]
func (h *ChatHandler) GetUnreadCount(c *gin.Context) {
	userID, _ := middleware.GetUserID(c)

	count, err := h.chatService.GetUnreadCount(c.Request.Context(), userID)
	if err != nil {
		middleware.ErrorResponse(c, 50000, err.Error())
		return
	}

	middleware.SuccessResponse(c, gin.H{
		"unread_count": count,
	})
}

// RegisterRoutes registers chat routes
func (h *ChatHandler) RegisterRoutes(r *gin.RouterGroup) {
	chat := r.Group("/chat")
	chat.Use(middleware.AuthMiddleware())
	{
		chat.POST("/messages", h.SendMessage)
		chat.GET("/conversations", h.GetConversations)
		chat.GET("/messages/:conversation_id", h.GetMessages)
		chat.PUT("/conversations/:conversation_id/read", h.MarkAsRead)
		chat.GET("/messages/unread-count", h.GetUnreadCount)
	}
}

func getLastMessageContent(message *models.ChatMessage) string {
	if message == nil {
		return ""
	}

	switch message.MsgType {
	case models.MessageTypeImage:
		return "[图片]"
	case models.MessageTypeVoice:
		return "[语音]"
	case models.MessageTypeVideo:
		return "[视频]"
	default:
		return message.Content
	}
}
