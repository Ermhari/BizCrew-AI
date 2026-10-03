import React from 'react';
import { 
  CheckCircle2, 
  Clock, 
  AlertTriangle, 
  AlertCircle, 
  ShieldCheck, 
  Check 
} from 'lucide-react';

interface StatusBadgeProps {
  status: 'clear' | 'action' | 'running' | 'completed' | 'needs_approval' | 'partial' | 'failed' | 'pending' | 'planning';
  size?: 'sm' | 'md';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, size = 'md' }) => {
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-xs';

  switch (status) {
    case 'clear':
    case 'completed':
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-status-greenBg text-status-green border border-status-greenBorder ${sizeClasses}`}>
          <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
          <span>All clear</span>
        </span>
      );
    case 'action':
    case 'needs_approval':
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-status-amberBg text-status-amber border border-status-amberBorder ${sizeClasses}`}>
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
          <span>Needs action</span>
        </span>
      );
    case 'running':
    case 'planning':
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-action-soft text-action-teal border border-action-teal/20 ${sizeClasses}`}>
          <span className="w-1.5 h-1.5 rounded-full bg-action-teal animate-pulse" />
          <span>Running now</span>
        </span>
      );
    case 'partial':
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-status-amberBg text-status-amber border border-status-amberBorder ${sizeClasses}`}>
          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
          <span>Partial result</span>
        </span>
      );
    case 'failed':
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-status-redBg text-status-red border border-status-redBorder ${sizeClasses}`}>
          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
          <span>Attention needed</span>
        </span>
      );
    case 'pending':
    default:
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-bg-surface text-ink-slate border border-border-warm ${sizeClasses}`}>
          <Clock className="w-3.5 h-3.5 shrink-0" />
          <span>Waiting</span>
        </span>
      );
  }
};

interface VerificationBadgeProps {
  status: 'VERIFIED' | 'VERIFIED_PARTIAL' | 'PENDING_VERIFICATION' | 'UNVERIFIED';
  size?: 'sm' | 'md';
}

export const VerificationBadge: React.FC<VerificationBadgeProps> = ({ status, size = 'md' }) => {
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-xs';

  switch (status) {
    case 'VERIFIED':
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-status-greenBg text-status-green border border-status-greenBorder ${sizeClasses}`}>
          <ShieldCheck className="w-3.5 h-3.5 shrink-0" />
          <span>Verified</span>
        </span>
      );
    case 'VERIFIED_PARTIAL':
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-status-amberBg text-status-amber border border-status-amberBorder ${sizeClasses}`}>
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
          <span>Partially verified</span>
        </span>
      );
    case 'PENDING_VERIFICATION':
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-bg-sage text-action-teal border border-action-teal/20 ${sizeClasses}`}>
          <Clock className="w-3.5 h-3.5 shrink-0" />
          <span>Pending verification</span>
        </span>
      );
    case 'UNVERIFIED':
    default:
      return (
        <span className={`inline-flex items-center gap-1.5 font-medium rounded-full bg-status-redBg text-status-red border border-status-redBorder ${sizeClasses}`}>
          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
          <span>Unverified</span>
        </span>
      );
  }
};
