'use client'

import { useState, useEffect, useRef } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Terminal, X, Maximize2, Minimize2 } from 'lucide-react'

interface TerminalSession {
  session_id: string
  container_id: string
  status: string
  created_at: string
}

interface WebTerminalProps {
  userId: string
  sessionId?: string
  cliType?: 'claude' | 'codex'
  onClose?: () => void
}

export default function WebTerminal({ userId, sessionId: initialSessionId, cliType = 'claude', onClose }: WebTerminalProps) {
  const [session, setSession] = useState<TerminalSession | null>(
    initialSessionId ? { session_id: initialSessionId, container_id: '', status: 'active', created_at: new Date().toISOString() } : null
  )
  const [isConnected, setIsConnected] = useState(false)
  const [isFullscreen, setIsFullscreen] = useState(false)
  const [output, setOutput] = useState<string[]>([])
  const [inputValue, setInputValue] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  const terminalRef = useRef<HTMLDivElement>(null)
  const websocketRef = useRef<WebSocket | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const isInitialized = useRef(false)

  useEffect(() => {
    // Auto-focus input when component mounts
    if (inputRef.current) {
      inputRef.current.focus()
    }

    // Prevent double initialization in React StrictMode
    if (isInitialized.current) return
    isInitialized.current = true

    // Initialize terminal session
    if (initialSessionId) {
      // If session already exists, connect directly
      connectWebSocket(initialSessionId)
    } else {
      // Otherwise create a new session
      createSession()
    }

    // Cleanup on unmount
    return () => {
      if (websocketRef.current) {
        websocketRef.current.close()
      }
    }
  }, [])

  useEffect(() => {
    // Auto-scroll to bottom when output changes
    if (terminalRef.current) {
      terminalRef.current.scrollTop = terminalRef.current.scrollHeight
    }
  }, [output])

  const createSession = async () => {
    try {
      setIsLoading(true)
      setOutput(prev => [...prev, '🔧 터미널 세션을 생성하는 중...'])
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'

      const response = await fetch(`${apiBase}/api/terminal/create`, {
        method: 'POST',
        headers: {
          'X-User-ID': userId,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ cli_type: cliType })  // Add body with cli_type
      })

      const result = await response.json()

      if (result.session_id) {
        setSession(result)
        setOutput(prev => [...prev, `✅ 터미널 세션이 생성되었습니다 (${result.session_id})`])
        connectWebSocket(result.session_id)
      } else {
        setOutput(prev => [...prev, `❌ 세션 생성 실패: ${result.error || 'Unknown error'}`])
      }
    } catch (error) {
      setOutput(prev => [...prev, `❌ 세션 생성 오류: ${error}`])
    } finally {
      setIsLoading(false)
    }
  }

  const connectWebSocket = (sessionId: string) => {
    try {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'
      const wsHost = apiBase.replace('http://', '').replace('https://', '')
      const wsUrl = `${protocol}//${wsHost}/api/terminal/${sessionId}/stream`

      setOutput(prev => [...prev, '🔗 터미널에 연결하는 중...'])

      const ws = new WebSocket(wsUrl)
      websocketRef.current = ws

      ws.onopen = () => {
        setIsConnected(true)
        setOutput([''])  // Start with empty terminal
      }

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)

          if (data.type === 'connected') {
            // Handle connection message
            console.log('Terminal connected:', data.message)
          } else if (data.type === 'output') {
            // Append terminal output directly (maintains formatting)
            setOutput(prev => {
              // Combine all previous output and add new data
              const combined = prev.join('') + data.data
              // Return as single element array for simplicity
              return [combined]
            })
          } else if (data.type === 'error') {
            setOutput(prev => [...prev, `❌ 오류: ${data.message}`])
          }
        } catch (error) {
          // Handle raw text output
          setOutput(prev => [...prev, event.data])
        }
      }

      ws.onclose = () => {
        setIsConnected(false)
        setOutput(prev => [...prev, '🔌 터미널 연결이 종료되었습니다'])
      }

      ws.onerror = (error) => {
        setOutput(prev => [...prev, `❌ WebSocket 오류: ${error}`])
      }

    } catch (error) {
      setOutput(prev => [...prev, `❌ WebSocket 연결 실패: ${error}`])
    }
  }

  const sendCommand = () => {
    if (!websocketRef.current || !inputValue.trim()) return

    try {
      // Send command to container with newline
      websocketRef.current.send(JSON.stringify({
        type: 'input',
        data: inputValue + '\n'
      }))

      setInputValue('')
    } catch (error) {
      setOutput(prev => [...prev, `❌ 명령어 전송 실패: ${error}`])
    }
  }

  const closeSession = async () => {
    try {
      // Close WebSocket
      if (websocketRef.current) {
        websocketRef.current.close()
        websocketRef.current = null
      }

      // Close session on server
      if (session) {
        const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'
        await fetch(`${apiBase}/api/terminal/${session.session_id}`, {
          method: 'DELETE',
          headers: {
            'X-User-ID': userId
          }
        })
      }

      setSession(null)
      setIsConnected(false)
    } catch (error) {
      console.error('Error closing session:', error)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      sendCommand()
    }
  }

  const toggleFullscreen = () => {
    setIsFullscreen(!isFullscreen)
  }

  return (
    <Card className={`${isFullscreen ? 'fixed inset-4 z-50' : 'w-full h-full'} bg-black text-green-400 font-mono flex flex-col`}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="flex items-center gap-2">
          <Terminal className="h-4 w-4" />
          AI CLI 터미널
          {session && (
            <Badge variant="secondary" className="text-xs">
              {session.session_id.slice(-8)}
            </Badge>
          )}
        </CardTitle>
        <div className="flex items-center gap-2">
          <Badge variant={isConnected ? "default" : "destructive"}>
            {isConnected ? '연결됨' : '연결 안됨'}
          </Badge>
          <Button
            variant="ghost"
            size="sm"
            onClick={toggleFullscreen}
            className="text-green-400 hover:text-green-300"
          >
            {isFullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={onClose || closeSession}
            className="text-red-400 hover:text-red-300"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-4 flex-1 flex flex-col overflow-hidden">
        {!session ? (
          <div className="flex-1 flex items-center justify-center">
            <Button
              onClick={createSession}
              disabled={isLoading}
              className="bg-green-700 hover:bg-green-600 text-white"
            >
              {isLoading ? '생성 중...' : '터미널 세션 시작'}
            </Button>
          </div>
        ) : (
          <>
            {/* Terminal Output */}
            <div
              ref={terminalRef}
              className="flex-1 overflow-y-auto p-2 bg-gray-900 rounded border border-green-800 mb-2"
              style={{ minHeight: '300px', maxHeight: 'calc(100vh - 300px)' }}
            >
              <pre className="whitespace-pre-wrap font-mono text-sm">
                {output.join('')}
              </pre>
            </div>

            {/* Command Input */}
            <div className="flex items-center gap-2">
              <span className="text-green-400">$</span>
              <input
                ref={inputRef}
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyPress={handleKeyPress}
                disabled={!isConnected}
                className="flex-1 bg-transparent border-none outline-none text-green-400 placeholder-green-600"
                placeholder={isConnected ? "명령어를 입력하세요..." : "터미널에 연결 중..."}
                autoComplete="off"
              />
              <Button
                onClick={sendCommand}
                disabled={!isConnected || !inputValue.trim()}
                size="sm"
                className="bg-green-700 hover:bg-green-600 text-white"
              >
                실행
              </Button>
            </div>

            {/* Help Text */}
            <div className="mt-2 text-xs text-green-600">
              💡 Claude 인증: <code>claude</code> → <code>/login</code> → <code>Continue with email</code><br />
              💡 Codex 인증: <code>codex</code> → <code>Sign in with ChatGPT</code>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}