"use client"

interface StockTableProps {
  data: Array<{
    name: string
    symbol: string
    price: number
    change: number
    sector: string
  }>
}

export default function StockTable({ data }: StockTableProps) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-border">
            <th className="px-2 py-2 text-left font-semibold">Symbol</th>
            <th className="px-2 py-2 text-left font-semibold">Price</th>
            <th className="px-2 py-2 text-left font-semibold">Change</th>
            <th className="px-2 py-2 text-left font-semibold">Sector</th>
          </tr>
        </thead>
        <tbody>
          {data.map((stock, idx) => (
            <tr key={idx} className="border-b border-border hover:bg-background/50">
              <td className="px-2 py-2 font-medium">{stock.symbol}</td>
              <td className="px-2 py-2">${stock.price.toFixed(2)}</td>
              <td className={`px-2 py-2 ${stock.change >= 0 ? "text-green-600" : "text-red-600"}`}>
                {stock.change >= 0 ? "+" : ""}
                {stock.change.toFixed(2)}%
              </td>
              <td className="px-2 py-2">{stock.sector}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
