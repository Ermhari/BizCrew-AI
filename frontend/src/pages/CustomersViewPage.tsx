import React, { useState } from 'react';
import { 
  Users, 
  Search, 
  Sparkles, 
  ShieldCheck, 
  Clock, 
  TrendingUp, 
  ChevronRight,
  ShoppingBag
} from 'lucide-react';
import { Button } from '../components/common/Button';

interface CustomersViewPageProps {
  onWinbackAction: (businessId: string) => void;
}

export const CustomersViewPage: React.FC<CustomersViewPageProps> = ({
  onWinbackAction,
}) => {
  const [activeSegment, setActiveSegment] = useState('All');
  const [search, setSearch] = useState('');

  const customerList = [
    {
      id: 'c-1',
      name: 'Kavitha Ramaswamy',
      phone: '+91 ••••• ••492',
      email: 'kavitha.r@example.com',
      segment: 'Inactive',
      lastPurchase: '68 days ago',
      lastItems: 'Cotton Poplin (3m), Sugar 5kg',
      totalSpent: 48200,
      totalOrders: 14,
    },
    {
      id: 'c-2',
      name: 'Sundaram Boutique',
      phone: '+91 ••••• ••105',
      email: 'sundaram.tex@example.com',
      segment: 'Inactive',
      lastPurchase: '62 days ago',
      lastItems: 'Kanchi Silk (10m)',
      totalSpent: 89000,
      totalOrders: 8,
    },
    {
      id: 'c-3',
      name: 'Murugan Silks & Sarees',
      phone: '+91 ••••• ••920',
      email: 'murugan.silks@example.com',
      segment: 'High Value',
      lastPurchase: '14 days ago',
      lastItems: 'Festive Saree Collection (12 pcs)',
      totalSpent: 142000,
      totalOrders: 22,
    },
    {
      id: 'c-4',
      name: 'Gayathri Natarajan',
      phone: '+91 ••••• ••334',
      email: 'gayathri.n@example.com',
      segment: 'Regular',
      lastPurchase: '5 days ago',
      lastItems: 'Ponni Rice 25kg, Sunflower Oil 5L',
      totalSpent: 24500,
      totalOrders: 19,
    },
    {
      id: 'c-5',
      name: 'Annamalai Provisions Store',
      phone: '+91 ••••• ••771',
      email: 'annamalai@example.com',
      segment: 'High Value',
      lastPurchase: '2 days ago',
      lastItems: 'Bulk Rice (10 bags)',
      totalSpent: 118000,
      totalOrders: 31,
    },
    {
      id: 'c-6',
      name: 'Priya Sundar',
      phone: '+91 ••••• ••619',
      email: 'priya.s@example.com',
      segment: 'New',
      lastPurchase: 'Yesterday',
      lastItems: 'Pure Ghee 1L, Cardamom 100g',
      totalSpent: 1450,
      totalOrders: 1,
    },
  ];

  const filteredCustomers = customerList.filter(c => {
    const matchesSearch = c.name.toLowerCase().includes(search.toLowerCase());
    const matchesSegment = activeSegment === 'All' || c.segment === activeSegment;
    return matchesSearch && matchesSegment;
  });

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border-warm">
        <div>
          <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
            Customers
          </h1>
          <p className="text-xs sm:text-sm text-ink-slate mt-1">
            Understand purchase frequency and customer relationships. Contact numbers are masked for data privacy.
          </p>
        </div>

        <Button
          variant="teal"
          size="md"
          onClick={() => onWinbackAction('biz-lakshmi')}
          icon={<Sparkles className="w-4 h-4" />}
        >
          Plan Inactive Customer Win-back
        </Button>
      </div>

      {/* Human Business Language Observation Banner (Section 11) */}
      <div className="p-4 rounded-card bg-bg-sage border border-action-teal/20 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-white flex items-center justify-center text-action-teal shadow-subtle font-bold">
            💡
          </div>
          <div>
            <span className="font-semibold text-brand-navy">
              18 customers haven't purchased in the last 30 days.
            </span>
            <p className="text-ink-slate mt-0.5">
              BizCrew can draft a polite 10% seasonal return offer for your review before any message is sent.
            </p>
          </div>
        </div>

        <button
          onClick={() => onWinbackAction('biz-lakshmi')}
          className="text-xs font-semibold text-action-teal hover:underline self-start sm:self-auto shrink-0"
        >
          Draft offer →
        </button>
      </div>

      {/* Segment Filter Pills & Search */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 sm:pb-0">
          {['All', 'Regular', 'Inactive', 'High Value', 'New'].map((seg) => (
            <button
              key={seg}
              onClick={() => setActiveSegment(seg)}
              className={`px-3 py-1.5 rounded-btn text-xs font-medium transition-colors whitespace-nowrap ${
                activeSegment === seg
                  ? 'bg-brand-navy text-white'
                  : 'bg-bg-surface text-ink-slate hover:text-brand-navy border border-border-warm'
              }`}
            >
              {seg}
            </button>
          ))}
        </div>

        <div className="relative min-w-[240px]">
          <Search className="w-3.5 h-3.5 text-ink-muted absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search customers..."
            className="w-full h-8 pl-8 pr-3 text-xs bg-bg-surface border border-border-warm rounded-btn focus:outline-none focus:border-action-teal text-ink-charcoal placeholder:text-ink-muted"
          />
        </div>
      </div>

      {/* Customers Table */}
      <div className="bg-bg-surface rounded-card border border-border-warm overflow-hidden shadow-subtle">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-bg-ivory border-b border-border-warm text-ink-slate font-semibold text-[11px] uppercase tracking-wider">
                <th className="py-3 px-4">Customer Name</th>
                <th className="py-3 px-4">Contact (Masked)</th>
                <th className="py-3 px-4">Segment</th>
                <th className="py-3 px-4">Last Purchase</th>
                <th className="py-3 px-4">Recent Items</th>
                <th className="py-3 px-4">Orders</th>
                <th className="py-3 px-4 text-right">Lifetime Total</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-warm">
              {filteredCustomers.map((c) => (
                <tr key={c.id} className="hover:bg-bg-ivory/50 transition-colors">
                  <td className="py-3 px-4 font-semibold text-brand-navy">
                    {c.name}
                  </td>
                  <td className="py-3 px-4 text-ink-slate font-mono text-[11px]">
                    {c.phone}
                  </td>
                  <td className="py-3 px-4">
                    <span
                      className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${
                        c.segment === 'High Value'
                          ? 'bg-status-greenBg text-status-green border-status-greenBorder'
                          : c.segment === 'Inactive'
                          ? 'bg-status-amberBg text-status-amber border-status-amberBorder'
                          : c.segment === 'New'
                          ? 'bg-action-soft text-action-teal border-action-teal/20'
                          : 'bg-bg-ivory text-ink-slate border-border-warm'
                      }`}
                    >
                      {c.segment}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-ink-slate">
                    {c.lastPurchase}
                  </td>
                  <td className="py-3 px-4 text-ink-muted">
                    {c.lastItems}
                  </td>
                  <td className="py-3 px-4 text-ink-slate">
                    {c.totalOrders}
                  </td>
                  <td className="py-3 px-4 text-right font-bold text-brand-navy">
                    ₹{c.totalSpent.toLocaleString('en-IN')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="p-3 bg-bg-ivory border-t border-border-warm flex items-center justify-between text-xs text-ink-slate">
          <span>PII protection active: raw customer numbers never sent to external LLMs.</span>
          <div className="flex items-center gap-1 text-[11px] text-status-green font-medium">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Database Aggregation Verified</span>
          </div>
        </div>
      </div>
    </div>
  );
};
