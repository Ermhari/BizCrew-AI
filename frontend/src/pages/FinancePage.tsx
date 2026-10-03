import React, { useState } from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  ChevronLeft, 
  ChevronRight, 
  Search, 
  Sparkles, 
  ShieldCheck, 
  ChevronDown, 
  Store, 
  Coins, 
  ArrowRight,
  AlertCircle
} from 'lucide-react';
import { FINANCE_METRICS, BUSINESSES_LIST } from '../data/mockData';
import { Button } from '../components/common/Button';

interface FinancePageProps {
  onTriggerGoal?: (goalText: string, businessId: string) => void;
}

export const FinancePage: React.FC<FinancePageProps> = ({
  onTriggerGoal,
}) => {
  const [selectedBusiness, setSelectedBusiness] = useState('biz-lakshmi');
  const [queryInput, setQueryInput] = useState('');
  const [agentAnswer, setAgentAnswer] = useState<string | null>(null);

  // Cycling states for the exactly three primary analysis areas
  const [area1Index, setArea1Index] = useState(0); // Area 1: Revenue (0..3)
  const [area2Index, setArea2Index] = useState(0); // Area 2: Expenses (0..3)
  const [area3Index, setArea3Index] = useState(0); // Area 3: Profitability (0..3)

  // Progressive disclosure toggle for additional analyses
  const [showProgressive, setShowProgressive] = useState(false);
  const [activeProgressiveTab, setActiveProgressiveTab] = useState<'cash_flow' | 'receivables' | 'supplier_costs'>('receivables');

  const area1Views = [
    { title: 'Revenue & Profit Trend', sub: 'Monthly gross receipts compared with net earnings' },
    { title: 'Revenue by Category', sub: 'Distribution across provisions, fabrics, and groceries' },
    { title: 'Revenue by Product', sub: 'Top performing sales contributors by volume and price' },
    { title: 'Revenue by Channel', sub: 'In-store walk-in vs. WhatsApp order distribution' },
  ];

  const area2Views = [
    { title: 'Expense Trend', sub: 'Month-over-month operating outlay progression' },
    { title: 'Expense Breakdown', sub: 'Inventory procurement, staff payroll, rent and utilities' },
    { title: 'Expense Category Changes', sub: 'Variance highlights from preceding quarter averages' },
    { title: 'Fixed vs Variable Costs', sub: 'Rent & permanent staff vs raw materials and shipping' },
  ];

  const area3Views = [
    { title: 'Profit & Margin', sub: 'Operating net margin progression across quarters' },
    { title: 'Product Profitability', sub: 'Gross margin ranking per catalog item' },
    { title: 'Customer Contribution', sub: 'Revenue concentration among regular wholesale buyers' },
    { title: 'Profit Opportunities', sub: 'Identified areas for margin recovery and cost reduction' },
  ];

  const handleAskQuestion = (question: string) => {
    const q = question.toLowerCase();
    if (q.includes('profit') && (q.includes('product') || q.includes('most'))) {
      setArea3Index(1); // switch to Product Profitability
      setAgentAnswer('Pure Cotton Kanchi Sarees generated the highest gross profit (₹97,000 at 45.1% margin), followed by Linen Shirting (₹72,000 at 42.8%). Poly-Cotton blend margins dropped to 24.1%.');
    } else if (q.includes('expense') || q.includes('cost')) {
      setArea2Index(1); // Expense breakdown
      setAgentAnswer('Inventory procurement represents 46% of expenses (₹2.40L). Supplier prices for raw silk warps increased 14.2% from Sri Balaji Silks.');
    } else if (q.includes('channel') || q.includes('category')) {
      setArea1Index(1);
      setAgentAnswer('Provisions and everyday staples contribute 58% of volume, while festive yardage delivers 62% of margin.');
    } else if (q.includes('receivable') || q.includes('pending') || q.includes('paid')) {
      setShowProgressive(true);
      setActiveProgressiveTab('receivables');
      setAgentAnswer('₹56,500 remains overdue across 2 wholesale accounts: Meenakshi Silks (₹34,500, 12 days overdue) and Vasantham Boutique (₹22,000, 6 days overdue).');
    } else {
      setArea3Index(0);
      setAgentAnswer('Operating profitability is up +26.2% month-over-month with an overall healthy 38.7% net margin.');
    }
  };

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-12">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border-warm">
        <div>
          <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
            Finance
          </h1>
          <p className="text-xs sm:text-sm text-ink-slate mt-1">
            Deterministic business intelligence. Financial truth comes from verified calculations.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1.5 bg-bg-surface border border-border-warm rounded-btn px-2.5 py-1.5 text-xs">
            <Store className="w-3.5 h-3.5 text-ink-muted" />
            <select
              value={selectedBusiness}
              onChange={(e) => setSelectedBusiness(e.target.value)}
              className="bg-transparent text-xs font-semibold text-brand-navy focus:outline-none cursor-pointer"
            >
              {BUSINESSES_LIST.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name} ({b.location})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Section 9: Default Visible KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Revenue */}
        <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
          <div className="flex items-center justify-between text-xs text-ink-slate">
            <span>Revenue</span>
            <span className="text-status-green font-medium flex items-center gap-0.5">
              <TrendingUp className="w-3.5 h-3.5" />
              <span>+{FINANCE_METRICS.revenue_change_pct}%</span>
            </span>
          </div>
          <div className="text-2xl sm:text-3xl font-bold text-brand-navy mt-1.5">
            ₹{(FINANCE_METRICS.revenue_inr / 100000).toFixed(2)}L
          </div>
          <div className="text-[11px] text-ink-muted mt-1">
            vs ₹7.49L preceding period
          </div>
        </div>

        {/* Expenses */}
        <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
          <div className="flex items-center justify-between text-xs text-ink-slate">
            <span>Expenses</span>
            <span className="text-ink-slate font-medium flex items-center gap-0.5">
              <TrendingUp className="w-3.5 h-3.5" />
              <span>+{FINANCE_METRICS.expenses_change_pct}%</span>
            </span>
          </div>
          <div className="text-2xl sm:text-3xl font-bold text-brand-navy mt-1.5">
            ₹{(FINANCE_METRICS.expenses_inr / 100000).toFixed(2)}L
          </div>
          <div className="text-[11px] text-ink-muted mt-1">
            vs ₹4.92L preceding period
          </div>
        </div>

        {/* Profit */}
        <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
          <div className="flex items-center justify-between text-xs text-ink-slate">
            <span>Profit</span>
            <span className="text-status-green font-medium flex items-center gap-0.5">
              <TrendingUp className="w-3.5 h-3.5" />
              <span>+{FINANCE_METRICS.profit_change_pct}%</span>
            </span>
          </div>
          <div className="text-2xl sm:text-3xl font-bold text-action-teal mt-1.5">
            ₹{(FINANCE_METRICS.profit_inr / 100000).toFixed(2)}L
          </div>
          <div className="text-[11px] text-ink-muted mt-1">
            vs ₹2.58L preceding period
          </div>
        </div>

        {/* Margin */}
        <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
          <div className="flex items-center justify-between text-xs text-ink-slate">
            <span>Margin</span>
            <span className="text-status-green font-medium flex items-center gap-0.5">
              <TrendingUp className="w-3.5 h-3.5" />
              <span>+{FINANCE_METRICS.margin_change_pp}pp</span>
            </span>
          </div>
          <div className="text-2xl sm:text-3xl font-bold text-brand-navy mt-1.5">
            {FINANCE_METRICS.profit_margin_pct}%
          </div>
          <div className="text-[11px] text-ink-muted mt-1">
            Healthy small business benchmark
          </div>
        </div>
      </div>

      {/* Natural Language Query Bar */}
      <div className="p-4 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (queryInput.trim()) handleAskQuestion(queryInput);
          }}
          className="flex items-center gap-2"
        >
          <Search className="w-4 h-4 text-ink-muted shrink-0" />
          <input
            type="text"
            value={queryInput}
            onChange={(e) => setQueryInput(e.target.value)}
            placeholder="Ask BizCrew about finances (e.g. Which products made the most profit this month?)"
            className="flex-1 text-xs bg-transparent focus:outline-none text-brand-navy placeholder:text-ink-muted"
          />
          <button
            type="submit"
            className="px-3 py-1.5 rounded-btn bg-brand-navy text-white text-xs font-semibold hover:bg-brand-hover transition-colors"
          >
            Ask
          </button>
        </form>

        {/* Example prompts */}
        <div className="flex items-center gap-2 flex-wrap text-xs text-ink-slate">
          <span className="text-[11px] text-ink-muted">Quick queries:</span>
          <button
            type="button"
            onClick={() => {
              setQueryInput('Which products made the most profit this month?');
              handleAskQuestion('Which products made the most profit this month?');
            }}
            className="px-2.5 py-1 rounded-full bg-bg-ivory hover:bg-bg-sage text-ink-slate hover:text-action-teal transition-colors text-[11px] border border-border-warm"
          >
            “Which products made the most profit this month?”
          </button>
          <button
            type="button"
            onClick={() => {
              setQueryInput('Where did expenses increase most?');
              handleAskQuestion('Where did expenses increase most?');
            }}
            className="px-2.5 py-1 rounded-full bg-bg-ivory hover:bg-bg-sage text-ink-slate hover:text-action-teal transition-colors text-[11px] border border-border-warm"
          >
            “Where did expenses increase most?”
          </button>
        </div>

        {agentAnswer && (
          <div className="p-3 rounded-btn bg-bg-sage border border-action-teal/20 text-xs text-brand-navy flex items-start gap-2">
            <Sparkles className="w-4 h-4 text-action-teal shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-action-teal">Finance Agent: </span>
              <span>{agentAnswer}</span>
            </div>
          </div>
        )}
      </div>

      {/* Section 9: EXACTLY THREE PRIMARY ANALYSIS AREAS SIMULTANEOUSLY */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* AREA 1: REVENUE */}
        <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-border-warm">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-action-teal">
                  Area 1: Revenue
                </span>
                <h3 className="text-sm font-semibold text-brand-navy mt-0.5">
                  {area1Views[area1Index].title}
                </h3>
              </div>
              <div className="flex items-center gap-1.5 text-xs text-ink-slate">
                <span className="font-mono text-[11px] text-ink-muted">{area1Index + 1}/4</span>
                <button
                  onClick={() => setArea1Index((area1Index - 1 + 4) % 4)}
                  className="p-1 rounded hover:bg-bg-ivory transition-colors text-ink-slate"
                  title="Previous view"
                >
                  <ChevronLeft className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => setArea1Index((area1Index + 1) % 4)}
                  className="p-1 rounded hover:bg-bg-ivory transition-colors text-ink-slate"
                  title="Next view"
                >
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            <p className="text-[11px] text-ink-muted mt-2">
              {area1Views[area1Index].sub}
            </p>

            {/* Area 1 Graph Slot */}
            <div className="h-44 w-full pt-3 flex items-center justify-center">
              {area1Index === 0 && (
                <svg viewBox="0 0 300 120" className="w-full h-full">
                  <line x1="20" y1="20" x2="280" y2="20" stroke="#EEF0EB" strokeWidth="1" />
                  <line x1="20" y1="60" x2="280" y2="60" stroke="#EEF0EB" strokeWidth="1" />
                  <line x1="20" y1="100" x2="280" y2="100" stroke="#E3E5E0" strokeWidth="1" />
                  <path d="M 30 85 L 90 70 L 150 72 L 210 50 L 270 32" fill="none" stroke="#123B3A" strokeWidth="2.5" />
                  <path d="M 30 100 L 90 92 L 150 94 L 210 82 L 270 66" fill="none" stroke="#087F73" strokeWidth="2.5" />
                  <circle cx="270" cy="32" r="3.5" fill="#123B3A" />
                  <circle cx="270" cy="66" r="3.5" fill="#087F73" />
                  <text x="30" y="115" textAnchor="middle" className="text-[9px] fill-ink-slate">Jun</text>
                  <text x="150" y="115" textAnchor="middle" className="text-[9px] fill-ink-slate">Aug</text>
                  <text x="270" y="115" textAnchor="middle" className="text-[9px] fill-ink-slate">Oct</text>
                </svg>
              )}
              {area1Index === 1 && (
                <div className="w-full space-y-2 text-xs">
                  <div>
                    <div className="flex justify-between text-[11px] mb-0.5">
                      <span>Provisions & Grains</span>
                      <span className="font-semibold text-brand-navy">54% · ₹4.54L</span>
                    </div>
                    <div className="w-full h-2 bg-bg-ivory rounded-full overflow-hidden">
                      <div className="h-full bg-brand-navy" style={{ width: '54%' }} />
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-[11px] mb-0.5">
                      <span>Festive Fabrics</span>
                      <span className="font-semibold text-brand-navy">32% · ₹2.69L</span>
                    </div>
                    <div className="w-full h-2 bg-bg-ivory rounded-full overflow-hidden">
                      <div className="h-full bg-action-teal" style={{ width: '32%' }} />
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-[11px] mb-0.5">
                      <span>Household Essentials</span>
                      <span className="font-semibold text-brand-navy">14% · ₹1.19L</span>
                    </div>
                    <div className="w-full h-2 bg-bg-ivory rounded-full overflow-hidden">
                      <div className="h-full bg-border-warm" style={{ width: '14%' }} />
                    </div>
                  </div>
                </div>
              )}
              {area1Index === 2 && (
                <div className="w-full space-y-1.5 text-xs">
                  <div className="flex justify-between p-2 rounded bg-bg-ivory">
                    <span className="font-medium text-brand-navy">1. Ponni Rice 25kg</span>
                    <span className="font-bold text-brand-navy">₹2,15,000</span>
                  </div>
                  <div className="flex justify-between p-2 rounded bg-bg-ivory">
                    <span className="font-medium text-brand-navy">2. Cotton Poplin Rolls</span>
                    <span className="font-bold text-brand-navy">₹1,68,000</span>
                  </div>
                  <div className="flex justify-between p-2 rounded bg-bg-ivory">
                    <span className="font-medium text-brand-navy">3. Pure Silk Yardage</span>
                    <span className="font-bold text-brand-navy">₹1,42,000</span>
                  </div>
                </div>
              )}
              {area1Index === 3 && (
                <div className="w-full flex items-center justify-around text-center">
                  <div>
                    <div className="text-xl font-bold text-brand-navy">72%</div>
                    <div className="text-[11px] text-ink-slate mt-0.5">In-Store Walk-in</div>
                  </div>
                  <div className="h-10 w-px bg-border-warm" />
                  <div>
                    <div className="text-xl font-bold text-action-teal">28%</div>
                    <div className="text-[11px] text-ink-slate mt-0.5">WhatsApp Orders</div>
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="pt-3 border-t border-border-warm/60 flex items-center justify-between text-[11px] text-ink-slate">
            <span>Primary source: Store POS Ledger</span>
            <span className="text-status-green font-medium">✓ Verified</span>
          </div>
        </div>

        {/* AREA 2: EXPENSES */}
        <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-border-warm">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-status-amber">
                  Area 2: Expenses
                </span>
                <h3 className="text-sm font-semibold text-brand-navy mt-0.5">
                  {area2Views[area2Index].title}
                </h3>
              </div>
              <div className="flex items-center gap-1.5 text-xs text-ink-slate">
                <span className="font-mono text-[11px] text-ink-muted">{area2Index + 1}/4</span>
                <button
                  onClick={() => setArea2Index((area2Index - 1 + 4) % 4)}
                  className="p-1 rounded hover:bg-bg-ivory transition-colors text-ink-slate"
                  title="Previous view"
                >
                  <ChevronLeft className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => setArea2Index((area2Index + 1) % 4)}
                  className="p-1 rounded hover:bg-bg-ivory transition-colors text-ink-slate"
                  title="Next view"
                >
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            <p className="text-[11px] text-ink-muted mt-2">
              {area2Views[area2Index].sub}
            </p>

            {/* Area 2 Graph Slot */}
            <div className="h-44 w-full pt-3 flex items-center justify-center">
              {area2Index === 0 && (
                <svg viewBox="0 0 300 120" className="w-full h-full">
                  <line x1="20" y1="20" x2="280" y2="20" stroke="#EEF0EB" strokeWidth="1" />
                  <line x1="20" y1="60" x2="280" y2="60" stroke="#EEF0EB" strokeWidth="1" />
                  <line x1="20" y1="100" x2="280" y2="100" stroke="#E3E5E0" strokeWidth="1" />
                  <path d="M 30 75 L 90 78 L 150 72 L 210 68 L 270 62" fill="none" stroke="#536168" strokeWidth="2.5" />
                  <circle cx="270" cy="62" r="3.5" fill="#536168" />
                  <text x="30" y="115" textAnchor="middle" className="text-[9px] fill-ink-slate">Jun</text>
                  <text x="150" y="115" textAnchor="middle" className="text-[9px] fill-ink-slate">Aug</text>
                  <text x="270" y="115" textAnchor="middle" className="text-[9px] fill-ink-slate">Oct</text>
                </svg>
              )}
              {area2Index === 1 && (
                <div className="w-full space-y-2 text-xs">
                  <div>
                    <div className="flex justify-between text-[11px] mb-0.5">
                      <span>Inventory Procurement</span>
                      <span className="font-semibold text-brand-navy">46% · ₹2.40L</span>
                    </div>
                    <div className="w-full h-2 bg-bg-ivory rounded-full overflow-hidden">
                      <div className="h-full bg-status-amber" style={{ width: '46%' }} />
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-[11px] mb-0.5">
                      <span>Staff & Store Wages</span>
                      <span className="font-semibold text-brand-navy">23% · ₹1.20L</span>
                    </div>
                    <div className="w-full h-2 bg-bg-ivory rounded-full overflow-hidden">
                      <div className="h-full bg-ink-slate" style={{ width: '23%' }} />
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-[11px] mb-0.5">
                      <span>Rent & Electricity</span>
                      <span className="font-semibold text-brand-navy">13% · ₹0.65L</span>
                    </div>
                    <div className="w-full h-2 bg-bg-ivory rounded-full overflow-hidden">
                      <div className="h-full bg-border-warm" style={{ width: '13%' }} />
                    </div>
                  </div>
                </div>
              )}
              {area2Index === 2 && (
                <div className="w-full space-y-1.5 text-xs">
                  <div className="p-2 rounded bg-status-amberBg border border-status-amberBorder flex items-center justify-between text-status-amber">
                    <span>Raw Silk Warps (Supplier)</span>
                    <span className="font-bold">+14.2%</span>
                  </div>
                  <div className="p-2 rounded bg-bg-ivory flex items-center justify-between text-ink-slate">
                    <span>Electricity & Air Con</span>
                    <span className="font-medium">+4.0%</span>
                  </div>
                  <div className="p-2 rounded bg-status-greenBg border border-status-greenBorder flex items-center justify-between text-status-green">
                    <span>Carded Cotton Yarn</span>
                    <span className="font-bold">-2.1%</span>
                  </div>
                </div>
              )}
              {area2Index === 3 && (
                <div className="w-full flex items-center justify-around text-center">
                  <div>
                    <div className="text-xl font-bold text-brand-navy">36%</div>
                    <div className="text-[11px] text-ink-slate mt-0.5">Fixed (Rent, Core Staff)</div>
                  </div>
                  <div className="h-10 w-px bg-border-warm" />
                  <div>
                    <div className="text-xl font-bold text-status-amber">64%</div>
                    <div className="text-[11px] text-ink-slate mt-0.5">Variable (Raw Goods, Packaging)</div>
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="pt-3 border-t border-border-warm/60 flex items-center justify-between text-[11px] text-ink-slate">
            <span>Deterministic bank reconciliation</span>
            <span className="text-status-green font-medium">✓ Verified</span>
          </div>
        </div>

        {/* AREA 3: PROFITABILITY */}
        <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-border-warm">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-brand-navy">
                  Area 3: Profitability
                </span>
                <h3 className="text-sm font-semibold text-brand-navy mt-0.5">
                  {area3Views[area3Index].title}
                </h3>
              </div>
              <div className="flex items-center gap-1.5 text-xs text-ink-slate">
                <span className="font-mono text-[11px] text-ink-muted">{area3Index + 1}/4</span>
                <button
                  onClick={() => setArea3Index((area3Index - 1 + 4) % 4)}
                  className="p-1 rounded hover:bg-bg-ivory transition-colors text-ink-slate"
                  title="Previous view"
                >
                  <ChevronLeft className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => setArea3Index((area3Index + 1) % 4)}
                  className="p-1 rounded hover:bg-bg-ivory transition-colors text-ink-slate"
                  title="Next view"
                >
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            <p className="text-[11px] text-ink-muted mt-2">
              {area3Views[area3Index].sub}
            </p>

            {/* Area 3 Graph Slot */}
            <div className="h-44 w-full pt-3 flex items-center justify-center">
              {area3Index === 0 && (
                <div className="w-full text-center space-y-2">
                  <div className="text-3xl font-bold text-action-teal">
                    {FINANCE_METRICS.profit_margin_pct}%
                  </div>
                  <div className="text-xs text-ink-slate">
                    Net Operating Margin (₹3.26L on ₹8.42L revenue)
                  </div>
                  <div className="text-[11px] text-status-green font-medium">
                    +4.2 percentage points over preceding quarter
                  </div>
                </div>
              )}
              {area3Index === 1 && (
                <div className="w-full space-y-1.5 text-xs">
                  {FINANCE_METRICS.products.map((p) => (
                    <div key={p.id} className="p-2 rounded bg-bg-ivory flex items-center justify-between">
                      <div>
                        <div className="font-semibold text-brand-navy">{p.name}</div>
                        <div className="text-[10px] text-ink-muted">{p.units} units sold</div>
                      </div>
                      <div className="text-right">
                        <div className="font-bold text-action-teal">{p.margin_pct}%</div>
                        <div className="text-[10px] text-ink-slate">₹{(p.gross_profit / 1000).toFixed(0)}K profit</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
              {area3Index === 2 && (
                <div className="w-full space-y-2 text-xs">
                  <div className="p-2.5 rounded bg-bg-ivory">
                    <div className="flex justify-between font-semibold text-brand-navy">
                      <span>Top 10 Wholesale Buyers</span>
                      <span>38% of total profit</span>
                    </div>
                    <p className="text-[10px] text-ink-muted mt-0.5">High repeat frequency with steady payment terms.</p>
                  </div>
                  <div className="p-2.5 rounded bg-bg-ivory">
                    <div className="flex justify-between font-semibold text-brand-navy">
                      <span>Walk-in Retail Shoppers</span>
                      <span>62% of total profit</span>
                    </div>
                    <p className="text-[10px] text-ink-muted mt-0.5">Full retail margin without bulk discounting.</p>
                  </div>
                </div>
              )}
              {area3Index === 3 && (
                <div className="w-full space-y-2 text-xs">
                  <div className="p-2 rounded bg-bg-sage border border-action-teal/20 text-brand-navy">
                    <span className="font-semibold text-action-teal">Price Adjustment: </span>
                    <span>Adjust Poly-Cotton Blend by +₹35/m to recover 30% gross margin.</span>
                  </div>
                  <div className="p-2 rounded bg-bg-sage border border-action-teal/20 text-brand-navy">
                    <span className="font-semibold text-action-teal">Bulk Bundling: </span>
                    <span>Combine Rice 25kg with Festive Oil to lift average order basket by ₹420.</span>
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="pt-3 border-t border-border-warm/60 flex items-center justify-between text-[11px] text-ink-slate">
            <span>Deterministic margin formulas</span>
            <span className="text-status-green font-medium">✓ Verified</span>
          </div>
        </div>
      </div>

      {/* PROGRESSIVE DISCLOSURE: Additional supported analyses */}
      <div className="border-t border-border-warm pt-6">
        <button
          onClick={() => setShowProgressive(!showProgressive)}
          className="w-full flex items-center justify-between p-4 rounded-card bg-bg-surface border border-border-warm hover:border-border-warm/80 transition-all text-xs font-semibold text-brand-navy"
        >
          <div className="flex items-center gap-2">
            <span>Additional Financial Details (Cash Flow, Receivables, Supplier Costs)</span>
          </div>
          <ChevronDown className={`w-4 h-4 text-ink-muted transition-transform ${showProgressive ? 'rotate-180' : ''}`} />
        </button>

        {showProgressive && (
          <div className="mt-4 p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-4">
            <div className="flex items-center gap-2 border-b border-border-warm pb-3">
              <button
                onClick={() => setActiveProgressiveTab('receivables')}
                className={`px-3 py-1.5 rounded-btn text-xs font-medium transition-colors ${
                  activeProgressiveTab === 'receivables' ? 'bg-brand-navy text-white' : 'text-ink-slate hover:bg-bg-ivory'
                }`}
              >
                Receivables & Pending Payments
              </button>
              <button
                onClick={() => setActiveProgressiveTab('cash_flow')}
                className={`px-3 py-1.5 rounded-btn text-xs font-medium transition-colors ${
                  activeProgressiveTab === 'cash_flow' ? 'bg-brand-navy text-white' : 'text-ink-slate hover:bg-bg-ivory'
                }`}
              >
                Cash Flow
              </button>
              <button
                onClick={() => setActiveProgressiveTab('supplier_costs')}
                className={`px-3 py-1.5 rounded-btn text-xs font-medium transition-colors ${
                  activeProgressiveTab === 'supplier_costs' ? 'bg-brand-navy text-white' : 'text-ink-slate hover:bg-bg-ivory'
                }`}
              >
                Supplier Costs
              </button>
            </div>

            {/* Receivables Table */}
            {activeProgressiveTab === 'receivables' && (
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-brand-navy">Uncollected Customer Payments</span>
                  <span className="text-status-amber font-semibold">₹56,500 overdue past terms</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="bg-bg-ivory border-b border-border-warm text-ink-slate text-[11px] uppercase tracking-wider">
                        <th className="py-2.5 px-3">Customer Account</th>
                        <th className="py-2.5 px-3">Amount Due</th>
                        <th className="py-2.5 px-3">Due Date</th>
                        <th className="py-2.5 px-3">Status</th>
                        <th className="py-2.5 px-3 text-right">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border-warm">
                      {FINANCE_METRICS.receivables.map((r) => (
                        <tr key={r.id}>
                          <td className="py-2.5 px-3 font-semibold text-brand-navy">{r.customer}</td>
                          <td className="py-2.5 px-3 font-bold text-brand-navy">₹{r.amount_inr.toLocaleString('en-IN')}</td>
                          <td className="py-2.5 px-3 text-ink-slate">{r.due_date}</td>
                          <td className="py-2.5 px-3">
                            <span className={`text-[10px] px-2 py-0.5 rounded-full font-semibold ${
                              r.status === 'overdue' 
                                ? 'bg-status-amberBg text-status-amber border border-status-amberBorder' 
                                : 'bg-bg-ivory text-ink-slate'
                            }`}>
                              {r.status === 'overdue' ? `${r.overdue_days}d overdue` : 'Within terms'}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 text-right">
                            {r.status === 'overdue' && onTriggerGoal && (
                              <button
                                onClick={() => onTriggerGoal(`Prepare polite payment reminder for ${r.customer} (₹${r.amount_inr})`, 'biz-lakshmi')}
                                className="text-action-teal font-semibold hover:underline"
                              >
                                Draft reminder
                              </button>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Cash Flow */}
            {activeProgressiveTab === 'cash_flow' && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div className="p-3 bg-bg-ivory rounded">
                  <span className="text-ink-muted">Cash Collected This Month</span>
                  <div className="text-lg font-bold text-brand-navy mt-1">₹8,10,000</div>
                </div>
                <div className="p-3 bg-bg-ivory rounded">
                  <span className="text-ink-muted">Cash Disbursed</span>
                  <div className="text-lg font-bold text-ink-slate mt-1">₹4,95,000</div>
                </div>
                <div className="p-3 bg-status-greenBg border border-status-greenBorder rounded text-status-green">
                  <span className="font-semibold">Net Cash Surplus</span>
                  <div className="text-lg font-bold mt-1">+₹3,15,000</div>
                </div>
              </div>
            )}

            {/* Supplier Costs */}
            {activeProgressiveTab === 'supplier_costs' && (
              <div className="space-y-2 text-xs">
                {FINANCE_METRICS.suppliers.map((s) => (
                  <div key={s.id} className="p-3 rounded bg-bg-ivory flex items-center justify-between">
                    <div>
                      <span className="font-semibold text-brand-navy">{s.name}</span>
                      <p className="text-[11px] text-ink-muted">Products: {s.products.join(', ')}</p>
                    </div>
                    <div className="text-right">
                      <span className="font-bold text-brand-navy">₹{(s.purchase_volume / 1000).toFixed(0)}K volume</span>
                      <div className={`text-[11px] font-semibold ${s.cost_change_pct > 0 ? 'text-status-amber' : 'text-status-green'}`}>
                        {s.cost_change_pct > 0 ? `+${s.cost_change_pct}% price increase` : `${s.cost_change_pct}% price drop`}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
