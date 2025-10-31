"use client"

import { Card } from "@/components/ui/card"
import StockTable from "./stock-table"
import PerformanceChart from "./performance-chart"
import TransactionsTable from "./transactions-table"
import GenericTable from "./generic-table"

interface MessageDisplayProps {
  message: {
    role: string
    content: string
  }
}

export default function MessageDisplay({ message }: MessageDisplayProps) {
  const isUser = message.role === "user"

  const parsedContent = message.content
  let hasTable = false
  let hasChart = false
  let tableData: any = null
  let chartData = null
  let textContent = message.content
  let tableType: "stocks" | "transactions" | "generic" | null = null

  try {
    const parsed = JSON.parse(message.content)
    if (parsed.type === "table" && parsed.data) {
      hasTable = true
      tableData = parsed.data
      textContent = parsed.summary || ""
      if (Array.isArray(parsed.data) && parsed.data.length > 0) {
        const row = parsed.data[0]
        if (row && ("id" in row || "amount" in row || "fromAccount" in row)) {
          tableType = "transactions"
        } else if ("symbol" in row && "price" in row) {
          tableType = "stocks"
        } else {
          tableType = "generic"
        }
      } else {
        tableType = "generic"
      }
    } else if (parsed.type === "chart" && parsed.data) {
      hasChart = true
      chartData = parsed.data
      textContent = parsed.summary || ""
    } else if (parsed.text) {
      textContent = parsed.text
    }
  } catch {
    // Content is plain text
  }

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <Card className={`max-w-md space-y-3 p-4 ${isUser ? "bg-primary text-primary-foreground" : "bg-muted"}`}>
        {textContent && <p className="text-sm">{textContent}</p>}
        {hasTable && tableData && tableType === "stocks" && <StockTable data={tableData} />}
        {hasTable && tableData && tableType === "transactions" && <TransactionsTable data={tableData} />}
        {hasTable && tableData && tableType === "generic" && <GenericTable data={tableData} />}
        {hasChart && chartData && <PerformanceChart data={chartData} />}
      </Card>
    </div>
  )
}
