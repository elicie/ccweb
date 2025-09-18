#!/bin/bash

echo "🚀 Claude Code Web 서비스 시작"

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 .env 파일을 생성합니다..."
    cp .env.example .env
    echo "✅ .env 파일이 생성되었습니다 (기존 Supabase 설정 사용)"
fi

# Check if Docker is running
if ! docker info >/dev/null 2>&1; then
    echo "❌ Docker가 실행되지 않았습니다. Docker Desktop을 시작해주세요."
    exit 1
fi

echo "📦 Docker Compose로 서비스 시작 중..."

# Build and start services
docker-compose up --build

echo "✅ 서비스가 시작되었습니다!"
echo ""
echo "📱 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📖 API Docs: http://localhost:8000/docs"
echo ""
echo "🛑 서비스 중지: Ctrl+C 또는 docker-compose down"