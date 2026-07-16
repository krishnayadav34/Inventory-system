import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { ReorderItem, ReorderResult } from '../types';

export default function ReorderPage() {
  const [items, setItems] = useState<ReorderItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [executing, setExecuting] = useState(false);
  const [result, setResult] = useState<ReorderResult | null>(null);
  const [lowStockCount, setLowStockCount] = useState(0);
  const [totalUnits, setTotalUnits] = useState(0);
  const [totalCost, setTotalCost] = useState(0);

  const loadPreview = () => {
    setLoading(true);
    setError('');
    api.reorderPreview()
      .then((preview) => {
        setItems(preview.items);
        setLowStockCount(preview.low_stock_count);
        setTotalUnits(preview.total_units);
        setTotalCost(preview.total_cost);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => { loadPreview(); }, []);

  const handleExecute = async () => {
    if (!confirm(`Confirm restock ${items.length} items? Total: ฿${totalCost.toLocaleString('th-TH', { minimumFractionDigits: 2 })}`)) return;
    setExecuting(true);
    setError('');
    try {
      const res = await api.reorderExecute(2);
      setResult(res);
      // Reload preview after execution
      loadPreview();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setExecuting(false);
    }
  };

  if (loading) return <div className="text-center py-12 text-slate-500">Loading reorder preview...</div>;
  if (error && !items.length) return <div className="text-center py-12 text-red-500">Error: {error}</div>;

  return (
    <div>
      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          <div className="flex items-center justify-between mb-3">
            <span className="text-2xl">⚠️</span>
            <span className="w-3 h-3 rounded-full bg-amber-500" />
          </div>
          <p className="text-sm text-slate-500 mb-1">Low Stock Items</p>
          <p className="text-2xl font-bold text-amber-600">{lowStockCount}</p>
        </div>
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          <div className="flex items-center justify-between mb-3">
            <span className="text-2xl">📦</span>
            <span className="w-3 h-3 rounded-full bg-blue-500" />
          </div>
          <p className="text-sm text-slate-500 mb-1">Total Units to Restock</p>
          <p className="text-2xl font-bold text-blue-600">{totalUnits.toLocaleString()}</p>
        </div>
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          <div className="flex items-center justify-between mb-3">
            <span className="text-2xl">💰</span>
            <span className="w-3 h-3 rounded-full bg-purple-500" />
          </div>
          <p className="text-sm text-slate-500 mb-1">Estimated Total Cost</p>
          <p className="text-2xl font-bold text-purple-600">
            ฿{totalCost.toLocaleString('th-TH', { minimumFractionDigits: 2 })}
          </p>
        </div>
      </div>

      {/* Success Result */}
      {result && (
        <div className="bg-green-50 border border-green-200 rounded-xl p-6 mb-6">
          <h3 className="text-lg font-semibold text-green-800 mb-2">✅ {result.message}</h3>
          <div className="flex gap-6 text-sm text-green-700">
            <span>Items: <strong>{result.items_restocked}</strong></span>
            <span>Units Added: <strong>{result.total_units_added.toLocaleString()}</strong></span>
            <span>Total Cost: <strong>฿{result.total_cost.toLocaleString('th-TH', { minimumFractionDigits: 2 })}</strong></span>
          </div>
        </div>
      )}

      {/* Error */}
      {error && items.length > 0 && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm mb-6">{error}</div>
      )}

      {/* Execute Button */}
      {items.length > 0 && (
        <div className="mb-6">
          <button
            onClick={handleExecute}
            disabled={executing}
            className="px-6 py-3 bg-green-600 text-white rounded-lg text-sm font-semibold hover:bg-green-700 disabled:opacity-50 transition-colors"
          >
            {executing ? '⏳ Restocking...' : `🚀 Execute Restock (${items.length} items)`}
          </button>
        </div>
      )}

      {/* Reorder Table */}
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 border-b border-slate-200">
            <tr className="text-left text-slate-600">
              <th className="px-4 py-3 font-medium">SKU</th>
              <th className="px-4 py-3 font-medium">Name</th>
              <th className="px-4 py-3 font-medium text-right">Current</th>
              <th className="px-4 py-3 font-medium text-right">Min</th>
              <th className="px-4 py-3 font-medium text-right">Max</th>
              <th className="px-4 py-3 font-medium text-right">Reorder Qty</th>
              <th className="px-4 py-3 font-medium text-right">Unit Cost</th>
              <th className="px-4 py-3 font-medium text-right">Total Cost</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id} className="border-b border-slate-100 hover:bg-slate-50">
                <td className="px-4 py-3 font-mono text-xs text-slate-600">{item.sku}</td>
                <td className="px-4 py-3 font-medium text-slate-800">{item.name}</td>
                <td className="px-4 py-3 text-right">
                  <span className="font-semibold text-red-600">{item.current_stock}</span>
                </td>
                <td className="px-4 py-3 text-right text-slate-500">{item.min_stock}</td>
                <td className="px-4 py-3 text-right text-slate-500">{item.max_stock}</td>
                <td className="px-4 py-3 text-right">
                  <span className="font-semibold text-blue-600">{item.reorder_quantity}</span>
                </td>
                <td className="px-4 py-3 text-right text-slate-600">฿{item.cost_price?.toFixed(2)}</td>
                <td className="px-4 py-3 text-right font-semibold text-purple-600">
                  ฿{item.total_cost.toLocaleString('th-TH', { minimumFractionDigits: 2 })}
                </td>
              </tr>
            ))}
            {!items.length && (
              <tr>
                <td colSpan={8} className="px-4 py-12 text-center text-slate-400">
                  🎉 All products are well stocked! No reorder needed.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
