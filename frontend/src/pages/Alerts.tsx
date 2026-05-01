import { Header } from '../components/Header';
import { useState, useEffect } from 'react';
import { getAlerts, markAlertAsRead } from '../lib/api';
import { cn } from '../lib/utils';
import { useNavigate } from 'react-router-dom';
import { 
  AlertTriangle, 
  Zap, 
  CreditCard, 
  X, 
  ChevronRight,
  Info,
  Activity,
  Users2,
  CheckCircle2,
  Loader2,
  Search
} from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';

interface Alert {
  id: number;
  type: 'BUDGET' | 'HEALTH' | 'SUBSCRIPTION' | 'GROUP' | 'INFO';
  priority: 'CRITICAL' | 'WARNING' | 'INFO';
  message: string;
  link: string | null;
  is_read: boolean;
  created_at: string;
}

const typeIcons: Record<string, any> = {
  BUDGET: Zap,
  HEALTH: Activity,
  SUBSCRIPTION: CreditCard,
  GROUP: Users2,
  INFO: Info,
};

const priorityStyles: Record<string, string> = {
  CRITICAL: "bg-rose-50 text-rose-500 border-rose-100",
  WARNING: "bg-amber-50 text-amber-500 border-amber-100",
  INFO: "bg-brand-50 text-brand-600 border-brand-100",
};

export default function Alerts() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'ALL' | 'CRITICAL' | 'WARNING' | 'INFO'>('ALL');
  const navigate = useNavigate();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const data = await getAlerts();
      setAlerts(data);
    } catch (error) {
      console.error("Failed to fetch alerts", error);
    } finally {
      setLoading(false);
    }
  };

  const handleAlertClick = async (alert: Alert) => {
    if (!alert.is_read) {
      try {
        await markAlertAsRead(alert.id);
        setAlerts(prev => prev.map(a => a.id === alert.id ? { ...a, is_read: true } : a));
      } catch (err) {
        console.error("Failed to mark alert as read", err);
      }
    }
    
    if (alert.link) {
      navigate(alert.link);
    }
  };

  const filteredAlerts = alerts.filter(alert => {
    if (activeTab === 'ALL') return true;
    return alert.priority === activeTab;
  });

  if (loading && alerts.length === 0) {
    return (
      <div className="flex-1 flex flex-col bg-[#f8fafc]">
        <Header title="Alerts" />
        <div className="flex-1 flex items-center justify-center">
          <Loader2 className="w-8 h-8 text-brand-600 animate-spin" />
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col min-h-0 bg-[#f8fafc]">
      <Header title="Alerts" />
      
      <div className="p-6 h-[calc(100vh-64px)] overflow-y-auto max-w-5xl mx-auto w-full space-y-8 pb-20">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-white p-3 rounded-2xl border border-slate-200 shadow-sm">
            <div className="flex bg-slate-50 p-1.5 rounded-xl border border-slate-100">
              {(['ALL', 'CRITICAL', 'WARNING', 'INFO'] as const).map((tab) => (
                <button 
                  key={tab} 
                  onClick={() => setActiveTab(tab)}
                  className={cn(
                    "px-5 py-2 rounded-lg text-xs font-bold transition-all uppercase tracking-wider",
                    tab === activeTab 
                      ? "bg-white text-slate-900 shadow-sm border border-slate-200" 
                      : "text-slate-400 hover:text-slate-600"
                  )}
                >
                  {tab === 'ALL' ? 'All Alerts' : tab}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-4 px-2">
              <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest">
                {filteredAlerts.filter(a => !a.is_read).length} New
              </span>
              <div className="h-4 w-px bg-slate-200" />
              <button 
                onClick={fetchData}
                className="text-[10px] font-black text-brand-600 hover:text-brand-700 uppercase tracking-widest transition-colors"
              >
                Refresh
              </button>
            </div>
        </div>

        <div className="grid gap-3">
          <AnimatePresence mode="popLayout">
            {filteredAlerts.length === 0 ? (
              <motion.div 
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="py-20 text-center bg-white rounded-3xl border border-dashed border-slate-200"
              >
                <div className="w-16 h-16 bg-slate-50 rounded-2xl flex items-center justify-center text-slate-300 mx-auto mb-4">
                  <Search className="w-8 h-8" />
                </div>
                <h3 className="text-lg font-bold text-slate-900 mb-1">No alerts found</h3>
                <p className="text-sm text-slate-500">You're all caught up! No notifications for this category.</p>
              </motion.div>
            ) : (
              filteredAlerts.map((alert, i) => {
                const Icon = typeIcons[alert.type] || Info;
                return (
                  <motion.div 
                    key={alert.id}
                    layout
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.95 }}
                    transition={{ delay: i * 0.05 }}
                    onClick={() => handleAlertClick(alert)}
                    className={cn(
                      "bg-white p-5 rounded-2xl border border-slate-100 hover:border-brand-400 transition-all flex items-center justify-between group cursor-pointer shadow-sm relative overflow-hidden",
                      !alert.is_read && "border-l-4 border-l-brand-600"
                    )}
                  >
                    {!alert.is_read && (
                      <div className="absolute top-0 right-0 w-24 h-24 bg-brand-50 -mr-12 -mt-12 rounded-full opacity-50 group-hover:bg-brand-100 transition-colors" />
                    )}

                    <div className="flex items-center gap-5 flex-1 relative z-10">
                       <div className={cn(
                         "w-12 h-12 rounded-xl flex items-center justify-center shrink-0 border",
                         priorityStyles[alert.priority]
                       )}>
                          <Icon className="w-6 h-6" />
                       </div>
                       <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 mb-1">
                            <span className={cn(
                              "text-[10px] font-black uppercase tracking-widest px-2 py-0.5 rounded-full border",
                              priorityStyles[alert.priority]
                            )}>
                              {alert.type}
                            </span>
                            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">
                              {new Date(alert.created_at).toLocaleDateString()} at {new Date(alert.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </span>
                          </div>
                          <h4 className={cn(
                            "text-sm font-bold text-slate-900 leading-snug mb-1",
                            !alert.is_read && "text-slate-950"
                          )}>
                            {alert.message}
                          </h4>
                          {alert.link && (
                            <p className="text-[11px] font-bold text-brand-600 uppercase tracking-widest flex items-center gap-1">
                              View Details <ChevronRight className="w-3 h-3" />
                            </p>
                          )}
                       </div>
                    </div>
                    
                    <div className="flex items-center gap-4 relative z-10">
                       {!alert.is_read && (
                         <div className="w-2.5 h-2.5 bg-brand-600 rounded-full" />
                       )}
                    </div>
                  </motion.div>
                );
              })
            )}
          </AnimatePresence>
        </div>

        {/* Actionable Tip */}
        <div className="bg-slate-900 p-8 rounded-3xl border border-slate-800 shadow-xl relative overflow-hidden group">
           <div className="absolute top-0 right-0 p-8 opacity-10 group-hover:rotate-12 transition-transform duration-500">
              <Zap className="w-32 h-32 text-brand-400" />
           </div>
           <div className="relative z-10 flex flex-col md:flex-row items-center gap-8">
              <div className="w-16 h-16 bg-white/10 backdrop-blur-xl rounded-2xl flex items-center justify-center text-brand-400 border border-white/10 shrink-0">
                <AlertTriangle className="w-8 h-8" />
              </div>
              <div className="flex-1 text-center md:text-left">
                <h3 className="text-xl font-bold text-white tracking-tight mb-2">Smart Management</h3>
                <p className="text-sm text-slate-400 font-medium max-w-xl">
                  Keeping your alerts clear helps you maintain a better health score. Regular reviews of your budgets and subscriptions prevent critical warnings.
                </p>
              </div>
              <button 
                onClick={() => navigate('/budgets')}
                className="px-8 py-3.5 bg-brand-600 hover:bg-brand-700 text-white rounded-xl text-sm font-bold shadow-lg shadow-brand-600/20 transition-all hover:scale-105"
              >
                Review Budgets
              </button>
           </div>
        </div>
      </div>
    </div>
  );
}
