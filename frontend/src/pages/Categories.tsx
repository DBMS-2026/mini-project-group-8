import { Header } from '../components/Header';
import { useEffect, useMemo, useState } from 'react';
import { getCategories, createCategory } from '../lib/api';
import { cn, formatCurrency } from '../lib/utils';
import { ArrowDownLeft, ArrowUpRight, Tag, Plus, X } from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';

export default function Categories() {
  const [categories, setCategories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [newCategoryName, setNewCategoryName] = useState('');
  const [newCategoryType, setNewCategoryType] = useState<'INCOME' | 'EXPENSE'>('EXPENSE');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const refreshCategories = async () => {
    const data = await getCategories();
    setCategories(data);
  };

  const handleAddCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCategoryName.trim()) return;
    setIsSubmitting(true);
    try {
      await createCategory({
        name: newCategoryName,
        transaction_type: newCategoryType
      });
      await refreshCategories();
      setIsAddModalOpen(false);
      setNewCategoryName('');
      setNewCategoryType('EXPENSE');
    } catch (error) {
      console.error('Failed to create category', error);
    } finally {
      setIsSubmitting(false);
    }
  };

  useEffect(() => {
    const fetchData = async () => {
      try {
        await refreshCategories();
      } catch (error) {
        console.error('Failed to fetch categories', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const sortedCategories = useMemo(() => {
    return [...categories].sort((a, b) => {
      const aType = String(a.transaction_type);
      const bType = String(b.transaction_type);
      if (aType !== bType) return aType.localeCompare(bType);
      return String(a.name).localeCompare(String(b.name));
    });
  }, [categories]);

  if (loading) {
    return <div className="p-8 text-center text-slate-500 font-bold">Loading categories...</div>;
  }

  return (
    <div className="flex-1 flex flex-col min-h-0 bg-[#f4f5f7]">
      <Header title="Categories" />

      <div className="p-6 h-[calc(100vh-64px)] overflow-y-auto max-w-5xl mx-auto w-full pb-12">
        <div className="flex items-center justify-between mb-5">
          <div>
            <h3 className="text-[13px] font-bold text-[#1e293b]">Manage Categories</h3>
            <p className="text-[11px] text-slate-500 font-medium">Create income or expense categories.</p>
          </div>
          <button
            onClick={() => setIsAddModalOpen(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-[#6366f1] hover:bg-[#4f46e5] text-white rounded-lg text-[11px] font-bold transition-colors shadow-sm"
          >
            <Plus className="w-3.5 h-3.5" />
            New Category
          </button>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-white rounded-xl border border-[#e2e8f0] overflow-hidden"
        >
          <div className="px-5 py-4 border-b border-[#e2e8f0] flex items-center justify-between">
            <div>
              <h3 className="text-[13px] font-bold text-[#1e293b]">All Categories</h3>
              <p className="text-[11px] text-slate-500 font-medium">{sortedCategories.length} total</p>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead className="bg-[#f8fafc] border-b border-[#e2e8f0]">
                <tr>
                  <th className="px-5 py-3 text-[10px] font-bold text-slate-500 uppercase tracking-widest">Type</th>
                  <th className="px-5 py-3 text-[10px] font-bold text-slate-500 uppercase tracking-widest">Name</th>
                  <th className="px-5 py-3 text-[10px] font-bold text-slate-500 uppercase tracking-widest text-right">
                    Monthly Limit
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#e2e8f0]">
                {sortedCategories.map((cat) => {
                  const isIncome = String(cat.transaction_type).toUpperCase() === 'INCOME';
                  const Icon = isIncome ? ArrowDownLeft : ArrowUpRight;
                  const limit = cat.monthly_budget_limit;

                  return (
                    <tr key={cat.id} className="hover:bg-slate-50 transition-colors">
                      <td className="px-5 py-3">
                        <div
                          className={cn(
                            "inline-flex items-center gap-2 px-2 py-1 rounded-lg border text-[10px] font-bold uppercase tracking-widest",
                            isIncome
                              ? "bg-emerald-50 text-emerald-700 border-emerald-100"
                              : "bg-slate-50 text-slate-600 border-slate-100"
                          )}
                        >
                          <Icon className="w-3.5 h-3.5" />
                          <span>{isIncome ? 'Income' : 'Expense'}</span>
                        </div>
                      </td>
                      <td className="px-5 py-3">
                        <div className="flex items-center gap-3">
                          <div className="w-7 h-7 rounded flex items-center justify-center shrink-0 border border-[#e2e8f0] bg-white text-slate-400">
                            <Tag className="w-3.5 h-3.5" />
                          </div>
                          <p className="text-[13px] font-bold text-[#1e293b] leading-tight">{cat.name}</p>
                        </div>
                      </td>
                      <td className="px-5 py-3 text-right text-[13px] font-bold font-mono text-[#1e293b]">
                        {typeof limit === 'number' ? formatCurrency(limit) : '-'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </motion.div>
      <AnimatePresence>
        {isAddModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center px-4">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 bg-slate-900/20 backdrop-blur-sm"
              onClick={() => setIsAddModalOpen(false)}
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 10 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 10 }}
              className="relative w-full max-w-md bg-white rounded-2xl shadow-xl border border-slate-100 overflow-hidden"
            >
              <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
                <h3 className="text-[13px] font-bold text-slate-800">Add New Category</h3>
                <button
                  onClick={() => setIsAddModalOpen(false)}
                  className="w-7 h-7 rounded-full flex items-center justify-center hover:bg-slate-200 text-slate-500 transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <form onSubmit={handleAddCategory} className="p-5">
                <div className="space-y-4">
                  <div>
                    <label className="block text-[11px] font-bold text-slate-700 uppercase tracking-wider mb-1.5">
                      Category Name
                    </label>
                    <input
                      type="text"
                      required
                      value={newCategoryName}
                      onChange={(e) => setNewCategoryName(e.target.value)}
                      placeholder="e.g. Groceries"
                      className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-[13px] text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-[#6366f1]/20 focus:border-[#6366f1] transition-all"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-[11px] font-bold text-slate-700 uppercase tracking-wider mb-1.5">
                      Type
                    </label>
                    <div className="grid grid-cols-2 gap-2">
                      <button
                        type="button"
                        onClick={() => setNewCategoryType('EXPENSE')}
                        className={cn(
                          "px-3 py-2 rounded-xl text-[12px] font-bold transition-all border flex items-center justify-center gap-2",
                          newCategoryType === 'EXPENSE'
                            ? "bg-slate-800 text-white border-slate-800"
                            : "bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100"
                        )}
                      >
                        <ArrowUpRight className="w-3.5 h-3.5" />
                        Expense
                      </button>
                      <button
                        type="button"
                        onClick={() => setNewCategoryType('INCOME')}
                        className={cn(
                          "px-3 py-2 rounded-xl text-[12px] font-bold transition-all border flex items-center justify-center gap-2",
                          newCategoryType === 'INCOME'
                            ? "bg-emerald-600 text-white border-emerald-600"
                            : "bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100"
                        )}
                      >
                        <ArrowDownLeft className="w-3.5 h-3.5" />
                        Income
                      </button>
                    </div>
                  </div>


                </div>

                <div className="mt-6 flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setIsAddModalOpen(false)}
                    className="px-4 py-2 text-[12px] font-bold text-slate-600 hover:bg-slate-100 rounded-xl transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={isSubmitting || !newCategoryName.trim()}
                    className="px-4 py-2 bg-[#6366f1] hover:bg-[#4f46e5] text-white text-[12px] font-bold rounded-xl transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                  >
                    {isSubmitting ? 'Saving...' : 'Save Category'}
                  </button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
      </div>
    </div>
  );
}
