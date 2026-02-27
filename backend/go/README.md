# HelpNet Backend API

Go-based RESTful API server for HelpNet platform built with Gin framework.

## Features

- **User Authentication**: JWT-based auth with SMS verification
- **Product Management**: Agricultural product listings with AI assistance
- **Order Processing**: Complete order lifecycle with payment integration
- **Job Matching**: Job postings and resume management
- **Real-time Messaging**: IM system with WebSocket support
- **Rate Limiting**: Redis-based rate limiting
- **Caching**: Redis caching for improved performance

## Tech Stack

- **Framework**: Gin Web Framework
- **ORM**: GORM
- **Database**: MySQL 8.0
- **Cache**: Redis 7
- **Auth**: JWT (golang-jwt/jwt)
- **Logging**: Uber Zap
- **Config**: Viper

## Project Structure

```
backend/go/
├── cmd/
│   └── server/
│       └── main.go          # Application entry point
├── internal/
│   ├── config/              # Configuration management
│   ├── database/            # Database connection
│   ├── handlers/            # HTTP request handlers
│   ├── middleware/          # Gin middleware
│   ├── models/              # Data models
│   └── services/            # Business logic
├── pkg/                     # Reusable packages
│   ├── jwt/                 # JWT utilities
│   ├── redis/               # Redis client
│   ├── kafka/               # Kafka producer/consumer
│   └── logger/              # Logging utilities
├── config/
│   └── config.yaml          # Configuration file
├── Makefile                 # Build automation
├── Dockerfile              # Docker image
└── docker-compose.yml      # Docker Compose setup
```

## Quick Start

### Prerequisites

- Go 1.21 or higher
- MySQL 8.0
- Redis 7
- Docker (optional)

### Local Development

1. **Clone the repository**
   ```bash
   cd backend/go
   ```

2. **Install dependencies**
   ```bash
   make deps
   ```

3. **Configure environment**
   ```bash
   cp config/config.yaml.example config/config.yaml
   # Edit config/config.yaml with your settings
   ```

4. **Run database migrations**
   ```bash
   make migrate
   ```

5. **Start the server**
   ```bash
   make run
   ```

The API will be available at `http://localhost:8080`

### Docker Deployment

```bash
# Start all services
docker-compose -f docker-compose.backend.yml up -d

# View logs
docker-compose -f docker-compose.backend.yml logs -f backend

# Stop services
docker-compose -f docker-compose.backend.yml down
```

## API Endpoints

### Authentication
- `POST /v1/auth/register` - User registration
- `POST /v1/auth/login` - User login
- `POST /v1/auth/logout` - User logout

### User
- `GET /v1/user/profile` - Get user profile
- `PUT /v1/user/profile` - Update profile
- `POST /v1/user/verify` - Identity verification

### Products
- `GET /v1/products` - List products
- `POST /v1/products` - Create product
- `GET /v1/products/:id` - Product details
- `PUT /v1/products/:id` - Update product
- `DELETE /v1/products/:id` - Delete product

### Orders
- `GET /v1/orders` - List orders
- `POST /v1/orders` - Create order
- `GET /v1/orders/:id` - Order details
- `PUT /v1/orders/:id/status` - Update status

### Jobs
- `GET /v1/jobs` - List jobs
- `POST /v1/jobs` - Create job posting
- `GET /v1/jobs/:id` - Job details
- `POST /v1/jobs/:id/apply` - Apply for job

### Chat
- `GET /v1/chat/conversations` - Conversation list
- `POST /v1/chat/messages` - Send message
- `GET /v1/chat/messages/:id` - Message history

## Testing

```bash
# Run all tests
make test

# Run with coverage
make test-cover

# Run linter
make lint
```

## Configuration

Key configuration options in `config/config.yaml`:

```yaml
server:
  port: 8080
  mode: debug  # debug, release

database:
  host: localhost
  port: 3306
  username: helpnet
  password: helpnet_password
  database: helpnet

redis:
  host: localhost
  port: 6379

jwt:
  secret: your-secret-key
  expire_time: 168h  # 7 days
```

## Make Commands

- `make all` - Install deps and build
- `make build` - Build the binary
- `make run` - Run the application
- `make test` - Run tests
- `make clean` - Clean build files
- `make docker-build` - Build Docker image
- `make docker-run` - Run Docker container

## Deployment

### Environment Variables

- `GIN_MODE` - Gin mode (debug/release)
- `DB_HOST` - Database host
- `DB_PORT` - Database port
- `REDIS_HOST` - Redis host
- `REDIS_PORT` - Redis port
- `JWT_SECRET` - JWT secret key

### Production Checklist

- [ ] Set `GIN_MODE=release`
- [ ] Use strong `JWT_SECRET`
- [ ] Configure proper database connection pooling
- [ ] Enable HTTPS/TLS
- [ ] Set up monitoring and logging
- [ ] Configure rate limiting
- [ ] Enable CORS for allowed origins only

## Contributing

1. Create a feature branch
2. Make your changes
3. Write tests
4. Run `make lint` and `make test`
5. Submit a pull request

## License

MIT License - see LICENSE file for details
