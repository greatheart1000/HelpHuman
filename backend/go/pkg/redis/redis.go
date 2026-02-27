package redis

import (
	"context"
	"fmt"
	"time"

	"github.com/helpnet/backend/internal/config"
	"github.com/redis/go-redis/v9"
)

var Client *redis.Client
var ctx = context.Background()

// Initialize initializes the Redis client
func Initialize(cfg *config.RedisConfig) (*redis.Client, error) {
	client := redis.NewClient(&redis.Options{
		Addr:         cfg.GetRedisAddr(),
		Password:     cfg.Password,
		DB:           cfg.DB,
		PoolSize:     cfg.PoolSize,
		MinIdleConns: cfg.MinIdleConn,
	})

	// Test connection
	if err := client.Ping(ctx).Err(); err != nil {
		return nil, fmt.Errorf("failed to connect to redis: %w", err)
	}

	Client = client
	return client, nil
}

// GetClient returns the Redis client
func GetClient() *redis.Client {
	return Client
}

// Cache operations

// Set sets a key-value pair with expiration
func Set(key string, value interface{}, expiration time.Duration) error {
	return Client.Set(ctx, key, value, expiration).Err()
}

// Get gets a value by key
func Get(key string) (string, error) {
	return Client.Get(ctx, key).Result()
}

// Del deletes keys
func Del(keys ...string) error {
	return Client.Del(ctx, keys...).Err()
}

// Exists checks if keys exist
func Exists(keys ...string) (int64, error) {
	return Client.Exists(ctx, keys...).Result()
}

// Expire sets expiration for a key
func Expire(key string, expiration time.Duration) error {
	return Client.Expire(ctx, key, expiration).Err()
}

// TTL returns the time to live for a key
func TTL(key string) (time.Duration, error) {
	return Client.TTL(ctx, key).Result()
}

// Hash operations

// HSet sets a field in a hash
func HSet(key, field string, value interface{}) error {
	return Client.HSet(ctx, key, field, value).Err()
}

// HGet gets a field from a hash
func HGet(key, field string) (string, error) {
	return Client.HGet(ctx, key, field).Result()
}

// HGetAll gets all fields from a hash
func HGetAll(key string) (map[string]string, error) {
	return Client.HGetAll(ctx, key).Result()
}

// HDel deletes fields from a hash
func HDel(key string, fields ...string) error {
	return Client.HDel(ctx, key, fields...).Err()
}

// List operations

// LPush pushes values to the left of a list
func LPush(key string, values ...interface{}) error {
	return Client.LPush(ctx, key, values...).Err()
}

// RPop pops a value from the right of a list
func RPop(key string) (string, error) {
	return Client.RPop(ctx, key).Result()
}

// LRange gets a range of elements from a list
func LRange(key string, start, stop int64) ([]string, error) {
	return Client.LRange(ctx, key, start, stop).Result()
}

// Set operations

// SAdd adds members to a set
func SAdd(key string, members ...interface{}) error {
	return Client.SAdd(ctx, key, members...).Err()
}

// SMembers gets all members of a set
func SMembers(key string) ([]string, error) {
	return Client.SMembers(ctx, key).Result()
}

// SIsMember checks if a member is in a set
func SIsMember(key string, member interface{}) (bool, error) {
	return Client.SIsMember(ctx, key, member).Result()
}

// Sorted set operations

// ZAdd adds members to a sorted set
func ZAdd(key string, members ...redis.Z) error {
	return Client.ZAdd(ctx, key, members...).Err()
}

// ZRange gets a range of members from a sorted set by score
func ZRange(key string, start, stop int64) ([]string, error) {
	return Client.ZRange(ctx, key, start, stop).Result()
}

// ZRangeByScore gets members from a sorted set by score range
func ZRangeByScore(key string, min, max float64, offset, count int64) ([]string, error) {
	return Client.ZRangeByScore(ctx, key, &redis.ZRangeBy{
		Min:    fmt.Sprintf("%f", min),
		Max:    fmt.Sprintf("%f", max),
		Offset: offset,
		Count:  count,
	}).Result()
}

// Rate limiting

// RateLimit checks if a request should be rate limited
func RateLimit(key string, limit int, window time.Duration) (bool, error) {
	// Use Redis INCR with expiration for simple rate limiting
	current, err := Client.Incr(ctx, key).Result()
	if err != nil {
		return false, err
	}

	if current == 1 {
		// First request, set expiration
		if err := Client.Expire(ctx, key, window).Err(); err != nil {
			return false, err
		}
	}

	return current <= int64(limit), nil
}

// Cache keys
const (
	// User cache keys
	UserInfoKey = "user:info:%d"
	UserSessionKey = "user:session:%s"

	// Product cache keys
	ProductInfoKey = "product:info:%d"
	ProductListKey = "product:list:%s"

	// Rate limit keys
	RateLimitAuthKey = "ratelimit:auth:%s"
	RateLimitAPIKey = "ratelimit:api:%d"

	// Lock keys
	LockKey = "lock:%s"
)

// BuildCacheKey builds a cache key with format
func BuildCacheKey(format string, args ...interface{}) string {
	return fmt.Sprintf(format, args...)
}
