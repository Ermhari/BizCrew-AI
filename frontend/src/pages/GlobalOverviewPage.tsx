import React, { useState } from 'react';
import { 
  Store, 
  ArrowRight, 
  Sparkles, 
  Mic, 
  Package, 
  Users, 
  Megaphone, 
  User, 
  FileText, 
  TrendingUp 
} from 'lucide-react';
import { BusinessProfile, ApprovalItem, WorkflowPlan, LanguageMode } from '../types';
import { WavingRobotMascot } from '../components/mascot/WavingRobotMascot';

interface GlobalOverviewPageProps {
  businesses: BusinessProfile[];
  pendingApprovals: ApprovalItem[];
  runningWorkflows: WorkflowPlan[];
  importantAlerts: { id: string; text: string; business: string }[];
  onSelectBusiness: (business: BusinessProfile) => void;
  onOpenApproval: (approval: ApprovalItem) => void;
  onSelectWorkflow: (workflow: WorkflowPlan) => void;
  onSubmitGoal: (goalText: string, businessId: string) => void;
  onNavigateToBusinesses: () => void;
  onNavigateToInventory?: () => void;
  onNavigateToFinance?: () => void;
  onNavigateToMarketing?: () => void;
  onNavigateToCustomers?: () => void;
  onNavigateToApprovals?: () => void;
  language?: LanguageMode;
}

export const GlobalOverviewPage: React.FC<GlobalOverviewPageProps> = ({
  businesses,
  pendingApprovals,
  onSelectBusiness,
  onOpenApproval,
  onSubmitGoal,
  onNavigateToBusinesses,
  onNavigateToInventory,
  onNavigateToFinance,
  onNavigateToMarketing,
  onNavigateToCustomers,
  onNavigateToApprovals,
}) => {
  const [goalInput, setGoalInput] = useState('');

  const targetBizId = businesses[0]?.id || 'biz-lakshmi';

  const handlePromptSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!goalInput.trim()) return;
    onSubmitGoal(goalInput.trim(), targetBizId);
  };

  const handleQuickPromptClick = (promptText: string) => {
    setGoalInput(promptText);
    onSubmitGoal(promptText, targetBizId);
  };

  const sampleSupplierApproval: ApprovalItem = pendingApprovals.find(a => a.action_type === 'money') || {
    id: 'app-supplier-1',
    workflow_id: 'wf-low-stock-restock',
    business_id: 'biz-lakshmi',
    business_name: 'Sri Lakshmi Stores',
    title: 'Supplier restock purchase order',
    description: 'Purchase authorization for 12 low stock items from Thanjavur Mills Co.',
    action_type: 'money',
    action_label: 'Review supplier order',
    supplier_name: 'Thanjavur Mills Co.',
    amount_inr: 24500,
    products_count: 12,
    content_preview: 'Purchase Order PO-9082 for 12 low-stock SKUs with safe inventory buffers.',
    recipient_hash: 'thanjavur_mills_hash',
    expires_in: 'Today, 6:00 PM',
    status: 'pending'
  };

  const sampleCampaignApproval: ApprovalItem = pendingApprovals.find(a => a.action_type === 'send') || {
    id: 'app-campaign-1',
    workflow_id: 'wf-autumn-restock',
    business_id: 'biz-lakshmi',
    business_name: 'Sri Lakshmi Stores',
    title: 'Rice & Provisions Autumn Restock broadcast',
    description: 'Rice & Provisions Autumn Restock broadcast ready for 142 customers.',
    action_type: 'send',
    action_label: 'Review campaign',
    customer_count: 142,
    channel: 'WhatsApp',
    content_preview: 'Special seasonal restock on premium Ponni rice and essential provisions. Exclusive 5% return bonus.',
    recipient_hash: '142_recipients_sha256',
    expires_in: 'Today, 8:00 PM',
    status: 'pending'
  };

  return (
    <div className="space-y-7 max-w-7xl mx-auto pb-16 px-1 sm:px-2">
      {/* =========================================================================
          HERO BANNER: GOOD MORNING, What would you like to get done today?
          ========================================================================= */}
      <section 
        className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-[#d9f2e6] via-[#e2f5ec] to-[#d6f0f7] border border-[#bcebd2] p-6 sm:p-8 lg:p-9 shadow-xs"
        aria-label="Good morning hero section"
      >
        {/* Subtle Decorative Star Sparkles */}
        <div className="absolute top-6 left-10 text-[#96d8be] select-none text-sm pointer-events-none opacity-80">✦</div>
        <div className="absolute top-20 left-1/3 text-[#96d8be] select-none text-xs pointer-events-none opacity-60">✦</div>
        <div className="absolute bottom-6 left-1/4 text-[#96d8be] select-none text-xs pointer-events-none opacity-70">✦</div>
        <div className="absolute top-8 right-1/3 text-[#96d8be] select-none text-sm pointer-events-none opacity-75">✦</div>

        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          {/* Left Column: Heading, Subheading, Input Bar, Quick Prompts */}
          <div className="flex-1 min-w-0">
            {/* Tagline */}
            <div className="text-[11px] font-bold tracking-[0.25em] text-[#248268] uppercase mb-1 flex items-center gap-1.5">
              <span>G O O D &nbsp; M O R N I N G , &nbsp; H A R I</span>
              <span className="tracking-normal text-sm">👏</span>
            </div>

            {/* Main Headline */}
            <h1 className="text-2xl sm:text-3xl lg:text-[2.25rem] font-bold text-[#143d36] tracking-tight leading-tight mb-2">
              What would you like to{' '}
              <span className="text-[#0d6e5a] font-extrabold">get done today?</span>
            </h1>

            {/* Subheading */}
            <p className="text-xs sm:text-sm text-[#356157] font-normal mb-5 leading-relaxed">
              Tell BizCrew what you need. It will plan, work and keep you in control.
            </p>

            {/* Goal Input Pill */}
            <form onSubmit={handlePromptSubmit} className="mb-4">
              <div className="bg-white rounded-full shadow-[0_4px_20px_rgba(15,70,55,0.08)] border border-[#bde6d3] p-1.5 pl-3 flex items-center gap-2.5 max-w-xl transition-all focus-within:ring-2 focus-within:ring-[#0d6e5a]/20 focus-within:border-[#0d6e5a]">
                {/* Sparkle Icon Badge */}
                <div className="w-8 h-8 rounded-full bg-[#e3f5ec] text-[#0d7663] flex items-center justify-center shrink-0">
                  <Sparkles className="w-4 h-4 text-[#0d7663]" />
                </div>

                {/* Input Text Box */}
                <input
                  type="text"
                  data-testid="hero-goal-input"
                  value={goalInput}
                  onChange={(e) => setGoalInput(e.target.value)}
                  placeholder="Tell BizCrew what you need..."
                  className="w-full text-xs sm:text-sm text-gray-800 placeholder-gray-400 bg-transparent focus:outline-none py-1"
                />

                {/* Microphone Icon Button */}
                <button
                  type="button"
                  onClick={() => onSubmitGoal('Check low-stock products and prepare supplier reorder', targetBizId)}
                  className="p-1.5 text-gray-400 hover:text-[#0d6e5a] transition-colors rounded-full hover:bg-gray-100 cursor-pointer"
                  title="Speak your goal"
                  aria-label="Microphone"
                >
                  <Mic className="w-4 h-4" />
                </button>

                {/* "Get it done ->" Button */}
                <button
                  type="submit"
                  data-testid="hero-goal-submit"
                  className="bg-[#0a4d46] hover:bg-[#073d37] text-white text-xs sm:text-sm font-semibold px-4 sm:px-5 py-2 sm:py-2.5 rounded-full flex items-center gap-2 shrink-0 transition-all shadow-sm cursor-pointer hover:shadow-md active:scale-98"
                >
                  <span>Get it done</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </form>

            {/* "Try asking:" Quick Pills Row (Single line, smooth fitting) */}
            <div className="flex items-center gap-2 pt-1 overflow-x-auto no-scrollbar flex-nowrap">
              <span className="text-xs font-bold text-[#14473b] shrink-0 mr-0.5 whitespace-nowrap">
                Try asking:
              </span>

              <button
                type="button"
                onClick={() => handleQuickPromptClick("Find customers who haven't purchased recently")}
                className="bg-white/95 hover:bg-white text-gray-800 hover:text-[#0a4d46] text-[11px] font-medium px-3.5 py-1.5 rounded-full border border-[#bde6d3] shadow-xs cursor-pointer transition-all hover:border-[#8ad6b5] hover:shadow-sm whitespace-nowrap shrink-0"
              >
                Find customers who haven't purchased recently
              </button>

              <button
                type="button"
                onClick={() => handleQuickPromptClick("Check which products are running low")}
                className="bg-white/95 hover:bg-white text-gray-800 hover:text-[#0a4d46] text-[11px] font-medium px-3.5 py-1.5 rounded-full border border-[#bde6d3] shadow-xs cursor-pointer transition-all hover:border-[#8ad6b5] hover:shadow-sm whitespace-nowrap shrink-0"
              >
                Check which products are running low
              </button>

              <button
                type="button"
                onClick={() => handleQuickPromptClick("Show me this month's sales")}
                className="bg-white/95 hover:bg-white text-gray-800 hover:text-[#0a4d46] text-[11px] font-medium px-3.5 py-1.5 rounded-full border border-[#bde6d3] shadow-xs cursor-pointer transition-all hover:border-[#8ad6b5] hover:shadow-sm whitespace-nowrap shrink-0"
              >
                Show me this month's sales
              </button>

              <button
                type="button"
                onClick={() => handleQuickPromptClick("Prepare a Diwali campaign")}
                className="bg-white/95 hover:bg-white text-gray-800 hover:text-[#0a4d46] text-[11px] font-medium px-3.5 py-1.5 rounded-full border border-[#bde6d3] shadow-xs cursor-pointer transition-all hover:border-[#8ad6b5] hover:shadow-sm whitespace-nowrap shrink-0"
              >
                Prepare a Diwali campaign
              </button>
            </div>
          </div>

          {/* Right Column: AI Mascot Waving Robot */}
          <div className="flex items-center justify-center lg:justify-end shrink-0 pt-1 lg:pt-0">
            <WavingRobotMascot />
          </div>
        </div>
      </section>


      {/* =========================================================================
          SECTION 1: Today at a glance (3 Columns)
          ========================================================================= */}
      <section aria-labelledby="today-glance-heading" className="space-y-3.5">
        <div className="flex items-center gap-2">
          <h2 id="today-glance-heading" className="text-base sm:text-lg font-bold text-gray-900 tracking-tight">
            Today at a glance
          </h2>
          <span className="text-xs text-gray-500 font-normal ml-1 hidden sm:inline">
            Key numbers from your connected systems.
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Card 1: Sales */}
          <div
            onClick={onNavigateToFinance}
            className="bg-white border border-gray-100 rounded-2xl p-4 sm:p-5 shadow-xs flex items-center gap-4 hover:border-gray-200 hover:shadow-sm transition-all cursor-pointer group"
          >
            <div className="w-12 h-12 rounded-full bg-[#dcfce7] text-[#16a34a] font-bold text-xl flex items-center justify-center shrink-0">
              ₹
            </div>
            <div className="flex-1">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-gray-500">Sales</span>
                <ArrowRight className="w-3.5 h-3.5 text-[#0a6659] group-hover:translate-x-0.5 transition-transform" />
              </div>
              <div className="text-2xl font-black text-gray-900 tracking-tight mt-0.5">
                ₹48,240
              </div>
              <div className="text-[11px] sm:text-xs text-emerald-600 font-semibold mt-0.5 flex items-center gap-1">
                <TrendingUp className="w-3.5 h-3.5" />
                <span>+6.4% compared to yesterday</span>
              </div>
            </div>
          </div>

          {/* Card 2: Customers */}
          <div
            onClick={onNavigateToCustomers}
            className="bg-white border border-gray-100 rounded-2xl p-4 sm:p-5 shadow-xs flex items-center gap-4 hover:border-gray-200 hover:shadow-sm transition-all cursor-pointer group"
          >
            <div className="w-12 h-12 rounded-full bg-[#e0f2fe] text-[#0284c7] flex items-center justify-center shrink-0">
              <User className="w-6 h-6 text-[#0284c7]" />
            </div>
            <div className="flex-1">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-gray-500">Customers</span>
                <ArrowRight className="w-3.5 h-3.5 text-[#0a6659] group-hover:translate-x-0.5 transition-transform" />
              </div>
              <div className="text-2xl font-black text-gray-900 tracking-tight mt-0.5">
                24
              </div>
              <div className="text-[11px] sm:text-xs text-gray-500 font-normal mt-0.5">
                Active store purchases recorded today
              </div>
            </div>
          </div>

          {/* Card 3: Pending Actions */}
          <div
            onClick={onNavigateToApprovals}
            className="bg-white border border-gray-100 rounded-2xl p-4 sm:p-5 shadow-xs flex items-center gap-4 hover:border-gray-200 hover:shadow-sm transition-all cursor-pointer group"
          >
            <div className="w-12 h-12 rounded-full bg-[#fef3c7] text-[#d97706] flex items-center justify-center shrink-0">
              <FileText className="w-6 h-6 text-[#d97706]" />
            </div>
            <div className="flex-1">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-gray-500">Pending Actions</span>
                <ArrowRight className="w-3.5 h-3.5 text-[#0a6659] group-hover:translate-x-0.5 transition-transform" />
              </div>
              <div className="text-2xl font-black text-gray-900 tracking-tight mt-0.5">
                8
              </div>
              <div className="text-[11px] sm:text-xs text-gray-500 font-normal mt-0.5">
                Require your approval or attention
              </div>
            </div>
          </div>
        </div>
      </section>


      {/* =========================================================================
          SECTION 2: Needs your attention (3 Columns)
          ========================================================================= */}
      <section aria-labelledby="needs-attention-heading" className="space-y-3.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-[#f0523d] shrink-0" />
            <h2 id="needs-attention-heading" className="text-base sm:text-lg font-bold text-gray-900 tracking-tight">
              Needs your attention
            </h2>
            <span className="text-xs text-gray-500 font-normal ml-1 hidden sm:inline">
              Important items that need your review or approval.
            </span>
          </div>

          <button
            onClick={onNavigateToApprovals}
            className="text-xs sm:text-sm font-semibold text-[#0a6659] hover:underline flex items-center gap-1 cursor-pointer"
          >
            <span>View all</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Card 1: 12 products are running low (Inventory) */}
          <div className="bg-[#fef9f3] border border-[#f5e6d2] rounded-2xl p-5 shadow-xs flex flex-col justify-between transition-all hover:border-[#ebd5bc] hover:shadow-sm">
            <div>
              <div className="flex items-start justify-between gap-3 mb-2">
                <div className="flex items-center gap-2.5">
                  <div className="w-9 h-9 rounded-full bg-[#fdecd5] text-[#d97706] flex items-center justify-center shrink-0">
                    <Package className="w-4.5 h-4.5" />
                  </div>
                  <h3 className="font-bold text-sm sm:text-base text-gray-900 leading-snug">
                    12 products are running low
                  </h3>
                </div>
                <span className="bg-[#fdecd5] text-[#b45309] text-[11px] font-semibold px-2.5 py-0.5 rounded-full shrink-0">
                  Inventory
                </span>
              </div>
              <p className="text-xs text-gray-600 mt-2 mb-5 leading-relaxed">
                I prepared the supplier order. Your approval is needed before sending it.
              </p>
            </div>

            <div className="flex items-center pt-2">
              <button
                type="button"
                onClick={() => onOpenApproval(sampleSupplierApproval)}
                className="bg-[#0a4d46] hover:bg-[#073d37] text-white text-xs font-semibold px-4 py-2 rounded-lg flex items-center gap-1.5 shadow-xs transition-all cursor-pointer"
              >
                <span>Review supplier order</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
              {onNavigateToInventory && (
                <button
                  type="button"
                  onClick={onNavigateToInventory}
                  className="text-xs font-semibold text-gray-700 hover:text-gray-950 ml-4 cursor-pointer"
                >
                  View products
                </button>
              )}
            </div>
          </div>

          {/* Card 2: 8 customer payments are pending (Finance) */}
          <div className="bg-[#fff7f7] border border-[#fce4e4] rounded-2xl p-5 shadow-xs flex flex-col justify-between transition-all hover:border-[#f9cfcf] hover:shadow-sm">
            <div>
              <div className="flex items-start justify-between gap-3 mb-2">
                <div className="flex items-center gap-2.5">
                  <div className="w-9 h-9 rounded-full bg-[#fee2e2] text-[#ef4444] flex items-center justify-center shrink-0">
                    <Users className="w-4.5 h-4.5" />
                  </div>
                  <h3 className="font-bold text-sm sm:text-base text-gray-900 leading-snug">
                    8 customer payments are pending
                  </h3>
                </div>
                <span className="bg-[#fee2e2] text-[#b91c1c] text-[11px] font-semibold px-2.5 py-0.5 rounded-full shrink-0">
                  Finance
                </span>
              </div>
              <p className="text-xs text-gray-600 mt-2 mb-5 leading-relaxed">
                <strong className="text-gray-900">₹56,500</strong> total pending across 2 wholesale accounts past due.
              </p>
            </div>

            <div className="flex items-center pt-2">
              <button
                type="button"
                onClick={() => {
                  if (onNavigateToFinance) onNavigateToFinance();
                }}
                className="bg-[#0a4d46] hover:bg-[#073d37] text-white text-xs font-semibold px-4 py-2 rounded-lg flex items-center gap-1.5 shadow-xs transition-all cursor-pointer"
              >
                <span>Inspect receivables</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
              {onNavigateToCustomers && (
                <button
                  type="button"
                  onClick={onNavigateToCustomers}
                  className="text-xs font-semibold text-gray-700 hover:text-gray-950 ml-4 cursor-pointer"
                >
                  View customers
                </button>
              )}
            </div>
          </div>

          {/* Card 3: 1 campaign is waiting for approval (Marketing) */}
          <div className="bg-[#f0f7ff] border border-[#d9ebff] rounded-2xl p-5 shadow-xs flex flex-col justify-between transition-all hover:border-[#c5e0ff] hover:shadow-sm">
            <div>
              <div className="flex items-start justify-between gap-3 mb-2">
                <div className="flex items-center gap-2.5">
                  <div className="w-9 h-9 rounded-full bg-[#dbeafe] text-[#2563eb] flex items-center justify-center shrink-0">
                    <Megaphone className="w-4.5 h-4.5" />
                  </div>
                  <h3 className="font-bold text-sm sm:text-base text-gray-900 leading-snug">
                    1 campaign is waiting for approval
                  </h3>
                </div>
                <span className="bg-[#dbeafe] text-[#1d4ed8] text-[11px] font-semibold px-2.5 py-0.5 rounded-full shrink-0">
                  Marketing
                </span>
              </div>
              <p className="text-xs text-gray-600 mt-2 mb-5 leading-relaxed">
                Rice & Provisions Autumn Restock broadcast ready for 142 customers.
              </p>
            </div>

            <div className="flex items-center pt-2">
              <button
                type="button"
                onClick={() => onOpenApproval(sampleCampaignApproval)}
                className="bg-[#0a4d46] hover:bg-[#073d37] text-white text-xs font-semibold px-4 py-2 rounded-lg flex items-center gap-1.5 shadow-xs transition-all cursor-pointer"
              >
                <span>Review campaign</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
              {onNavigateToMarketing && (
                <button
                  type="button"
                  onClick={onNavigateToMarketing}
                  className="text-xs font-semibold text-gray-700 hover:text-gray-950 ml-4 cursor-pointer"
                >
                  View campaign
                </button>
              )}
            </div>
          </div>
        </div>
      </section>


      {/* =========================================================================
          SECTION 3: Your businesses (3 Columns)
          ========================================================================= */}
      <section aria-labelledby="your-businesses-heading" className="space-y-3.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <h2 id="your-businesses-heading" className="text-base sm:text-lg font-bold text-gray-900 tracking-tight">
              Your businesses
            </h2>
            <span className="text-xs text-gray-500 font-normal ml-1 hidden sm:inline">
              Switch between your businesses or manage them.
            </span>
          </div>

          <button
            onClick={onNavigateToBusinesses}
            className="text-xs sm:text-sm font-semibold text-[#0a6659] hover:underline flex items-center gap-1 cursor-pointer"
          >
            <span>Manage businesses</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Business 1: Sri Lakshmi Stores */}
          <div
            onClick={() => onSelectBusiness(businesses[0] || {
              id: 'biz-lakshmi',
              name: 'Sri Lakshmi Stores',
              location: 'Chennai',
              category: 'Retail & Provisions',
              statusText: 'Connected',
              statusType: 'clear',
              activeIssuesCount: 1,
              monthlyRevenueInr: 964000,
              inventoryHealthPct: 91,
            })}
            className="bg-white border border-gray-100 hover:border-emerald-200 rounded-2xl p-4 shadow-xs flex items-center justify-between cursor-pointer transition-all hover:shadow-sm group"
          >
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-2xl bg-[#e6f4ea] text-[#137333] flex items-center justify-center shrink-0">
                <Store className="w-5 h-5 text-[#137333]" />
              </div>
              <div>
                <h3 className="font-bold text-sm text-gray-900 group-hover:text-[#0a6659] transition-colors">
                  Sri Lakshmi Stores
                </h3>
                <div className="text-xs text-gray-500 mt-0.5">
                  Retail & Provisions · Chennai
                </div>
                <div className="text-xs text-[#137333] font-medium flex items-center gap-1.5 mt-1">
                  <span className="w-2 h-2 rounded-full bg-[#137333]" />
                  <span>Connected</span>
                </div>
              </div>
            </div>
            <ArrowRight className="w-4 h-4 text-emerald-700 group-hover:translate-x-1 transition-transform" />
          </div>

          {/* Business 2: Hari Textiles */}
          <div
            onClick={() => onSelectBusiness(businesses[1] || {
              id: 'biz-textiles',
              name: 'Hari Textiles',
              location: 'Chennai',
              category: 'Apparel & Fabrics',
              statusText: 'Connected',
              statusType: 'clear',
              activeIssuesCount: 2,
              monthlyRevenueInr: 842000,
              inventoryHealthPct: 88,
            })}
            className="bg-white border border-gray-100 hover:border-emerald-200 rounded-2xl p-4 shadow-xs flex items-center justify-between cursor-pointer transition-all hover:shadow-sm group"
          >
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-2xl bg-[#e6f4ea] text-[#137333] flex items-center justify-center shrink-0">
                <Store className="w-5 h-5 text-[#137333]" />
              </div>
              <div>
                <h3 className="font-bold text-sm text-gray-900 group-hover:text-[#0a6659] transition-colors">
                  Hari Textiles
                </h3>
                <div className="text-xs text-gray-500 mt-0.5">
                  Apparel & Fabrics · Chennai
                </div>
                <div className="text-xs text-[#137333] font-medium flex items-center gap-1.5 mt-1">
                  <span className="w-2 h-2 rounded-full bg-[#137333]" />
                  <span>Connected</span>
                </div>
              </div>
            </div>
            <ArrowRight className="w-4 h-4 text-emerald-700 group-hover:translate-x-1 transition-transform" />
          </div>

          {/* Business 3: Hari Pharmacy */}
          <div
            onClick={() => onSelectBusiness(businesses[2] || {
              id: 'biz-pharmacy',
              name: 'Hari Pharmacy',
              location: 'Villupuram',
              category: 'Healthcare & Retail',
              statusText: 'Connected',
              statusType: 'clear',
              activeIssuesCount: 0,
              monthlyRevenueInr: 480000,
              inventoryHealthPct: 94,
            })}
            className="bg-white border border-gray-100 hover:border-blue-200 rounded-2xl p-4 shadow-xs flex items-center justify-between cursor-pointer transition-all hover:shadow-sm group"
          >
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-2xl bg-[#e0f2fe] text-[#0284c7] flex items-center justify-center shrink-0">
                <Store className="w-5 h-5 text-[#0284c7]" />
              </div>
              <div>
                <h3 className="font-bold text-sm text-gray-900 group-hover:text-[#0a6659] transition-colors">
                  Hari Pharmacy
                </h3>
                <div className="text-xs text-gray-500 mt-0.5">
                  Healthcare & Retail · Villupuram
                </div>
                <div className="text-xs text-[#137333] font-medium flex items-center gap-1.5 mt-1">
                  <span className="w-2 h-2 rounded-full bg-[#137333]" />
                  <span>Connected</span>
                </div>
              </div>
            </div>
            <ArrowRight className="w-4 h-4 text-emerald-700 group-hover:translate-x-1 transition-transform" />
          </div>
        </div>
      </section>
    </div>
  );
};
