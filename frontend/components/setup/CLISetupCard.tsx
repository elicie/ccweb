'use client'

import { useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Bot, Code, Terminal, CheckCircle, Loader2, AlertCircle } from 'lucide-react'
import XTerminal from '@/components/terminal/XTerminal'

interface CLISetupCardProps {
  cliType: 'claude' | 'codex'
  userId: string
  onSetupComplete?: (cliType: string) => void
}

export default function CLISetupCard({ cliType, userId, onSetupComplete }: CLISetupCardProps) {
  const [status, setStatus] = useState<'idle' | 'creating' | 'ready' | 'error'>('idle')
  const [showTerminal, setShowTerminal] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [errorMessage, setErrorMessage] = useState('')

  const cliInfo = {
    claude: {
      name: 'Claude Code',
      description: 'Anthropic의 AI 코딩 어시스턴트',
      icon: Bot,
      color: 'text-blue-600',
      bgColor: 'bg-blue-50',
      borderColor: 'border-blue-200'
    },
    codex: {
      name: 'Codex',
      description: 'OpenAI의 코드 생성 어시스턴트',
      icon: Code,
      color: 'text-green-600',
      bgColor: 'bg-green-50',
      borderColor: 'border-green-200'
    }
  }

  const info = cliInfo[cliType]
  const Icon = info.icon

  const startContainer = async () => {
    try {
      setStatus('creating')
      setErrorMessage('')

      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'

      // Create terminal session with specific CLI type
      const response = await fetch(`${apiBase}/api/terminal/create`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': userId
        },
        body: JSON.stringify({ cli_type: cliType })
      })

      if (response.ok) {
        const result = await response.json()
        setSessionId(result.session_id)
        setStatus('ready')
        setShowTerminal(true)
      } else {
        const error = await response.json()
        setErrorMessage(error.detail || '컨테이너 생성에 실패했습니다')
        setStatus('error')
      }
    } catch (error) {
      console.error('Container creation error:', error)
      setErrorMessage('네트워크 오류가 발생했습니다')
      setStatus('error')
    }
  }

  const handleTerminalClose = () => {
    setShowTerminal(false)
    setStatus('idle')
    setSessionId(null)
  }

  const getStatusDisplay = () => {
    switch (status) {
      case 'creating':
        return (
          <div className="flex items-center space-x-2 text-blue-600">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>컨테이너 생성 중...</span>
          </div>
        )
      case 'ready':
        return (
          <div className="flex items-center space-x-2 text-green-600">
            <CheckCircle className="h-4 w-4" />
            <span>터미널 준비 완료</span>
          </div>
        )
      case 'error':
        return (
          <div className="flex items-center space-x-2 text-red-600">
            <AlertCircle className="h-4 w-4" />
            <span>오류 발생</span>
          </div>
        )
      default:
        return null
    }
  }

  if (showTerminal && sessionId) {
    return (
      <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
        <div className="w-full max-w-4xl h-[80vh] bg-white rounded-lg overflow-hidden">
          <div className="bg-gray-100 px-4 py-3 border-b flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Icon className={`h-5 w-5 ${info.color}`} />
              <span className="font-medium">{info.name} 설정</span>
            </div>
            <Button variant="outline" size="sm" onClick={handleTerminalClose}>
              닫기
            </Button>
          </div>
          <div className="h-full">
            <XTerminal
              userId={userId}
              sessionId={sessionId}
              cliType={cliType}
              onClose={handleTerminalClose}
            />
          </div>
        </div>
      </div>
    )
  }

  return (
    <Card className={`${info.borderColor} ${info.bgColor} hover:shadow-lg transition-all duration-200`}>
      <CardHeader className="text-center">
        <div className="flex justify-center mb-4">
          <div className={`p-4 rounded-full ${info.bgColor} border-2 ${info.borderColor}`}>
            <Icon className={`h-12 w-12 ${info.color}`} />
          </div>
        </div>
        <CardTitle className="text-xl">{info.name}</CardTitle>
        <CardDescription className="text-center">
          {info.description}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Status Display */}
        {getStatusDisplay()}

        {/* Error Message */}
        {errorMessage && (
          <div className="text-sm text-red-600 bg-red-50 p-3 rounded-md">
            {errorMessage}
          </div>
        )}

        {/* Setup Instructions */}
        <div className="text-sm text-gray-600 space-y-2">
          <h4 className="font-medium">설정 순서:</h4>
          <ol className="list-decimal list-inside space-y-1 text-xs">
            <li>아래 "시작하기" 버튼을 클릭하여 컨테이너를 실행합니다</li>
            <li>터미널이 열리면 CLI 도구가 자동으로 로드됩니다</li>
            <li>
              {cliType === 'claude' ? (
                <>Claude 로그인: <code className="bg-gray-100 px-1 rounded">claude auth login</code></>
              ) : (
                <>OpenAI 로그인: API 키를 설정하거나 웹 인증을 진행하세요</>
              )}
            </li>
            <li>로그인 완료 후 CLI를 사용할 수 있습니다</li>
          </ol>
        </div>

        {/* Action Button */}
        <Button
          onClick={startContainer}
          disabled={status === 'creating'}
          className="w-full"
          variant={status === 'ready' ? 'secondary' : 'default'}
        >
          {status === 'creating' ? (
            <>
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              컨테이너 생성 중...
            </>
          ) : status === 'ready' ? (
            <>
              <Terminal className="h-4 w-4 mr-2" />
              터미널 다시 열기
            </>
          ) : (
            <>
              <Terminal className="h-4 w-4 mr-2" />
              시작하기
            </>
          )}
        </Button>

        {/* Additional Info */}
        {status === 'ready' && (
          <div className="text-xs text-green-700 bg-green-50 p-2 rounded">
            💡 터미널에서 인증을 완료하면 프로젝트에서 {info.name}을(를) 사용할 수 있습니다.
          </div>
        )}
      </CardContent>
    </Card>
  )
}