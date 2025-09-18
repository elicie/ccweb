'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { CheckCircle, XCircle, Terminal, Mail, ExternalLink } from 'lucide-react'
import WebTerminal from '@/components/terminal/WebTerminal'

interface AuthStatus {
  model: string
  authenticated: boolean
  email?: string
  auth_method: string
  expires_at?: string
}

export default function AuthPage() {
  const [authStatuses, setAuthStatuses] = useState<Record<string, AuthStatus>>({})
  const [showTerminal, setShowTerminal] = useState(false)
  const [activeModel, setActiveModel] = useState<'claude' | 'codex'>('claude')
  const [loading, setLoading] = useState(true)
  const [userId, setUserId] = useState<string>('')

  useEffect(() => {
    // Get user ID from localStorage
    const storedUserId = localStorage.getItem('userId')
    if (storedUserId) {
      setUserId(storedUserId)
      loadAuthStatuses()
    } else {
      // Redirect to home if no user ID
      window.location.href = '/'
    }
  }, [])

  const loadAuthStatuses = async () => {
    try {
      setLoading(true)
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'
      const models = ['claude', 'codex']
      const statuses: Record<string, AuthStatus> = {}

      for (const model of models) {
        const response = await fetch(`${apiBase}/api/auth/status/${model}`, {
          headers: {
            'X-User-ID': userId
          }
        })
        const data = await response.json()
        statuses[model] = data
      }

      setAuthStatuses(statuses)
    } catch (error) {
      console.error('Failed to load auth statuses:', error)
    } finally {
      setLoading(false)
    }
  }

  const getInstructions = async (model: string) => {
    try {
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'
      const response = await fetch(`${apiBase}/api/auth/instructions/${model}`)
      const data = await response.json()
      return data
    } catch (error) {
      console.error('Failed to get instructions:', error)
      return null
    }
  }

  const verifyAuthentication = async (model: string, email: string) => {
    try {
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'
      const response = await fetch(`${apiBase}/api/auth/verify/${model}`, {
        method: 'POST',
        headers: {
          'X-User-ID': userId,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ email })
      })

      const result = await response.json()

      if (result.status === 'verified') {
        // Refresh auth statuses
        await loadAuthStatuses()
      }

      return result
    } catch (error) {
      console.error('Failed to verify authentication:', error)
      return { status: 'error', error: error }
    }
  }

  const logout = async (model: string) => {
    try {
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'
      const response = await fetch(`${apiBase}/api/auth/logout/${model}`, {
        method: 'POST',
        headers: {
          'X-User-ID': userId
        }
      })

      const result = await response.json()

      if (result.status === 'logged_out') {
        await loadAuthStatuses()
      }

      return result
    } catch (error) {
      console.error('Failed to logout:', error)
      return { status: 'error', error: error }
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto py-8 flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-gray-900"></div>
      </div>
    )
  }

  return (
    <div className="container mx-auto py-8 space-y-8">
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-bold">AI CLI 인증</h1>
        <p className="text-xl text-muted-foreground">
          Claude Code와 Codex CLI를 이메일로 인증하세요
        </p>
      </div>

      {/* Terminal Section */}
      {showTerminal && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-2xl font-bold flex items-center gap-2">
              <Terminal className="h-6 w-6" />
              웹 터미널
            </h2>
            <Button
              variant="outline"
              onClick={() => setShowTerminal(false)}
            >
              터미널 닫기
            </Button>
          </div>
          <WebTerminal
            userId={userId}
            onClose={() => setShowTerminal(false)}
          />
        </div>
      )}

      {/* Authentication Status Cards */}
      <Tabs value={activeModel} onValueChange={(value) => setActiveModel(value as 'claude' | 'codex')}>
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="claude" className="flex items-center gap-2">
            <span>🤖</span> Claude Code
            {authStatuses.claude?.authenticated && (
              <CheckCircle className="h-4 w-4 text-green-500" />
            )}
          </TabsTrigger>
          <TabsTrigger value="codex" className="flex items-center gap-2">
            <span>🚀</span> Codex CLI
            {authStatuses.codex?.authenticated && (
              <CheckCircle className="h-4 w-4 text-green-500" />
            )}
          </TabsTrigger>
        </TabsList>

        {['claude', 'codex'].map((model) => (
          <TabsContent key={model} value={model} className="space-y-6">
            {authStatuses[model] && (
              <>
                {/* Authentication Status */}
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center justify-between">
                      <span>인증 상태</span>
                      <Badge variant={authStatuses[model].authenticated ? "default" : "destructive"}>
                        {authStatuses[model].authenticated ? '인증됨' : '인증 필요'}
                      </Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {authStatuses[model].authenticated ? (
                      <Alert>
                        <CheckCircle className="h-4 w-4" />
                        <AlertDescription>
                          {authStatuses[model].email && (
                            <div className="flex items-center gap-2 mb-2">
                              <Mail className="h-4 w-4" />
                              <span>{authStatuses[model].email}</span>
                            </div>
                          )}
                          <div className="flex items-center gap-2">
                            <span>{model} CLI가 성공적으로 인증되었습니다</span>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => logout(model)}
                            >
                              로그아웃
                            </Button>
                          </div>
                        </AlertDescription>
                      </Alert>
                    ) : (
                      <Alert variant="destructive">
                        <XCircle className="h-4 w-4" />
                        <AlertDescription>
                          {model} CLI 인증이 필요합니다. 아래 단계를 따라 인증을 완료하세요.
                        </AlertDescription>
                      </Alert>
                    )}
                  </CardContent>
                </Card>

                {/* Authentication Steps */}
                {!authStatuses[model].authenticated && (
                  <Card>
                    <CardHeader>
                      <CardTitle>인증 단계</CardTitle>
                      <CardDescription>
                        웹 터미널에서 직접 CLI 도구를 사용하여 인증하세요
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4">
                      {/* Step 1: Open Terminal */}
                      <div className="flex items-start gap-4 p-4 border rounded-lg">
                        <div className="bg-blue-500 text-white rounded-full w-6 h-6 flex items-center justify-center text-sm font-bold">
                          1
                        </div>
                        <div className="flex-1">
                          <h3 className="font-semibold">웹 터미널 열기</h3>
                          <p className="text-sm text-muted-foreground mb-2">
                            Docker 컨테이너 내에서 CLI 도구에 접근하기 위해 웹 터미널을 시작합니다.
                          </p>
                          {!showTerminal && (
                            <Button
                              onClick={() => setShowTerminal(true)}
                              className="flex items-center gap-2"
                            >
                              <Terminal className="h-4 w-4" />
                              터미널 열기
                            </Button>
                          )}
                        </div>
                      </div>

                      {/* Step 2: Run CLI Command */}
                      <div className="flex items-start gap-4 p-4 border rounded-lg">
                        <div className="bg-blue-500 text-white rounded-full w-6 h-6 flex items-center justify-center text-sm font-bold">
                          2
                        </div>
                        <div className="flex-1">
                          <h3 className="font-semibold">CLI 명령어 실행</h3>
                          <p className="text-sm text-muted-foreground mb-2">
                            터미널에서 {model} CLI를 실행하여 인증을 시작합니다.
                          </p>
                          <div className="bg-muted p-3 rounded font-mono text-sm">
                            {model === 'claude' ? '$ claude' : '$ codex'}
                          </div>
                        </div>
                      </div>

                      {/* Step 3: Follow Authentication Flow */}
                      <div className="flex items-start gap-4 p-4 border rounded-lg">
                        <div className="bg-blue-500 text-white rounded-full w-6 h-6 flex items-center justify-center text-sm font-bold">
                          3
                        </div>
                        <div className="flex-1">
                          <h3 className="font-semibold">인증 플로우 따르기</h3>
                          <p className="text-sm text-muted-foreground mb-2">
                            {model === 'claude'
                              ? '"/login" → "Continue with email" → 이메일 링크 클릭'
                              : '"Sign in with ChatGPT" → 이메일 인증 완료'
                            }
                          </p>
                        </div>
                      </div>

                      {/* Step 4: Verify */}
                      <div className="flex items-start gap-4 p-4 border rounded-lg">
                        <div className="bg-green-500 text-white rounded-full w-6 h-6 flex items-center justify-center text-sm font-bold">
                          4
                        </div>
                        <div className="flex-1">
                          <h3 className="font-semibold">인증 완료 확인</h3>
                          <p className="text-sm text-muted-foreground mb-2">
                            이메일 인증 완료 후 이 페이지에서 상태를 새로고침합니다.
                          </p>
                          <Button
                            variant="outline"
                            onClick={loadAuthStatuses}
                          >
                            상태 새로고침
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                )}
              </>
            )}
          </TabsContent>
        ))}
      </Tabs>

      {/* Help Section */}
      <Card>
        <CardHeader>
          <CardTitle>도움말</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <h4 className="font-semibold">Claude CLI 인증</h4>
            <ul className="list-disc list-inside space-y-1 text-sm text-muted-foreground">
              <li>활성화된 Anthropic 계정이 필요합니다</li>
              <li>Pro/Max 구독 또는 Console 크레딧이 있어야 합니다</li>
              <li>이메일로 전송된 로그인 링크는 15분간 유효합니다</li>
            </ul>
          </div>

          <div className="space-y-2">
            <h4 className="font-semibold">Codex CLI 인증</h4>
            <ul className="list-disc list-inside space-y-1 text-sm text-muted-foreground">
              <li>OpenAI/ChatGPT 계정이 필요합니다 (Free, Plus, Pro 모두 지원)</li>
              <li>이메일 인증 코드 또는 원클릭 링크로 인증합니다</li>
              <li>Plus 사용자는 $5, Pro 사용자는 $50 API 크레딧을 받습니다</li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}