import React from 'react';
import { BarChart3, Megaphone, Package, Send } from 'lucide-react';

interface RobotMascotProps {
  onAnalyze?: () => void;
  onCreateCampaign?: () => void;
  onManageInventory?: () => void;
  onSendMessages?: () => void;
}

export const RobotMascot: React.FC<RobotMascotProps> = ({
  onAnalyze,
  onCreateCampaign,
  onManageInventory,
  onSendMessages,
}) => {
  return (
    <div className="relative w-full max-w-[340px] h-[260px] flex items-center justify-center select-none">
      {/* Soft Background Radial Aura */}
      <div className="absolute inset-0 bg-radial from-teal-200/40 via-teal-100/10 to-transparent blur-2xl pointer-events-none" />

      {/* Orbiting Badge 1: Top-Left (Analyse my business) */}
      <button
        onClick={onAnalyze}
        type="button"
        className="absolute top-2 left-1 z-10 bg-white/95 hover:bg-white text-gray-800 rounded-2xl p-2.5 px-3 shadow-[0_4px_16px_rgba(15,70,55,0.08)] border border-emerald-100/80 flex flex-col items-center gap-1 hover:scale-105 active:scale-95 transition-all duration-200 group text-center cursor-pointer"
        title="Analyse my business"
      >
        <div className="w-6 h-6 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center group-hover:scale-110 transition-transform">
          <BarChart3 className="w-4 h-4 text-emerald-600" />
        </div>
        <span className="text-[11px] font-semibold text-gray-800 leading-tight">
          Analyse<br />my business
        </span>
      </button>

      {/* Orbiting Badge 2: Top-Right (Create campaign) */}
      <button
        onClick={onCreateCampaign}
        type="button"
        className="absolute top-2 right-1 z-10 bg-white/95 hover:bg-white text-gray-800 rounded-2xl p-2.5 px-3 shadow-[0_4px_16px_rgba(15,70,55,0.08)] border border-emerald-100/80 flex flex-col items-center gap-1 hover:scale-105 active:scale-95 transition-all duration-200 group text-center cursor-pointer"
        title="Create campaign"
      >
        <div className="w-6 h-6 rounded-lg bg-amber-50 text-amber-500 flex items-center justify-center group-hover:scale-110 transition-transform">
          <Megaphone className="w-4 h-4 text-amber-500" />
        </div>
        <span className="text-[11px] font-semibold text-gray-800 leading-tight">
          Create<br />campaign
        </span>
      </button>

      {/* Orbiting Badge 3: Bottom-Left (Manage inventory) */}
      <button
        onClick={onManageInventory}
        type="button"
        className="absolute bottom-2 left-0 z-10 bg-white/95 hover:bg-white text-gray-800 rounded-2xl p-2.5 px-3 shadow-[0_4px_16px_rgba(15,70,55,0.08)] border border-emerald-100/80 flex flex-col items-center gap-1 hover:scale-105 active:scale-95 transition-all duration-200 group text-center cursor-pointer"
        title="Manage inventory"
      >
        <div className="w-6 h-6 rounded-lg bg-teal-50 text-teal-600 flex items-center justify-center group-hover:scale-110 transition-transform">
          <Package className="w-4 h-4 text-teal-600" />
        </div>
        <span className="text-[11px] font-semibold text-gray-800 leading-tight">
          Manage<br />inventory
        </span>
      </button>

      {/* Orbiting Badge 4: Bottom-Right (Send messages) */}
      <button
        onClick={onSendMessages}
        type="button"
        className="absolute bottom-2 right-0 z-10 bg-white/95 hover:bg-white text-gray-800 rounded-2xl p-2.5 px-3 shadow-[0_4px_16px_rgba(15,70,55,0.08)] border border-emerald-100/80 flex flex-col items-center gap-1 hover:scale-105 active:scale-95 transition-all duration-200 group text-center cursor-pointer"
        title="Send messages"
      >
        <div className="w-6 h-6 rounded-lg bg-cyan-50 text-cyan-600 flex items-center justify-center group-hover:scale-110 transition-transform">
          <Send className="w-3.5 h-3.5 text-cyan-600" />
        </div>
        <span className="text-[11px] font-semibold text-gray-800 leading-tight">
          Send<br />messages
        </span>
      </button>

      {/* Center: Friendly 3D Robot Mascot (SVG) */}
      <div className="relative z-0 w-36 h-44 sm:w-40 sm:h-48 animate-float">
        <svg
          viewBox="0 0 160 190"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="w-full h-full drop-shadow-md"
        >
          <defs>
            {/* Robot Head & Body Gradients */}
            <linearGradient id="headGloss" x1="40" y1="20" x2="120" y2="90" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#FFFFFF" />
              <stop offset="60%" stopColor="#F1F5F9" />
              <stop offset="100%" stopColor="#CBD5E1" />
            </linearGradient>

            <linearGradient id="bodyGloss" x1="50" y1="85" x2="110" y2="155" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#FFFFFF" />
              <stop offset="70%" stopColor="#E2E8F0" />
              <stop offset="100%" stopColor="#94A3B8" />
            </linearGradient>

            {/* Screen Face Gradient */}
            <linearGradient id="faceScreen" x1="50" y1="35" x2="110" y2="80" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#0B1C22" />
              <stop offset="100%" stopColor="#040D10" />
            </linearGradient>

            {/* Cyan Eye & LED Glow */}
            <radialGradient id="cyanEyeGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#67E8F9" />
              <stop offset="60%" stopColor="#06B6D4" />
              <stop offset="100%" stopColor="#0891B2" />
            </radialGradient>

            {/* Ear Ring Light */}
            <linearGradient id="cyanRing" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#22D3EE" />
              <stop offset="100%" stopColor="#0D9488" />
            </linearGradient>

            {/* Belly Screen Accent */}
            <linearGradient id="bellyScreen" x1="60" y1="110" x2="100" y2="140" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#F0FDFA" />
              <stop offset="100%" stopColor="#CCFBF1" />
            </linearGradient>

            {/* Soft Shadow */}
            <radialGradient id="dropShadow" cx="80" cy="180" r="50" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#0E3B3A" stopOpacity="0.25" />
              <stop offset="100%" stopColor="#0E3B3A" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Ground Contact Shadow */}
          <ellipse cx="80" cy="180" rx="42" ry="7" fill="url(#dropShadow)" />

          {/* Left Floating Arm */}
          <g>
            <path
              d="M38 108 C30 115, 24 125, 30 133 C35 139, 44 135, 45 127 C46 120, 44 113, 38 108 Z"
              fill="url(#bodyGloss)"
              stroke="#CBD5E1"
              strokeWidth="1.5"
            />
            {/* Hand Mitten */}
            <circle cx="31" cy="132" r="5.5" fill="#E2E8F0" stroke="#CBD5E1" strokeWidth="1" />
          </g>

          {/* Right Floating Arm */}
          <g>
            <path
              d="M122 108 C130 115, 136 125, 130 133 C125 139, 116 135, 115 127 C114 120, 116 113, 122 108 Z"
              fill="url(#bodyGloss)"
              stroke="#CBD5E1"
              strokeWidth="1.5"
            />
            {/* Hand Mitten */}
            <circle cx="129" cy="132" r="5.5" fill="#E2E8F0" stroke="#CBD5E1" strokeWidth="1" />
          </g>

          {/* Body Torso */}
          <g>
            {/* Neck connection */}
            <rect x="70" y="86" width="20" height="12" rx="4" fill="#94A3B8" />

            {/* Main curved torso */}
            <path
              d="M50 100 C50 94, 110 94, 110 100 C116 120, 114 152, 102 160 C92 166, 68 166, 58 160 C46 152, 44 120, 50 100 Z"
              fill="url(#bodyGloss)"
              stroke="#CBD5E1"
              strokeWidth="1.5"
            />

            {/* Belly Plate / Badge */}
            <path
              d="M62 108 C62 105, 98 105, 98 108 C100 120, 100 138, 92 144 C86 148, 74 148, 68 144 C60 138, 60 120, 62 108 Z"
              fill="url(#bellyScreen)"
              stroke="#99F6E4"
              strokeWidth="1.2"
            />

            {/* Core Heart Pulse Indicator */}
            <circle cx="80" cy="126" r="3.5" fill="#0D9488" />
            <circle cx="80" cy="126" r="1.5" fill="#5EEAD4" />
          </g>

          {/* Head & Antenna */}
          <g>
            {/* Antenna stalk */}
            <rect x="78" y="8" width="4" height="16" rx="2" fill="#94A3B8" />
            {/* Antenna beacon bulb */}
            <circle cx="80" cy="8" r="5" fill="#22D3EE" stroke="#FFFFFF" strokeWidth="1.5" />
            <circle cx="80" cy="8" r="2" fill="#FFFFFF" />

            {/* Left Headphone Earcup */}
            <rect x="25" y="42" width="11" height="26" rx="5" fill="#FFFFFF" stroke="#CBD5E1" strokeWidth="1.5" />
            <circle cx="30" cy="55" r="3.5" fill="none" stroke="url(#cyanRing)" strokeWidth="2" />

            {/* Right Headphone Earcup */}
            <rect x="124" y="42" width="11" height="26" rx="5" fill="#FFFFFF" stroke="#CBD5E1" strokeWidth="1.5" />
            <circle cx="130" cy="55" r="3.5" fill="none" stroke="url(#cyanRing)" strokeWidth="2" />

            {/* Headphone band */}
            <path
              d="M32 44 C35 20, 125 20, 128 44"
              stroke="#E2E8F0"
              strokeWidth="4"
              strokeLinecap="round"
              fill="none"
            />

            {/* Main Head Helmet */}
            <rect
              x="32"
              y="22"
              width="96"
              height="68"
              rx="28"
              fill="url(#headGloss)"
              stroke="#CBD5E1"
              strokeWidth="1.5"
            />

            {/* Helmet top highlight curve */}
            <path
              d="M50 30 C65 25, 95 25, 110 30"
              stroke="#FFFFFF"
              strokeWidth="2.5"
              strokeLinecap="round"
              fill="none"
              opacity="0.8"
            />

            {/* Visor / Face Screen */}
            <rect
              x="42"
              y="32"
              width="76"
              height="48"
              rx="18"
              fill="url(#faceScreen)"
              stroke="#1E293B"
              strokeWidth="1"
            />

            {/* Screen Glass Reflection Angle */}
            <path
              d="M48 36 L100 36 C80 50, 60 65, 48 65 Z"
              fill="#FFFFFF"
              opacity="0.04"
            />

            {/* Left Eye: Happy Arc (◕ ‿ ◕) */}
            <path
              d="M55 56 C55 49, 67 49, 67 56"
              stroke="url(#cyanEyeGlow)"
              strokeWidth="4.5"
              strokeLinecap="round"
              fill="none"
            />
            {/* Eye highlight glint */}
            <circle cx="58" cy="51" r="1.5" fill="#FFFFFF" />

            {/* Right Eye: Happy Arc */}
            <path
              d="M93 56 C93 49, 105 49, 105 56"
              stroke="url(#cyanEyeGlow)"
              strokeWidth="4.5"
              strokeLinecap="round"
              fill="none"
            />
            {/* Eye highlight glint */}
            <circle cx="96" cy="51" r="1.5" fill="#FFFFFF" />

            {/* Cute Cheeks */}
            <circle cx="53" cy="62" r="3" fill="#2DD4BF" opacity="0.3" />
            <circle cx="107" cy="62" r="3" fill="#2DD4BF" opacity="0.3" />

            {/* Smiling Mouth */}
            <path
              d="M74 62 Q80 67 86 62"
              stroke="#22D3EE"
              strokeWidth="2.5"
              strokeLinecap="round"
              fill="none"
            />
          </g>
        </svg>
      </div>
    </div>
  );
};
