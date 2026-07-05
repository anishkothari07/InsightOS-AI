import React from 'react';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'danger';
  isLoading?: boolean;
  children: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  isLoading = false,
  children,
  className = '',
  disabled,
  ...props
}) => {
  const getStyles = () => {
    switch (variant) {
      case 'primary':
        return 'brand-gradient text-white hover:brand-gradient-hover shadow-md shadow-brand-500/10 focus:ring-brand-500/20';
      case 'secondary':
        return 'bg-slate-100 hover:bg-slate-200 text-slate-800 dark:bg-slate-800 dark:hover:bg-slate-700 dark:text-slate-100 focus:ring-slate-500/20';
      case 'outline':
        return 'bg-transparent border border-slate-200 hover:bg-slate-50 text-slate-700 dark:border-dark-border dark:hover:bg-dark-bg dark:text-slate-300 focus:ring-brand-500/10';
      case 'danger':
        return 'bg-red-600 hover:bg-red-700 text-white shadow-md shadow-red-500/10 focus:ring-red-500/20';
      default:
        return '';
    }
  };

  return (
    <button
      disabled={disabled || isLoading}
      className={`px-4 py-2 rounded-lg text-xs font-semibold focus:outline-none focus:ring-2 focus:ring-offset-2 dark:focus:ring-offset-dark-bg disabled:opacity-50 disabled:pointer-events-none transition-all flex items-center justify-center gap-2 ${getStyles()} ${className}`}
      {...props}
    >
      {isLoading ? (
        <svg
          className="animate-spin h-4 w-4 text-current"
          fill="none"
          viewBox="0 0 24 24"
        >
          <circle
            className="opacity-25"
            cx="12"
            cy="12"
            r="10"
            stroke="currentColor"
            strokeWidth="4"
          ></circle>
          <path
            className="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
          ></path>
        </svg>
      ) : null}
      {children}
    </button>
  );
};
