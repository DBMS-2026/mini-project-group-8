import { useState, useEffect } from 'react';
import { Header } from '../components/Header';
import { getTransactions, getBudgets } from '../lib/api';
import { motion } from 'motion/react';
import { 
  HeartPulse, 
  TrendingUp, 
  TrendingDown, 
  AlertCircle, 
  CheckCircle2, 
  Trophy, 
  Target, 
  Activity 
} from 'lucide-react';
import { cn } from '../lib/utils';

export default function HealthScore() {
  const [transactions, setTransactions] = useState<any[]>([]);
  const [budgets, setBudgets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [txs, bdgts] = await Promise.all([
          getTransactions(),
          getBudgets(),
        ]);
        setTransactions(txs);
        setBudgets(bdgts);
      } catch (error) {
        console.error("Failed to fetch data for health score", error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="flex-1 flex flex-col min-h-0 bg-[#f4f5f7]">
        <Header title="Financial Health Score" />
        <div className="p-8 text-center text-slate-500 font-bold">Calculating your score...</div>
      </div>
    );
  }

  // Logic to calculate health score
  let score = 0;
  const factors = [];

  const totalSpent = transactions.filter(t => t.category?.transaction_type === 'EXPENSE').reduce((acc, t) => acc + t.amount, 0);
  const totalIncome = transactions.filter(t => t.category?.transaction_type === 'INCOME').reduce((acc, t) => acc + t.amount, 0);
  
  // 1. Base Logic
  if (transactions.length === 0) {
    score = 0;
    factors.push({ name: 'No Data', effect: 'neutral', description: 'Start adding transactions to build your score.' });
  } else {
    // Base score just for using the app
    score += 4;
    factors.push({ name: 'Active User', effect: 'positive', description: 'Base score for tracking finances.' });

    // 2. Savings Rate (Max +4, Min -2)
    if (totalIncome > 0) {
      const savingsRate = ((totalIncome - totalSpent) / totalIncome) * 100;
      if (savingsRate >= 20) {
        score += 4;
        factors.push({ name: 'Excellent Savings', effect: 'positive', description: `You are saving ${savingsRate.toFixed(1)}% of your income! (Target: >20%)` });
      } else if (savingsRate >= 10) {
        score += 2;
        factors.push({ name: 'Good Savings', effect: 'positive', description: `You are saving ${savingsRate.toFixed(1)}% of your income. Push for 20%! ` });
      } else if (savingsRate >= 0) {
        score += 1;
        factors.push({ name: 'Low Savings', effect: 'warning', description: `You are saving only ${savingsRate.toFixed(1)}%. Try to reduce expenses.` });
      } else {
        score -= 2;
        factors.push({ name: 'Overspending', effect: 'negative', description: `You are spending more than you earn by ${Math.abs(savingsRate).toFixed(1)}%.` });
      }
    } else {
      score -= 1;
      factors.push({ name: 'No Income', effect: 'warning', description: 'No income recorded. Add your income to improve your score.' });
    }

    // 3. Budget Adherence (Max +2, Min -2)
    if (budgets.length > 0) {
      let overBudgetCount = 0;
      let totalBudgetLimit = 0;
      let totalBudgetSpent = 0;

      budgets.forEach(b => {
        totalBudgetLimit += b.amount;
        totalBudgetSpent += b.spent || 0;
        if ((b.spent || 0) > b.amount) {
          overBudgetCount++;
        }
      });

      const budgetUtilization = totalBudgetLimit > 0 ? (totalBudgetSpent / totalBudgetLimit) * 100 : 0;

      if (overBudgetCount === 0 && budgetUtilization <= 80) {
        score += 2;
        factors.push({ name: 'Perfect Budgeting', effect: 'positive', description: `You kept all budgets under control (${budgetUtilization.toFixed(1)}% utilized).` });
      } else if (overBudgetCount === 0) {
        score += 1;
        factors.push({ name: 'Good Budgeting', effect: 'positive', description: 'You stayed within all your limits.' });
      } else {
        score -= overBudgetCount; // deduct 1 point for each over budget
        factors.push({ name: 'Budget Breached', effect: 'negative', description: `You exceeded limits on ${overBudgetCount} budget(s).` });
      }
    } else {
      factors.push({ name: 'No Budgets', effect: 'warning', description: 'Create budgets to earn more points and control spending.' });
    }
  }

  // Cap the score between 0 and 10
  score = Math.max(0, Math.min(10, score));
  
  // Determine tier
  let tier = 'Needs Work';
  let tierColor = 'text-red-500';
  let bgGradient = 'from-red-500 to-rose-600';
  
  if (score >= 8) {
    tier = 'Excellent';
    tierColor = 'text-emerald-500';
    bgGradient = 'from-emerald-400 to-teal-500';
  } else if (score >= 6) {
    tier = 'Good';
    tierColor = 'text-blue-500';
    bgGradient = 'from-blue-400 to-indigo-500';
  } else if (score >= 4) {
    tier = 'Fair';
    tierColor = 'text-amber-500';
    bgGradient = 'from-amber-400 to-orange-500';
  }

  // Animation variants
  const containerVars = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: { staggerChildren: 0.1 }
    }
  };

  const itemVars = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0 }
  };

  return (
    <div className="flex-1 flex flex-col min-h-0 bg-[#f4f5f7]">
      <Header title="Financial Health Score" />
      
      <div className="p-6 md:p-10 space-y-8 overflow-y-auto h-[calc(100vh-64px)]">
        
        {/* Top Hero Section */}
        <motion.div 
          className="relative bg-white rounded-3xl p-8 border border-[#e2e8f0] overflow-hidden shadow-sm"
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
        >
          <div className="absolute top-0 right-0 p-12 opacity-5 pointer-events-none">
            <Trophy className="w-64 h-64" />
          </div>

          <div className="flex flex-col md:flex-row items-center justify-between gap-10 relative z-10">
            <div className="flex-1 text-center md:text-left space-y-4">
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-100 border border-slate-200">
                <Target className="w-4 h-4 text-brand-600" />
                <span className="text-xs font-bold text-slate-600 uppercase tracking-wider">Your Goal: Reach 10/10</span>
              </div>
              <h2 className="text-3xl md:text-4xl font-bold text-slate-800 tracking-tight">
                Your Financial Health is <span className={tierColor}>{tier}</span>
              </h2>
              <p className="text-slate-500 max-w-lg leading-relaxed font-medium">
                Your health score is calculated based on your savings rate, budget adherence, and spending habits. Improve your habits to level up!
              </p>
            </div>

            <div className="shrink-0 relative">
              {/* Circular Progress */}
              <div className="w-48 h-48 relative flex items-center justify-center">
                <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
                  {/* Background track */}
                  <circle 
                    cx="50" cy="50" r="45" 
                    fill="transparent" 
                    stroke="#f1f5f9" 
                    strokeWidth="10" 
                  />
                  {/* Progress arc */}
                  <motion.circle 
                    cx="50" cy="50" r="45" 
                    fill="transparent" 
                    stroke="url(#gradient)" 
                    strokeWidth="10"
                    strokeDasharray="283"
                    initial={{ strokeDashoffset: 283 }}
                    animate={{ strokeDashoffset: 283 - (283 * score) / 10 }}
                    transition={{ duration: 1.5, ease: "easeOut" }}
                    strokeLinecap="round"
                  />
                  <defs>
                    <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="0%">
                      <stop offset="0%" stopColor={score >= 8 ? '#34d399' : score >= 6 ? '#60a5fa' : score >= 4 ? '#fbbf24' : '#f87171'} />
                      <stop offset="100%" stopColor={score >= 8 ? '#10b981' : score >= 6 ? '#3b82f6' : score >= 4 ? '#f59e0b' : '#ef4444'} />
                    </linearGradient>
                  </defs>
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <span className="text-5xl font-black text-slate-800 tracking-tighter">{score.toFixed(1)}</span>
                  <span className="text-sm font-bold text-slate-400 uppercase tracking-widest mt-1">/ 10</span>
                </div>
              </div>
            </div>
          </div>
        </motion.div>

        {/* Breakdown Section */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <motion.div 
            variants={containerVars}
            initial="hidden"
            animate="show"
            className="space-y-4"
          >
            <h3 className="text-sm font-bold text-slate-800 uppercase tracking-widest mb-4 flex items-center gap-2">
              <Activity className="w-4 h-4 text-brand-600" />
              Score Breakdown
            </h3>
            
            {factors.map((factor, idx) => (
              <motion.div 
                key={idx}
                variants={itemVars}
                className={cn(
                  "p-5 rounded-2xl border flex items-start gap-4 transition-all hover:shadow-md",
                  factor.effect === 'positive' ? "bg-emerald-50/50 border-emerald-100" :
                  factor.effect === 'negative' ? "bg-red-50/50 border-red-100" :
                  "bg-amber-50/50 border-amber-100"
                )}
              >
                <div className={cn(
                  "p-2 rounded-xl shrink-0 mt-0.5",
                  factor.effect === 'positive' ? "bg-emerald-100 text-emerald-600" :
                  factor.effect === 'negative' ? "bg-red-100 text-red-600" :
                  "bg-amber-100 text-amber-600"
                )}>
                  {factor.effect === 'positive' ? <TrendingUp className="w-5 h-5" /> : 
                   factor.effect === 'negative' ? <TrendingDown className="w-5 h-5" /> : 
                   <AlertCircle className="w-5 h-5" />}
                </div>
                <div>
                  <h4 className="text-sm font-bold text-slate-800 mb-1">{factor.name}</h4>
                  <p className="text-xs text-slate-600 font-medium leading-relaxed">{factor.description}</p>
                </div>
              </motion.div>
            ))}
          </motion.div>

          <motion.div 
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            className="bg-[#1e293b] rounded-3xl p-8 text-white flex flex-col justify-between"
          >
            <div>
              <div className="w-12 h-12 bg-white/10 rounded-2xl flex items-center justify-center mb-6">
                <HeartPulse className="w-6 h-6 text-brand-400" />
              </div>
              <h3 className="text-xl font-bold mb-3">How to reach a perfect 10?</h3>
              <ul className="space-y-4 mb-8">
                <li className="flex items-start gap-3">
                  <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
                  <span className="text-sm text-slate-300">Maintain a savings rate of 20% or higher every month.</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
                  <span className="text-sm text-slate-300">Keep your overall budget utilization below 80%.</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
                  <span className="text-sm text-slate-300">Ensure you never exceed the limit on any individual category budget.</span>
                </li>
              </ul>
            </div>
            
            <div className="bg-white/5 border border-white/10 p-5 rounded-2xl">
              <p className="text-xs font-bold text-brand-300 uppercase tracking-wider mb-2">Pro Tip</p>
              <p className="text-sm text-slate-300 leading-relaxed">
                Consistency is key. Even small reductions in unnecessary expenses compound over time and significantly boost your health score.
              </p>
            </div>
          </motion.div>
        </div>

      </div>
    </div>
  );
}
