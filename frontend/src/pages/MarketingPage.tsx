import React, { useState } from 'react';
import { 
  Megaphone, 
  Plus, 
  Calendar, 
  Users, 
  Tag, 
  ArrowRight, 
  ShieldCheck, 
  Clock, 
  CheckCircle2, 
  Share2, 
  Sparkles, 
  Eye, 
  MousePointer, 
  ShoppingBag,
  MessageCircle,
  Smartphone
} from 'lucide-react';
import { MarketingOffer, MarketingCampaign, PostedAd } from '../types';
import { MARKETING_OFFERS, MARKETING_CAMPAIGNS, POSTED_ADS } from '../data/mockData';
import { Button } from '../components/common/Button';

const InstagramIcon = ({ className }: { className?: string }) => (
  <svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect>
    <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path>
    <line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line>
  </svg>
);

interface MarketingPageProps {
  onTriggerGoal: (goalText: string, businessId: string) => void;
  onOpenApprovalModal?: () => void;
}

export const MarketingPage: React.FC<MarketingPageProps> = ({
  onTriggerGoal,
  onOpenApprovalModal,
}) => {
  const [activeTab, setActiveTab] = useState<'offers' | 'campaigns' | 'ads'>('offers');
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [goalInput, setGoalInput] = useState('');

  const offers = MARKETING_OFFERS;
  const campaigns = MARKETING_CAMPAIGNS;
  const postedAds = POSTED_ADS;

  const handleCreateSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (goalInput.trim()) {
      onTriggerGoal(goalInput.trim(), 'biz-lakshmi');
      setIsCreateModalOpen(false);
      setGoalInput('');
    }
  };

  const getPlatformIcon = (platform: string) => {
    switch (platform.toLowerCase()) {
      case 'instagram':
        return <InstagramIcon className="w-3.5 h-3.5 text-rose-600" />;
      case 'whatsapp':
        return <MessageCircle className="w-3.5 h-3.5 text-emerald-600" />;
      default:
        return <Smartphone className="w-3.5 h-3.5 text-blue-600" />;
    }
  };

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border-warm">
        <div>
          <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
            Marketing
          </h1>
          <p className="text-xs sm:text-sm text-ink-slate mt-1">
            Create and manage campaigns. Consequential broadcasts and ad publications require owner approval.
          </p>
        </div>

        <Button
          variant="teal"
          size="md"
          onClick={() => setIsCreateModalOpen(true)}
          icon={<Plus className="w-4 h-4" />}
        >
          Create with BizCrew
        </Button>
      </div>

      {/* Section 12: Marketing Workflow Chain Banner */}
      <div className="p-4 rounded-card bg-bg-surface border border-border-warm shadow-subtle flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-btn bg-bg-sage text-action-teal flex items-center justify-center font-bold">
            <Sparkles className="w-4 h-4" />
          </div>
          <div>
            <span className="font-semibold text-brand-navy">Autonomous Marketing Orchestration</span>
            <p className="text-ink-slate text-[11px]">Coordinated multi-agent workflow ensuring budget safety and verified delivery.</p>
          </div>
        </div>

        <div className="flex items-center gap-1.5 text-[10px] font-medium text-ink-muted bg-bg-ivory px-3 py-1.5 rounded-btn overflow-x-auto whitespace-nowrap">
          <span>Goal</span>
          <span>→</span>
          <span>Customer analysis</span>
          <span>→</span>
          <span>Inventory</span>
          <span>→</span>
          <span>Finance check</span>
          <span>→</span>
          <span>Offer</span>
          <span>→</span>
          <span className="text-status-amber font-semibold">Owner approval</span>
          <span>→</span>
          <span>Publish</span>
          <span>→</span>
          <span className="text-status-green font-semibold">Verify</span>
        </div>
      </div>

      {/* Tabs: Offers / Campaigns / Posted Ads */}
      <div className="flex items-center gap-2 border-b border-border-warm pb-3">
        <button
          onClick={() => setActiveTab('offers')}
          className={`px-4 py-2 rounded-btn text-xs font-semibold transition-colors ${
            activeTab === 'offers'
              ? 'bg-brand-navy text-white shadow-subtle'
              : 'text-ink-slate hover:text-brand-navy hover:bg-bg-ivory'
          }`}
        >
          Offers ({offers.length})
        </button>
        <button
          onClick={() => setActiveTab('campaigns')}
          className={`px-4 py-2 rounded-btn text-xs font-semibold transition-colors ${
            activeTab === 'campaigns'
              ? 'bg-brand-navy text-white shadow-subtle'
              : 'text-ink-slate hover:text-brand-navy hover:bg-bg-ivory'
          }`}
        >
          Campaigns ({campaigns.length})
        </button>
        <button
          onClick={() => setActiveTab('ads')}
          className={`px-4 py-2 rounded-btn text-xs font-semibold transition-colors ${
            activeTab === 'ads'
              ? 'bg-brand-navy text-white shadow-subtle'
              : 'text-ink-slate hover:text-brand-navy hover:bg-bg-ivory'
          }`}
        >
          Posted Ads ({postedAds.length})
        </button>
      </div>

      {/* TAB 1: OFFERS */}
      {activeTab === 'offers' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {offers.map((offer) => (
              <div
                key={offer.id}
                className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle flex flex-col justify-between space-y-3"
              >
                <div>
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <span
                      className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${
                        offer.status === 'Active'
                          ? 'bg-status-greenBg text-status-green border-status-greenBorder'
                          : offer.status === 'Waiting approval'
                          ? 'bg-status-amberBg text-status-amber border-status-amberBorder'
                          : offer.status === 'Ready'
                          ? 'bg-action-soft text-action-teal border-action-teal/20'
                          : offer.status === 'Draft'
                          ? 'bg-bg-ivory text-ink-slate border-border-warm'
                          : 'bg-bg-ivory text-ink-muted border-border-warm'
                      }`}
                    >
                      {offer.status}
                    </span>
                    <span className="text-[11px] text-ink-muted flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      <span>{offer.validity}</span>
                    </span>
                  </div>

                  <h3 className="text-base font-semibold text-brand-navy">
                    {offer.title}
                  </h3>
                  <div className="text-xs font-medium text-action-teal mt-1">
                    {offer.promotion}
                  </div>
                  <p className="text-xs text-ink-slate mt-2">
                    <strong className="text-ink-charcoal">Eligible Products: </strong>
                    {offer.products}
                  </p>
                </div>

                <div className="pt-3 border-t border-border-warm/60 flex items-center justify-between text-xs">
                  {offer.claimedCount ? (
                    <span className="text-ink-slate font-medium">
                      {offer.claimedCount} claimed · ₹{(offer.revenueGeneratedInr! / 1000).toFixed(0)}K sales
                    </span>
                  ) : (
                    <span className="text-ink-muted">Awaiting campaign launch</span>
                  )}

                  {offer.status === 'Waiting approval' && (
                    <button
                      onClick={onOpenApprovalModal}
                      className="text-xs font-semibold text-status-amber hover:underline flex items-center gap-1"
                    >
                      <span>Review & Approve</span>
                      <ArrowRight className="w-3 h-3" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 2: CAMPAIGNS */}
      {activeTab === 'campaigns' && (
        <div className="bg-bg-surface rounded-card border border-border-warm overflow-hidden shadow-subtle">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-bg-ivory border-b border-border-warm text-ink-slate font-semibold text-[11px] uppercase tracking-wider">
                  <th className="py-3 px-4">Campaign Name</th>
                  <th className="py-3 px-4">Platform</th>
                  <th className="py-3 px-4">Target Audience</th>
                  <th className="py-3 px-4">Associated Offer</th>
                  <th className="py-3 px-4 text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-warm">
                {campaigns.map((c) => (
                  <tr key={c.id} className="hover:bg-bg-ivory/50 transition-colors">
                    <td className="py-3 px-4 font-semibold text-brand-navy">
                      {c.name}
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-1.5 font-medium text-ink-charcoal">
                        {getPlatformIcon(c.platform)}
                        <span>{c.platform}</span>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-ink-slate">
                      {c.audience}
                    </td>
                    <td className="py-3 px-4 text-ink-slate">
                      {c.offer}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <span
                        className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${
                          c.status === 'Active'
                            ? 'bg-status-greenBg text-status-green border-status-greenBorder'
                            : c.status === 'Waiting approval'
                            ? 'bg-status-amberBg text-status-amber border-status-amberBorder'
                            : c.status === 'Completed'
                            ? 'bg-action-soft text-action-teal border-action-teal/20'
                            : 'bg-bg-ivory text-ink-slate border-border-warm'
                        }`}
                      >
                        {c.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: POSTED ADS (Visual Content Library Grid) */}
      {activeTab === 'ads' && (
        <div className="space-y-4">
          <div className="text-xs text-ink-slate flex items-center justify-between">
            <span>Visual creative asset library and verified publication metrics.</span>
            <div className="flex items-center gap-1 text-[11px] text-status-green font-medium">
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>Independent Webhook Verification</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {postedAds.map((ad) => (
              <div
                key={ad.id}
                className="rounded-card bg-bg-surface border border-border-warm shadow-subtle overflow-hidden flex flex-col justify-between"
              >
                {/* Visual Creative Header */}
                <div className={`h-40 bg-gradient-to-br ${ad.creativePlaceholderBg} p-4 flex flex-col justify-between text-white relative`}>
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1 px-2 py-0.5 rounded-full bg-black/40 backdrop-blur-sm text-[10px] font-semibold">
                      {getPlatformIcon(ad.platform)}
                      <span>{ad.platform}</span>
                    </span>
                    <span className="text-[10px] bg-white/20 backdrop-blur-sm px-2 py-0.5 rounded-full font-medium">
                      {ad.publicationStatus}
                    </span>
                  </div>

                  <div>
                    <h4 className="font-bold text-sm leading-snug drop-shadow-sm">
                      {ad.title}
                    </h4>
                    <span className="text-[10px] text-white/80 block mt-1">
                      Posted {ad.postedDate}
                    </span>
                  </div>
                </div>

                {/* Caption Body */}
                <div className="p-4 space-y-3 flex-1 flex flex-col justify-between">
                  <p className="text-xs text-ink-slate leading-relaxed italic">
                    "{ad.caption}"
                  </p>

                  {/* Verified Metrics (Section 12: Do NOT invent metrics) */}
                  {ad.metrics ? (
                    <div className="pt-3 border-t border-border-warm/60 grid grid-cols-3 gap-2 text-center text-xs">
                      <div className="p-2 rounded bg-bg-ivory">
                        <span className="text-[10px] text-ink-muted block">Impressions</span>
                        <span className="font-bold text-brand-navy">{ad.metrics.impressions.toLocaleString()}</span>
                      </div>
                      <div className="p-2 rounded bg-bg-ivory">
                        <span className="text-[10px] text-ink-muted block">Clicks</span>
                        <span className="font-bold text-brand-navy">{ad.metrics.clicks}</span>
                      </div>
                      <div className="p-2 rounded bg-status-greenBg border border-status-greenBorder text-status-green">
                        <span className="text-[10px] block font-medium">Verified Orders</span>
                        <span className="font-bold">{ad.metrics.verifiedOrders}</span>
                      </div>
                    </div>
                  ) : (
                    <div className="pt-3 border-t border-border-warm/60 p-2 rounded bg-bg-ivory text-center text-[11px] text-ink-muted">
                      Publication pending verification webhook confirmation.
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Modal: Create with BizCrew */}
      {isCreateModalOpen && (
        <div className="fixed inset-0 z-50 bg-brand-navy/30 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-panel bg-bg-surface border border-border-warm shadow-dialog p-6 space-y-4 animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between pb-3 border-b border-border-warm">
              <div>
                <h3 className="text-base font-semibold text-brand-navy">
                  Create Campaign with BizCrew
                </h3>
                <p className="text-xs text-ink-slate mt-0.5">
                  State your marketing objective. BizCrew will analyze customers, check inventory, and draft the offer.
                </p>
              </div>
              <button
                onClick={() => setIsCreateModalOpen(false)}
                className="text-ink-muted hover:text-ink-charcoal p-1"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateSubmit} className="space-y-4">
              <div>
                <label className="text-xs font-semibold text-brand-navy block mb-1">
                  What is your marketing goal?
                </label>
                <textarea
                  rows={3}
                  value={goalInput}
                  onChange={(e) => setGoalInput(e.target.value)}
                  placeholder="e.g. Create an offer for recent rice customers to announce Deepavali festival bundles..."
                  className="w-full p-3 rounded-btn border border-border-warm text-xs text-ink-charcoal bg-bg-ivory focus:bg-white focus:outline-none focus:border-action-teal"
                  autoFocus
                />
              </div>

              {/* Suggestions */}
              <div className="space-y-1.5">
                <span className="text-[11px] text-ink-muted font-medium">Quick suggestions:</span>
                <div className="space-y-1 text-xs">
                  {[
                    'Create an offer for recent rice customers',
                    'Win back customers who haven’t purchased in 60 days with a 10% discount',
                    'Announce festive silk saree arrivals on WhatsApp for registered boutique clients'
                  ].map((s, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setGoalInput(s)}
                      className="w-full text-left p-2 rounded bg-bg-ivory hover:bg-bg-sage text-ink-slate hover:text-action-teal text-[11px] transition-colors"
                    >
                      "{s}"
                    </button>
                  ))}
                </div>
              </div>

              <div className="pt-3 border-t border-border-warm flex items-center justify-end gap-2.5">
                <Button
                  variant="secondary"
                  size="sm"
                  type="button"
                  onClick={() => setIsCreateModalOpen(false)}
                >
                  Cancel
                </Button>
                <Button
                  variant="teal"
                  size="sm"
                  type="submit"
                  disabled={!goalInput.trim()}
                >
                  Plan & Orchestrate
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
