#!/bin/bash

echo "🔧 Claude Code Web 개발 모드 시작"

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 .env 파일을 생성합니다..."
    cp .env.example .env
    echo "✅ .env 파일이 생성되었습니다 (기존 Supabase 설정 사용)"
fi

# Function to kill background processes
cleanup() {
    echo ""
    echo "🛑 개발 서버 중지 중..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    wait $BACKEND_PID $FRONTEND_PID 2>/dev/null
    echo "✅ 개발 서버가 중지되었습니다."
    exit 0
}

# Set up cleanup on script exit
trap cleanup EXIT INT TERM

echo "🐳 AI CLI 도커 이미지 빌드 중..."
docker build -t ai-cli-tools:latest ./backend/docker/

echo "🔧 백엔드 서버 시작 중..."
cd backend
source .env 2>/dev/null || true
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

echo "📱 프론트엔드 서버 시작 중..."
cd ../frontend
npm install
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ 개발 서버가 시작되었습니다!"
echo ""
echo "📱 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📖 API Docs: http://localhost:8000/docs"
echo ""
echo "🛑 서비스 중지: Ctrl+C"
echo ""

# Wait for processes
wait $BACKEND_PID $FRONTEND_PID