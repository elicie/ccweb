'use client'

import { useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { X, Github, GitBranch, Folder, Bot, Code, AlertCircle, CheckCircle } from 'lucide-react'

interface CreateProjectModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: (project: any) => void
  userId: string
}

interface ProjectFormData {
  name: string
  description: string
  repo_url: string
  cli_type: 'claude' | 'codex'
  project_type: 'new' | 'existing'
}

export default function CreateProjectModal({ isOpen, onClose, onSuccess, userId }: CreateProjectModalProps) {
  const [formData, setFormData] = useState<ProjectFormData>({
    name: '',
    description: '',
    repo_url: '',
    cli_type: 'claude',
    project_type: 'new'
  })
  const [loading, setLoading] = useState(false)
  const [repoInfo, setRepoInfo] = useState<any>(null)
  const [repoError, setRepoError] = useState<string>('')

  if (!isOpen) return null

  const validateRepoUrl = (url: string) => {
    if (!url.trim()) {
      setRepoInfo(null)
      setRepoError('')
      return
    }

    // GitHub URL patterns
    const githubPatterns = [
      /^https:\/\/github\.com\/([^\/]+)\/([^\/]+?)(?:\.git)?(?:\/)?$/,
      /^git@github\.com:([^\/]+)\/([^\/]+?)(?:\.git)?$/
    ]

    // GitLab URL patterns
    const gitlabPatterns = [
      /^https:\/\/gitlab\.com\/([^\/]+)\/([^\/]+?)(?:\.git)?(?:\/)?$/,
      /^git@gitlab\.com:([^\/]+)\/([^\/]+?)(?:\.git)?$/
    ]

    let platform = ''
    let owner = ''
    let repo = ''

    // Check GitHub patterns
    for (const pattern of githubPatterns) {
      const match = url.match(pattern)
      if (match) {
        platform = 'GitHub'
        owner = match[1]
        repo = match[2]
        break
      }
    }

    // Check GitLab patterns if not GitHub
    if (!platform) {
      for (const pattern of gitlabPatterns) {
        const match = url.match(pattern)
        if (match) {
          platform = 'GitLab'
          owner = match[1]
          repo = match[2]
          break
        }
      }
    }

    if (platform) {
      setRepoInfo({ platform, owner, repo, full_name: `${owner}/${repo}` })
      setRepoError('')

      // Auto-fill project name if empty
      if (!formData.name) {
        setFormData(prev => ({ ...prev, name: repo }))
      }
    } else {
      setRepoInfo(null)
      setRepoError('지원되는 형식: GitHub 또는 GitLab URL')
    }
  }

  const handleRepoUrlChange = (url: string) => {
    setFormData(prev => ({ ...prev, repo_url: url }))
    validateRepoUrl(url)
  }

  const handleSubmit = async () => {
    if (!formData.name.trim()) {
      alert('프로젝트 이름을 입력해주세요')
      return
    }

    if (formData.project_type === 'existing' && !formData.repo_url.trim()) {
      alert('저장소 URL을 입력해주세요')
      return
    }

    if (formData.project_type === 'existing' && repoError) {
      alert('올바른 저장소 URL을 입력해주세요')
      return
    }

    try {
      setLoading(true)
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'

      const projectData = {
        name: formData.name.trim(),
        description: formData.description.trim() || '',
        repo_url: formData.repo_url.trim() || '',
        cli_type: formData.cli_type,
        project_type: formData.project_type,
        repo_info: repoInfo
      }

      const response = await fetch(`${apiBase}/api/projects`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': userId
        },
        body: JSON.stringify(projectData)
      })

      if (response.ok) {
        const result = await response.json()
        onSuccess(result.project)
        onClose()

        // Reset form
        setFormData({
          name: '',
          description: '',
          repo_url: '',
          cli_type: 'claude',
          project_type: 'new'
        })
        setRepoInfo(null)
        setRepoError('')
      } else {
        const error = await response.json()
        alert(`프로젝트 생성 실패: ${error.detail || '알 수 없는 오류'}`)
      }
    } catch (error) {
      console.error('Project creation error:', error)
      alert('프로젝트 생성 중 오류가 발생했습니다')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
      <Card className="w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-xl">새 프로젝트 만들기</CardTitle>
              <CardDescription>AI 어시스턴트와 함께할 새 프로젝트를 설정하세요</CardDescription>
            </div>
            <Button variant="ghost" size="sm" onClick={onClose}>
              <X className="h-4 w-4" />
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Project Type Selection */}
          <Tabs
            value={formData.project_type}
            onValueChange={(value) => setFormData(prev => ({ ...prev, project_type: value as 'new' | 'existing' }))}
          >
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="new" className="flex items-center space-x-2">
                <Folder className="h-4 w-4" />
                <span>새 프로젝트</span>
              </TabsTrigger>
              <TabsTrigger value="existing" className="flex items-center space-x-2">
                <GitBranch className="h-4 w-4" />
                <span>기존 저장소</span>
              </TabsTrigger>
            </TabsList>

            <TabsContent value="new" className="space-y-4 mt-6">
              <div className="text-sm text-muted-foreground">
                완전히 새로운 프로젝트를 시작합니다. AI 어시스턴트가 프로젝트 구조를 도와드립니다.
              </div>
            </TabsContent>

            <TabsContent value="existing" className="space-y-4 mt-6">
              <div className="space-y-3">
                <div>
                  <label className="text-sm font-medium">저장소 URL</label>
                  <Input
                    placeholder="https://github.com/username/repository 또는 https://gitlab.com/username/repository"
                    value={formData.repo_url}
                    onChange={(e) => handleRepoUrlChange(e.target.value)}
                  />
                  {repoError && (
                    <div className="flex items-center space-x-2 text-sm text-red-600 mt-1">
                      <AlertCircle className="h-4 w-4" />
                      <span>{repoError}</span>
                    </div>
                  )}
                  {repoInfo && (
                    <div className="flex items-center space-x-2 text-sm text-green-600 mt-1">
                      <CheckCircle className="h-4 w-4" />
                      <span>{repoInfo.platform} 저장소: {repoInfo.full_name}</span>
                    </div>
                  )}
                </div>
              </div>
            </TabsContent>
          </Tabs>

          {/* Basic Information */}
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium">프로젝트 이름 *</label>
              <Input
                placeholder="my-awesome-project"
                value={formData.name}
                onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              />
            </div>

            <div>
              <label className="text-sm font-medium">설명 (선택사항)</label>
              <Input
                placeholder="프로젝트에 대한 간단한 설명"
                value={formData.description}
                onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              />
            </div>
          </div>

          {/* AI Assistant Selection */}
          <div className="space-y-3">
            <label className="text-sm font-medium">AI 어시스턴트 선택</label>
            <div className="grid grid-cols-2 gap-3">
              <Card
                className={`cursor-pointer transition-colors ${
                  formData.cli_type === 'claude' ? 'border-primary bg-primary/5' : 'hover:bg-muted/50'
                }`}
                onClick={() => setFormData(prev => ({ ...prev, cli_type: 'claude' }))}
              >
                <CardContent className="p-4 text-center">
                  <Bot className="h-8 w-8 mx-auto mb-2 text-primary" />
                  <div className="font-medium">Claude</div>
                  <div className="text-xs text-muted-foreground">Anthropic의 AI 어시스턴트</div>
                </CardContent>
              </Card>

              <Card
                className={`cursor-pointer transition-colors ${
                  formData.cli_type === 'codex' ? 'border-primary bg-primary/5' : 'hover:bg-muted/50'
                }`}
                onClick={() => setFormData(prev => ({ ...prev, cli_type: 'codex' }))}
              >
                <CardContent className="p-4 text-center">
                  <Code className="h-8 w-8 mx-auto mb-2 text-primary" />
                  <div className="font-medium">Codex</div>
                  <div className="text-xs text-muted-foreground">OpenAI의 코드 어시스턴트</div>
                </CardContent>
              </Card>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex justify-end space-x-3 pt-4 border-t">
            <Button variant="outline" onClick={onClose} disabled={loading}>
              취소
            </Button>
            <Button onClick={handleSubmit} disabled={loading}>
              {loading ? '생성 중...' : '프로젝트 생성'}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}