'use client'

import { useState, useEffect } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ArrowLeft, Plus, Terminal, Bot, Code, FolderOpen, GitBranch, Calendar } from 'lucide-react'
import XTerminal from '@/components/terminal/XTerminal'

interface Project {
  id: string
  name: string
  description: string
  created_at: string
  last_modified: string
  cli_type: 'claude' | 'codex'
  status: 'active' | 'inactive'
  repo_url?: string
  workspace_path?: string
}

interface Agent {
  id: string
  type: 'claude' | 'codex'
  session_id?: string
  status: 'idle' | 'running'
  created_at: string
}

export default function ProjectDetailsPage() {
  const params = useParams()
  const router = useRouter()
  const projectId = params.id as string

  const [userId, setUserId] = useState<string>('')
  const [project, setProject] = useState<Project | null>(null)
  const [agents, setAgents] = useState<Agent[]>([])
  const [loading, setLoading] = useState(true)
  const [showAgentSelector, setShowAgentSelector] = useState(false)
  const [activeTerminal, setActiveTerminal] = useState<{ type: 'claude' | 'codex', sessionId?: string } | null>(null)

  useEffect(() => {
    const storedUserId = localStorage.getItem('userId')
    if (storedUserId) {
      setUserId(storedUserId)
      loadProject(storedUserId)
    } else {
      window.location.href = '/'
    }
  }, [projectId])

  const loadProject = async (userId: string) => {
    try {
      setLoading(true)
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'

      // Load project details
      const response = await fetch(`${apiBase}/api/projects/${projectId}`, {
        headers: {
          'X-User-ID': userId
        }
      })

      if (response.ok) {
        const data = await response.json()
        setProject(data)
      } else if (response.status === 404) {
        // Project not found
        router.push('/dashboard')
        return
      }

      // Load agents for this project
      const agentsResponse = await fetch(`${apiBase}/api/projects/${projectId}/agents`, {
        headers: {
          'X-User-ID': userId
        }
      })

      if (agentsResponse.ok) {
        const agentsData = await agentsResponse.json()
        setAgents(agentsData.agents || [])
      }
    } catch (error) {
      console.error('Failed to load project:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleAddAgent = async (type: 'claude' | 'codex') => {
    try {
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'

      // Create agent in database
      const response = await fetch(`${apiBase}/api/projects/${projectId}/agents`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': userId
        },
        body: JSON.stringify({ type })
      })

      if (response.ok) {
        const result = await response.json()
        const newAgent = result.agent

        // Add to agents list
        setAgents(prev => [...prev, newAgent])

        // Hide selector and show terminal
        setShowAgentSelector(false)
        setActiveTerminal({ type })
      }
    } catch (error) {
      console.error('Failed to create agent:', error)
    }
  }

  const handleTerminalClose = () => {
    setActiveTerminal(null)
  }

  const getCliIcon = (type: 'claude' | 'codex') => {
    return type === 'claude' ? <Bot className="h-4 w-4" /> : <Code className="h-4 w-4" />
  }

  const getCliColor = (type: 'claude' | 'codex') => {
    return type === 'claude' ? 'text-blue-600' : 'text-green-600'
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-4"></div>
          <p>프로젝트를 불러오는 중...</p>
        </div>
      </div>
    )
  }

  if (!project) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <p>프로젝트를 찾을 수 없습니다.</p>
          <Button className="mt-4" onClick={() => router.push('/dashboard')}>
            대시보드로 돌아가기
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card/50 backdrop-blur">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => router.push('/dashboard')}
              >
                <ArrowLeft className="h-4 w-4 mr-2" />
                대시보드
              </Button>
              <h1 className="text-xl font-bold">{project.name}</h1>
              <Badge variant={project.status === 'active' ? 'default' : 'secondary'}>
                {project.status}
              </Badge>
            </div>
            <div className="flex items-center space-x-2">
              <Badge variant="secondary">사용자: {userId}</Badge>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        {/* Project Info Card */}
        <Card className="mb-8">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-2xl flex items-center gap-2">
                  <FolderOpen className="h-6 w-6" />
                  {project.name}
                </CardTitle>
                <CardDescription className="mt-2">{project.description}</CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
              <div className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-muted-foreground" />
                <span className="text-muted-foreground">생성일:</span>
                <span>{new Date(project.created_at).toLocaleDateString('ko-KR')}</span>
              </div>
              <div className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-muted-foreground" />
                <span className="text-muted-foreground">수정일:</span>
                <span>{new Date(project.last_modified).toLocaleDateString('ko-KR')}</span>
              </div>
              {project.repo_url && (
                <div className="flex items-center gap-2">
                  <GitBranch className="h-4 w-4 text-muted-foreground" />
                  <span className="text-muted-foreground">저장소:</span>
                  <span className="truncate">{project.repo_url}</span>
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Agents Section */}
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl font-bold">AI Agents</h2>
              <p className="text-muted-foreground">프로젝트에서 사용할 AI 어시스턴트를 추가하세요</p>
            </div>
            <Button onClick={() => setShowAgentSelector(true)}>
              <Plus className="h-4 w-4 mr-2" />
              Agent 추가
            </Button>
          </div>

          {/* Agent Selector */}
          {showAgentSelector && (
            <Card className="border-2 border-primary">
              <CardHeader>
                <CardTitle>AI Agent 선택</CardTitle>
                <CardDescription>사용할 AI 어시스턴트를 선택하세요</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid md:grid-cols-2 gap-4">
                  <Card
                    className="cursor-pointer hover:border-blue-600 transition-colors"
                    onClick={() => handleAddAgent('claude')}
                  >
                    <CardHeader className="text-center">
                      <div className="flex justify-center mb-2">
                        <div className="p-3 rounded-full bg-blue-50">
                          <Bot className="h-8 w-8 text-blue-600" />
                        </div>
                      </div>
                      <CardTitle className="text-lg">Claude Code</CardTitle>
                      <CardDescription>Anthropic의 AI 코딩 어시스턴트</CardDescription>
                    </CardHeader>
                  </Card>

                  <Card
                    className="cursor-pointer hover:border-green-600 transition-colors"
                    onClick={() => handleAddAgent('codex')}
                  >
                    <CardHeader className="text-center">
                      <div className="flex justify-center mb-2">
                        <div className="p-3 rounded-full bg-green-50">
                          <Code className="h-8 w-8 text-green-600" />
                        </div>
                      </div>
                      <CardTitle className="text-lg">Codex</CardTitle>
                      <CardDescription>OpenAI의 코드 생성 어시스턴트</CardDescription>
                    </CardHeader>
                  </Card>
                </div>
                <div className="mt-4 flex justify-end">
                  <Button variant="outline" onClick={() => setShowAgentSelector(false)}>
                    취소
                  </Button>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Active Agents */}
          {agents.length > 0 && (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              {agents.map((agent) => (
                <Card key={agent.id} className="hover:shadow-lg transition-shadow">
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        {getCliIcon(agent.type)}
                        <CardTitle className={`text-lg ${getCliColor(agent.type)}`}>
                          {agent.type === 'claude' ? 'Claude Code' : 'Codex'}
                        </CardTitle>
                      </div>
                      <Badge variant={agent.status === 'running' ? 'default' : 'secondary'}>
                        {agent.status}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="text-sm text-muted-foreground mb-4">
                      생성: {new Date(agent.created_at).toLocaleTimeString('ko-KR')}
                    </div>
                    <Button
                      className="w-full"
                      variant="outline"
                      onClick={() => setActiveTerminal({ type: agent.type, sessionId: agent.session_id })}
                    >
                      <Terminal className="h-4 w-4 mr-2" />
                      터미널 열기
                    </Button>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}

          {/* Empty State */}
          {agents.length === 0 && !showAgentSelector && (
            <Card className="text-center py-12">
              <CardContent>
                <div className="flex justify-center mb-4">
                  <div className="p-4 rounded-full bg-muted">
                    <Terminal className="h-8 w-8 text-muted-foreground" />
                  </div>
                </div>
                <h3 className="text-lg font-semibold mb-2">아직 Agent가 없습니다</h3>
                <p className="text-muted-foreground mb-6">
                  AI 어시스턴트를 추가하여 코딩을 시작하세요
                </p>
                <Button onClick={() => setShowAgentSelector(true)}>
                  <Plus className="h-4 w-4 mr-2" />
                  첫 Agent 추가하기
                </Button>
              </CardContent>
            </Card>
          )}
        </div>
      </main>

      {/* Terminal Modal */}
      {activeTerminal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
          <div className="w-full max-w-4xl h-[80vh] bg-white rounded-lg overflow-hidden">
            <div className="bg-gray-100 px-4 py-3 border-b flex items-center justify-between">
              <div className="flex items-center space-x-3">
                {getCliIcon(activeTerminal.type)}
                <span className="font-medium">
                  {activeTerminal.type === 'claude' ? 'Claude Code' : 'Codex'} Terminal
                </span>
              </div>
              <Button variant="outline" size="sm" onClick={handleTerminalClose}>
                닫기
              </Button>
            </div>
            <div className="h-full">
              <XTerminal
                userId={userId}
                sessionId={activeTerminal.sessionId}
                cliType={activeTerminal.type}
                onClose={handleTerminalClose}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}