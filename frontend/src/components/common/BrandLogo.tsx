import React from 'react';

interface BrandLogoProps {
  size?: 'sm' | 'md' | 'lg';
  showWordmark?: boolean;
  variant?: 'dark' | 'light';
}

export const BrandLogo: React.FC<BrandLogoProps> = ({
  size = 'md',
  showWordmark = true,
  variant = 'dark',
}) => {
  const iconSizes = {
    sm: 'w-7 h-7',
    md: 'w-8 h-8',
    lg: 'w-10 h-10',
  };

  const isLight = variant === 'light';

  return (
    <div className="flex items-center gap-2.5 select-none">
      {/* Quiet luxury abstract mark: Deep Green-Navy plate with Refined Teal node and subtle Muted Gold accent */}
      <div className={`relative ${iconSizes[size]} shrink-0`}>
        <svg viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-full h-full">
          {/* Base Navy/Green Frame */}
          <rect width="36" height="36" rx="9" fill={isLight ? '#FFFFFF' : '#123B3A'} />
          
          {/* Subtle Orchestration Coordination Lines */}
          <path 
            d="M12 18L24 11M12 18L24 25M24 11V25" 
            stroke={isLight ? '#123B3A' : '#E8F1EE'} 
            strokeWidth="1.5" 
            strokeLinecap="round" 
            strokeLinejoin="round"
            strokeOpacity={isLight ? '0.3' : '0.4'}
          />

          {/* Core Coordinator (Refined Teal) */}
          <circle cx="12" cy="18" r="4.5" fill="#087F73" />
          <circle cx="12" cy="18" r="2" fill="#FFFFFF" />

          {/* Specialist Node 1 */}
          <circle cx="24" cy="11" r="3.5" fill={isLight ? '#123B3A' : '#E8F1EE'} />

          {/* Specialist Node 2 with 2% Muted Gold Touch */}
          <circle cx="24" cy="25" r="3.5" fill="#C89B4C" />
        </svg>
      </div>

      {showWordmark && (
        <div className="flex items-center tracking-tight">
          <span className={`font-semibold tracking-wider text-sm uppercase ${isLight ? 'text-white' : 'text-brand-navy'}`}>
            BizCrew
          </span>
          <span className="text-[10px] font-bold ml-1.5 px-1 py-0.2 rounded bg-bg-sage text-brand-navy border border-border-warm">
            OS
          </span>
        </div>
      )}
    </div>
  );
};
