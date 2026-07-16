import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { Product, StockTransaction } from '../types';
import { isLowStock } from '../types';

export default function StockManager() {
  const [products, setProducts] = useState<Product[]>([]);
  const [selected, setSelected] = useState<Product | null>(null);
  const [qty, setQty] = useState(1);
  const [note, setNote] = useState('');
  const [result, setResult] = useState<StockTransaction | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.listProducts(1, 100).then((r) => setProducts(r.items)).catch(() => {});
  }, []);

  const handleAction = async (action: 'add' | 'remove' | 'adjust' | 'return' | 'damaged') => {
    if (!selected) return;
    setLoading(true);
    setError('');
    setResult(null);
    try {
      let res: StockTransaction;
      if (action === 'add') {
        res = await api.stockAdd(selected.id, { quantity: qty, note: note || undefined });
      } else if (action === 'remove') {
        res = await api.stockRemove(selected.id, { quantity: qty, note: note || undefined });
      } else if (action === 'adjust') {
        res = await api.stockAdjust(selected.id, { quantity: qty, note: note || undefined });
      } else if (action === 'return') {
        res = await api.stockReturn(selected.id, { quantity: qty, note: note || undefined });
      } else {
        res = await api.stockDamaged(selected.id, { quantity: qty, note: note || undefined });
      }
      setResult(res);
      // Refresh product
      const updated = await api.getProduct(selected.id);
      setSelected(updated);
      // Refresh list
      api.listProducts(1, 100).then((r) => setProducts(r.items)).catch(() => {});
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Product Selector */}
      <div className="lg:col-span-1 bg-white rounded-xl shadow-sm border border-slate-200 p-6">
        <h3 className="text-lg font-semibold text-slate-800 mb-4">Select Product</h3>
        <div className="space-y-2 max-h-96 overflow-y-auto">
          {products.map((p) => (
            <button
              key={p.id}
              onClick={() => { setSelected(p); setResult(null); setError(''); }}
              className={`w-full text-left px-4 py-3 rounded-lg border transition-colors ${
                selected?.id === p.id
                  ? 'border-blue-400 bg-blue-50'
                  : 'border-slate-200 hover:bg-slate-50'
              }`}
            >
              <div className="flex justify-between items-center">
                <span className="font-medium text-slate-800 text-sm">{p.name}</span>
                <span className={`text-xs font-semibold ${isLowStock(p) ? 'text-red-600' : 'text-green-600'}`}>
                  {p.current_stock}
                </span>
              </div>
              <div className="text-xs text-slate-500 mt-0.5">{p.sku} · {p.category}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Stock Actions */}
      <div className="lg:col-span-2 space-y-6">
        {selected ? (
          <>
            <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
              <h3 className="text-lg font-semibold text-slate-800 mb-2">{selected.name}</h3>
              <div className="grid grid-cols-3 gap-4 mb-6 text-sm">
                <div><span className="text-slate-500">SKU:</span> <span className="font-mono">{selected.sku}</span></div>
                <div><span className="text-slate-500">Current:</span> <span className="font-bold">{selected.current_stock}</span></div>
                <div><span className="text-slate-500">Min:</span> <span>{selected.min_stock}</span></div>
              </div>

              <div className="flex items-end gap-4">
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Quantity</label>
                  <input type="number" min={1} value={qty} onChange={(e) => setQty(Math.max(1, parseInt(e.target.value) || 1))}
                    className="w-24 px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-400 focus:outline-none" />
                </div>
                <div className="flex-1">
                  <label className="block text-xs font-medium text-slate-600 mb-1">Note</label>
                  <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Optional note..."
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-400 focus:outline-none" />
                </div>
              </div>

              <div className="flex gap-3 mt-4 flex-wrap">
                <button onClick={() => handleAction('add')} disabled={loading}
                  className="px-5 py-2 bg-green-600 text-white rounded-lg text-sm hover:bg-green-700 disabled:opacity-50">
                  ➕ Stock In
                </button>
                <button onClick={() => handleAction('remove')} disabled={loading}
                  className="px-5 py-2 bg-red-600 text-white rounded-lg text-sm hover:bg-red-700 disabled:opacity-50">
                  ➖ Stock Out
                </button>
                <button onClick={() => handleAction('adjust')} disabled={loading}
                  className="px-5 py-2 bg-amber-600 text-white rounded-lg text-sm hover:bg-amber-700 disabled:opacity-50">
                  🔄 Adjust
                </button>
                <button onClick={() => handleAction('return')} disabled={loading}
                  className="px-5 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50">
                  ↩️ Return
                </button>
                <button onClick={() => handleAction('damaged')} disabled={loading}
                  className="px-5 py-2 bg-purple-600 text-white rounded-lg text-sm hover:bg-purple-700 disabled:opacity-50">
                  💔 Damaged
                </button>
              </div>
            </div>

            {error && <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">{error}</div>}

            {result && (
              <div className="bg-green-50 border border-green-200 rounded-lg p-4 text-sm">
                <p className="font-semibold text-green-800 mb-2">✅ Stock updated</p>
                <div className="grid grid-cols-2 gap-2 text-green-700">
                  <div>Type: <span className="font-semibold">{result.type}</span></div>
                  <div>Qty: <span className="font-semibold">{result.quantity}</span></div>
                  <div>Before: {result.quantity_before}</div>
                  <div>After: <span className="font-semibold">{result.quantity_after}</span></div>
                </div>
              </div>
            )}
          </>
        ) : (
          <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-12 text-center text-slate-400">
            Select a product from the list to manage stock
          </div>
        )}
      </div>
    </div>
  );
}
