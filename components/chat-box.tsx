"use client"

import type React from "react"

import { useEffect, useState } from "react"
import { Send, Loader2, Stars } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import MessageDisplay from "./message-display"

interface Message {
  role: string
  content: string
}

interface ChatBoxProps {
  messages: Message[]
  setMessages: (messages: Message[]) => void
  queuedQuery?: string
  onQueueConsumed?: () => void
}

export default function ChatBox({ messages, setMessages, queuedQuery, onQueueConsumed }: ChatBoxProps) {
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)

  const suggestions = [
    "Show my portfolio summary for C0001",
    "Find circular transactions",
    "Detect rapid large withdrawals in the last 7 days",
    "List accounts with balances and bank names for C0001",
  ]

  const sendQuery = async (text: string) => {
    if (!text.trim()) return
    const userMessage = { role: "user", content: text }
    setMessages([...messages, userMessage])
    setInput("")
    setLoading(true)
    try {
      const response = await fetch("/api/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: text }),
      })
      const data = await response.json()
      const assistantMessage = { role: "assistant", content: JSON.stringify(data) }
      setMessages([...messages, userMessage, assistantMessage])
    } catch (error) {
      console.error("Error:", error)
      const errorMessage = { role: "assistant", content: "Sorry, I encountered an error. Please try again." }
      setMessages([...messages, userMessage, errorMessage])
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    await sendQuery(input)
  }

  const handleSuggestion = async (s: string) => {
    await sendQuery(s)
  }

  useEffect(() => {
    if (queuedQuery && queuedQuery.trim()) {
      // Execute and then consume
      sendQuery(queuedQuery)
      onQueueConsumed && onQueueConsumed()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [queuedQuery])

  return (
    <div className="space-y-6">
      <div className="max-h-96 space-y-4 overflow-y-auto rounded-lg border border-border bg-card p-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center gap-3 py-10 text-center">
            <Stars className="h-6 w-6 text-muted-foreground" />
            <p className="text-sm text-muted-foreground">Ask about your portfolio, risk, fraud patterns, or accounts.</p>
          </div>
        ) : (
          messages.map((msg, idx) => <MessageDisplay key={idx} message={msg} />)
        )}
        {loading && (
          <div className="flex items-center gap-2 text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Analyzing your query...</span>
          </div>
        )}
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2">
        <Input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about transactions, portfolio, risk, or fraud (e.g., 'Show circular transactions')"
          disabled={loading}
          className="flex-1"
        />
        <Button type="submit" disabled={loading} className="gap-2">
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
          Send
        </Button>
      </form>

      <div className="flex flex-wrap gap-2">
        {suggestions.map((s) => (
          <button
            key={s}
            onClick={() => handleSuggestion(s)}
            className="rounded-full border border-border px-3 py-1 text-xs text-muted-foreground hover:bg-background/60"
          >
            {s}
          </button>
        ))}
      </div>
    </div>
  )
}
