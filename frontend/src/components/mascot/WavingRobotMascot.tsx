import React from 'react';

export const WavingRobotMascot: React.FC = () => {
  return (
    <div className="relative w-40 h-44 sm:w-44 sm:h-48 lg:w-48 lg:h-52 flex items-center justify-center select-none pointer-events-none shrink-0">
      {/* Background Soft Glow & Sparkles */}
      <div className="absolute inset-0 bg-radial from-teal-200/30 via-teal-100/10 to-transparent blur-xl pointer-events-none" />

      {/* Decorative Star Sparkles near robot */}
      <div className="absolute top-2 right-4 text-[#99d7bd] text-sm select-none opacity-80 pointer-events-none">✦</div>
      <div className="absolute bottom-12 right-2 text-[#99d7bd] text-xs select-none opacity-70 pointer-events-none">✦</div>

      {/* The Waving Robot SVG */}
      <div className="relative z-10 w-full h-full animate-float">
        <svg
          viewBox="0 0 220 220"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="w-full h-full drop-shadow-md"
        >
          <defs>
            {/* Glossy White/Light-Slate Body Gradient */}
            <linearGradient id="robotBodyGrad" x1="70" y1="30" x2="160" y2="180" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#FFFFFF" />
              <stop offset="65%" stopColor="#F1F5F9" />
              <stop offset="100%" stopColor="#CBD5E1" />
            </linearGradient>

            {/* Arm Gradient */}
            <linearGradient id="robotArmGrad" x1="20" y1="90" x2="80" y2="150" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#FFFFFF" />
              <stop offset="100%" stopColor="#CBD5E1" />
            </linearGradient>

            {/* Visor Screen Face */}
            <linearGradient id="robotScreenFace" x1="80" y1="50" x2="160" y2="110" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#0B1C22" />
              <stop offset="100%" stopColor="#040D10" />
            </linearGradient>

            {/* Cyan Eye & Mouth Glow */}
            <radialGradient id="cyanEyeGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#67E8F9" />
              <stop offset="65%" stopColor="#06B6D4" />
              <stop offset="100%" stopColor="#0891B2" />
            </radialGradient>

            {/* Ground Shadow */}
            <radialGradient id="groundShadow" cx="130" cy="205" r="55" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#0E3B3A" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#0E3B3A" stopOpacity="0" />
            </radialGradient>

            {/* Ear Cup Light */}
            <linearGradient id="earRing" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#22D3EE" />
              <stop offset="100%" stopColor="#0D9488" />
            </linearGradient>
          </defs>

          {/* Ground Contact Shadow */}
          <ellipse cx="135" cy="204" rx="42" ry="7" fill="url(#groundShadow)" />

          {/* Waving Motion Lines near left hand */}
          <g stroke="#2DD4BF" strokeWidth="2.2" strokeLinecap="round" opacity="0.85">
            <line x1="38" y1="68" x2="48" y2="76" />
            <line x1="48" y1="54" x2="52" y2="64" />
            <line x1="26" y1="88" x2="35" y2="92" />
          </g>

          {/* Waving Left Arm (curved up and to the left) */}
          <g>
            <path
              d="M102 122 C78 126, 52 110, 48 88 C46 80, 52 74, 60 76 C72 80, 84 100, 108 112"
              fill="url(#robotArmGrad)"
              stroke="#CBD5E1"
              strokeWidth="2"
              strokeLinejoin="round"
            />
            {/* Cute Green/Teal Waving Hand Palm */}
            <circle cx="52" cy="80" r="8.5" fill="#0D9488" stroke="#5EEAD4" strokeWidth="2" />
            <circle cx="52" cy="80" r="4.5" fill="#14B8A6" />
          </g>

          {/* Right Resting Arm */}
          <g>
            <path
              d="M165 125 C175 130, 185 142, 178 152 C172 158, 160 152, 158 142 C156 134, 160 128, 165 125 Z"
              fill="url(#robotBodyGrad)"
              stroke="#CBD5E1"
              strokeWidth="1.8"
            />
            {/* Right hand mitten */}
            <circle cx="176" cy="150" r="6" fill="#0D9488" stroke="#5EEAD4" strokeWidth="1.5" />
          </g>

          {/* Torso Body */}
          <g>
            {/* Neck connector */}
            <rect x="122" y="104" width="22" height="12" rx="4" fill="#94A3B8" />

            {/* Main torso */}
            <path
              d="M104 118 C104 112, 164 112, 164 118 C170 142, 168 174, 154 184 C144 190, 122 190, 112 184 C98 174, 98 142, 104 118 Z"
              fill="url(#robotBodyGrad)"
              stroke="#CBD5E1"
              strokeWidth="2"
            />

            {/* Glowing Chest Core Ring (as seen in screenshot) */}
            <circle cx="134" cy="148" r="9" fill="none" stroke="#0D9488" strokeWidth="3" />
            <circle cx="134" cy="148" r="5" fill="#22D3EE" opacity="0.3" />
          </g>

          {/* Head & Antenna */}
          <g>
            {/* Antenna Stalk */}
            <line x1="135" y1="20" x2="135" y2="34" stroke="#94A3B8" strokeWidth="3" strokeLinecap="round" />
            {/* Antenna Loop / Ring on Top (as seen in screenshot) */}
            <circle cx="135" cy="15" r="6.5" fill="none" stroke="#0D9488" strokeWidth="3" />

            {/* Left Ear Cup */}
            <rect x="74" y="56" width="12" height="28" rx="6" fill="#FFFFFF" stroke="#CBD5E1" strokeWidth="2" />
            <circle cx="80" cy="70" r="4" fill="none" stroke="url(#earRing)" strokeWidth="2.5" />

            {/* Right Ear Cup */}
            <rect x="180" y="56" width="12" height="28" rx="6" fill="#FFFFFF" stroke="#CBD5E1" strokeWidth="2" />
            <circle cx="186" cy="70" r="4" fill="none" stroke="url(#earRing)" strokeWidth="2.5" />

            {/* Head Helmet Base */}
            <rect
              x="82"
              y="34"
              width="102"
              height="74"
              rx="30"
              fill="url(#robotBodyGrad)"
              stroke="#CBD5E1"
              strokeWidth="2"
            />

            {/* Gloss highlight on top curve */}
            <path
              d="M102 42 C118 37, 148 37, 164 42"
              stroke="#FFFFFF"
              strokeWidth="3"
              strokeLinecap="round"
              fill="none"
              opacity="0.85"
            />

            {/* Face Screen Visor */}
            <rect
              x="92"
              y="44"
              width="82"
              height="54"
              rx="20"
              fill="url(#robotScreenFace)"
              stroke="#1E293B"
              strokeWidth="1.2"
            />

            {/* Visor Glass Reflection */}
            <path
              d="M98 48 L154 48 C135 62, 114 78, 100 80 Z"
              fill="#FFFFFF"
              opacity="0.05"
            />

            {/* Left Eye: Happy Arc (◕ ‿ ◕) */}
            <path
              d="M106 68 C106 60, 119 60, 119 68"
              stroke="url(#cyanEyeGlow)"
              strokeWidth="5"
              strokeLinecap="round"
              fill="none"
            />
            {/* Eye glint */}
            <circle cx="109" cy="62" r="1.5" fill="#FFFFFF" />

            {/* Right Eye: Happy Arc */}
            <path
              d="M147 68 C147 60, 160 60, 160 68"
              stroke="url(#cyanEyeGlow)"
              strokeWidth="5"
              strokeLinecap="round"
              fill="none"
            />
            {/* Eye glint */}
            <circle cx="150" cy="62" r="1.5" fill="#FFFFFF" />

            {/* Smiling Cyan Mouth */}
            <path
              d="M127 75 Q133 81 139 75"
              stroke="#22D3EE"
              strokeWidth="3"
              strokeLinecap="round"
              fill="none"
            />
          </g>
        </svg>
      </div>
    </div>
  );
};
