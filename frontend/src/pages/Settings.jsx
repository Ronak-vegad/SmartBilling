import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { getBudgetStatus, updateBudget, healthCheck } from '../services/api';
import toast from 'react-hot-toast';

export default function Settings() {
    const [budget, setBudget] = useState({ monthly_budget: 0, alert_threshold: 0.8, category_budgets: {} });
    const [budgetStatus, setBudgetStatus] = useState(null);
    const [health, setHealth] = useState(null);

    useEffect(() => {
        getBudgetStatus().then((r) => setBudgetStatus(r.data)).catch(() => { });
        healthCheck().then((r) => setHealth(r.data)).catch(() => setHealth({ status: 'error' }));
    }, []);

    const handleSaveBudget = async () => {
        try {
            await updateBudget(budget);
            toast.success('Budget settings saved!');
            getBudgetStatus().then((r) => setBudgetStatus(r.data));
        } catch {
            toast.error('Failed to save budget');
        }
    };

    return (
        <div className="page-container">
            <h1 className="page-title">Settings</h1>
            <p className="page-subtitle">Configure your Smart Bill Analyzer</p>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Budget Settings */}
                <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="glass-card p-6">
                    <h2 className="text-lg font-semibold mb-4">💰 Budget Settings</h2>
                    <div className="space-y-4">
                        <div>
                            <label className="text-sm font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>Monthly Budget (₹)</label>
                            <input type="number" className="input-field" value={budget.monthly_budget}
                                onChange={(e) => setBudget({ ...budget, monthly_budget: parseFloat(e.target.value) || 0 })} />
                        </div>
                        <div>
                            <label className="text-sm font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>
                                Alert Threshold ({(budget.alert_threshold * 100).toFixed(0)}%)
                            </label>
                            <input type="range" min="0.5" max="1" step="0.05" value={budget.alert_threshold}
                                className="w-full mt-1"
                                style={{ accentColor: '#e63946' }}
                                onChange={(e) => setBudget({ ...budget, alert_threshold: parseFloat(e.target.value) })} />
                            <div className="flex justify-between text-xs mt-1" style={{ color: 'var(--text-secondary)' }}>
                                <span>50%</span><span>100%</span>
                            </div>
                        </div>
                        <button className="btn-primary w-full justify-center" onClick={handleSaveBudget}>
                            Save Budget Settings
                        </button>
                    </div>
                </motion.div>

                {/* Budget Status */}
                <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}
                    className="glass-card p-6">
                    <h2 className="text-lg font-semibold mb-4">📊 Budget Status</h2>
                    {budgetStatus ? (
                        <div className="space-y-4">
                            <div className="flex justify-between">
                                <span style={{ color: 'var(--text-secondary)' }}>Budget</span>
                                <span className="font-semibold">₹{budgetStatus.monthly_budget.toLocaleString()}</span>
                            </div>
                            <div className="flex justify-between">
                                <span style={{ color: 'var(--text-secondary)' }}>Spent</span>
                                <span className="font-semibold" style={{ color: 'var(--accent-red)' }}>
                                    ₹{budgetStatus.spent_this_month.toLocaleString()}
                                </span>
                            </div>
                            <div className="flex justify-between">
                                <span style={{ color: 'var(--text-secondary)' }}>Remaining</span>
                                <span className="font-semibold" style={{
                                    color: budgetStatus.remaining > 0 ? 'var(--accent-green)' : 'var(--accent-red)'
                                }}>
                                    ₹{budgetStatus.remaining.toLocaleString()}
                                </span>
                            </div>
                            {/* Progress bar */}
                            <div>
                                <div className="w-full h-3 rounded-full" style={{ background: 'rgba(255,255,255,0.05)' }}>
                                    <div className="h-full rounded-full transition-all duration-500"
                                        style={{
                                            width: `${Math.min(budgetStatus.percentage_used, 100)}%`,
                                            background: budgetStatus.percentage_used > 90
                                                ? 'var(--accent-red)' : budgetStatus.percentage_used > 70
                                                    ? 'var(--accent-amber)' : 'var(--accent-green)',
                                        }} />
                                </div>
                                <p className="text-xs mt-1" style={{ color: 'var(--text-secondary)' }}>
                                    {budgetStatus.percentage_used.toFixed(1)}% used
                                </p>
                            </div>
                            {/* Alerts */}
                            {budgetStatus.alerts?.map((a, i) => (
                                <div key={i} className="p-3 rounded-xl text-sm"
                                    style={{ background: 'rgba(230,57,70,0.08)', border: '1px solid rgba(230,57,70,0.2)' }}>
                                    {a}
                                </div>
                            ))}
                        </div>
                    ) : (
                        <p style={{ color: 'var(--text-secondary)' }}>Loading...</p>
                    )}
                </motion.div>

                {/* System Health */}
                <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}
                    className="glass-card p-6 lg:col-span-2">
                    <h2 className="text-lg font-semibold mb-4">⚙️ System Health</h2>
                    {health ? (
                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                            <div className="p-4 rounded-xl" style={{ background: 'rgba(255,255,255,0.03)' }}>
                                <p className="text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>API Status</p>
                                <div className="flex items-center gap-2">
                                    <div className="w-2.5 h-2.5 rounded-full" style={{
                                        background: health.status === 'healthy' ? 'var(--accent-green)' : 'var(--accent-red)'
                                    }} />
                                    <span className="font-semibold capitalize">{health.status}</span>
                                </div>
                            </div>
                            <div className="p-4 rounded-xl" style={{ background: 'rgba(255,255,255,0.03)' }}>
                                <p className="text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>Ollama LLM</p>
                                <div className="flex items-center gap-2">
                                    <div className="w-2.5 h-2.5 rounded-full" style={{
                                        background: health.ollama === 'connected' ? 'var(--accent-green)' : 'var(--accent-red)'
                                    }} />
                                    <span className="font-semibold capitalize">{health.ollama}</span>
                                </div>
                            </div>
                            <div className="p-4 rounded-xl" style={{ background: 'rgba(255,255,255,0.03)' }}>
                                <p className="text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>FAISS Index</p>
                                <span className="font-semibold">{health.faiss?.total_vectors || 0} vectors</span>
                            </div>
                        </div>
                    ) : (
                        <p style={{ color: 'var(--text-secondary)' }}>Checking system health...</p>
                    )}
                </motion.div>
            </div>
        </div>
    );
}
