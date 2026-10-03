import React from 'react';
import { 
  FileText, 
  Download, 
  ArrowRight, 
  TrendingUp, 
  Boxes, 
  Users, 
  CheckCircle2, 
  Calendar,
  Store
} from 'lucide-react';
import { Button } from '../components/common/Button';

interface ReportsPageProps {
  onTriggerGoal?: (goal: string, businessId: string) => void;
}

export const ReportsPage: React.FC<ReportsPageProps> = ({ onTriggerGoal }) => {
  const reports = [
    {
      id: 'rep-monthly-sep26',
      title: 'Monthly Business Operations Summary',
      period: 'September 2026',
      type: 'Executive',
      summary: 'Automated 142 routine operational workflows across Hari Textiles and Hari Pharmacy. Verified 18 supplier replenishment orders with zero discrepancies.',
      highlights: [
        'Total Revenue: ₹14.82L across all locations',
        'Net Profit Margin: 36.4% (↑ 3.2% vs August)',
        'Inventory stockout incidents prevented: 14'
      ],
      icon: Store,
      color: 'text-brand-navy',
      bg: 'bg-brand-navy/10'
    },
    {
      id: 'rep-fin-q3',
      title: 'Quarterly Finance & Margin Analysis',
      period: 'Q3 2026 (Jul – Sep)',
      type: 'Finance',
      summary: 'Operating expenses remained within safety limits. Cost of goods in textile line experienced 4.8% inflation reconciled against volume supplier discounts.',
      highlights: [
        'Gross Margin: 44.2%',
        'Operating Cash Flow: Positive at ₹4.12L',
        'Top contributing business: Hari Textiles (Chennai)'
      ],
      icon: TrendingUp,
      color: 'text-teal-800',
      bg: 'bg-teal-500/10'
    },
    {
      id: 'rep-inv-sep26',
      title: 'Inventory Turnover & Buffer Report',
      period: 'Last 30 Days',
      type: 'Inventory',
      summary: '7 SKUs currently below recommended safety buffer. Average supplier fulfillment lead time is 4.2 days with ABC Textiles Ltd.',
      highlights: [
        'Total Tracked SKUs: 124',
        'Average Turnover Velocity: 18.5 days',
        'Depleted items pending order approval: 1'
      ],
      icon: Boxes,
      color: 'text-blue-700',
      bg: 'bg-blue-500/10'
    },
    {
      id: 'rep-cust-sep26',
      title: 'Customer Retention & Engagement Report',
      period: 'Last 60 Days',
      type: 'Customers',
      summary: '842 pharmacy customers due for seasonal refill reminders. 42 textile wholesale accounts flagged for inactive relationship check.',
      highlights: [
        'Repeat Purchase Rate: 68.2%',
        'Inactive accounts identified (>60d): 84',
        'Average customer lifetime value: ₹12,400'
      ],
      icon: Users,
      color: 'text-purple-700',
      bg: 'bg-purple-500/10'
    }
  ];

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-brand-navy">
            Executive Reports
          </h1>
          <p className="text-xs text-ink-slate mt-0.5">
            Verified monthly and quarterly operating summaries across your businesses.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" onClick={() => alert('Downloading consolidated PDF report...')}>
            <Download className="w-3.5 h-3.5" />
            <span>Download All (PDF)</span>
          </Button>
        </div>
      </div>

      {/* Reports Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {reports.map((report) => {
          const Icon = report.icon;

          return (
            <div
              key={report.id}
              className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle hover:border-action-teal/40 transition-all flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-2 mb-3">
                  <div className="flex items-center gap-2.5">
                    <div className={`w-8 h-8 rounded-btn flex items-center justify-center ${report.bg} ${report.color}`}>
                      <Icon className="w-4 h-4" />
                    </div>
                    <div>
                      <h2 className="text-sm font-semibold text-brand-navy">
                        {report.title}
                      </h2>
                      <div className="text-[11px] text-ink-slate flex items-center gap-1 mt-0.5">
                        <Calendar className="w-3 h-3 text-ink-muted" />
                        <span>{report.period}</span>
                        <span>·</span>
                        <span className="font-medium text-action-teal">{report.type}</span>
                      </div>
                    </div>
                  </div>
                </div>

                <p className="text-xs text-ink-slate leading-relaxed">
                  {report.summary}
                </p>

                <div className="mt-3.5 pt-3 border-t border-border-warm/60 space-y-1.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                    Key Highlights
                  </div>
                  {report.highlights.map((h, i) => (
                    <div key={i} className="text-xs text-ink-charcoal flex items-start gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5 text-status-green shrink-0 mt-0.5" />
                      <span>{h}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="pt-4 mt-4 border-t border-border-warm/60 flex items-center justify-between text-xs">
                <button
                  onClick={() => alert(`Exporting ${report.title} summary...`)}
                  className="text-action-teal font-medium hover:underline flex items-center gap-1"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download Summary</span>
                </button>

                {onTriggerGoal && (
                  <button
                    onClick={() => onTriggerGoal(`Deep dive analysis for ${report.title}`, 'biz-textiles')}
                    className="text-ink-muted hover:text-brand-navy flex items-center gap-0.5 transition-colors"
                  >
                    <span>Analyze with BizCrew</span>
                    <ArrowRight className="w-3 h-3" />
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
