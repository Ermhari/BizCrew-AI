import React from 'react';
import { 
  Bell, 
  Calendar, 
  MapPin 
} from 'lucide-react';
import { BusinessProfile } from '../../types';

interface TopbarProps {
  activeBusiness: BusinessProfile | null;
  pendingApprovalsCount: number;
  onNavigateToApprovals: () => void;
}

export const Topbar: React.FC<TopbarProps> = ({
  activeBusiness,
  pendingApprovalsCount,
  onNavigateToApprovals,
}) => {
  return (
    <header className="h-16 bg-bg-surface border-b border-border-warm px-6 flex items-center justify-between sticky top-0 z-20">
      {/* Left: Context / Store or Greeting */}
      <div>
        {activeBusiness ? (
          <div className="flex items-center gap-2">
            <span className="font-semibold text-brand-navy text-sm sm:text-base">
              {activeBusiness.name}
            </span>
            <span className="text-xs text-ink-slate flex items-center gap-0.5">
              <MapPin className="w-3 h-3 text-ink-muted" />
              <span>{activeBusiness.location}</span>
            </span>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-bg-ivory border border-border-warm text-ink-slate">
              {activeBusiness.category}
            </span>
          </div>
        ) : (
          <div>
            <h1 className="text-sm sm:text-base font-semibold text-brand-navy">
              Good morning, Hari.
            </h1>
            <p className="text-xs text-ink-slate">
              Here's what's happening across your businesses today.
            </p>
          </div>
        )}
      </div>

      {/* Right: Date, Notifications, Profile */}
      <div className="flex items-center gap-3.5">
        {/* Date */}
        <div className="hidden md:flex items-center gap-1.5 text-xs text-ink-slate">
          <Calendar className="w-3.5 h-3.5 text-ink-muted" />
          <span>Friday, 2 Oct 2026</span>
        </div>

        <div className="h-4 w-px bg-border-warm hidden sm:block" />

        {/* Notifications / Approvals */}
        <button
          onClick={onNavigateToApprovals}
          className="relative p-1.5 rounded-btn text-ink-slate hover:text-ink-charcoal hover:bg-bg-ivory transition-colors"
          title="Approvals and alerts"
        >
          <Bell className="w-4 h-4" />
          {pendingApprovalsCount > 0 && (
            <span className="absolute top-1 right-1 w-2 h-2 bg-status-amber rounded-full ring-2 ring-bg-surface" />
          )}
        </button>

        <div className="h-4 w-px bg-border-warm" />

        {/* User Profile */}
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-full bg-brand-navy text-white flex items-center justify-center text-xs font-semibold tracking-wider">
            H
          </div>
          <div className="hidden sm:block text-left text-xs">
            <div className="font-semibold text-ink-charcoal leading-none">
              Hariharan S.
            </div>
            <div className="text-[11px] text-ink-slate mt-0.5">
              Owner
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};
