import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { Product } from '../types';

export default function Dashboard() {
  const [products, setProducts] = useState<Product[]>([]);
  const [lowStock, setLowStock] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([
      api.listProducts(1, 100),
      api.listLowStock(1, 50),
    ])
      .then(([all, low]) => {
        setProducts(all.items);
        setLowStock(low.items);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-center py-12 text-slate-500">Loading dashboard...</div>;
  if (error) return <div className="text-center py-12 text-red-500">Error: {error}</div>;

  const totalItems = products.reduce((sum, p) => sum + p.current_stock, 0);
  const totalValue = products.reduce((sum, p) => sum + p.cost_price * p.current_stock, 0);
  const outOfStock = products.filter((p) => p.current_stock === 0).length;

  const cards = [
    { label: 'Total Products', value: products.length, color: 'bg-blue-500', icon: '📦' },
    { label: 'Total Items', value: totalItems.toLocaleString(), color: 'bg-green-500', icon: '📊' },
    { label: 'Low Stock', value: lowStock.length, color: 'bg-amber-500', icon: '⚠️' },
    { label: 'Stock Value', value: `฿${totalValue.toLocaleString('th-TH', { minimumFractionDigits: 2 })}`, color: 'bg-purple-500', icon: '💰' },
  ];

  return (
    <div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {cards.map((card) => (
          <div key={card.label} className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
            <div className="flex items-center justify-between mb-3">
              <span className="text-2xl">{card.icon}</span>
              <span className={`w-3 h-3 rounded-full ${card.color}`} />
            </div>
            <p className="text-sm text-slate-500 mb-1">{card.label}</p>
            <p className="text-2xl font-bold text-slate-800">{card.value}</p>
          </div>
        ))}
      </div>

      {/* Low Stock Alerts */}
      {lowStock.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-amber-200 p-6">
          <h3 className="text-lg font-semibold text-amber-700 mb-4">⚠️ Stock Alerts</h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-100">
                <th className="pb-2 font-medium">SKU</th>
                <th className="pb-2 font-medium">Name</th>
                <th className="pb-2 font-medium">Stock</th>
                <th className="pb-2 font-medium">Min</th>
                <th className="pb-2 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {lowStock.map((p) => (
                <tr key={p.id} className="border-b border-slate-50">
                  <td className="py-2 text-slate-600 font-mono text-xs">{p.sku}</td>
                  <td className="py-2 text-slate-800">{p.name}</td>
                  <td className="py-2 font-semibold text-red-600">{p.current_stock}</td>
                  <td className="py-2 text-slate-500">{p.min_stock}</td>
                  <td className="py-2">
                    <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${
                      p.current_stock === 0 ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-700'
                    }`}>
                      {p.current_stock === 0 ? 'OUT' : 'LOW'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Out of Stock */}
      {outOfStock > 0 && !lowStock.length && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-700 mt-4">
          ⚠️ {outOfStock} product{outOfStock > 1 ? 's' : ''} out of stock
        </div>
      )}
    </div>
  );
}
