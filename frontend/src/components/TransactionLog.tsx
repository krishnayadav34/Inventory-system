import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { StockTransaction } from '../types';

interface TransactionWithProduct extends StockTransaction {
  product_name?: string;
}

export default function TransactionLog() {
  const [movements, setMovements] = useState<TransactionWithProduct[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const pageSize = 20;

  useEffect(() => {
    setLoading(true);
    // Fetch all transactions + product names in parallel
    Promise.all([
      api.allTransactions(page, pageSize),
      api.listProducts(1, 100),
    ])
      .then(([txList, prodList]) => {
        const productMap = new Map(prodList.items.map((p) => [p.id, p.name]));
        const enriched = txList.items.map((tx) => ({
          ...tx,
          product_name: productMap.get(tx.product_id) || `#${tx.product_id}`,
        }));
        setMovements(enriched);
        setTotal(txList.total);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [page]);

  const totalPages = Math.ceil(total / pageSize);

  const typeColors: Record<string, string> = {
    stock_in: 'bg-green-100 text-green-700',
    stock_out: 'bg-red-100 text-red-700',
    adjust: 'bg-amber-100 text-amber-700',
    return: 'bg-blue-100 text-blue-700',
    damaged: 'bg-purple-100 text-purple-700',
  };

  if (loading) return <div className="text-center py-12 text-slate-500">Loading transactions...</div>;
  if (error) return <div className="text-center py-12 text-red-500">Error: {error}</div>;

  return (
    <div>
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 border-b border-slate-200">
            <tr className="text-left text-slate-600">
              <th className="px-4 py-3 font-medium">ID</th>
              <th className="px-4 py-3 font-medium">Product</th>
              <th className="px-4 py-3 font-medium">Type</th>
              <th className="px-4 py-3 font-medium text-right">Qty</th>
              <th className="px-4 py-3 font-medium text-right">Before</th>
              <th className="px-4 py-3 font-medium text-right">After</th>
              <th className="px-4 py-3 font-medium">Note</th>
              <th className="px-4 py-3 font-medium">Time</th>
            </tr>
          </thead>
          <tbody>
            {movements.map((tx) => (
              <tr key={tx.id} className="border-b border-slate-100 hover:bg-slate-50">
                <td className="px-4 py-3 font-mono text-xs text-slate-500">{tx.id}</td>
                <td className="px-4 py-3 text-slate-800 font-medium text-xs">{tx.product_name}</td>
                <td className="px-4 py-3">
                  <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${typeColors[tx.type] || 'bg-slate-100 text-slate-700'}`}>
                    {tx.type}
                  </span>
                </td>
                <td className="px-4 py-3 text-right font-semibold">{tx.quantity}</td>
                <td className="px-4 py-3 text-right text-slate-600">{tx.quantity_before}</td>
                <td className="px-4 py-3 text-right font-semibold text-slate-800">{tx.quantity_after}</td>
                <td className="px-4 py-3 text-slate-500 text-xs max-w-[200px] truncate">{tx.note || '—'}</td>
                <td className="px-4 py-3 text-xs text-slate-500">
                  {new Date(tx.created_at).toLocaleString('th-TH', { dateStyle: 'short', timeStyle: 'medium' })}
                </td>
              </tr>
            ))}
            {!movements.length && (
              <tr>
                <td colSpan={8} className="px-4 py-12 text-center text-slate-400">No transactions yet</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="flex justify-center gap-2 mt-4">
          {Array.from({ length: totalPages }, (_, i) => (
            <button key={i} onClick={() => setPage(i + 1)}
              className={`px-3 py-1 rounded text-sm ${
                page === i + 1 ? 'bg-blue-600 text-white' : 'bg-white border border-slate-300 text-slate-600 hover:bg-slate-50'
              }`}>
              {i + 1}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
