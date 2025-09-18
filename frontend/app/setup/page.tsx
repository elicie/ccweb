'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { CheckCircle, XCircle, Download, Terminal, Loader2 } from 'lucide-react'
import CLISetupCard from '@/components/setup/CLISetupCard'

interface SystemRequirements {
  os: {
    type: string
    version: string
    machine: string
    supported: boolean
  }
  tools: Record<string, {
    installed: boolean
    version?: string
    error?: string
  }>
}

interface InstallationMethod {
  method: string
  name: string
  description: string
  commands: string[]
  supported_os: string[]
}

interface InstallationGuide {
  model: string
  title: string
  installation_methods: InstallationMethod[]
  verification: {
    command: string
    expected_output: string
  }
  requirements: string[]
  troubleshooting: Array<{
    issue: string
    solution: string
  }>
}

export default function SetupPage() {
  const [activeModel, setActiveModel] = useState<'claude' | 'codex'>('claude')
  const [systemRequirements, setSystemRequirements] = useState<SystemRequirements | null>(null)
  const [userId, setUserId] = useState<string>('')
  const [installationGuides, setInstallationGuides] = useState<Record<string, InstallationGuide>>({})
  const [installationStatus, setInstallationStatus] = useState<Record<string, any>>({})
  const [loading, setLoading] = useState(true)
  const [installing, setInstalling] = useState<string | null>(null)

  useEffect(() => {
    // Get user ID from localStorage
    const storedUserId = localStorage.getItem('userId')
    if (storedUserId) {
      setUserId(storedUserId)
      loadSetupData()
    } else {
      // Redirect to home if no user ID
      window.location.href = '/'
    }
  }, [])

  const loadSetupData = async () => {
    try {
      setLoading(true)
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'

      // Load system requirements
      const reqResponse = await fetch(`${apiBase}/api/setup/requirements`)
      const reqData = await reqResponse.json()
      setSystemRequirements(reqData.requirements)

      // Load installation guides
      const models = ['claude', 'codex']
      const guides: Record<string, InstallationGuide> = {}
      const statuses: Record<string, any> = {}

      for (const model of models) {
        // Get installation guide
        const guideResponse = await fetch(`${apiBase}/api/setup/installation/${model}`)
        const guideData = await guideResponse.json()
        guides[model] = guideData

        // Check installation status
        const statusResponse = await fetch(`${apiBase}/api/setup/check/${model}`)
        const statusData = await statusResponse.json()
        statuses[model] = statusData
      }

      setInstallationGuides(guides)
      setInstallationStatus(statuses)

    } catch (error) {
      console.error('Failed to load setup data:', error)
    } finally {
      setLoading(false)
    }
  }

  const installCLI = async (model: string, method: string) => {
    try {
      setInstalling(`${model}-${method}`)
      const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:13000'

      const response = await fetch(`${apiBase}/api/setup/install/${model}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ method }),
      })

      const result = await response.json()

      if (result.installation_result.success) {
        // Refresh installation status
        const statusResponse = await fetch(`${apiBase}/api/setup/check/${model}`)
        const statusData = await statusResponse.json()
        setInstallationStatus(prev => ({
          ...prev,
          [model]: statusData
        }))
      }

    } catch (error) {
      console.error('Installation failed:', error)
    } finally {
      setInstalling(null)
    }
  }

  const getOSIcon = (os: string) => {
    switch (os.toLowerCase()) {
      case 'darwin': return '🍎'
      case 'linux': return '🐧'
      case 'windows': return '🪟'
      default: return '💻'
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto py-8 flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin" />
      </div>
    )
  }

  return (
    <div className="container mx-auto py-8 space-y-8">
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-bold">AI CLI 도구 설치</h1>
        <p className="text-xl text-muted-foreground">
          Claude Code와 Codex CLI를 설치하고 설정하세요
        </p>
      </div>

      {/* System Requirements Card */}
      {systemRequirements && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              {getOSIcon(systemRequirements.os.type)} 시스템 요구사항
            </CardTitle>
            <CardDescription>
              현재 시스템: {systemRequirements.os.type} {systemRequirements.os.version}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {Object.entries(systemRequirements.tools).map(([tool, info]) => (
                <div key={tool} className="flex items-center gap-2">
                  {info.installed ? (
                    <CheckCircle className="h-4 w-4 text-green-500" />
                  ) : (
                    <XCircle className="h-4 w-4 text-red-500" />
                  )}
                  <span className="capitalize">{tool}</span>
                  {info.installed && (
                    <Badge variant="secondary" className="text-xs">
                      설치됨
                    </Badge>
                  )}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* CLI Setup Cards */}
      <div className="space-y-6">
        <div className="text-center space-y-2">
          <h2 className="text-2xl font-bold">CLI 도구 설정</h2>
          <p className="text-muted-foreground">
            사용하고 싶은 AI 어시스턴트를 선택하여 설정하세요
          </p>
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          <CLISetupCard cliType="claude" userId={userId} />
          <CLISetupCard cliType="codex" userId={userId} />
        </div>
      </div>

    </div>
  )
}