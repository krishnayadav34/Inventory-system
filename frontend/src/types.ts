export interface Product {
  id: number;
  name: string;
  sku: string;
  category: string;
  description: string | null;
  unit: string;
  current_stock: number;
  min_stock: number;
  max_stock: number;
  unit_price: number;
  cost_price: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// Computed helpers
export function isLowStock(p: Product): boolean {
  return p.current_stock <= p.min_stock;
}

export interface ProductCreate {
  name: string;
  sku: string;
  category?: string;
  description?: string;
  unit?: string;
  current_stock?: number;
  min_stock?: number;
  max_stock?: number;
  unit_price?: number;
  cost_price?: number;
}

export interface ProductUpdate {
  name?: string;
  sku?: string;
  category?: string;
  description?: string;
  unit?: string;
  min_stock?: number;
  max_stock?: number;
  unit_price?: number;
  cost_price?: number;
}

export interface ProductList {
  total: number;
  page: number;
  page_size: number;
  items: Product[];
}

export interface StockTransaction {
  id: number;
  product_id: number;
  type: string;
  quantity: number;
  quantity_before: number;
  quantity_after: number;
  note: string | null;
  created_at: string;
}

export interface StockAdjust {
  quantity: number;
  note?: string;
}

export interface TransactionList {
  total: number;
  page: number;
  page_size: number;
  items: StockTransaction[];
}

export interface ReorderItem {
  id: number;
  sku: string;
  name: string;
  current_stock: number;
  min_stock: number;
  max_stock: number;
  unit_price: number;
  cost_price: number;
  reorder_quantity: number;
  total_cost: number;
}

export interface ReorderPreview {
  low_stock_count: number;
  items: ReorderItem[];
  total_units: number;
  total_cost: number;
}

export interface ReorderResult {
  message: string;
  items_restocked: number;
  total_units_added: number;
  total_cost: number;
  details: ReorderItem[];
}
