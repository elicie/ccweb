'use client'

import { useEffect, useRef, useState } from 'react'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import { WebLinksAddon } from '@xterm/addon-web-links'
import { WebglAddon } from '@xterm/addon-webgl'
import { AttachAddon } from '@xterm/addon-attach'
import '@xterm/xterm/css/xterm.css'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Terminal as TerminalIcon, X, Maximize2, Minimize2 } from 'lucide-react'

interface XTerminalProps {
  userId: string
  sessionId?: string
  cliType?: 'claude' | 'codex'
  onClose?: () => void
}

export default function XTerminal({ userId, sessionId: initialSessionId, cliType = 'claude', onClose }: XTerminalProps) {
  const terminalRef = useRef<HTMLDivElement>(null)
  const termRef = useRef<Terminal | null>(null)
  const fitAddonRef = useRef<FitAddon | null>(null)
  const wsRef = useRef<WebSocket | null>(null)
  const attachAddonRef = useRef<AttachAddon | null>(null)

  const [session, setSession] = useState<any>(
    initialSessionId ? { session_id: initialSessionId, container_id: '', status: 'active' } : null
  )
  const [isConnected, setIsConnected] = useState(false)
  const [isFullscreen, setIsFullscreen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)

  useEffect(() => {
    if (!terminalRef.current) return

    // Create terminal instance
    const term = new Terminal({
      cursorBlink: true,
      fontSize: 14,
      fontFamily: 'Menlo, Monaco, "Courier New", monospace',
      theme: {
        background: '#1a1a1a',
        foreground: '#00ff00',
        cursor: '#00ff00',
        black: '#000000',
        red: '#ff5555',
        green: '#50fa7b',
        yellow: '#f1fa8c',
        blue: '#bd93f9',
        magenta: '#ff79c6',
        cyan: '#8be9fd',
        white: '#bbbbbb',
        brightBlack: '#555555',
        brightRed: '#ff5555',
        brightGreen: '#50fa7b',
        brightYellow: '#f1fa8c',
        brightBlue: '#bd93f9',
        brightMagenta: '#ff79c6',
        brightCyan: '#8be9fd',
        brightWhite: '#ffffff'
      },
      allowProposedApi: true,
      convertEol: true,
      screenReaderMode: false,
      scrollback: 10000
    })

    // Open terminal in container
    term.open(terminalRef.current)

    // Add fit addon
    const fitAddon = new FitAddon()
    term.loadAddon(fitAddon)
    fitAddon.fit()

    // Add web links addon
    const webLinksAddon = new WebLinksAddon()
    term.loadAddon(webLinksAddon)

    // Try to use WebGL addon for better performance
    try {
      const webglAddon = new WebglAddon()
      webglAddon.onContextLoss(() => {
        // If WebGL context is lost, dispose and recreate
        webglAddon.dispose()
      })
      term.loadAddon(webglAddon)
      console.log('WebGL addon loaded successfully')
    } catch (e) {
      console.warn('WebGL addon failed to load:', e)
    }

    termRef.current = term
    fitAddonRef.current = fitAddon

    // Initialize session if not provided
    if (!initialSessionId && !session) {
      createSession()
    } else if (initialSessionId) {
      connectWebSocket(initialSessionId)
    }

    // Handle resize
    const handleResize = () => {
      if (fitAddonRef.current && termRef.current) {
        fitAddonRef.current.fit()

        // Send resize information to backend if connected
        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
          const dimensions = fitAddonRef.current.proposeDimensions()
          if (dimensions) {
            // Send resize command to PTY
            wsRef.current.send(JSON.stringify({
              type: 'resize',
              cols: dimensions.cols,
              rows: dimensions.rows
            }))
          }
        }
      }
    }
    window.addEventListener('resize', handleResize)

    // Cleanup
    return () => {
      window.removeEventListener('resize', handleResize)
      if (attachAddonRef.current) {
        attachAddonRef.current.dispose()
      }
      if (wsRef.current) {
        wsRef.current.close()
      }
      if (termRef.current) {
        termRef.current.dispose()
      }
    }
  }, [])

  const createSession = async () => {
    try {
      setIsLoading(true)
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'

      const response = await fetch(`${apiBase}/api/terminal/create`, {
        method: 'POST',
        headers: {
          'X-User-ID': userId,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ cli_type: cliType })
      })

      const result = await response.json()

      if (result.session_id) {
        setSession(result)
        connectWebSocket(result.session_id)
      } else {
        termRef.current?.writeln(`\r\n❌ 세션 생성 실패: ${result.error || 'Unknown error'}`)
      }
    } catch (error) {
      termRef.current?.writeln(`\r\n❌ 세션 생성 오류: ${error}`)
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

      const ws = new WebSocket(wsUrl)
      wsRef.current = ws

      // Set binary type for raw PTY stream
      ws.binaryType = 'arraybuffer'

      ws.onopen = () => {
        setIsConnected(true)
        console.log('WebSocket connected, attaching to terminal')

        // Clear terminal and show connection message
        termRef.current?.clear()

        // Create attach addon for bidirectional communication
        if (termRef.current && !attachAddonRef.current) {
          // We need to manually handle the communication since AttachAddon
          // expects a different protocol

          // Handle terminal input
          termRef.current.onData((data) => {
            if (ws.readyState === WebSocket.OPEN) {
              // Send as text wrapped in JSON for compatibility with backend
              ws.send(JSON.stringify({
                type: 'input',
                data: data
              }))
            }
          })

          // Handle special keys (like arrow keys, backspace, etc.)
          termRef.current.onBinary((data) => {
            if (ws.readyState === WebSocket.OPEN) {
              // Send binary data as base64 encoded JSON
              const bytes = new Uint8Array(data.length)
              for (let i = 0; i < data.length; i++) {
                bytes[i] = data.charCodeAt(i)
              }
              ws.send(JSON.stringify({
                type: 'input',
                data: data
              }))
            }
          })
        }
      }

      ws.onmessage = (event) => {
        // Handle both binary and text messages
        if (event.data instanceof ArrayBuffer) {
          // Raw PTY binary stream
          const decoder = new TextDecoder()
          const text = decoder.decode(event.data)
          termRef.current?.write(text)
        } else {
          // Text message (for backward compatibility)
          try {
            const data = JSON.parse(event.data)
            if (data.type === 'output' && data.data) {
              termRef.current?.write(data.data)
            } else if (data.type === 'error') {
              termRef.current?.writeln(`\r\n❌ 오류: ${data.message}`)
            }
          } catch (error) {
            // If it's not JSON, treat it as raw text
            termRef.current?.write(event.data)
          }
        }
      }

      ws.onclose = () => {
        setIsConnected(false)
        termRef.current?.writeln('\r\n\r\n🔌 터미널 연결이 종료되었습니다')
      }

      ws.onerror = (error) => {
        termRef.current?.writeln(`\r\n❌ WebSocket 오류: ${error}`)
      }

    } catch (error) {
      termRef.current?.writeln(`\r\n❌ WebSocket 연결 실패: ${error}`)
    }
  }

  const closeSession = async () => {
    try {
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }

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

  const toggleFullscreen = () => {
    setIsFullscreen(!isFullscreen)
    setTimeout(() => {
      if (fitAddonRef.current) {
        fitAddonRef.current.fit()
      }
    }, 100)
  }

  return (
    <Card className={`${isFullscreen ? 'fixed inset-4 z-50' : 'w-full h-full'} bg-black text-green-400 font-mono flex flex-col`}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2 shrink-0">
        <CardTitle className="flex items-center gap-2">
          <TerminalIcon className="h-4 w-4" />
          {cliType === 'claude' ? 'Claude' : 'Codex'} Terminal (tmux)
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
            {/* Terminal Display */}
            <div ref={terminalRef} className="flex-1 overflow-hidden" />

            {/* Help Text */}
            {isConnected && (
              <div className="mt-2 text-xs text-green-600 border-t border-green-800 pt-2">
                💡 tmux 세션에 연결되었습니다. Ctrl+B를 눌러 tmux 명령을 사용할 수 있습니다.
              </div>
            )}
          </>
        )}
      </CardContent>
    </Card>
  )
}