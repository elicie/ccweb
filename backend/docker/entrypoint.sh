#!/bin/bash

# Set up environment
export PATH="/usr/local/bin:$PATH"

# Check if CLI tools are available
echo "Checking CLI tools..."

if command -v claude &> /dev/null; then
    echo "✅ Claude CLI is available"
    claude --version
else
    echo "❌ Claude CLI not found"
fi

if command -v codex &> /dev/null; then
    echo "✅ Codex CLI is available"
    codex --version
else
    echo "❌ Codex CLI not found"
fi

# Execute the passed command
exec "$@"