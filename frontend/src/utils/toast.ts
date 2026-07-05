export type ToastType = 'success' | 'error' | 'info' | 'warning';

export const showToast = (message: string, type: ToastType = 'info', duration = 5000) => {
  if (typeof window === 'undefined') return;

  // Find or create container
  let container = document.getElementById('custom-toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'custom-toast-container';
    container.className = 'fixed bottom-4 right-4 z-[9999] flex flex-col gap-3 max-w-sm w-full p-4 pointer-events-none';
    document.body.appendChild(container);
  }

  // Create toast element
  const toast = document.createElement('div');
  toast.className = 'pointer-events-auto flex items-start gap-3 px-4 py-3.5 rounded-xl border backdrop-blur-md shadow-2xl transition-all duration-300 transform translate-y-4 opacity-0 font-sans text-xs';
  
  // Choose styles based on type
  let bgClass = '';
  let borderClass = '';
  let icon = '';

  switch (type) {
    case 'success':
      bgClass = 'bg-slate-950/90 border-emerald-500/20 text-emerald-400';
      borderClass = 'border-l-4 border-l-emerald-500';
      icon = '✓';
      break;
    case 'error':
      bgClass = 'bg-slate-950/90 border-rose-500/20 text-rose-400';
      borderClass = 'border-l-4 border-l-rose-500';
      icon = '✕';
      break;
    case 'warning':
      bgClass = 'bg-slate-950/90 border-amber-500/20 text-amber-400';
      borderClass = 'border-l-4 border-l-amber-500';
      icon = '⚠';
      break;
    case 'info':
    default:
      bgClass = 'bg-slate-950/90 border-blue-500/20 text-blue-400';
      borderClass = 'border-l-4 border-l-blue-500';
      icon = 'ℹ';
      break;
  }

  toast.className += ` ${bgClass} ${borderClass}`;
  
  // Structure layout
  toast.innerHTML = `
    <span class="flex items-center justify-center w-5 h-5 rounded-full bg-slate-900 border border-slate-800 font-bold shrink-0">${icon}</span>
    <div class="flex-1 text-slate-200 font-medium leading-normal">${message}</div>
    <button class="text-slate-500 hover:text-slate-300 transition-colors text-sm font-semibold focus:outline-none shrink-0" aria-label="Close">✕</button>
  `;

  container.appendChild(toast);

  // Trigger animation next frame
  requestAnimationFrame(() => {
    toast.classList.remove('translate-y-4', 'opacity-0');
    toast.classList.add('translate-y-0', 'opacity-100');
  });

  const dismiss = () => {
    toast.classList.remove('translate-y-0', 'opacity-100');
    toast.classList.add('translate-y-4', 'opacity-0');
    setTimeout(() => {
      toast.remove();
    }, 300);
  };

  // Setup auto-expire timer
  const expireTimeout = setTimeout(dismiss, duration);

  // Dismiss on button click
  toast.querySelector('button')?.addEventListener('click', () => {
    clearTimeout(expireTimeout);
    dismiss();
  });
};
