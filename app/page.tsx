"use client"

import { useState } from "react"
import Header from "@/components/header"
import ChatBox from "@/components/chat-box"
import ExampleQueries from "@/components/example-queries"
import Sidebar from "@/components/sidebar"

export default function Home() {
  const [messages, setMessages] = useState<Array<{ role: string; content: string }>>([])
  const [isDark, setIsDark] = useState(false)
  const [queuedQuery, setQueuedQuery] = useState<string>("")

  const handleQuickQuery = (q: string) => {
    setQueuedQuery(q)
  }

  return (
    <div className={isDark ? "dark" : ""}>
      <div className="min-h-screen bg-background text-foreground">
        <Header isDark={isDark} setIsDark={setIsDark} />
        <main className="mx-auto max-w-7xl px-4 py-8">
          <div className="flex gap-6">
            <div className="flex-1">
              <div className="mx-auto w-full max-w-3xl">
                <ChatBox
                  messages={messages}
                  setMessages={setMessages}
                  queuedQuery={queuedQuery}
                  onQueueConsumed={() => setQueuedQuery("")}
                />
                {messages.length === 0 && <ExampleQueries onQuickQuery={handleQuickQuery} />}
              </div>
            </div>
            <Sidebar onQuickQuery={handleQuickQuery} />
          </div>
        </main>
      </div>
    </div>
  )
}
