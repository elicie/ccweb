import './globals.css'

export const metadata = {
  title: 'Claude Code Web',
  description: 'Web interface for Claude Code and Codex AI assistants',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="ko">
      <body className="min-h-screen bg-background font-sans antialiased">
        {children}
      </body>
    </html>
  )
}
