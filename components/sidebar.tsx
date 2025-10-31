"use client"

interface SidebarProps {
  onQuickQuery: (q: string) => void
}

export default function Sidebar({ onQuickQuery }: SidebarProps) {
  const quickQueries = [
    "Show all transactions",
    "Show my transactions for C0001",
    "Find circular transactions",
    "Detect rapid large withdrawals in the last 7 days",
    "List accounts with balances for C0001",
    "Show high-risk customers",
  ]

  return (
    <aside className="hidden lg:block w-80 shrink-0 border-l border-border p-4 space-y-4">
      <div>
        <h3 className="mb-2 text-sm font-semibold">Quick actions</h3>
        <div className="flex flex-col gap-2">
          {quickQueries.map((q) => (
            <button
              key={q}
              onClick={() => onQuickQuery(q)}
              className="rounded border border-border px-3 py-2 text-left text-sm hover:bg-background/60"
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      <div>
        <h3 className="mb-2 text-sm font-semibold">Tips</h3>
        <ul className="list-disc pl-5 text-xs text-muted-foreground space-y-1">
          <li>Include customerId (e.g., C0001) to scope results.</li>
          <li>Try natural language like “portfolio summary last 30 days”.</li>
          <li>Use the graph DB for relationship questions.</li>
        </ul>
      </div>
    </aside>
  )
}
