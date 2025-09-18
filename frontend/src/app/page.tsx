import { Button } from "@/components/ui/button";
import { Code, Zap, Github } from "lucide-react";

export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800">
      <div className="container mx-auto px-4 py-16">
        <div className="text-center mb-16">
          <div className="flex justify-center mb-6">
            <div className="p-4 bg-primary/10 rounded-full">
              <Code className="h-12 w-12 text-primary" />
            </div>
          </div>
          <h1 className="text-4xl md:text-6xl font-bold mb-4 bg-gradient-to-r from-primary to-purple-600 bg-clip-text text-transparent">
            Claude Code Web
          </h1>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto mb-8">
            Powerful web interface for Claude Code and Codex automation.
            Transform your repositories with AI-powered code generation and modification.
          </p>
          <div className="flex gap-4 justify-center">
            <Button size="lg" className="gap-2">
              <Zap className="h-5 w-5" />
              Get Started
            </Button>
            <Button variant="outline" size="lg" className="gap-2">
              <Github className="h-5 w-5" />
              View GitHub
            </Button>
          </div>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8 max-w-6xl mx-auto">
          <div className="bg-card rounded-lg p-6 shadow-sm border">
            <div className="p-2 bg-blue-100 dark:bg-blue-900/20 rounded-lg w-fit mb-4">
              <Code className="h-6 w-6 text-blue-600 dark:text-blue-400" />
            </div>
            <h3 className="text-xl font-semibold mb-2">Claude Code</h3>
            <p className="text-muted-foreground">
              Leverage Anthropic's Claude for intelligent code generation,
              refactoring, and repository modifications.
            </p>
          </div>

          <div className="bg-card rounded-lg p-6 shadow-sm border">
            <div className="p-2 bg-green-100 dark:bg-green-900/20 rounded-lg w-fit mb-4">
              <Zap className="h-6 w-6 text-green-600 dark:text-green-400" />
            </div>
            <h3 className="text-xl font-semibold mb-2">OpenAI Codex</h3>
            <p className="text-muted-foreground">
              Harness the power of OpenAI's Codex for advanced programming tasks
              and automated code solutions.
            </p>
          </div>

          <div className="bg-card rounded-lg p-6 shadow-sm border">
            <div className="p-2 bg-purple-100 dark:bg-purple-900/20 rounded-lg w-fit mb-4">
              <Github className="h-6 w-6 text-purple-600 dark:text-purple-400" />
            </div>
            <h3 className="text-xl font-semibold mb-2">GitHub Integration</h3>
            <p className="text-muted-foreground">
              Seamless integration with GitHub for automated pull requests,
              branch management, and repository operations.
            </p>
          </div>
        </div>

        <div className="mt-16 text-center">
          <h2 className="text-2xl font-semibold mb-4">Ready to automate your coding workflow?</h2>
          <p className="text-muted-foreground mb-8">
            Start by connecting your GitHub repository and choosing your preferred AI model.
          </p>
          <Button size="lg" className="gap-2">
            <Zap className="h-5 w-5" />
            Start Automation
          </Button>
        </div>
      </div>
    </div>
  );
}
