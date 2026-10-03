import React from 'react';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'teal' | 'navy' | 'secondary' | 'outline' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  icon?: React.ReactNode;
  iconPosition?: 'left' | 'right';
  isLoading?: boolean;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'teal',
  size = 'md',
  icon,
  iconPosition = 'left',
  isLoading = false,
  className = '',
  disabled,
  ...props
}) => {
  const baseClasses = 'inline-flex items-center justify-center font-medium rounded-btn transition-colors focus:outline-none focus:ring-2 focus:ring-offset-1 select-none disabled:opacity-50 disabled:cursor-not-allowed';

  const sizeClasses = {
    sm: 'text-xs px-3 py-1.5 gap-1.5 h-8',
    md: 'text-xs sm:text-sm px-4 py-2 gap-2 h-9 sm:h-10',
    lg: 'text-sm sm:text-base px-5 py-2.5 gap-2.5 h-11',
  }[size];

  const variantClasses = {
    teal: 'bg-action-teal text-white hover:bg-action-hover focus:ring-action-teal/30 shadow-subtle',
    navy: 'bg-brand-navy text-white hover:bg-brand-hover focus:ring-brand-navy/30 shadow-subtle',
    secondary: 'bg-bg-surface text-ink-charcoal border border-border-warm hover:bg-bg-ivory hover:border-ink-slate/30 focus:ring-ink-slate/20 shadow-subtle',
    outline: 'bg-transparent text-ink-charcoal border border-border-warm hover:bg-bg-surface focus:ring-action-teal/30',
    danger: 'bg-status-red text-white hover:bg-[#8F3F3F] focus:ring-status-red/30 shadow-subtle',
    ghost: 'bg-transparent text-ink-slate hover:text-ink-charcoal hover:bg-bg-surface/80 focus:ring-action-teal/30',
  }[variant];

  return (
    <button
      className={`${baseClasses} ${sizeClasses} ${variantClasses} ${className}`}
      disabled={disabled || isLoading}
      {...props}
    >
      {isLoading ? (
        <span className="inline-flex items-center gap-2">
          <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
          <span>Processing...</span>
        </span>
      ) : (
        <>
          {icon && iconPosition === 'left' && <span className="shrink-0">{icon}</span>}
          <span>{children}</span>
          {icon && iconPosition === 'right' && <span className="shrink-0">{icon}</span>}
        </>
      )}
    </button>
  );
};
