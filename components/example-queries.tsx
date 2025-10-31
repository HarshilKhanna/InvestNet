"use client"

import { Button } from "@/components/ui/button"

interface ExampleQueriesProps {
  onQuickQuery: (query: string) => void
}

export default function ExampleQueries({ onQuickQuery }: ExampleQueriesProps) {
  const examples = [
    "Show my portfolio summary for C0001",
    "Find circular transactions",
    "Detect rapid large withdrawals in the last 7 days",
    "List accounts with balances and bank names for C0001",
  ]

  return (
    <div className="mt-8 space-y-4">
      <h2 className="text-center text-lg font-semibold text-foreground">Try asking about:</h2>
      <div className="grid gap-3 sm:grid-cols-2">
        {examples.map((example, idx) => (
          <Button
            key={idx}
            variant="outline"
            onClick={() => onQuickQuery(example)}
            className="h-auto whitespace-normal py-3 text-left"
          >
            {example}
          </Button>
        ))}
      </div>
    </div>
  )
}
