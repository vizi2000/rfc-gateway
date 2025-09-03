# RFC Gateway for Agent Zero 🚀

An intelligent API Gateway that transforms Agent Zero's Remote Function Call (RFC) protocol into a powerful distributed AI platform with multiple access interfaces.

## 🌟 Features

- **RFC Protocol Gateway** - Direct Python function invocation across network boundaries
- **Multiple Interfaces** - REST API, WebSocket, and GraphQL-ready endpoints
- **Function Discovery** - Dynamic exploration of available Agent Zero functions
- **Performance Optimization** - Redis caching, connection pooling, batch operations
- **Real-time Communication** - WebSocket bridge for streaming RFC calls
- **Security** - Hash-based authentication, API key management, rate limiting ready
- **Load Balancing** - Intelligent routing across multiple Agent Zero instances
- **Monitoring** - Built-in health checks and performance metrics

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────┐
│              RFC Gateway (Port 9000)                 │
│  ┌────────────┬────────────┬────────────────────┐   │
│  │ Discovery  │  Router    │  WebSocket Bridge  │   │
│  └────────────┴────────────┴────────────────────┘   │
└──────────────────────────────────────────────────────┘
                          ↓ RFC Protocol
┌──────────────────────────────────────────────────────┐
│           Agent Zero Container (Port 55080)          │
│  ┌────────────┬────────────┬────────────────────┐   │
│  │    UI      │    Core    │      Tools         │   │
│  └────────────┴────────────┴────────────────────┘   │
└──────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- Redis (optional, for caching)
- Agent Zero container running with RFC ports exposed

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/rfc-gateway.git
cd rfc-gateway
```

2. Create virtual environment and install dependencies:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. Configure environment variables:
```bash
export RFC_PASSWORD="agent1234"
export REDIS_URL="redis://localhost:6379"
export RFC_MAIN_URL="http://localhost:55080"
```

4. Start the gateway:
```bash
uvicorn src.main:app --host 0.0.0.0 --port 9000
```

### Docker Deployment

```bash
docker-compose up -d
```

This will start:
- RFC Gateway on port 9000
- Optional distributed Agent Zero instances
- Redis for caching

## 📝 Usage Examples

### JavaScript (Browser)

```javascript
// Initialize client
const rfc = new RFCClient({
    gatewayUrl: 'http://localhost:9000',
    apiKey: 'your-api-key'
});

// Execute any Python function
const result = await rfc.call(
    'python.tools.code_execution_tool',
    'execute_code',
    ['print("Hello from RFC!")'],
    { language: 'python' }
);

// Use helper functions
const sysInfo = await rfc.getSystemInfo();
const fileContent = await rfc.readFile('/path/to/file');
```

### Python

```python
import aiohttp
import asyncio

async def call_rfc(module, function, args=[], kwargs={}):
    url = f"http://localhost:9000/api/v1/rfc/{module}/{function}"
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json={
            "args": args,
            "kwargs": kwargs
        }, headers={
            "X-API-Key": "your-api-key"
        }) as response:
            data = await response.json()
            return data["result"]

# Example usage
result = await call_rfc(
    "python.agent.agent",
    "message_loop",
    ["Hello Agent Zero!"]
)
```

### cURL

```bash
# Health check
curl http://localhost:9000/health

# Discover available functions
curl http://localhost:9000/discovery

# Execute a function
curl -X POST http://localhost:9000/api/v1/rfc/python.helpers.runtime/get_system_info \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"args": [], "kwargs": {}}'

# Batch multiple calls
curl -X POST http://localhost:9000/api/v1/batch \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"calls": [
    {"module": "python.helpers.runtime", "function": "get_system_info"},
    {"module": "python.helpers.runtime", "function": "get_memory_usage"}
  ]}'
```

## 🔌 API Endpoints

### Core Endpoints

- `GET /` - Gateway information
- `GET /health` - Health status
- `GET /stats` - Performance statistics
- `GET /discovery` - List all available functions
- `GET /discovery/{module}` - Get functions for specific module

### RFC Execution

- `POST /api/v1/rfc/{module}/{function}` - Execute single RFC call
- `POST /api/v1/batch` - Execute multiple RFC calls in parallel
- `WS /ws` - WebSocket endpoint for real-time RFC

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `RFC_PASSWORD` | RFC authentication password | `agent1234` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379` |
| `RFC_MAIN_URL` | Main Agent Zero RFC endpoint | `http://localhost:55080` |
| `RFC_UI_URL` | UI instance RFC endpoint | `http://localhost:55081` |
| `RFC_TOOLS_URL` | Tools instance RFC endpoint | `http://localhost:55082` |
| `LOG_LEVEL` | Logging level | `INFO` |

### Multi-Instance Setup

For distributed architecture, you can configure multiple Agent Zero instances:

```yaml
# docker-compose.yml
services:
  agent-zero-main:
    image: frdel/agent-zero-run:latest
    ports:
      - "55080:55080"
  
  agent-zero-ui:
    image: frdel/agent-zero-run:latest
    ports:
      - "55081:55080"
    environment:
      INSTANCE_TYPE: ui
  
  agent-zero-tools:
    image: frdel/agent-zero-run:latest
    ports:
      - "55082:55080"
    environment:
      INSTANCE_TYPE: tools
```

## 🛡️ Security

### Authentication

The gateway supports multiple authentication methods:

1. **RFC Password** - Shared secret for RFC protocol
2. **API Keys** - Per-client API key authentication
3. **Rate Limiting** - Configurable rate limits per endpoint

### Best Practices

- Always use HTTPS in production
- Rotate RFC passwords regularly
- Implement per-function permissions
- Enable audit logging
- Monitor for suspicious activity

## 📊 Monitoring

### Metrics

The gateway provides comprehensive metrics:

- Request count per function
- Response time percentiles
- Cache hit rates
- Error rates
- WebSocket connections

Access metrics at: `GET /stats`

### Health Checks

```bash
curl http://localhost:9000/health
```

Response:
```json
{
  "status": "healthy",
  "redis": "connected",
  "rfc_endpoints": {
    "main": "http://localhost:55080",
    "ui": "http://localhost:55081",
    "tools": "http://localhost:55082"
  },
  "timestamp": "2025-01-03T10:00:00.000000"
}
```

## 🔬 Testing

Run the test suite:

```bash
pytest tests/
```

For integration testing with Agent Zero:

```bash
python tests/integration_test.py
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Agent Zero](https://github.com/frdel/agent-zero) - The powerful AI framework this gateway extends
- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework for building APIs
- [Redis](https://redis.io/) - In-memory data structure store for caching

## 📚 Documentation

For detailed documentation, see:
- [Architecture Overview](docs/architecture.md)
- [API Reference](docs/api.md)
- [Deployment Guide](docs/deployment.md)
- [Security Guidelines](docs/security.md)

## 🚀 Future Roadmap

- [ ] GraphQL interface implementation
- [ ] Prometheus metrics export
- [ ] Function permission system
- [ ] Request signing and encryption
- [ ] Distributed tracing support
- [ ] Auto-scaling based on load
- [ ] Function marketplace integration
- [ ] WebAssembly function support

## 💬 Support

For issues and questions:
- Open an issue on [GitHub](https://github.com/yourusername/rfc-gateway/issues)
- Join our [Discord community](https://discord.gg/yourinvite)
- Check the [FAQ](docs/faq.md)

---

**Built with ❤️ for the Agent Zero community**