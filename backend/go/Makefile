.PHONY: all build run test clean deps lint

# Variables
APP_NAME=helpnet-backend
CMD_DIR=./cmd/server
BUILD_DIR=./build
GO_FILES=$(shell find . -name '*.go' -type f)

# Build settings
BUILD_FLAGS=-ldflags="-s -w"
GO=go

all: deps build

## deps: Install dependencies
deps:
	@echo "Installing dependencies..."
	$(GO) mod download
	$(GO) mod tidy

## build: Build the application
build:
	@echo "Building $(APP_NAME)..."
	@mkdir -p $(BUILD_DIR)
	$(GO) build $(BUILD_FLAGS) -o $(BUILD_DIR)/$(APP_NAME) $(CMD_DIR)/main.go
	@echo "Build complete: $(BUILD_DIR)/$(APP_NAME)"

## run: Run the application
run:
	@echo "Running $(APP_NAME)..."
	$(GO) run $(CMD_DIR)/main.go

## test: Run tests
test:
	@echo "Running tests..."
	$(GO) test -v -cover -race ./...

## test-cover: Run tests with coverage
test-cover:
	@echo "Running tests with coverage..."
	$(GO) test -v -coverprofile=coverage.out ./...
	$(GO) tool cover -html=coverage.out -o coverage.html
	@echo "Coverage report: coverage.html"

## lint: Run linter
lint:
	@echo "Running linter..."
	golangci-lint run ./...

## fmt: Format code
fmt:
	@echo "Formatting code..."
	$(GO) fmt ./...
	$(GO) mod tidy

## clean: Clean build files
clean:
	@echo "Cleaning..."
	rm -rf $(BUILD_DIR)
	rm -f coverage.out coverage.html

## docker-build: Build Docker image
docker-build:
	@echo "Building Docker image..."
	docker build -t helpnet-backend:latest .

## docker-run: Run Docker container
docker-run:
	@echo "Running Docker container..."
	docker run -p 8080:8080 --env-file .env helpnet-backend:latest

## migrate: Run database migrations
migrate:
	@echo "Running migrations..."
	$(GO) run $(CMD_DIR)/main.go migrate

## help: Show this help
help:
	@echo "Usage: make [target]"
	@echo ""
	@echo "Available targets:"
	@sed -n 's/^##//p' $(MAKEFILE_LIST) | column -t -s ':' | sed -e 's/^/ /'
