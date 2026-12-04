import { Activity } from 'lucide-react';
import { Link } from 'react-router-dom';

export function BrandLogo({ dark = false }: { dark?: boolean }) {
  return (
    <Link to="/" className="inline-flex items-center gap-2.5 focus:outline-none">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-navy-800 text-teal-400 shadow-sm ring-1 ring-teal-500/30">
        <Activity aria-hidden="true" className="h-5 w-5" />
      </span>
      <span className="flex flex-col leading-tight">
        <span
          className={`text-base font-extrabold tracking-tight ${
            dark ? 'text-white' : 'text-navy-900'
          }`}
        >
          MediSense <span className="text-teal-600">AI</span>
        </span>
        <span className={`text-[10px] font-semibold uppercase tracking-widest ${dark ? 'text-slate-300' : 'text-slate-500'}`}>
          By Team Nexora
        </span>
      </span>
    </Link>
  );
}
