import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import {
    AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts';
import {
    HiOutlineCurrencyRupee, HiOutlineDocumentText,
    HiOutlineShoppingCart, HiOutlineTrendingUp, HiOutlineTrendingDown,
    HiOutlineTrash
} from 'react-icons/hi';
import { getOverview, getTrends, getBills, deleteBill } from '../services/api';
import toast from 'react-hot-toast';

const container = {
    hidden: { opacity: 0 },
    show: { opacity: 1, transition: { staggerChildren: 0.08 } }
};
const item = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0, transition: { duration: 0.4 } }
};

export default function Dashboard() {
    const [overview, setOverview] = useState(null);
    const [trends, setTrends] = useState([]);
    const [recentBills, setRecentBills] = useState([]);
    const [loading, setLoading] = useState(true);

    const loadData = () => {
        Promise.all([
            getOverview().catch(() => ({ data: null })),
            getTrends(6).catch(() => ({ data: [] })),
            getBills({ page: 1, page_size: 5 }).catch(() => ({ data: { bills: [] } })),
        ]).then(([ov, tr, bl]) => {
            setOverview(ov.data);
            setTrends(tr.data || []);
            setRecentBills(bl.data?.bills || []);
            setLoading(false);
        });
    };

    useEffect(() => { loadData(); }, []);

    const handleDeleteBill = async (id, storeName) => {
        if (!confirm(`Delete bill from "${storeName || 'Unknown'}"?`)) return;
        try {
            await deleteBill(id);
            toast.success('Bill deleted');
            loadData();
        } catch {
            toast.error('Failed to delete bill');
        }
    };

    if (loading) {
        return (
            <div className="page-container flex items-center justify-center min-h-[60vh]">
                <div className="text-center">
                    <div className="ai-spinner mx-auto mb-4" />
                    <p style={{ color: 'var(--text-secondary)' }}>Loading dashboard...</p>
                </div>
            </div>
        );
    }

    const stats = overview || {};

    const statCards = [
        { label: 'Total Spent', value: `₹${(stats.total_spent || 0).toLocaleString()}`, icon: HiOutlineCurrencyRupee, color: 'var(--accent-red)' },
        { label: 'Bills Scanned', value: stats.total_bills || 0, icon: HiOutlineDocumentText, color: '#ffffff' },
        { label: 'Items Tracked', value: stats.total_items || 0, icon: HiOutlineShoppingCart, color: 'var(--text-secondary)' },
        {
            label: 'Month Change',
            value: `${stats.month_over_month_change > 0 ? '+' : ''}${(stats.month_over_month_change || 0).toFixed(1)}%`,
            icon: stats.month_over_month_change >= 0 ? HiOutlineTrendingUp : HiOutlineTrendingDown,
            color: stats.month_over_month_change >= 0 ? 'var(--accent-red)' : 'var(--accent-green)',
        },
    ];

    return (
        <div className="page-container">
            <motion.div variants={container} initial="hidden" animate="show">
                <motion.div variants={item}>
                    <h1 className="page-title">Dashboard</h1>
                    <p className="page-subtitle">Your expense intelligence at a glance</p>
                </motion.div>

                {/* Stat Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 mb-8">
                    {statCards.map((s, i) => (
                        <motion.div key={i} variants={item} className="glass-card stat-card">
                            <div className="flex items-center justify-between">
                                <span className="stat-label">{s.label}</span>
                                <s.icon className="text-xl" style={{ color: s.color }} />
                            </div>
                            <span className="stat-value" style={{ color: s.color }}>{s.value}</span>
                        </motion.div>
                    ))}
                </div>

                {/* Trend Chart — only shown when there is trend data */}
                {trends.length > 0 && (
                    <motion.div variants={item} className="glass-card p-6 mb-8">
                        <h2 className="text-lg font-semibold mb-4">Spending Trends</h2>
                        <ResponsiveContainer width="100%" height={280}>
                            <AreaChart data={trends}>
                                <defs>
                                    <linearGradient id="trendGrad" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor="#e63946" stopOpacity={0.25} />
                                        <stop offset="100%" stopColor="#e63946" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                                <XAxis dataKey="month" stroke="#666" fontSize={12} />
                                <YAxis stroke="#666" fontSize={12} tickFormatter={(v) => `₹${v}`} />
                                <Tooltip
                                    contentStyle={{
                                        background: '#1a1a1a', border: '1px solid rgba(255,255,255,0.1)',
                                        borderRadius: '12px', fontSize: '13px', color: '#f5f5f5',
                                    }}
                                    formatter={(v) => [`₹${v.toLocaleString()}`, 'Spent']}
                                />
                                <Area type="monotone" dataKey="total" stroke="#e63946" fill="url(#trendGrad)" strokeWidth={2} />
                            </AreaChart>
                        </ResponsiveContainer>
                    </motion.div>
                )}

                {/* Quick Actions + Recent Bills */}
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
                    <motion.div variants={item} className="glass-card p-6">
                        <h2 className="text-lg font-semibold mb-4">Quick Actions</h2>
                        <div className="flex flex-col gap-3">
                            <Link to="/scanner" className="btn-primary text-center justify-center">
                                📸 Scan New Bill
                            </Link>
                            <Link to="/analytics" className="btn-secondary text-center">
                                📊 View Analytics
                            </Link>
                            <Link to="/search" className="btn-secondary text-center">
                                🔍 Search Bills
                            </Link>
                        </div>
                    </motion.div>

                    <motion.div variants={item} className="glass-card p-6 lg:col-span-2">
                        <div className="flex items-center justify-between mb-4">
                            <h2 className="text-lg font-semibold">Recent Bills</h2>
                            <Link to="/scanner" className="text-sm" style={{ color: 'var(--accent-red)' }}>View all →</Link>
                        </div>
                        {recentBills.length > 0 ? (
                            <div className="space-y-2">
                                {recentBills.map((bill) => (
                                    <div key={bill.id} className="flex items-center justify-between p-3 rounded-xl group"
                                        style={{ background: 'rgba(255,255,255,0.03)' }}>
                                        <div className="flex-1 min-w-0">
                                            <p className="font-medium text-[14px]">{bill.store_name || 'Unknown Store'}</p>
                                            <div className="flex items-center gap-2 mt-0.5">
                                                <span className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                                                    {bill.bill_date || 'No date'}
                                                </span>
                                                {bill.category_name && (
                                                    <span className="text-xs px-2 py-0.5 rounded-md"
                                                        style={{ background: 'rgba(255,255,255,0.06)', color: 'var(--text-secondary)' }}>
                                                        {bill.category_name}
                                                    </span>
                                                )}
                                            </div>
                                        </div>
                                        <div className="flex items-center gap-3">
                                            <span className="font-semibold text-[15px]" style={{ color: 'var(--accent-red)' }}>
                                                ₹{(bill.total_amount || 0).toLocaleString()}
                                            </span>
                                            <button
                                                onClick={() => handleDeleteBill(bill.id, bill.store_name)}
                                                className="opacity-0 group-hover:opacity-100 transition-opacity p-1.5 rounded-lg"
                                                style={{ color: '#888' }}
                                                title="Delete bill"
                                            >
                                                <HiOutlineTrash className="text-base" />
                                            </button>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        ) : (
                            <p className="text-center py-8" style={{ color: 'var(--text-secondary)' }}>
                                No bills yet. Start by scanning your first bill!
                            </p>
                        )}
                    </motion.div>
                </div>
            </motion.div>
        </div>
    );
}
