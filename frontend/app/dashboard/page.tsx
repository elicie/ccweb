'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Plus, FolderOpen, Settings, Terminal, Code, Bot } from 'lucide-react'
import CreateProjectModal from '@/components/project/CreateProjectModal'

interface Project {
  id: string
  name: string
  description: string
  created_at: string
  last_modified: string
  cli_type: 'claude' | 'codex'
  status: 'active' | 'inactive'
}

export default function DashboardPage() {
  const router = useRouter()
  const [userId, setUserId] = useState<string>('')
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)

  useEffect(() => {
    // Get user ID from localStorage
    const storedUserId = localStorage.getItem('userId')
    if (storedUserId) {
      setUserId(storedUserId)
      loadProjects(storedUserId)
    } else {
      // Redirect to home if no user ID
      window.location.href = '/'
    }
  }, [])

  const loadProjects = async (userId: string) => {
    try {
      setLoading(true)
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'

      const response = await fetch(`${apiBase}/api/projects`, {
        headers: {
          'X-User-ID': userId
        }
      })

      if (response.ok) {
        const data = await response.json()
        setProjects(data.projects || [])
      }
    } catch (error) {
      console.error('Failed to load projects:', error)
    } finally {
      setLoading(false)
    }
  }

  const createNewProject = () => {
    setShowCreateModal(true)
  }

  const handleProjectCreated = (project: Project) => {
    setProjects(prev => [project, ...prev])
    setShowCreateModal(false)
  }

  const openProject = (projectId: string) => {
    router.push(`/projects/${projectId}`)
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

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card/50 backdrop-blur">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <h1 className="text-2xl font-bold">Claude Code Web</h1>
              <Badge variant="secondary">사용자: {userId}</Badge>
            </div>
            <div className="flex items-center space-x-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => router.push('/setup')}
              >
                <Settings className="h-4 w-4 mr-2" />
                설정
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => router.push('/auth')}
              >
                <Terminal className="h-4 w-4 mr-2" />
                인증
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-3xl font-bold">프로젝트</h2>
            <p className="text-muted-foreground">AI 어시스턴트와 함께하는 코딩 프로젝트</p>
          </div>
          <Button onClick={createNewProject} className="flex items-center">
            <Plus className="h-4 w-4 mr-2" />
            새 프로젝트
          </Button>
        </div>

        {projects.length === 0 ? (
          // Empty State
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <div className="rounded-full bg-muted p-6 mb-6">
              <FolderOpen className="h-12 w-12 text-muted-foreground" />
            </div>
            <h3 className="text-xl font-semibold mb-2">아직 프로젝트가 없습니다</h3>
            <p className="text-muted-foreground mb-6 max-w-md">
              Claude Code 또는 Codex와 함께 첫 번째 프로젝트를 시작해보세요.
              AI 어시스턴트가 코딩을 도와드립니다.
            </p>
            <div className="flex flex-col sm:flex-row gap-4">
              <Button onClick={createNewProject} className="flex items-center">
                <Code className="h-4 w-4 mr-2" />
                첫 프로젝트 만들기
              </Button>
              <Button variant="outline" onClick={() => router.push('/setup')}>
                <Settings className="h-4 w-4 mr-2" />
                CLI 설정하기
              </Button>
            </div>
          </div>
        ) : (
          // Projects Grid
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {projects.map((project) => (
              <Card key={project.id} className="hover:shadow-lg transition-shadow cursor-pointer">
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-lg">{project.name}</CardTitle>
                    <div className="flex items-center space-x-2">
                      <Badge variant={project.cli_type === 'claude' ? 'default' : 'secondary'}>
                        {project.cli_type === 'claude' ? (
                          <Bot className="h-3 w-3 mr-1" />
                        ) : (
                          <Code className="h-3 w-3 mr-1" />
                        )}
                        {project.cli_type}
                      </Badge>
                      <Badge variant={project.status === 'active' ? 'default' : 'secondary'}>
                        {project.status}
                      </Badge>
                    </div>
                  </div>
                  <CardDescription>{project.description}</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-between text-sm text-muted-foreground">
                    <span>생성: {new Date(project.created_at).toLocaleDateString('ko-KR')}</span>
                    <span>수정: {new Date(project.last_modified).toLocaleDateString('ko-KR')}</span>
                  </div>
                  <Button
                    className="w-full mt-4"
                    onClick={() => openProject(project.id)}
                  >
                    <FolderOpen className="h-4 w-4 mr-2" />
                    프로젝트 열기
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Create Project Modal */}
        <CreateProjectModal
          isOpen={showCreateModal}
          onClose={() => setShowCreateModal(false)}
          onSuccess={handleProjectCreated}
          userId={userId}
        />
      </main>
    </div>
  )
}