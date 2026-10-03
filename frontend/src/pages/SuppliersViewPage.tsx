import React from 'react';
import { 
  Truck, 
  TrendingUp, 
  TrendingDown, 
  AlertTriangle, 
  ChevronRight, 
  ShieldCheck 
} from 'lucide-react';
import { FINANCE_METRICS } from '../data/mockData';

export const SuppliersViewPage: React.FC = () => {
  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="pb-4 border-b border-border-warm">
        <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
          Suppliers
        </h1>
        <p className="text-xs sm:text-sm text-ink-slate mt-0.5">
          Track procurement volume, average unit costs, contracted terms, and cost inflation trends.
        </p>
      </div>

      {/* Supplier Cards Grid */}
      <div className="space-y-4">
        {FINANCE_METRICS.suppliers.map((sup) => (
          <div
            key={sup.id}
            className="p-6 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-4"
          >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <Truck className="w-4 h-4 text-action-teal" />
                  <h2 className="text-base font-semibold text-brand-navy">
                    {sup.name}
                  </h2>
                </div>
                <div className="text-xs text-ink-slate">
                  Supplies: <strong>{sup.products.join(', ')}</strong>
                </div>
              </div>

              <div className="flex items-center gap-4 text-xs">
                <div className="text-right">
                  <span className="text-ink-muted block text-[11px]">Monthly Volume</span>
                  <span className="font-bold text-brand-navy">₹{sup.purchase_volume.toLocaleString('en-IN')}</span>
                </div>
                <div className="text-right">
                  <span className="text-ink-muted block text-[11px]">Cost Trend</span>
                  {sup.cost_change_pct > 0 ? (
                    <span className="text-status-amber font-semibold flex items-center gap-0.5">
                      <TrendingUp className="w-3.5 h-3.5" />
                      <span>+{sup.cost_change_pct}%</span>
                    </span>
                  ) : (
                    <span className="text-status-green font-semibold flex items-center gap-0.5">
                      <TrendingDown className="w-3.5 h-3.5" />
                      <span>{sup.cost_change_pct}%</span>
                    </span>
                  )}
                </div>
              </div>
            </div>

            {sup.cost_change_pct > 10 && (
              <div className="p-3 rounded-btn bg-status-amberBg border border-status-amberBorder text-xs text-status-amber flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                  <span>Cost inflation alert: Pricing creep of +{sup.cost_change_pct}% detected across last 3 batches.</span>
                </div>
                <span className="font-semibold text-brand-navy underline cursor-pointer">
                  Compare alternative vendors
                </span>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
