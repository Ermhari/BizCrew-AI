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
  ShieldCheck,
  X 
} from 'lucide-react';
import { ViewMode, BusinessProfile } from '../../types';
import { BrandLogo } from '../common/BrandLogo';

interface SidebarProps {
  currentView: ViewMode;
  onSelectView: (view: ViewMode) => void;
  activeBusiness: BusinessProfile | null;
  onClearActiveBusiness: () => void;
  pendingApprovalsCount: number;
  isMobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentView,
  onSelectView,
  activeBusiness,
  onClearActiveBusiness,
  pendingApprovalsCount,
  isMobileOpen = false,
  onCloseMobile,
}) => {
  const [isMoreExpanded, setIsMoreExpanded] = useState<boolean>(true);

  // Primary Navigation Items
  const primaryNavItems = [
    { id: 'overview' as ViewMode, label: 'Overview', icon: Home },
    { id: 'businesses' as ViewMode, label: 'Businesses', icon: Store },
    { id: 'finance' as ViewMode, label: 'Finance', icon: Coins },
    { id: 'inventory' as ViewMode, label: 'Inventory', icon: Boxes },
    { id: 'customers' as ViewMode, label: 'Customers', icon: Users },
    { id: 'marketing' as ViewMode, label: 'Marketing', icon: Megaphone },
    { id: 'agents' as ViewMode, label: 'Agents', icon: Bot },
  ];

  // Secondary Expandable Items
  const moreNavItems = [
    { id: 'approvals' as ViewMode, label: 'Approvals', icon: CheckSquare, badge: pendingApprovalsCount },
    { id: 'reports' as ViewMode, label: 'Reports', icon: FileText },
    { id: 'activity' as ViewMode, label: 'Activity', icon: History },
    { id: 'integrations' as ViewMode, label: 'Integrations', icon: Layers },
    { id: 'business_rules' as ViewMode, label: 'Business Rules', icon: Sliders },
    { id: 'settings' as ViewMode, label: 'Settings', icon: Settings },
  ];

  const handleNavClick = (viewId: ViewMode) => {
    onSelectView(viewId);
    if (onCloseMobile) onCloseMobile();
  };

  const navContent = (
    <div className="flex flex-col justify-between h-full select-none">
      <div className="py-5 px-3.5 space-y-4 overflow-y-auto">
        {/* Brand & Close button on mobile */}
        <div className="px-2 pb-1 flex items-center justify-between">
          <BrandLogo size="md" showWordmark={true} />
          {onCloseMobile && (
            <button
              onClick={onCloseMobile}
              className="md:hidden p-1 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors cursor-pointer"
              title="Close menu"
            >
              <X className="w-5 h-5" />
            </button>
          )}
        </div>

        {/* Contextual Active Business Pill */}
        {activeBusiness && (
          <div className="p-2.5 rounded-xl bg-[#ecfdf5] border border-[#a7f3d0] text-xs">
            <div className="flex items-center justify-between text-gray-500 text-[11px] mb-0.5">
              <span className="font-semibold uppercase tracking-wider text-[10px] text-[#065f46]">Selected Store</span>
              <button 
                onClick={onClearActiveBusiness}
                className="text-[#065f46] font-medium hover:underline text-[10px] cursor-pointer"
              >
                All businesses
              </button>
            </div>
            <div className="font-semibold text-[#0e3b3a] truncate">
              {activeBusiness.name}
            </div>
            <div className="text-[11px] text-gray-500 flex items-center gap-1 mt-0.5">
              <span>{activeBusiness.location}</span>
              <span>·</span>
              <span className="text-[#065f46] font-medium">{activeBusiness.statusText}</span>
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
                onClick={() => handleNavClick(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-medium transition-colors cursor-pointer group ${
                  isActive
                    ? 'bg-[#0a4d46] text-white shadow-xs font-semibold'
                    : 'text-gray-600 hover:text-gray-950 hover:bg-[#f0fbf6]'
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <Icon className={`w-4 h-4 shrink-0 transition-colors ${
                    isActive ? 'text-teal-200' : 'text-gray-400 group-hover:text-[#0a4d46]'
                  }`} />
                  <span>{item.label}</span>
                </div>
              </button>
            );
          })}

          {/* Divider */}
          <div className="pt-2 pb-1">
            <div className="border-t border-gray-100" />
          </div>

          {/* Expandable More Section */}
          <div className="space-y-1">
            <button
              onClick={() => setIsMoreExpanded(!isMoreExpanded)}
              className="w-full flex items-center justify-between px-3 py-1.5 text-xs font-medium text-gray-500 hover:text-gray-900 rounded-lg transition-colors cursor-pointer"
            >
              <span className="flex items-center gap-2">
                <span>More Tools</span>
                {pendingApprovalsCount > 0 && !isMoreExpanded && (
                  <span className="w-2 h-2 rounded-full bg-amber-500" />
                )}
              </span>
              {isMoreExpanded ? (
                <ChevronDown className="w-3.5 h-3.5 text-gray-400" />
              ) : (
                <ChevronRight className="w-3.5 h-3.5 text-gray-400" />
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
                      onClick={() => handleNavClick(item.id)}
                      className={`w-full flex items-center justify-between px-3 py-1.5 rounded-lg text-xs font-medium transition-colors cursor-pointer group ${
                        isActive
                          ? 'bg-[#0a4d46] text-white shadow-xs font-semibold'
                          : 'text-gray-600 hover:text-gray-900 hover:bg-[#f0fbf6]'
                      }`}
                    >
                      <div className="flex items-center gap-2.5">
                        <Icon className={`w-3.5 h-3.5 shrink-0 transition-colors ${
                          isActive ? 'text-teal-200' : 'text-gray-400 group-hover:text-[#0a4d46]'
                        }`} />
                        <span>{item.label}</span>
                      </div>

                      {item.badge !== undefined && item.badge > 0 && (
                        <span className={`px-1.5 py-0.2 text-[10px] font-bold rounded-full ${
                          isActive 
                            ? 'bg-amber-400 text-gray-900' 
                            : 'bg-amber-50 text-amber-700 border border-amber-200'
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

      {/* Footer: Verification status & Quick Help */}
      <div className="p-3 border-t border-gray-100 bg-gray-50/60 space-y-2">
        <button
          onClick={() => handleNavClick('how_it_works')}
          className={`w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
            currentView === 'how_it_works' 
              ? 'bg-teal-50 text-[#0a4d46] border border-teal-200 font-semibold' 
              : 'text-gray-600 hover:text-gray-900 hover:bg-white'
          }`}
        >
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-3.5 h-3.5 text-[#0a4d46]" />
            <span>How BizCrew Works</span>
          </div>
          <ChevronRight className="w-3 h-3 opacity-60" />
        </button>

        <div className="px-2 py-0.5 flex items-center gap-1.5 text-[10px] text-gray-400">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
          <span>Independent Verification</span>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* 1. Permanent Desktop Sidebar */}
      <aside className="hidden md:flex w-60 bg-white border-r border-gray-100 flex-col h-screen sticky top-0 z-20 shrink-0">
        {navContent}
      </aside>

      {/* 2. Mobile Slide-out Drawer */}
      {isMobileOpen && (
        <>
          <div 
            className="md:hidden fixed inset-0 bg-[#0e3b3a]/40 backdrop-blur-xs z-40 transition-opacity"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside 
            className="md:hidden fixed inset-y-0 left-0 w-64 bg-white border-r border-gray-200 shadow-2xl flex flex-col h-full z-50 animate-in slide-in-from-left duration-200"
            aria-label="Mobile Navigation"
          >
            {navContent}
          </aside>
        </>
      )}
    </>
  );
};
