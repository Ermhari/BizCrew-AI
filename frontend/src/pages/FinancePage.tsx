import React, { useState } from 'react';
import { 
  BarChart2, 
  Wallet, 
  Coins, 
  Percent, 
  TrendingUp, 
  Search, 
  Calendar, 
  ChevronDown, 
  ChevronLeft, 
  ChevronRight, 
  ArrowRight, 
  FileText, 
  CheckCircle2, 
  Sparkles,
  ArrowUpRight,
  AlertTriangle,
  Building2,
  Clock
} from 'lucide-react';
import { FINANCE_METRICS } from '../data/mockData';

interface FinancePageProps {
  onTriggerGoal?: (goalText: string, businessId: string) => void;
}

type TrendMetric = 
  | 'revenue' 
  | 'expenses' 
  | 'profit' 
  | 'margin' 
  | 'cash_flow' 
  | 'receivables' 
  | 'supplier_costs';

export const FinancePage: React.FC<FinancePageProps> = ({
  onTriggerGoal,
}) => {
  const [activeTab, setActiveTab] = useState<TrendMetric>('revenue');
  const [carouselIndex, setCarouselIndex] = useState(0);
  const [isAccordionOpen, setIsAccordionOpen] = useState(false);
  const [queryInput, setQueryInput] = useState('');
  const [agentAnswer, setAgentAnswer] = useState<string | null>(null);
  const [detailsSubTab, setDetailsSubTab] = useState<'cash_flow' | 'receivables' | 'supplier_costs' | 'products'>('receivables');
  const [hoveredPoint, setHoveredPoint] = useState<{ month: string; value: string; x: number; y: number } | null>(null);

  // Six-month trend data across metrics
  const months = ['Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep'];

  const trendDatasets: Record<TrendMetric, {
    title: string;
    unit: string;
    yLabels: string[];
    values: number[]; // normalized to 0-100 scale for SVG rendering
    displayValues: string[];
    color: string;
    gradientStart: string;
    gradientEnd: string;
  }> = {
    revenue: {
      title: 'Revenue Trend',
      unit: 'Monthly revenue over the last 6 months (INR)',
      yLabels: ['₹12L', '₹8L', '₹4L', '₹0'],
      values: [35, 46, 44, 56, 60, 70], // Scale max ~12L (8.42L is ~70%)
      displayValues: ['₹4.20L', '₹5.50L', '₹5.30L', '₹6.70L', '₹7.20L', '₹8.42L'],
      color: '#0d9488',
      gradientStart: '#14b8a6',
      gradientEnd: '#ccfbf1',
    },
    expenses: {
      title: 'Expenses Trend',
      unit: 'Monthly operating expenses over the last 6 months (INR)',
      yLabels: ['₹8L', '₹6L', '₹4L', '₹0'],
      values: [47, 51, 54, 57, 61, 64],
      displayValues: ['₹3.80L', '₹4.10L', '₹4.30L', '₹4.60L', '₹4.90L', '₹5.16L'],
      color: '#e02424',
      gradientStart: '#f87171',
      gradientEnd: '#fee2e2',
    },
    profit: {
      title: 'Profit Trend',
      unit: 'Net operating profits over the last 6 months (INR)',
      yLabels: ['₹6L', '₹4L', '₹2L', '₹0'],
      values: [12, 38, 28, 56, 62, 85],
      displayValues: ['₹0.48L', '₹1.52L', '₹1.12L', '₹2.24L', '₹2.48L', '₹3.26L'],
      color: '#2563eb',
      gradientStart: '#60a5fa',
      gradientEnd: '#dbeafe',
    },
    margin: {
      title: 'Margin Trend',
      unit: 'Gross margin percentage over the last 6 months',
      yLabels: ['50%', '35%', '20%', '0%'],
      values: [22, 54, 40, 68, 70, 84],
      displayValues: ['11.4%', '27.6%', '21.1%', '33.4%', '34.4%', '38.7%'],
      color: '#d97706',
      gradientStart: '#fbbf24',
      gradientEnd: '#fef3c7',
    },
    cash_flow: {
      title: 'Cash Flow Trend',
      unit: 'Net monthly cash inflow surplus over the last 6 months',
      yLabels: ['₹6L', '₹4L', '₹2L', '₹0'],
      values: [18, 34, 26, 52, 60, 80],
      displayValues: ['₹0.70L', '₹1.35L', '₹1.05L', '₹2.10L', '₹2.40L', '₹3.15L'],
      color: '#059669',
      gradientStart: '#34d399',
      gradientEnd: '#d1fae5',
    },
    receivables: {
      title: 'Wholesale Receivables Trend',
      unit: 'Uncollected invoiced accounts receivable amount (INR)',
      yLabels: ['₹80K', '₹60K', '₹40K', '₹0'],
      values: [26, 36, 44, 58, 66, 76],
      displayValues: ['₹19.5K', '₹27.0K', '₹33.0K', '₹43.5K', '₹49.5K', '₹56.5K'],
      color: '#b45309',
      gradientStart: '#f59e0b',
      gradientEnd: '#fef3c7',
    },
    supplier_costs: {
      title: 'Supplier Costs Trend',
      unit: 'Direct procurement outlay to verified fabric & provisions mills',
      yLabels: ['₹4L', '₹3L', '₹2L', '₹0'],
      values: [48, 55, 52, 58, 62, 68],
      displayValues: ['₹1.70L', '₹1.95L', '₹1.85L', '₹2.05L', '₹2.20L', '₹2.40L'],
      color: '#0284c7',
      gradientStart: '#38bdf8',
      gradientEnd: '#e0f2fe',
    },
  };

  const currentDataset = trendDatasets[activeTab];

  // SVG Chart points calculation
  const chartWidth = 720;
  const chartHeight = 170;
  const paddingX = 40;
  const paddingY = 25;
  const stepX = (chartWidth - paddingX * 2) / (months.length - 1);

  const points = currentDataset.values.map((val, idx) => {
    const x = paddingX + idx * stepX;
    const y = chartHeight - paddingY - (val / 100) * (chartHeight - paddingY * 2);
    return { x, y, month: months[idx], val: currentDataset.displayValues[idx] };
  });

  const pathD = points.reduce((acc, pt, idx) => {
    return idx === 0 ? `M ${pt.x} ${pt.y}` : `${acc} L ${pt.x} ${pt.y}`;
  }, '');

  const areaD = `${pathD} L ${points[points.length - 1].x} ${chartHeight - paddingY} L ${points[0].x} ${chartHeight - paddingY} Z`;

  const tabsList: { id: TrendMetric; label: string }[] = [
    { id: 'revenue', label: 'Revenue Trend' },
    { id: 'expenses', label: 'Expenses Trend' },
    { id: 'profit', label: 'Profit Trend' },
    { id: 'margin', label: 'Margin Trend' },
    { id: 'cash_flow', label: 'Cash Flow' },
    { id: 'receivables', label: 'Receivables' },
    { id: 'supplier_costs', label: 'Supplier Costs' },
  ];

  const handleNextTab = () => {
    const currentIndex = tabsList.findIndex(t => t.id === activeTab);
    const nextIndex = (currentIndex + 1) % tabsList.length;
    setActiveTab(tabsList[nextIndex].id);
    setCarouselIndex((carouselIndex + 1) % 5);
  };

  const handlePrevTab = () => {
    const currentIndex = tabsList.findIndex(t => t.id === activeTab);
    const prevIndex = (currentIndex - 1 + tabsList.length) % tabsList.length;
    setActiveTab(tabsList[prevIndex].id);
    setCarouselIndex((carouselIndex - 1 + 5) % 5);
  };

  const handleAskQuestion = (question: string) => {
    const q = question.toLowerCase();
    if (q.includes('expense') || q.includes('increase') || q.includes('cost')) {
      setActiveTab('expenses');
      setAgentAnswer('Operating expenses rose by +4.8% (₹5.16L vs ₹4.92L). This was driven by seasonal inventory stocking (raw silk and festive bundles from ABC Textiles Ltd., representing 46% of total outlay).');
    } else if (q.includes('profit') || q.includes('margin')) {
      setActiveTab('profit');
      setAgentAnswer('Net profit expanded by +26.2% to ₹3.26L, pushing operating margin to 38.7%. The strongest margin contributor is Pure Cotton Kanchi Sarees at 45.1%.');
    } else if (q.includes('receivable') || q.includes('pending') || q.includes('due')) {
      setActiveTab('receivables');
      setIsAccordionOpen(true);
      setDetailsSubTab('receivables');
      setAgentAnswer('₹56,500 in wholesale receivables is currently overdue across 2 accounts: Meenakshi Silks (₹34,500, 12 days past due) and Vasantham Boutique (₹22,000, 6 days past due).');
    } else {
      setActiveTab('revenue');
      setAgentAnswer('Monthly sales reached ₹8.42L (+12.4% vs previous period), propelled by steady retail grocery walk-ins and weekend festive textile pre-orders.');
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-16 px-1 sm:px-2">
      {/* =========================================================================
          HEADER ROW: Business finances & Ask BizCrew bar
          ========================================================================= */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-gray-900 tracking-tight">
            Business finances
          </h1>
          <p className="text-xs sm:text-sm text-gray-500 mt-1">
            A simple view of how your business is performing.
          </p>
        </div>

        {/* Ask BizCrew Search Pill */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (queryInput.trim()) handleAskQuestion(queryInput.trim());
          }}
          className="w-full md:w-auto"
        >
          <div className="bg-white rounded-2xl sm:rounded-full border border-gray-200/90 shadow-xs px-3.5 py-1.5 flex items-center gap-2.5 max-w-md w-full transition-all focus-within:ring-2 focus-within:ring-[#0a6659]/20 focus-within:border-[#0a6659]">
            <Search className="w-4 h-4 text-gray-400 shrink-0" />
            <input
              type="text"
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
              placeholder="Ask BizCrew about your finances (e.g. Why did expenses increase?)"
              className="w-full text-xs text-gray-800 placeholder-gray-400 bg-transparent focus:outline-none py-1"
            />
            <button
              type="submit"
              className="bg-[#0a4d46] hover:bg-[#073d37] text-white text-xs font-semibold px-4 py-1.5 rounded-xl transition-all cursor-pointer shadow-xs active:scale-95 shrink-0"
            >
              Ask
            </button>
          </div>
        </form>
      </div>

      {/* Optional AI Response Banner */}
      {agentAnswer && (
        <div className="p-3.5 rounded-2xl bg-[#f0fbf6] border border-[#a7f3d0] flex items-start gap-3 text-xs text-gray-900 animate-in fade-in duration-200 shadow-xs">
          <div className="w-6 h-6 rounded-full bg-[#0a6659] text-white flex items-center justify-center shrink-0 mt-0.5">
            <Sparkles className="w-3.5 h-3.5" />
          </div>
          <div className="flex-1">
            <span className="font-bold text-[#0a6659]">Finance Specialist Insight: </span>
            <span className="text-gray-800 leading-relaxed">{agentAnswer}</span>
          </div>
          <button
            onClick={() => setAgentAnswer(null)}
            className="text-gray-400 hover:text-gray-700 text-xs font-bold cursor-pointer"
          >
            ×
          </button>
        </div>
      )}

      {/* =========================================================================
          TOP KPI CARDS: Revenue, Expenses, Profit, Profit margin (4 Cards)
          ========================================================================= */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Card 1: Revenue */}
        <div 
          onClick={() => setActiveTab('revenue')}
          className={`bg-white border rounded-2xl p-5 shadow-xs transition-all cursor-pointer hover:shadow-sm ${
            activeTab === 'revenue' ? 'border-[#0a6659] ring-1 ring-[#0a6659]/30' : 'border-gray-100 hover:border-gray-200'
          }`}
        >
          <div className="flex items-start justify-between">
            <div className="w-10 h-10 rounded-full bg-[#e6f4ea] text-[#137333] flex items-center justify-center shrink-0">
              <BarChart2 className="w-5 h-5 text-[#137333]" />
            </div>
            <div className="text-xs font-semibold text-emerald-600 flex items-center gap-0.5">
              <ArrowUpRight className="w-3.5 h-3.5" />
              <span>+{FINANCE_METRICS.revenue_change_pct}%</span>
            </div>
          </div>
          <div className="mt-3">
            <div className="text-xs font-medium text-gray-500">Revenue</div>
            <div className="text-2xl font-black text-gray-900 tracking-tight mt-0.5">
              ₹{(FINANCE_METRICS.revenue_inr / 100000).toFixed(2)}L
            </div>
            <div className="text-[11px] text-gray-400 mt-1">
              vs ₹7.49L preceding period
            </div>
          </div>
        </div>

        {/* Card 2: Expenses */}
        <div 
          onClick={() => setActiveTab('expenses')}
          className={`bg-white border rounded-2xl p-5 shadow-xs transition-all cursor-pointer hover:shadow-sm ${
            activeTab === 'expenses' ? 'border-[#e02424] ring-1 ring-[#e02424]/30' : 'border-gray-100 hover:border-gray-200'
          }`}
        >
          <div className="flex items-start justify-between">
            <div className="w-10 h-10 rounded-full bg-[#fde8e8] text-[#e02424] flex items-center justify-center shrink-0">
              <Wallet className="w-5 h-5 text-[#e02424]" />
            </div>
            <div className="text-xs font-semibold text-emerald-600 flex items-center gap-0.5">
              <ArrowUpRight className="w-3.5 h-3.5" />
              <span>+{FINANCE_METRICS.expenses_change_pct}%</span>
            </div>
          </div>
          <div className="mt-3">
            <div className="text-xs font-medium text-gray-500">Expenses</div>
            <div className="text-2xl font-black text-gray-900 tracking-tight mt-0.5">
              ₹{(FINANCE_METRICS.expenses_inr / 100000).toFixed(2)}L
            </div>
            <div className="text-[11px] text-gray-400 mt-1">
              vs ₹4.92L preceding period
            </div>
          </div>
        </div>

        {/* Card 3: Profit */}
        <div 
          onClick={() => setActiveTab('profit')}
          className={`bg-white border rounded-2xl p-5 shadow-xs transition-all cursor-pointer hover:shadow-sm ${
            activeTab === 'profit' ? 'border-[#2563eb] ring-1 ring-[#2563eb]/30' : 'border-gray-100 hover:border-gray-200'
          }`}
        >
          <div className="flex items-start justify-between">
            <div className="w-10 h-10 rounded-full bg-[#e1effe] text-[#1a56db] flex items-center justify-center shrink-0">
              <Coins className="w-5 h-5 text-[#1a56db]" />
            </div>
            <div className="text-xs font-semibold text-emerald-600 flex items-center gap-0.5">
              <ArrowUpRight className="w-3.5 h-3.5" />
              <span>+{FINANCE_METRICS.profit_change_pct}%</span>
            </div>
          </div>
          <div className="mt-3">
            <div className="text-xs font-medium text-gray-500">Profit</div>
            <div className="text-2xl font-black text-gray-900 tracking-tight mt-0.5">
              ₹{(FINANCE_METRICS.profit_inr / 100000).toFixed(2)}L
            </div>
            <div className="text-[11px] text-gray-400 mt-1">
              vs ₹2.58L preceding period
            </div>
          </div>
        </div>

        {/* Card 4: Profit margin */}
        <div 
          onClick={() => setActiveTab('margin')}
          className={`bg-white border rounded-2xl p-5 shadow-xs transition-all cursor-pointer hover:shadow-sm ${
            activeTab === 'margin' ? 'border-[#d97706] ring-1 ring-[#d97706]/30' : 'border-gray-100 hover:border-gray-200'
          }`}
        >
          <div className="flex items-start justify-between">
            <div className="w-10 h-10 rounded-full bg-[#fef3c7] text-[#b45309] font-bold text-base flex items-center justify-center shrink-0">
              <Percent className="w-5 h-5 text-[#b45309]" />
            </div>
            <div className="text-xs font-semibold text-emerald-600 flex items-center gap-0.5">
              <ArrowUpRight className="w-3.5 h-3.5" />
              <span>+{FINANCE_METRICS.margin_change_pp}pp</span>
            </div>
          </div>
          <div className="mt-3">
            <div className="text-xs font-medium text-gray-500">Profit margin</div>
            <div className="text-2xl font-black text-gray-900 tracking-tight mt-0.5">
              {FINANCE_METRICS.profit_margin_pct}%
            </div>
            <div className="text-[11px] text-gray-400 mt-1">
              Healthy small business benchmark
            </div>
          </div>
        </div>
      </div>


      {/* =========================================================================
          MAIN INTERACTIVE CHART CARD: Revenue Trend & Metric Switcher
          ========================================================================= */}
      <div className="bg-white border border-gray-100 rounded-3xl p-6 shadow-xs space-y-4">
        {/* Chart Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-teal-50 text-teal-700 flex items-center justify-center">
              <BarChart2 className="w-4 h-4 text-teal-700" />
            </div>
            <div>
              <h2 className="text-base font-bold text-gray-900 leading-none">
                {currentDataset.title}
              </h2>
              <p className="text-xs text-gray-400 mt-1">
                {currentDataset.unit}
              </p>
            </div>
          </div>

          {/* Date Range Selector Pill */}
          <div className="flex items-center gap-2 border border-gray-200/90 rounded-xl px-3 py-1.5 text-xs font-semibold text-gray-700 bg-white hover:bg-gray-50 transition-colors cursor-pointer select-none">
            <Calendar className="w-3.5 h-3.5 text-gray-400" />
            <span>Apr 2026 – Sep 2026</span>
            <ChevronDown className="w-3.5 h-3.5 text-gray-400" />
          </div>
        </div>

        {/* Chart View with Carousel Navigation Arrows */}
        <div className="relative flex items-center justify-between gap-3 pt-2">
          {/* Left Arrow */}
          <button
            onClick={handlePrevTab}
            className="w-9 h-9 rounded-full bg-white border border-gray-200 shadow-xs flex items-center justify-center text-gray-600 hover:text-black hover:bg-gray-50 hover:shadow-sm transition-all cursor-pointer shrink-0 z-10"
            title="Previous metric"
            aria-label="Previous metric"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>

          {/* SVG Line Graph */}
          <div className="flex-1 overflow-x-auto relative min-h-[180px] flex flex-col justify-center">
            {/* Tooltip on hover */}
            {hoveredPoint && (
              <div 
                className="absolute z-20 pointer-events-none bg-gray-900 text-white text-[11px] font-semibold py-1 px-2 rounded-lg shadow-lg -translate-x-1/2 -translate-y-full transform"
                style={{ left: `${hoveredPoint.x}px`, top: `${hoveredPoint.y - 8}px` }}
              >
                {hoveredPoint.month}: {hoveredPoint.value}
              </div>
            )}

            <svg viewBox={`0 0 ${chartWidth} ${chartHeight}`} className="w-full h-44 select-none">
              <defs>
                <linearGradient id="trendGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={currentDataset.gradientStart} stopOpacity="0.32" />
                  <stop offset="100%" stopColor={currentDataset.gradientEnd} stopOpacity="0.02" />
                </linearGradient>
              </defs>

              {/* Horizontal Gridlines & Y-axis labels */}
              {currentDataset.yLabels.map((lbl, idx) => {
                const yPos = paddingY + (idx / (currentDataset.yLabels.length - 1)) * (chartHeight - paddingY * 2);
                return (
                  <g key={lbl}>
                    <line
                      x1={paddingX}
                      y1={yPos}
                      x2={chartWidth - paddingX}
                      y2={yPos}
                      stroke="#f1f5f9"
                      strokeWidth="1.2"
                      strokeDasharray={idx === currentDataset.yLabels.length - 1 ? 'none' : '3 3'}
                    />
                    <text
                      x={paddingX - 10}
                      y={yPos + 3.5}
                      textAnchor="end"
                      fill="#94a3b8"
                      fontSize="9.5"
                      fontFamily="Inter, sans-serif"
                    >
                      {lbl}
                    </text>
                  </g>
                );
              })}

              {/* Gradient Area Fill */}
              <path d={areaD} fill="url(#trendGradient)" />

              {/* Line Stroke */}
              <path
                d={pathD}
                fill="none"
                stroke={currentDataset.color}
                strokeWidth="2.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              />

              {/* Data points & X-axis labels */}
              {points.map((pt) => (
                <g key={pt.month}>
                  {/* Point circle */}
                  <circle
                    cx={pt.x}
                    cy={pt.y}
                    r="4.5"
                    fill="#ffffff"
                    stroke={currentDataset.color}
                    strokeWidth="2.5"
                    className="cursor-pointer transition-all hover:scale-125"
                    onMouseEnter={() => setHoveredPoint({ month: pt.month, value: pt.val, x: pt.x, y: pt.y })}
                    onMouseLeave={() => setHoveredPoint(null)}
                  />

                  {/* Month Label */}
                  <text
                    x={pt.x}
                    y={chartHeight - 6}
                    textAnchor="middle"
                    fill="#64748b"
                    fontSize="10"
                    fontWeight="500"
                    fontFamily="Inter, sans-serif"
                  >
                    {pt.month}
                  </text>
                </g>
              ))}
            </svg>
          </div>

          {/* Right Arrow */}
          <button
            onClick={handleNextTab}
            className="w-9 h-9 rounded-full bg-white border border-gray-200 shadow-xs flex items-center justify-center text-gray-600 hover:text-black hover:bg-gray-50 hover:shadow-sm transition-all cursor-pointer shrink-0 z-10"
            title="Next metric"
            aria-label="Next metric"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>

        {/* Carousel Pagination Dots */}
        <div className="flex items-center justify-center gap-1.5 pt-1">
          {[0, 1, 2, 3, 4].map((dot) => (
            <span
              key={dot}
              onClick={() => setCarouselIndex(dot)}
              className={`w-1.5 h-1.5 rounded-full cursor-pointer transition-all ${
                carouselIndex === dot ? 'bg-gray-900 w-2.5' : 'bg-gray-300 hover:bg-gray-400'
              }`}
            />
          ))}
        </div>

        {/* Metric Selector Tabs Row with Radio Dots */}
        <div className="flex items-center justify-center flex-wrap gap-x-6 gap-y-2 pt-2 border-t border-gray-100">
          {tabsList.map((tab) => {
            const isSelected = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 text-xs transition-colors cursor-pointer py-1 ${
                  isSelected ? 'font-bold text-gray-900' : 'text-gray-500 hover:text-gray-900 font-medium'
                }`}
              >
                <span
                  className={`w-2 h-2 rounded-full transition-all ${
                    isSelected ? 'bg-gray-900 ring-2 ring-gray-900/20' : 'bg-gray-300'
                  }`}
                />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>


      {/* =========================================================================
          AI FINANCIAL INSIGHTS CARDS (4 Cards Grid)
          ========================================================================= */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Insight 1: Revenue is growing */}
        <div 
          onClick={() => setActiveTab('revenue')}
          className="bg-white border border-gray-100 rounded-2xl p-5 shadow-xs flex flex-col justify-between hover:border-gray-200 transition-all cursor-pointer group"
        >
          <div>
            <div className="w-9 h-9 rounded-full bg-[#e6f4ea] text-[#137333] flex items-center justify-center mb-3">
              <TrendingUp className="w-4.5 h-4.5 text-[#137333]" />
            </div>
            <h3 className="font-bold text-sm text-gray-900 leading-snug group-hover:text-[#0a6659] transition-colors">
              Revenue is growing
            </h3>
            <p className="text-xs text-gray-600 mt-1.5 leading-relaxed">
              Your revenue increased by 12.4% compared to the previous period.
            </p>
          </div>

          <div className="flex items-center justify-between pt-4 mt-2 border-t border-gray-50 text-[11px]">
            <div className="flex items-center gap-1.5 font-semibold text-emerald-700">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>Verified by BizCrew</span>
            </div>
            <ArrowRight className="w-3.5 h-3.5 text-[#0a6659] group-hover:translate-x-1 transition-transform" />
          </div>
        </div>

        {/* Insight 2: Expenses increased slightly */}
        <div 
          onClick={() => setActiveTab('expenses')}
          className="bg-white border border-gray-100 rounded-2xl p-5 shadow-xs flex flex-col justify-between hover:border-gray-200 transition-all cursor-pointer group"
        >
          <div>
            <div className="w-9 h-9 rounded-full bg-[#fee2e2] text-[#ef4444] flex items-center justify-center mb-3">
              <TrendingUp className="w-4.5 h-4.5 text-[#ef4444]" />
            </div>
            <h3 className="font-bold text-sm text-gray-900 leading-snug group-hover:text-[#0a6659] transition-colors">
              Expenses increased slightly
            </h3>
            <p className="text-xs text-gray-600 mt-1.5 leading-relaxed">
              Your expenses are up by 4.8%, mainly due to higher inventory purchases.
            </p>
          </div>

          <div className="flex items-center justify-between pt-4 mt-2 border-t border-gray-50 text-[11px]">
            <div className="flex items-center gap-1.5 font-semibold text-emerald-700">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>Verified by BizCrew</span>
            </div>
            <ArrowRight className="w-3.5 h-3.5 text-[#0a6659] group-hover:translate-x-1 transition-transform" />
          </div>
        </div>

        {/* Insight 3: Profit is up 26.2% */}
        <div 
          onClick={() => setActiveTab('profit')}
          className="bg-white border border-gray-100 rounded-2xl p-5 shadow-xs flex flex-col justify-between hover:border-gray-200 transition-all cursor-pointer group"
        >
          <div>
            <div className="w-9 h-9 rounded-full bg-[#dbeafe] text-[#2563eb] flex items-center justify-center mb-3">
              <TrendingUp className="w-4.5 h-4.5 text-[#2563eb]" />
            </div>
            <h3 className="font-bold text-sm text-gray-900 leading-snug group-hover:text-[#0a6659] transition-colors">
              Profit is up 26.2%
            </h3>
            <p className="text-xs text-gray-600 mt-1.5 leading-relaxed">
              Your profit increased significantly compared to the previous period.
            </p>
          </div>

          <div className="flex items-center justify-between pt-4 mt-2 border-t border-gray-50 text-[11px]">
            <div className="flex items-center gap-1.5 font-semibold text-emerald-700">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>Verified by BizCrew</span>
            </div>
            <ArrowRight className="w-3.5 h-3.5 text-[#0a6659] group-hover:translate-x-1 transition-transform" />
          </div>
        </div>

        {/* Insight 4: Margin is healthy */}
        <div 
          onClick={() => setActiveTab('margin')}
          className="bg-white border border-gray-100 rounded-2xl p-5 shadow-xs flex flex-col justify-between hover:border-gray-200 transition-all cursor-pointer group"
        >
          <div>
            <div className="w-9 h-9 rounded-full bg-[#fef3c7] text-[#b45309] font-bold text-sm flex items-center justify-center mb-3">
              <Percent className="w-4.5 h-4.5 text-[#b45309]" />
            </div>
            <h3 className="font-bold text-sm text-gray-900 leading-snug group-hover:text-[#0a6659] transition-colors">
              Margin is healthy
            </h3>
            <p className="text-xs text-gray-600 mt-1.5 leading-relaxed">
              Your operating margin is 38.7%, which is above the small business benchmark.
            </p>
          </div>

          <div className="flex items-center justify-between pt-4 mt-2 border-t border-gray-50 text-[11px]">
            <div className="flex items-center gap-1.5 font-semibold text-emerald-700">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>Verified by BizCrew</span>
            </div>
            <ArrowRight className="w-3.5 h-3.5 text-[#0a6659] group-hover:translate-x-1 transition-transform" />
          </div>
        </div>
      </div>


      {/* =========================================================================
          BOTTOM ACCORDION BAR: More financial details
          ========================================================================= */}
      <div className="bg-white border border-gray-100 rounded-2xl shadow-xs overflow-hidden transition-all">
        <button
          onClick={() => setIsAccordionOpen(!isAccordionOpen)}
          className="w-full p-4 sm:p-5 flex items-center justify-between text-left hover:bg-gray-50/70 transition-colors cursor-pointer select-none"
        >
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-[#0a6659] flex items-center justify-center shrink-0">
              <FileText className="w-4 h-4 text-[#0a6659]" />
            </div>
            <span className="text-xs sm:text-sm font-semibold text-gray-800">
              More financial details (Cash Flow, Receivables, Supplier Costs, Transactions)
            </span>
          </div>
          <ChevronDown
            className={`w-4 h-4 text-gray-400 transition-transform duration-200 ${
              isAccordionOpen ? 'rotate-180 text-gray-700' : ''
            }`}
          />
        </button>

        {/* Expanded Detailed Breakdown */}
        {isAccordionOpen && (
          <div className="p-5 border-t border-gray-100 space-y-4 bg-gray-50/40 animate-in fade-in slide-in-from-top-1 duration-150">
            {/* Tabs inside details */}
            <div className="flex items-center gap-2 border-b border-gray-200 pb-2 text-xs">
              <button
                onClick={() => setDetailsSubTab('receivables')}
                className={`px-3 py-1.5 rounded-lg font-semibold transition-colors cursor-pointer ${
                  detailsSubTab === 'receivables' ? 'bg-[#0a4d46] text-white' : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                Wholesale Receivables (Overdue)
              </button>
              <button
                onClick={() => setDetailsSubTab('cash_flow')}
                className={`px-3 py-1.5 rounded-lg font-semibold transition-colors cursor-pointer ${
                  detailsSubTab === 'cash_flow' ? 'bg-[#0a4d46] text-white' : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                Cash Flow Summary
              </button>
              <button
                onClick={() => setDetailsSubTab('supplier_costs')}
                className={`px-3 py-1.5 rounded-lg font-semibold transition-colors cursor-pointer ${
                  detailsSubTab === 'supplier_costs' ? 'bg-[#0a4d46] text-white' : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                Supplier Procurement Costs
              </button>
              <button
                onClick={() => setDetailsSubTab('products')}
                className={`px-3 py-1.5 rounded-lg font-semibold transition-colors cursor-pointer ${
                  detailsSubTab === 'products' ? 'bg-[#0a4d46] text-white' : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                Unit Economics & Catalog Margins
              </button>
            </div>

            {/* Sub-tab 1: Receivables Table */}
            {detailsSubTab === 'receivables' && (
              <div className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-xs">
                <div className="p-3.5 bg-gray-50 border-b border-gray-200 flex items-center justify-between text-xs">
                  <div className="font-bold text-gray-900">
                    Overdue Wholesale Invoices (Total: ₹56,500)
                  </div>
                  <button
                    onClick={() => onTriggerGoal && onTriggerGoal("Send polite payment reminder via WhatsApp connector to overdue accounts", "biz-lakshmi")}
                    className="text-xs font-semibold text-[#0a6659] hover:underline flex items-center gap-1 cursor-pointer"
                  >
                    <span>Request payment reminders</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-gray-50/70 text-gray-500 font-semibold border-b border-gray-100">
                      <tr>
                        <th className="p-3">Customer Account</th>
                        <th className="p-3">Amount Due</th>
                        <th className="p-3">Due Date</th>
                        <th className="p-3">Status</th>
                        <th className="p-3 text-right">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {FINANCE_METRICS.receivables.map((rec) => (
                        <tr key={rec.id} className="hover:bg-gray-50/80">
                          <td className="p-3 font-semibold text-gray-900">{rec.customer}</td>
                          <td className="p-3 font-bold text-gray-900">₹{rec.amount_inr.toLocaleString()}</td>
                          <td className="p-3 text-gray-500">{rec.due_date}</td>
                          <td className="p-3">
                            {rec.status === 'overdue' ? (
                              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                                {rec.overdue_days} days overdue
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-gray-100 text-gray-600">
                                Current
                              </span>
                            )}
                          </td>
                          <td className="p-3 text-right">
                            <button
                              onClick={() => onTriggerGoal && onTriggerGoal(`Draft payment reminder for ${rec.customer}`, 'biz-lakshmi')}
                              className="text-xs font-semibold text-[#0a6659] hover:underline cursor-pointer"
                            >
                              Follow up
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Sub-tab 2: Cash Flow Summary */}
            {detailsSubTab === 'cash_flow' && (
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 bg-white p-4 rounded-xl border border-gray-200 shadow-xs text-xs">
                <div className="p-3 rounded-lg bg-gray-50">
                  <div className="text-gray-400">Total Cash Inflows</div>
                  <div className="text-lg font-bold text-gray-900 mt-1">₹{(FINANCE_METRICS.cash_in / 100000).toFixed(2)}L</div>
                </div>
                <div className="p-3 rounded-lg bg-gray-50">
                  <div className="text-gray-400">Total Cash Outflows</div>
                  <div className="text-lg font-bold text-gray-900 mt-1">₹{(FINANCE_METRICS.cash_out / 100000).toFixed(2)}L</div>
                </div>
                <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-100">
                  <div className="text-emerald-700 font-medium">Net Cash Surplus</div>
                  <div className="text-lg font-bold text-emerald-800 mt-1">+₹{(FINANCE_METRICS.net_cash_flow / 100000).toFixed(2)}L</div>
                </div>
                <div className="p-3 rounded-lg bg-gray-50">
                  <div className="text-gray-400">Total Cash Reserves</div>
                  <div className="text-lg font-bold text-gray-900 mt-1">₹{(FINANCE_METRICS.cash_position / 100000).toFixed(2)}L</div>
                </div>
              </div>
            )}

            {/* Sub-tab 3: Supplier Costs */}
            {detailsSubTab === 'supplier_costs' && (
              <div className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-xs">
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-gray-50 text-gray-500 font-semibold border-b border-gray-100">
                      <tr>
                        <th className="p-3">Supplier Name</th>
                        <th className="p-3">Monthly Outlay</th>
                        <th className="p-3">Avg Unit Cost</th>
                        <th className="p-3">Price Trend</th>
                        <th className="p-3">Key Products Procured</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {FINANCE_METRICS.suppliers.map((sup) => (
                        <tr key={sup.id} className="hover:bg-gray-50/80">
                          <td className="p-3 font-semibold text-gray-900">{sup.name}</td>
                          <td className="p-3 font-bold text-gray-900">₹{(sup.purchase_volume / 1000).toFixed(1)}k</td>
                          <td className="p-3 text-gray-600">₹{sup.avg_cost}</td>
                          <td className="p-3">
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                              sup.cost_change_pct > 0 ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-700'
                            }`}>
                              {sup.cost_change_pct > 0 ? `+${sup.cost_change_pct}%` : `${sup.cost_change_pct}%`}
                            </span>
                          </td>
                          <td className="p-3 text-gray-500">{sup.products.join(', ')}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Sub-tab 4: Product Profitability Margins */}
            {detailsSubTab === 'products' && (
              <div className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-xs">
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-gray-50 text-gray-500 font-semibold border-b border-gray-100">
                      <tr>
                        <th className="p-3">Product Name</th>
                        <th className="p-3">Monthly Revenue</th>
                        <th className="p-3">Gross Profit</th>
                        <th className="p-3">Margin %</th>
                        <th className="p-3">Units Sold</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {FINANCE_METRICS.products.map((prod) => (
                        <tr key={prod.id} className="hover:bg-gray-50/80">
                          <td className="p-3 font-semibold text-gray-900">{prod.name}</td>
                          <td className="p-3 font-bold text-gray-900">₹{(prod.revenue / 1000).toFixed(1)}k</td>
                          <td className="p-3 font-bold text-emerald-700">₹{(prod.gross_profit / 1000).toFixed(1)}k</td>
                          <td className="p-3">
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                              prod.margin_pct > 35 ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'
                            }`}>
                              {prod.margin_pct}%
                            </span>
                          </td>
                          <td className="p-3 text-gray-500">{prod.units} units</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
