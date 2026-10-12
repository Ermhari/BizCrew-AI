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
import { UserProfile } from '../../types/api';

interface TopbarProps {
  activeBusiness: BusinessProfile | null;
  businesses: BusinessProfile[];
  onSelectBusiness: (business: BusinessProfile | null) => void;
  pendingApprovalsCount: number;
  onNavigateToApprovals: () => void;
  onToggleSidebar?: () => void;
  isSidebarOpen?: boolean;
  onNavigateToSettings?: () => void;
  currentUser?: UserProfile | null;
  onLogin?: (email: string) => Promise<void>;
  onLogout?: () => void;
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
  currentUser,
  onLogin,
  onLogout,
}) => {
  const [isStoreDropdownOpen, setIsStoreDropdownOpen] = useState(false);
  const [isProfileDropdownOpen, setIsProfileDropdownOpen] = useState(false);
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);
  const [loginEmail, setLoginEmail] = useState('');
  const [loginLoading, setLoginLoading] = useState(false);
  const [loginError, setLoginError] = useState<string | null>(null);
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
            data-testid="store-selector"
            onClick={() => setIsStoreDropdownOpen(!isStoreDropdownOpen)}
            className="flex items-center gap-2 py-1.5 px-3 rounded-xl border border-gray-200/80 hover:border-gray-300 hover:bg-gray-50/70 transition-all cursor-pointer group"
          >
            <Store className="w-4 h-4 text-[#0e3b3a]" />
            <span className="font-semibold text-[#0e3b3a] text-sm tracking-tight" data-testid="selected-store-name">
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
                    data-testid={`store-option-${biz.id}`}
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
                data-testid="store-option-all"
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
          data-testid="notifications-button"
          className="relative p-1.5 rounded-full text-gray-500 hover:text-gray-800 hover:bg-gray-100 transition-colors cursor-pointer"
          title="Review approvals and alerts"
          aria-label="Notifications"
        >
          <Bell className="w-4.5 h-4.5 text-gray-600" />
          {pendingApprovalsCount > 0 && (
            <span data-testid="approvals-badge" className="absolute top-1 right-1 w-2 h-2 bg-[#f59e0b] rounded-full ring-2 ring-white" />
          )}
        </button>

        {/* User Profile Avatar & Name */}
        <div className="relative" ref={profileDropdownRef}>
          <button
            type="button"
            data-testid="user-profile-menu"
            onClick={() => setIsProfileDropdownOpen(!isProfileDropdownOpen)}
            className="flex items-center gap-2.5 p-1 rounded-xl hover:bg-gray-50 transition-colors cursor-pointer group"
          >
            {/* Avatar Circle */}
            <div className="w-8 h-8 rounded-full bg-[#0e3b3a] text-white flex items-center justify-center text-xs font-bold shadow-xs">
              {(currentUser?.full_name?.[0] || 'H').toUpperCase()}
            </div>

            {/* User Info */}
            <div className="hidden sm:block text-left">
              <div className="text-xs font-bold text-[#0e3b3a] leading-tight group-hover:text-[#065f46] transition-colors" data-testid="current-user-name">
                {currentUser?.full_name || 'Hariharan S.'}
              </div>
              <div className="text-[10px] text-gray-400 font-medium leading-tight capitalize">
                {currentUser?.role || 'Owner'}
              </div>
            </div>

            <ChevronDown className={`w-3.5 h-3.5 text-gray-400 group-hover:text-gray-600 transition-transform ${isProfileDropdownOpen ? 'rotate-180' : ''}`} />
          </button>

          {/* Profile Dropdown */}
          {isProfileDropdownOpen && (
            <div className="absolute top-full right-0 mt-2 w-56 bg-white rounded-2xl shadow-xl border border-gray-100 py-2 z-50 animate-in fade-in slide-in-from-top-1 duration-150">
              <div className="px-4 py-2 border-b border-gray-100">
                <div className="font-semibold text-xs text-gray-900">{currentUser?.full_name || 'Hariharan S.'}</div>
                <div className="text-[11px] text-gray-400" data-testid="current-user-email">{currentUser?.email || 'operator@bizcrew.local'}</div>
              </div>
              {onLogin && (
                <button
                  data-testid="switch-user-button"
                  onClick={() => {
                    setIsProfileDropdownOpen(false);
                    setIsLoginModalOpen(true);
                  }}
                  className="w-full text-left px-4 py-2 text-xs text-gray-700 hover:bg-gray-50 flex items-center gap-2"
                >
                  <Store className="w-3.5 h-3.5 text-gray-400" />
                  <span>Switch Account / Sign In</span>
                </button>
              )}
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
                data-testid="sign-out-button"
                onClick={() => {
                  setIsProfileDropdownOpen(false);
                  if (onLogout) onLogout();
                }}
                className="w-full text-left px-4 py-2 text-xs text-red-600 hover:bg-red-50 flex items-center gap-2"
              >
                <LogOut className="w-3.5 h-3.5 text-red-400" />
                <span>Sign Out</span>
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Login / Switch Account Modal */}
      {isLoginModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 w-full max-w-sm shadow-2xl border border-gray-100 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-gray-900">Sign In to BizCrew</h3>
              <button onClick={() => setIsLoginModalOpen(false)} className="text-gray-400 hover:text-gray-600">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!loginEmail.trim() || !onLogin) return;
                setLoginLoading(true);
                setLoginError(null);
                try {
                  await onLogin(loginEmail.trim());
                  setIsLoginModalOpen(false);
                  setLoginEmail('');
                } catch (err: any) {
                  setLoginError(err.message || 'Login failed');
                } finally {
                  setLoginLoading(false);
                }
              }}
              className="space-y-3"
            >
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">Email Address</label>
                <input
                  type="email"
                  data-testid="login-email-input"
                  required
                  placeholder="owner@srilakshmi.in"
                  value={loginEmail}
                  onChange={(e) => setLoginEmail(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-gray-200 text-xs focus:ring-2 focus:ring-[#0a6659] focus:outline-none"
                />
              </div>
              {loginError && (
                <div className="text-xs text-red-600 bg-red-50 p-2 rounded-lg">{loginError}</div>
              )}
              <button
                type="submit"
                disabled={loginLoading}
                data-testid="login-submit-button"
                className="w-full py-2 bg-[#0e3b3a] hover:bg-[#0a6659] text-white rounded-xl text-xs font-semibold transition-colors disabled:opacity-50"
              >
                {loginLoading ? 'Signing In...' : 'Sign In'}
              </button>
            </form>
          </div>
        </div>
      )}
    </header>
  );
};
