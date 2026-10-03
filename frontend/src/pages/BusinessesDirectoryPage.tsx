import React from 'react';
import { 
  Store, 
  MapPin, 
  ArrowRight, 
  Plus, 
  CheckCircle2, 
  Sparkles 
} from 'lucide-react';
import { BusinessProfile } from '../types';
import { Button } from '../components/common/Button';

interface BusinessesDirectoryPageProps {
  businesses: BusinessProfile[];
  onSelectBusiness: (business: BusinessProfile) => void;
  onAddBusiness: () => void;
}

export const BusinessesDirectoryPage: React.FC<BusinessesDirectoryPageProps> = ({
  businesses,
  onSelectBusiness,
  onAddBusiness,
}) => {
  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border-warm">
        <div>
          <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
            Businesses
          </h1>
          <p className="text-xs sm:text-sm text-ink-slate mt-1">
            Connected shops and operating locations managed by BizCrew.
          </p>
        </div>

        <Button
          variant="secondary"
          size="sm"
          onClick={onAddBusiness}
          icon={<Plus className="w-3.5 h-3.5" />}
        >
          Connect Store
        </Button>
      </div>

      {/* Businesses List */}
      <div className="space-y-4">
        {businesses.map((biz) => (
          <div
            key={biz.id}
            onClick={() => onSelectBusiness(biz)}
            className="p-6 rounded-card bg-bg-surface border border-border-warm hover:border-action-teal/40 hover:shadow-subtle transition-all cursor-pointer flex flex-col sm:flex-row sm:items-center justify-between gap-4 group"
          >
            <div className="space-y-1.5">
              <div className="flex items-center gap-3">
                <h2 className="text-lg font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                  {biz.name}
                </h2>
                <div className="flex items-center gap-1.5 text-xs text-status-green font-medium">
                  <span className="w-2 h-2 rounded-full bg-status-green" />
                  <span>Connected</span>
                </div>
              </div>

              <div className="text-xs text-ink-slate flex items-center gap-2">
                <span>{biz.category}</span>
                <span>·</span>
                <span className="flex items-center gap-1">
                  <MapPin className="w-3 h-3 text-ink-muted" />
                  <span>{biz.location}</span>
                </span>
              </div>

              <p className="text-xs text-ink-muted pt-1">
                {biz.id === 'biz-lakshmi' 
                  ? 'Daily retail groceries, rice inventory, and neighborhood household delivery.'
                  : biz.id === 'biz-textiles'
                  ? 'Handloom fabrics, apparel yardage, seasonal collections, and boutique orders.'
                  : biz.id === 'biz-pharmacy'
                  ? 'Essential prescriptions, wellness subscribers, and repeat medication refills.'
                  : 'Consumer gadgets, appliance inventory, and electronics service.'}
              </p>
            </div>

            <div className="flex items-center gap-4 shrink-0 sm:self-center">
              <button
                type="button"
                className="px-4 py-2 rounded-btn bg-bg-ivory border border-border-warm group-hover:border-action-teal group-hover:bg-bg-sage group-hover:text-action-teal text-brand-navy text-xs font-semibold flex items-center gap-1.5 transition-all shadow-subtle"
              >
                <span>Open business</span>
                <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
