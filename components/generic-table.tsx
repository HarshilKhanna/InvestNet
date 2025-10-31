"use client"

export default function GenericTable({ data }: { data: Array<Record<string, any>> }) {
  if (!Array.isArray(data) || data.length === 0) return null
  const columns = Array.from(
    data.reduce<Set<string>>((set, row) => {
      Object.keys(row || {}).forEach((k) => set.add(k))
      return set
    }, new Set())
  )

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-border">
            {columns.map((c) => (
              <th key={c} className="px-2 py-2 text-left font-semibold">{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, idx) => (
            <tr key={idx} className="border-b border-border hover:bg-background/50">
              {columns.map((c) => (
                <td key={c} className="px-2 py-2">{String(row?.[c] ?? "-")}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
