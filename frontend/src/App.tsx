import { useState } from 'react';
import Layout from './components/Layout';
import Dashboard from './components/Dashboard';
import ProductList from './components/ProductList';
import StockManager from './components/StockManager';
import TransactionLog from './components/TransactionLog';
import ReorderPage from './components/ReorderPage';

type Tab = 'dashboard' | 'products' | 'stock' | 'transactions' | 'reorder';

export default function App() {
  const [tab, setTab] = useState<Tab>('dashboard');

  const renderTab = () => {
    switch (tab) {
      case 'dashboard':    return <Dashboard />;
      case 'products':     return <ProductList />;
      case 'stock':        return <StockManager />;
      case 'transactions': return <TransactionLog />;
      case 'reorder':      return <ReorderPage />;
    }
  };

  return (
    <Layout activeTab={tab} onTabChange={(t) => setTab(t as Tab)}>
      {renderTab()}
    </Layout>
  );
}
