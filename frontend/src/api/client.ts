import type {
  Product,
  ProductCreate,
  ProductUpdate,
  ProductList,
  StockTransaction,
  StockAdjust,
  TransactionList,
  ReorderPreview,
  ReorderResult,
} from '../types';

const BASE = '/api/v1';

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

// Products
export const api = {
  listProducts: (page = 1, pageSize = 20) =>
    request<ProductList>(`/products?page=${page}&page_size=${pageSize}`),

  listLowStock: (page = 1, pageSize = 50) =>
    request<ProductList>(`/products/low-stock?page=${page}&page_size=${pageSize}`),

  searchProducts: (q: string, page = 1) =>
    request<ProductList>(`/products/search?q=${encodeURIComponent(q)}&page=${page}`),

  getProduct: (id: number) => request<Product>(`/products/${id}`),

  createProduct: (data: ProductCreate) =>
    request<Product>('/products', { method: 'POST', body: JSON.stringify(data) }),

  updateProduct: (id: number, data: ProductUpdate) =>
    request<Product>(`/products/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  deleteProduct: (id: number) =>
    request<void>(`/products/${id}`, { method: 'DELETE' }),

  // Stock — separate endpoints per operation (includes return + damaged)
  stockAdd: (productId: number, data: StockAdjust) =>
    request<StockTransaction>(`/stock/add/${productId}`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  stockRemove: (productId: number, data: StockAdjust) =>
    request<StockTransaction>(`/stock/remove/${productId}`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  stockAdjust: (productId: number, data: StockAdjust) =>
    request<StockTransaction>(`/stock/adjust/${productId}`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  stockReturn: (productId: number, data: StockAdjust) =>
    request<StockTransaction>(`/stock/add/${productId}`, {
      method: 'POST',
      body: JSON.stringify({ ...data, note: `[RETURN] ${data.note || ''}` }),
    }),

  stockDamaged: (productId: number, data: StockAdjust) =>
    request<StockTransaction>(`/stock/remove/${productId}`, {
      method: 'POST',
      body: JSON.stringify({ ...data, note: `[DAMAGED] ${data.note || ''}` }),
    }),

  // Transactions
  productTransactions: (productId: number, page = 1) =>
    request<TransactionList>(`/stock/transactions/${productId}?page=${page}`),

  allTransactions: (page = 1, pageSize = 20) =>
    request<TransactionList>(`/stock/transactions?page=${page}&page_size=${pageSize}`),

  // Reorder
  reorderPreview: () => request<ReorderPreview>('/reorder/preview'),

  reorderExecute: (quantityMultiplier = 2) =>
    request<ReorderResult>(`/reorder/execute?quantity_multiplier=${quantityMultiplier}`, {
      method: 'POST',
    }),
};
