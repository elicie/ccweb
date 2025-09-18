FROM node:20-slim
# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    git \
    python3 \
    python3-pip \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Claude CLI (실제 설치 방법 확인 필요 - 임시로 주석 처리)
# RUN curl -fsSL https://claude.ai/install.sh | sh
# 실제 Claude CLI 설치 명령어가 확인되면 여기에 추가

# Install Codex CLI (올바른 패키지명)
RUN npm install -g @openai/codex

# Install Claude Code (올바른 패키지명)
RUN npm install -g @anthropic-ai/claude-code


# Create user directories for CLI data
RUN mkdir -p /root/.claude /root/.openai /root/.config/openai

# Create workspace directory
WORKDIR /workspace

# Copy any additional configuration
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]