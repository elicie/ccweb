'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'

export default function HomePage() {
  const router = useRouter()
  const [userId, setUserId] = useState('')

  const handleStart = () => {
    if (userId.trim()) {
      // Store user ID in localStorage for prototype
      localStorage.setItem('userId', userId.trim())
      router.push('/dashboard')
    } else {
      alert('사용자 ID를 입력해주세요')
    }
  }

  const handleAuth = () => {
    if (userId.trim()) {
      localStorage.setItem('userId', userId.trim())
      router.push('/auth')
    } else {
      alert('사용자 ID를 입력해주세요')
    }
  }

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <CardTitle className="text-2xl font-bold">Claude Code Web</CardTitle>
          <CardDescription>
            Web interface for Claude Code and Codex AI assistants
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <label htmlFor="userId" className="text-sm font-medium">
              사용자 ID (프로토타입용)
            </label>
            <Input
              id="userId"
              type="text"
              value={userId}
              onChange={(e) => setUserId(e.target.value)}
              placeholder="원하는 사용자 ID를 입력하세요"
            />
          </div>
          <Button
            onClick={handleStart}
            className="w-full"
          >
            Get Started
          </Button>
          <Button
            onClick={handleAuth}
            variant="outline"
            className="w-full"
          >
            Authentication Setup
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}