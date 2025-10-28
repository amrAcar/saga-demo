#!/bin/bash

echo "🚀 Saga Demo - Docker Setup and Test Guide"
echo "============================================"

echo ""
echo "📋 Container Overview:"
echo "  - 1 RabbitMQ broker (with management UI)"
echo "  - 4 Web services (FastAPI apps)"
echo "  - 4 Worker services (Celery workers)"
echo "  - Total: 9 containers"

echo ""
echo "🔧 Quick Setup:"
echo "1. Start all services:"
echo "   docker compose up --build"
echo ""
echo "2. Wait for all containers to be healthy (check logs)"
echo ""
echo "3. Verify services are running:"
echo "   curl http://localhost:8001/health  # Order Service"
echo "   curl http://localhost:8002/health  # Consumer Service"
echo "   curl http://localhost:8003/health  # Restaurant Service"
echo "   curl http://localhost:8004/health  # Accounting Service"
echo ""
echo "4. Check RabbitMQ Management UI:"
echo "   http://localhost:15672 (guest/guest)"

echo ""
echo "🧪 Testing Options:"
echo ""
echo "A) Postman Collection:"
echo "   - Import: Saga_Demo_Postman_Collection.json"
echo "   - Run the 'Health Checks' folder first"
echo "   - Then test 'Happy Path Tests' and 'Failure Path Tests'"
echo ""
echo "B) Curl Commands:"
echo ""
echo "# Happy Path Test"
echo 'curl -X POST http://localhost:8001/orders \'
echo '  -H "Content-Type: application/json" \'
echo '  -d "{'
echo '    \"customer_id\": \"customer-123\",'
echo '    \"restaurant_id\": \"restaurant-456\",'
echo '    \"items\": [{\"name\": \"burger\", \"price\": 12.99}],'
echo '    \"total\": 12.99'
echo '  }"'
echo ""
echo "# Check saga status (replace SAGA_ID with actual ID from response)"
echo "curl http://localhost:8001/sagas/SAGA_ID"
echo ""
echo "# List all sagas"
echo "curl http://localhost:8001/sagas"
echo ""
echo "# Failure Test (triggers compensation)"
echo 'curl -X POST http://localhost:8001/orders \'
echo '  -H "Content-Type: application/json" \'
echo '  -d "{'
echo '    \"customer_id\": \"customer-123\",'
echo '    \"restaurant_id\": \"restaurant-456\",'
echo '    \"items\": [{\"name\": \"burger\", \"price\": 12.99}],'
echo '    \"total\": 12.99,'
echo '    \"simulate_failure\": \"restaurant\"'
echo '  }"'

echo ""
echo "🔍 What to Look For:"
echo ""
echo "✅ Happy Path Success:"
echo "  - Response: {\"success\": true, \"saga_id\": \"...\", \"details\": \"Saga completed\"}"
echo "  - Saga status: \"succeeded\""
echo "  - 5 steps in saga record (consumer.verify, restaurant.create, accounting.authorize, restaurant.approve, order.approve)"
echo ""
echo "✅ Failure Path Success:"
echo "  - Response: {\"success\": false, \"reason\": \"...\", \"saga_id\": \"...\"}"
echo "  - Saga status: \"failed\""
echo "  - Steps show partial completion + compensation attempts in logs"
echo ""
echo "📊 Monitoring:"
echo "  - RabbitMQ Management: http://localhost:15672"
echo "  - Watch Docker logs: docker compose logs -f"
echo "  - Watch specific service: docker compose logs -f order_worker"

echo ""
echo "🚨 Common Issues:"
echo "  - Port conflicts: Make sure ports 8001-8004, 5672, 15672 are free"
echo "  - Container startup order: RabbitMQ must be ready before workers"
echo "  - Missing .env file: Copy .env.example to .env if needed"

echo ""
echo "🎯 Expected Results:"
echo "  - Happy path: All 8 saga steps complete successfully"
echo "  - Failure path: Compensation tasks are triggered for completed steps"
echo "  - All services respond to health checks"
echo "  - RabbitMQ shows message traffic in management UI"

echo ""
echo "Ready to test! 🎉"