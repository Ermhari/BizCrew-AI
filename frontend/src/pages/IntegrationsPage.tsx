import React from 'react';
import { 
  Layers, 
  CheckCircle2, 
  Database, 
  Mail, 
  MessageCircle, 
  FileSpreadsheet, 
  ShieldCheck, 
  RefreshCw 
} from 'lucide-react';
import { INTEGRATIONS_LIST } from '../data/mockData';

const InstagramIcon = ({ className }: { className?: string }) => (
  <svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect>
    <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path>
    <line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line>
  </svg>
);

export const IntegrationsPage: React.FC = () => {
  const getIcon = (id: string) => {
    switch (id) {
      case 'int-pg':
        return <Database className="w-4 h-4 text-action-teal" />;
      case 'int-smtp':
        return <Mail className="w-4 h-4 text-blue-600" />;
      case 'int-wa':
        return <MessageCircle className="w-4 h-4 text-emerald-600" />;
      case 'int-meta':
        return <InstagramIcon className="w-4 h-4 text-rose-600" />;
      default:
        return <FileSpreadsheet className="w-4 h-4 text-amber-600" />;
    }
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Header */}
      <div className="pb-4 border-b border-border-warm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
            Integrations
          </h1>
          <p className="text-xs sm:text-sm text-ink-slate mt-1">
            Connected data sources, simulators, and outbound delivery connectors.
          </p>
        </div>

        <div className="flex items-center gap-1.5 text-xs text-status-green font-medium bg-status-greenBg border border-status-greenBorder px-3 py-1.5 rounded-full self-start sm:self-auto">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>Tenant Isolated & Verified</span>
        </div>
      </div>

      {/* Principle Note */}
      <div className="p-4 rounded-card bg-bg-surface border border-border-warm shadow-subtle text-xs text-ink-slate space-y-1">
        <span className="font-semibold text-brand-navy">Approved Integration Scope</span>
        <p className="leading-relaxed">
          BizCrew connects with trusted PostgreSQL database repositories, CSV uploads, Mailpit SMTP testing sandboxes, and WhatsApp/Meta simulators. Cross-tenant leakage is strictly rejected at the database query abstraction layer.
        </p>
      </div>

      {/* Integrations List */}
      <div className="space-y-3.5">
        {INTEGRATIONS_LIST.map((item) => (
          <div
            key={item.id}
            className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle flex flex-col sm:flex-row sm:items-center justify-between gap-4"
          >
            <div className="flex items-start gap-3.5">
              <div className="w-9 h-9 rounded-btn bg-bg-ivory border border-border-warm flex items-center justify-center shrink-0 mt-0.5">
                {getIcon(item.id)}
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-semibold text-brand-navy">
                    {item.name}
                  </h3>
                  <span className="text-[10px] font-mono px-2 py-0.2 rounded bg-bg-ivory border border-border-warm text-ink-muted">
                    {item.type}
                  </span>
                </div>
                <p className="text-xs text-ink-slate mt-1 leading-relaxed">
                  {item.description}
                </p>
                <div className="text-[11px] text-ink-muted mt-1.5 flex items-center gap-1">
                  <span>Status: </span>
                  <span className="font-medium text-brand-navy">{item.lastSync}</span>
                </div>
              </div>
            </div>

            <div className="flex items-center gap-3 shrink-0 sm:self-center">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-status-green bg-status-greenBg border border-status-greenBorder px-2.5 py-1 rounded-full">
                <span className="w-1.5 h-1.5 rounded-full bg-status-green" />
                <span>{item.status}</span>
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
