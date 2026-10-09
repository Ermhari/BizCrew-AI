import React, { useState, useRef, useEffect } from 'react';
import { 
  Bell, 
  Calendar, 
  Store, 
  ChevronDown, 
  Check, 
  Menu,
  X,
  Settings,
  Sliders,
  LogOut,
  Building2
} from 'lucide-react';
import { BusinessProfile } from '../../types';

interface TopbarProps {
  activeBusiness: BusinessProfile | null;
  businesses: BusinessProfile[];
  onSelectBusiness: (business: BusinessProfile | null) => void;
  pendingApprovalsCount: number;
  onNavigateToApprovals: () => void;
  onToggleSidebar?: () => void;
  isSidebarOpen?: boolean;
  onNavigateToSettings?: () => void;
}

export const Topbar: React.FC<TopbarProps> = ({
  activeBusiness,
  businesses = [],
  onSelectBusiness,
  pendingApprovalsCount,
  onNavigateToApprovals,
  onToggleSidebar,
  isSidebarOpen,
  onNavigateToSettings,
}) => {
  const [isStoreDropdownOpen, setIsStoreDropdownOpen] = useState(false);
  const [isProfileDropdownOpen, setIsProfileDropdownOpen] = useState(false);
  const storeDropdownRef = useRef<HTMLDivElement>(null);
  const profileDropdownRef = useRef<HTMLDivElement>(null);

  // Close dropdowns on outside click
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (storeDropdownRef.current && !storeDropdownRef.current.contains(event.target as Node)) {
        setIsStoreDropdownOpen(false);
      }
      if (profileDropdownRef.current && !profileDropdownRef.current.contains(event.target as Node)) {
        setIsProfileDropdownOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const currentStoreName = activeBusiness ? activeBusiness.name : (businesses?.[0]?.name || 'Sri Lakshmi Stores');

  return (
    <header className="h-16 bg-white border-b border-gray-100 px-4 sm:px-8 flex items-center justify-between sticky top-0 z-30 select-none">
      {/* Left: Store Selector Dropdown + Connected Status Badge */}
      <div className="flex items-center gap-3">
        {/* Mobile menu toggle for accessing deep navigation */}
        {onToggleSidebar && (
          <button
            onClick={onToggleSidebar}
            className="md:hidden p-1.5 rounded-lg text-gray-500 hover:text-gray-800 hover:bg-gray-100 transition-colors mr-1 cursor-pointer"
            title="Open menu"
            aria-label="Toggle navigation"
          >
            {isSidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        )}

        {/* Store Selector Pill / Dropdown */}
        <div className="relative" ref={storeDropdownRef}>
          <button
            type="button"
            onClick={() => setIsStoreDropdownOpen(!isStoreDropdownOpen)}
            className="flex items-center gap-2 py-1.5 px-3 rounded-xl border border-gray-200/80 hover:border-gray-300 hover:bg-gray-50/70 transition-all cursor-pointer group"
          >
            <Store className="w-4 h-4 text-[#0e3b3a]" />
            <span className="font-semibold text-[#0e3b3a] text-sm tracking-tight">
              {currentStoreName}
            </span>
            <ChevronDown className={`w-3.5 h-3.5 text-gray-400 group-hover:text-gray-600 transition-transform ${isStoreDropdownOpen ? 'rotate-180' : ''}`} />
          </button>

          {/* Store Switcher Dropdown Menu */}
          {isStoreDropdownOpen && (
            <div className="absolute top-full left-0 mt-2 w-64 bg-white rounded-2xl shadow-xl border border-gray-100 py-2 z-50 animate-in fade-in slide-in-from-top-1 duration-150">
              <div className="px-3.5 py-1.5 text-[10px] font-bold uppercase tracking-wider text-gray-400">
                Switch Business
              </div>
              {businesses?.map((biz) => {
                const isSelected = activeBusiness ? activeBusiness.id === biz.id : biz.id === businesses?.[0]?.id;
                return (
                  <button
                    key={biz.id}
                    onClick={() => {
                      onSelectBusiness(biz);
                      setIsStoreDropdownOpen(false);
                    }}
                    className={`w-full text-left px-3.5 py-2.5 flex items-center justify-between text-xs hover:bg-[#f0fbf6] transition-colors ${
                      isSelected ? 'bg-[#f0fbf6] font-semibold text-[#0a6659]' : 'text-gray-700'
                    }`}
                  >
                    <div>
                      <div className="font-semibold">{biz.name}</div>
                      <div className="text-[11px] text-gray-400">{biz.category} · {biz.location}</div>
                    </div>
                    {isSelected && <Check className="w-4 h-4 text-[#0a6659]" />}
                  </button>
                );
              })}
              <div className="border-t border-gray-100 my-1" />
              <button
                onClick={() => {
                  onSelectBusiness(null);
                  setIsStoreDropdownOpen(false);
                }}
                className="w-full text-left px-3.5 py-2 text-xs text-gray-600 hover:bg-gray-50 hover:text-gray-900 flex items-center gap-2"
              >
                <Building2 className="w-3.5 h-3.5 text-gray-400" />
                <span>All Businesses (Overview)</span>
              </button>
            </div>
          )}
        </div>

        {/* Status Badge: Connected */}
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#ecfdf5] border border-[#a7f3d0] text-[#065f46] text-xs font-medium">
          <span className="w-2 h-2 rounded-full bg-[#10b981]" />
          <span>Connected</span>
        </div>
      </div>

      {/* Right: Date, Notifications, User Profile */}
      <div className="flex items-center gap-4 sm:gap-6">
        {/* Calendar / Date */}
        <div className="hidden md:flex items-center gap-2 text-xs font-medium text-gray-500">
          <Calendar className="w-4 h-4 text-gray-400" />
          <span>Friday, 2 Oct 2026</span>
        </div>

        {/* Notification Bell with Amber Dot */}
        <button
          onClick={onNavigateToApprovals}
          className="relative p-1.5 rounded-full text-gray-500 hover:text-gray-800 hover:bg-gray-100 transition-colors cursor-pointer"
          title="Review approvals and alerts"
          aria-label="Notifications"
        >
          <Bell className="w-4.5 h-4.5 text-gray-600" />
          {pendingApprovalsCount > 0 && (
            <span className="absolute top-1 right-1 w-2 h-2 bg-[#f59e0b] rounded-full ring-2 ring-white" />
          )}
        </button>

        {/* User Profile Avatar & Name */}
        <div className="relative" ref={profileDropdownRef}>
          <button
            type="button"
            onClick={() => setIsProfileDropdownOpen(!isProfileDropdownOpen)}
            className="flex items-center gap-2.5 p-1 rounded-xl hover:bg-gray-50 transition-colors cursor-pointer group"
          >
            {/* Avatar Circle */}
            <div className="w-8 h-8 rounded-full bg-[#0e3b3a] text-white flex items-center justify-center text-xs font-bold shadow-xs">
              H
            </div>

            {/* User Info */}
            <div className="hidden sm:block text-left">
              <div className="text-xs font-bold text-[#0e3b3a] leading-tight group-hover:text-[#065f46] transition-colors">
                Hariharan S.
              </div>
              <div className="text-[10px] text-gray-400 font-medium leading-tight">
                Owner
              </div>
            </div>

            <ChevronDown className={`w-3.5 h-3.5 text-gray-400 group-hover:text-gray-600 transition-transform ${isProfileDropdownOpen ? 'rotate-180' : ''}`} />
          </button>

          {/* Profile Dropdown */}
          {isProfileDropdownOpen && (
            <div className="absolute top-full right-0 mt-2 w-52 bg-white rounded-2xl shadow-xl border border-gray-100 py-2 z-50 animate-in fade-in slide-in-from-top-1 duration-150">
              <div className="px-4 py-2 border-b border-gray-100">
                <div className="font-semibold text-xs text-gray-900">Hariharan S.</div>
                <div className="text-[11px] text-gray-400">hariharan@bizcrew.local</div>
              </div>
              {onNavigateToSettings && (
                <button
                  onClick={() => {
                    onNavigateToSettings();
                    setIsProfileDropdownOpen(false);
                  }}
                  className="w-full text-left px-4 py-2 text-xs text-gray-700 hover:bg-gray-50 flex items-center gap-2"
                >
                  <Settings className="w-3.5 h-3.5 text-gray-400" />
                  <span>Settings & Preferences</span>
                </button>
              )}
              <button
                onClick={() => {
                  onNavigateToApprovals();
                  setIsProfileDropdownOpen(false);
                }}
                className="w-full text-left px-4 py-2 text-xs text-gray-700 hover:bg-gray-50 flex items-center gap-2"
              >
                <Sliders className="w-3.5 h-3.5 text-gray-400" />
                <span>Approvals & Guardrails</span>
              </button>
              <div className="border-t border-gray-100 my-1" />
              <button
                onClick={() => setIsProfileDropdownOpen(false)}
                className="w-full text-left px-4 py-2 text-xs text-red-600 hover:bg-red-50 flex items-center gap-2"
              >
                <LogOut className="w-3.5 h-3.5 text-red-400" />
                <span>Sign Out</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
