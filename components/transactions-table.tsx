"use client"

interface TransactionRow {
  id: string
  date: string
  type: string
  amount: number
  fromAccount?: string
  toAccount?: string
}

export default function TransactionsTable({ data }: { data: TransactionRow[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-border">
            <th className="px-2 py-2 text-left font-semibold">ID</th>
            <th className="px-2 py-2 text-left font-semibold">Date</th>
            <th className="px-2 py-2 text-left font-semibold">Type</th>
            <th className="px-2 py-2 text-left font-semibold">Amount</th>
            <th className="px-2 py-2 text-left font-semibold">From</th>
            <th className="px-2 py-2 text-left font-semibold">To</th>
          </tr>
        </thead>
        <tbody>
          {data.map((t, idx) => (
            <tr key={idx} className="border-b border-border hover:bg-background/50">
              <td className="px-2 py-2 font-medium">{t.id || "-"}</td>
              <td className="px-2 py-2">{t.date || "-"}</td>
              <td className="px-2 py-2">{t.type || "-"}</td>
              <td className="px-2 py-2">
                {t.amount != null ? `$${Number(t.amount).toFixed(2)}` : "-"}
              </td>
              <td className="px-2 py-2">{t.fromAccount || "-"}</td>
              <td className="px-2 py-2">{t.toAccount || "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
