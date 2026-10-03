import React, { useState } from 'react';
import { 
  Boxes, 
  AlertTriangle, 
  ShoppingCart, 
  CheckCircle2, 
  Clock, 
  ArrowRight, 
  ShieldCheck, 
  TrendingUp, 
  Search,
  Filter
} from 'lucide-react';
import { Button } from '../components/common/Button';

interface InventoryViewPageProps {
  onPrepareReorder: (businessId: string) => void;
}

export const InventoryViewPage: React.FC<InventoryViewPageProps> = ({
  onPrepareReorder,
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [filterCategory, setFilterCategory] = useState('All');

  // Conforming to Section 10 specs
  const products = [
    {
      id: 'prod-rice',
      name: 'Ponni Boiled Rice 25kg',
      sku: 'GR-RICE-25KG',
      category: 'Provisions',
      available: 18,
      recommendedReorder: 50,
      bufferLimit: 30,
      daysToDepletion: 3,
      status: 'Low stock',
      movement: 'Fast (12 bags/day)',
      unitCost: 1150,
      supplier: 'Thanjavur Mills Co.',
    },
    {
      id: 'prod-oil',
      name: 'Refined Sunflower Oil 5L Can',
      sku: 'GR-OIL-5L',
      category: 'Provisions',
      available: 14,
      recommendedReorder: 40,
      bufferLimit: 25,
      daysToDepletion: 4,
      status: 'Low stock',
      movement: 'Fast (8 cans/day)',
      unitCost: 620,
      supplier: 'Madurai Refineries',
    },
    {
      id: 'prod-poplin',
      name: 'Cotton Poplin Fabric Bolt (60")',
      sku: 'TEX-POPLIN-01',
      category: 'Fabrics',
      available: 4,
      recommendedReorder: 15,
      bufferLimit: 12,
      daysToDepletion: 4,
      status: 'Low stock',
      movement: 'Moderate (2 bolts/week)',
      unitCost: 420,
      supplier: 'ABC Textiles Ltd.',
    },
    {
      id: 'prod-silk',
      name: 'Kanchi Pure Silk Yardage',
      sku: 'TEX-SILK-02',
      category: 'Fabrics',
      available: 2,
      recommendedReorder: 10,
      bufferLimit: 8,
      daysToDepletion: 3,
      status: 'Low stock',
      movement: 'High margin (1 cut/day)',
      unitCost: 650,
      supplier: 'Sri Balaji Silks',
    },
    {
      id: 'prod-sugar',
      name: 'Cane White Sugar 5kg Pack',
      sku: 'GR-SUGAR-5K',
      category: 'Provisions',
      available: 48,
      recommendedReorder: 0,
      bufferLimit: 20,
      daysToDepletion: 24,
      status: 'Healthy',
      movement: 'Steady (3 packs/day)',
      unitCost: 210,
      supplier: 'Arcot Sugar Syndicate',
    },
    {
      id: 'prod-linen',
      name: 'Linen Slub Natural Weave',
      sku: 'TEX-LINEN-03',
      category: 'Fabrics',
      available: 32,
      recommendedReorder: 0,
      bufferLimit: 10,
      daysToDepletion: 38,
      status: 'Healthy',
      movement: 'Steady (2 bolts/week)',
      unitCost: 580,
      supplier: 'ABC Textiles Ltd.',
    },
  ];

  const filteredProducts = products.filter(p => {
    const matchesSearch = p.name.toLowerCase().includes(searchTerm.toLowerCase()) || p.sku.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesCategory = filterCategory === 'All' || p.category === filterCategory;
    return matchesSearch && matchesCategory;
  });

  const lowStockCount = products.filter(p => p.status === 'Low stock').length;

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border-warm">
        <div>
          <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
            Inventory
          </h1>
          <p className="text-xs sm:text-sm text-ink-slate mt-1">
            Practical stock management. Consequential supplier purchases require explicit owner approval.
          </p>
        </div>

        <Button
          variant="teal"
          size="md"
          onClick={() => onPrepareReorder('biz-lakshmi')}
          icon={<ShoppingCart className="w-4 h-4" />}
        >
          Prepare Supplier Reorder
        </Button>
      </div>

      {/* Section 10 Workflow Reminder Banner */}
      <div className="p-4 rounded-card bg-bg-surface border border-border-warm shadow-subtle flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-status-amberBg border border-status-amberBorder flex items-center justify-center text-status-amber font-bold">
            !
          </div>
          <div>
            <span className="font-semibold text-brand-navy">
              12 products need attention across your stores.
            </span>
            <p className="text-ink-slate mt-0.5">
              BizCrew can draft purchase orders within pre-set contract terms. Consequential orders are paused at the approval gate.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-[11px] font-medium text-ink-muted bg-bg-ivory px-3 py-1.5 rounded-btn shrink-0">
          <span>Prepare order</span>
          <span>→</span>
          <span className="text-status-amber font-semibold">Owner approval</span>
          <span>→</span>
          <span>Place order</span>
          <span>→</span>
          <span className="text-status-green font-semibold">Verify</span>
        </div>
      </div>

      {/* Summary KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="p-4 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
          <div className="text-xs text-ink-slate">Tracked SKUs</div>
          <div className="text-2xl font-bold text-brand-navy mt-1">124</div>
          <div className="text-[11px] text-ink-muted mt-0.5">Sri Lakshmi Stores</div>
        </div>

        <div className="p-4 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
          <div className="text-xs text-ink-slate">Low-Stock Products</div>
          <div className="text-2xl font-bold text-status-amber mt-1">{lowStockCount}</div>
          <div className="text-[11px] text-status-amber font-medium mt-0.5">
            Below safety buffer
          </div>
        </div>

        <div className="p-4 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
          <div className="text-xs text-ink-slate">Next Stockout Risk</div>
          <div className="text-2xl font-bold text-brand-navy mt-1">3 days</div>
          <div className="text-[11px] text-ink-muted mt-0.5">Ponni Rice & Pure Silk</div>
        </div>

        <div className="p-4 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
          <div className="text-xs text-ink-slate">Stock Health</div>
          <div className="text-2xl font-bold text-status-green mt-1">91%</div>
          <div className="text-[11px] text-status-green mt-0.5">Balanced inventory</div>
        </div>
      </div>

      {/* Filters and Search */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="flex items-center gap-1.5">
          {['All', 'Provisions', 'Fabrics'].map((cat) => (
            <button
              key={cat}
              onClick={() => setFilterCategory(cat)}
              className={`px-3 py-1.5 rounded-btn text-xs font-medium transition-colors ${
                filterCategory === cat
                  ? 'bg-brand-navy text-white'
                  : 'bg-bg-surface text-ink-slate hover:text-brand-navy border border-border-warm'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        <div className="relative min-w-[240px]">
          <Search className="w-3.5 h-3.5 text-ink-muted absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search products or SKU..."
            className="w-full h-8 pl-8 pr-3 text-xs bg-bg-surface border border-border-warm rounded-btn focus:outline-none focus:border-action-teal text-ink-charcoal placeholder:text-ink-muted"
          />
        </div>
      </div>

      {/* Practical Inventory Table */}
      <div className="bg-bg-surface rounded-card border border-border-warm overflow-hidden shadow-subtle">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-bg-ivory border-b border-border-warm text-ink-slate font-semibold text-[11px] uppercase tracking-wider">
                <th className="py-3 px-4">Product Name & SKU</th>
                <th className="py-3 px-4">Available</th>
                <th className="py-3 px-4">Recommended Reorder</th>
                <th className="py-3 px-4">Stockout Risk</th>
                <th className="py-3 px-4">Movement</th>
                <th className="py-3 px-4">Preferred Supplier</th>
                <th className="py-3 px-4 text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-warm">
              {filteredProducts.map((p) => (
                <tr key={p.id} className="hover:bg-bg-ivory/50 transition-colors">
                  <td className="py-3 px-4">
                    <div className="font-semibold text-brand-navy">{p.name}</div>
                    <div className="text-[11px] font-mono text-ink-muted">{p.sku}</div>
                  </td>
                  <td className="py-3 px-4 font-bold text-brand-navy">
                    {p.available} units
                  </td>
                  <td className="py-3 px-4">
                    {p.recommendedReorder > 0 ? (
                      <span className="font-semibold text-action-teal">
                        +{p.recommendedReorder} units
                      </span>
                    ) : (
                      <span className="text-ink-muted">—</span>
                    )}
                  </td>
                  <td className="py-3 px-4">
                    <span className={p.daysToDepletion <= 4 ? 'text-status-amber font-semibold' : 'text-ink-slate'}>
                      {p.daysToDepletion} days
                    </span>
                  </td>
                  <td className="py-3 px-4 text-ink-slate">
                    {p.movement}
                  </td>
                  <td className="py-3 px-4 text-ink-slate">
                    {p.supplier}
                  </td>
                  <td className="py-3 px-4 text-right">
                    <span
                      className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${
                        p.status === 'Low stock'
                          ? 'bg-status-amberBg text-status-amber border-status-amberBorder'
                          : 'bg-status-greenBg text-status-green border-status-greenBorder'
                      }`}
                    >
                      {p.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="p-3 bg-bg-ivory border-t border-border-warm flex items-center justify-between text-xs text-ink-slate">
          <span>Physical counts verified against database read.</span>
          <div className="flex items-center gap-1 text-[11px] text-status-green font-medium">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Database Reread Verified</span>
          </div>
        </div>
      </div>
    </div>
  );
};
