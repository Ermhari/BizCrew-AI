import React, { useState } from 'react';
import { 
  Home, 
  Store, 
  Coins, 
  Boxes, 
  Users, 
  Megaphone, 
  Bot, 
  ChevronDown, 
  ChevronRight, 
  CheckSquare, 
  FileText, 
  History, 
  Layers, 
  Sliders, 
  Settings, 
  ShieldCheck 
} from 'lucide-react';
import { ViewMode, BusinessProfile } from '../../types';
import { BrandLogo } from '../common/BrandLogo';

interface SidebarProps {
  currentView: ViewMode;
  onSelectView: (view: ViewMode) => void;
  activeBusiness: BusinessProfile | null;
  onClearActiveBusiness: () => void;
  pendingApprovalsCount: number;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentView,
  onSelectView,
  activeBusiness,
  onClearActiveBusiness,
  pendingApprovalsCount,
}) => {
  const [isMoreExpanded, setIsMoreExpanded] = useState<boolean>(true);

  // Section 6: Primary Navigation Items
  const primaryNavItems = [
    { id: 'overview' as ViewMode, label: 'Overview', icon: Home },
    { id: 'businesses' as ViewMode, label: 'Businesses', icon: Store },
    { id: 'finance' as ViewMode, label: 'Finance', icon: Coins },
    { id: 'inventory' as ViewMode, label: 'Inventory', icon: Boxes },
    { id: 'customers' as ViewMode, label: 'Customers', icon: Users },
    { id: 'marketing' as ViewMode, label: 'Marketing', icon: Megaphone },
    { id: 'agents' as ViewMode, label: 'Agents', icon: Bot },
  ];

  // Section 6: Expandable More items
  const moreNavItems = [
    { id: 'approvals' as ViewMode, label: 'Approvals', icon: CheckSquare, badge: pendingApprovalsCount },
    { id: 'reports' as ViewMode, label: 'Reports', icon: FileText },
    { id: 'activity' as ViewMode, label: 'Activity', icon: History },
    { id: 'integrations' as ViewMode, label: 'Integrations', icon: Layers },
    { id: 'business_rules' as ViewMode, label: 'Business Rules', icon: Sliders },
    { id: 'settings' as ViewMode, label: 'Settings', icon: Settings },
  ];

  const isMoreActive = moreNavItems.some(item => item.id === currentView);

  return (
    <aside className="w-60 bg-bg-surface border-r border-border-warm shrink-0 flex flex-col justify-between h-screen sticky top-0 select-none z-30">
      <div className="py-5 px-3.5 space-y-4 overflow-y-auto">
        {/* Brand at top */}
        <div className="px-2 pb-1">
          <BrandLogo size="md" showWordmark={true} />
        </div>

        {/* Contextual Active Business Pill */}
        {activeBusiness && (
          <div className="p-2.5 rounded-card bg-bg-sage border border-action-teal/20 text-xs">
            <div className="flex items-center justify-between text-ink-slate text-[11px] mb-0.5">
              <span className="font-semibold uppercase tracking-wider text-[10px] text-action-teal">Selected Store</span>
              <button 
                onClick={onClearActiveBusiness}
                className="text-action-teal font-medium hover:underline text-[10px]"
              >
                All businesses
              </button>
            </div>
            <div className="font-semibold text-brand-navy truncate">
              {activeBusiness.name}
            </div>
            <div className="text-[11px] text-ink-slate flex items-center gap-1 mt-0.5">
              <span>{activeBusiness.location}</span>
              <span>·</span>
              <span className="text-action-teal font-medium">{activeBusiness.statusText}</span>
            </div>
          </div>
        )}

        {/* Primary Navigation List */}
        <nav className="space-y-1" aria-label="Main Navigation">
          {primaryNavItems.map((item) => {
            const Icon = item.icon;
            const isActive = currentView === item.id;

            return (
              <button
                key={item.id}
                onClick={() => onSelectView(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-btn text-xs font-medium transition-colors ${
                  isActive
                    ? 'bg-brand-navy text-white shadow-subtle'
                    : 'text-ink-slate hover:text-ink-charcoal hover:bg-bg-ivory'
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-action-soft' : 'text-ink-slate'}`} />
                  <span>{item.label}</span>
                </div>
              </button>
            );
          })}

          {/* Section 6 Divider */}
          <div className="pt-2 pb-1">
            <div className="border-t border-border-warm" />
          </div>

          {/* Expandable More Section */}
          <div className="space-y-1">
            <button
              onClick={() => setIsMoreExpanded(!isMoreExpanded)}
              className="w-full flex items-center justify-between px-3 py-1.5 text-xs font-medium text-ink-slate hover:text-brand-navy rounded-btn transition-colors"
            >
              <span className="flex items-center gap-2">
                <span>More</span>
                {pendingApprovalsCount > 0 && !isMoreExpanded && (
                  <span className="w-2 h-2 rounded-full bg-status-amber" />
                )}
              </span>
              {isMoreExpanded ? (
                <ChevronDown className="w-3.5 h-3.5 text-ink-muted" />
              ) : (
                <ChevronRight className="w-3.5 h-3.5 text-ink-muted" />
              )}
            </button>

            {isMoreExpanded && (
              <div className="space-y-0.5 pl-1.5">
                {moreNavItems.map((item) => {
                  const Icon = item.icon;
                  const isActive = currentView === item.id;

                  return (
                    <button
                      key={item.id}
                      onClick={() => onSelectView(item.id)}
                      className={`w-full flex items-center justify-between px-3 py-1.5 rounded-btn text-xs font-medium transition-colors ${
                        isActive
                          ? 'bg-brand-navy text-white shadow-subtle'
                          : 'text-ink-slate hover:text-ink-charcoal hover:bg-bg-ivory'
                      }`}
                    >
                      <div className="flex items-center gap-2.5">
                        <Icon className={`w-3.5 h-3.5 shrink-0 ${isActive ? 'text-action-soft' : 'text-ink-muted'}`} />
                        <span>{item.label}</span>
                      </div>

                      {item.badge !== undefined && item.badge > 0 && (
                        <span className={`px-1.5 py-0.2 text-[10px] font-bold rounded-full ${
                          isActive 
                            ? 'bg-status-amber text-white' 
                            : 'bg-status-amberBg text-status-amber border border-status-amberBorder'
                        }`}>
                          {item.badge}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </nav>
      </div>

      {/* Footer: Trust badge & Quick Help */}
      <div className="p-3 border-t border-border-warm bg-bg-ivory/50 space-y-2">
        <button
          onClick={() => onSelectView('how_it_works')}
          className={`w-full flex items-center justify-between px-2.5 py-1.5 rounded-btn text-xs font-medium transition-colors ${
            currentView === 'how_it_works' 
              ? 'bg-bg-sage text-action-teal border border-action-teal/20 font-semibold' 
              : 'text-ink-slate hover:text-ink-charcoal hover:bg-bg-surface'
          }`}
        >
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-3.5 h-3.5 text-action-teal" />
            <span>How BizCrew Works</span>
          </div>
          <ChevronRight className="w-3 h-3 opacity-60" />
        </button>

        <div className="px-2 py-0.5 flex items-center gap-1.5 text-[10px] text-ink-muted">
          <span className="w-1.5 h-1.5 rounded-full bg-status-green" />
          <span>Independent Verification Active</span>
        </div>
      </div>
    </aside>
  );
};
