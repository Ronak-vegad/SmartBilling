import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
    AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
    XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts';
import {
    getTrends, getCategoryBreakdown, getTopItems,
    getStoreFrequency, getUnusualSpending, getPredictions
} from '../services/api';

const container = { hidden: { opacity: 0 }, show: { opacity: 1, transition: { staggerChildren: 0.08 } } };
const item = { hidden: { opacity: 0, y: 20 }, show: { opacity: 1, y: 0 } };

const CHART_COLORS = ['#e63946', '#ff6b6b', '#ffffff', '#8a8a8a', '#f0a500', '#c0392b', '#4a9eff', '#2ecc71', '#555', '#cc3333'];

const tooltipStyle = {
    contentStyle: { background: '#1a1a1a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px', fontSize: '13px', color: '#f5f5f5' },
};

export default function Analytics() {
    const [trends, setTrends] = useState([]);
    const [catBreakdown, setCatBreakdown] = useState([]);
    const [topItems, setTopItems] = useState([]);
    const [storeFreq, setStoreFreq] = useState([]);
    const [anomalies, setAnomalies] = useState([]);
    const [predictions, setPredictions] = useState([]);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('trends');

    useEffect(() => {
        Promise.all([
            getTrends(12).catch(() => ({ data: [] })),
            getCategoryBreakdown().catch(() => ({ data: [] })),
            getTopItems(15).catch(() => ({ data: [] })),
            getStoreFrequency().catch(() => ({ data: [] })),
            getUnusualSpending().catch(() => ({ data: [] })),
            getPredictions().catch(() => ({ data: [] })),
        ]).then(([tr, cb, ti, sf, an, pr]) => {
            setTrends(tr.data || []);
            setCatBreakdown(cb.data || []);
            setTopItems(ti.data || []);
            setStoreFreq(sf.data || []);
            setAnomalies(an.data || []);
            setPredictions(pr.data || []);
            setLoading(false);
        });
    }, []);

    if (loading) {
        return (
            <div className="page-container flex items-center justify-center min-h-[60vh]">
                <div className="text-center">
                    <div className="ai-spinner mx-auto mb-4" />
                    <p style={{ color: 'var(--text-secondary)' }}>Crunching your data...</p>
                </div>
            </div>
        );
    }

    const tabs = [
        { id: 'trends', label: '📈 Trends' },
        { id: 'categories', label: '🏷️ Categories' },
        { id: 'items', label: '🛒 Top Items' },
        { id: 'stores', label: '🏪 Store Visits' },
        { id: 'anomalies', label: '⚠️ Anomalies' },
        { id: 'predictions', label: '🔮 Predictions' },
    ];

    return (
        <div className="page-container">
            <h1 className="page-title">Analytics</h1>
            <p className="page-subtitle">Deep insights into your spending patterns</p>

            {/* Tabs */}
            <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
                {tabs.map((tab) => (
                    <button key={tab.id} onClick={() => setActiveTab(tab.id)}
                        className={`px-4 py-2 rounded-xl text-sm font-medium whitespace-nowrap transition-all ${activeTab === tab.id ? 'text-white' : ''
                            }`}
                        style={{
                            background: activeTab === tab.id ? 'var(--gradient-primary)' : 'rgba(255,255,255,0.05)',
                            border: `1px solid ${activeTab === tab.id ? 'transparent' : 'var(--border-glass)'}`,
                        }}>
                        {tab.label}
                    </button>
                ))}
            </div>

            <motion.div variants={container} initial="hidden" animate="show">
                {/* Spending Trends */}
                {activeTab === 'trends' && (
                    <motion.div variants={item} className="glass-card p-6">
                        <h2 className="text-lg font-semibold mb-4">Monthly Spending Trends</h2>
                        {trends.length > 0 ? (
                            <ResponsiveContainer width="100%" height={380}>
                                <AreaChart data={trends}>
                                    <defs>
                                        <linearGradient id="aGrad" x1="0" y1="0" x2="0" y2="1">
                                            <stop offset="0%" stopColor="#e63946" stopOpacity={0.25} />
                                            <stop offset="100%" stopColor="#e63946" stopOpacity={0} />
                                        </linearGradient>
                                    </defs>
                                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                                    <XAxis dataKey="month" stroke="#666" fontSize={12} />
                                    <YAxis stroke="#666" fontSize={12} tickFormatter={(v) => `₹${v}`} />
                                    <Tooltip {...tooltipStyle} formatter={(v) => [`₹${v.toLocaleString()}`, 'Spent']} />
                                    <Area type="monotone" dataKey="total" stroke="#e63946" fill="url(#aGrad)" strokeWidth={2} />
                                </AreaChart>
                            </ResponsiveContainer>
                        ) : <EmptyState text="No spending data yet" />}
                    </motion.div>
                )}

                {/* Category Breakdown */}
                {activeTab === 'categories' && (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                        <motion.div variants={item} className="glass-card p-6">
                            <h2 className="text-lg font-semibold mb-4">Spending by Category</h2>
                            {catBreakdown.length > 0 ? (
                                <ResponsiveContainer width="100%" height={350}>
                                    <PieChart>
                                        <Pie data={catBreakdown} cx="50%" cy="50%" innerRadius={80} outerRadius={130}
                                            dataKey="total" nameKey="category" paddingAngle={2}>
                                            {catBreakdown.map((entry, i) => (
                                                <Cell key={i} fill={entry.color || CHART_COLORS[i % CHART_COLORS.length]} />
                                            ))}
                                        </Pie>
                                        <Tooltip {...tooltipStyle} formatter={(v) => `₹${v.toLocaleString()}`} />
                                        <Legend />
                                    </PieChart>
                                </ResponsiveContainer>
                            ) : <EmptyState text="No category data" />}
                        </motion.div>
                        <motion.div variants={item} className="glass-card p-6">
                            <h2 className="text-lg font-semibold mb-4">Category Details</h2>
                            <div className="space-y-3">
                                {catBreakdown.map((cat, i) => (
                                    <div key={i} className="flex items-center gap-3">
                                        <div className="w-2 h-8 rounded-full" style={{ background: cat.color }} />
                                        <div className="flex-1">
                                            <div className="flex justify-between">
                                                <span className="text-sm font-medium">{cat.category}</span>
                                                <span className="text-sm font-semibold">₹{cat.total.toLocaleString()}</span>
                                            </div>
                                            <div className="w-full h-1.5 rounded-full mt-1" style={{ background: 'rgba(255,255,255,0.05)' }}>
                                                <div className="h-full rounded-full" style={{ width: `${cat.percentage}%`, background: cat.color }} />
                                            </div>
                                        </div>
                                        <span className="text-xs" style={{ color: 'var(--text-secondary)' }}>{cat.percentage}%</span>
                                    </div>
                                ))}
                            </div>
                        </motion.div>
                    </div>
                )}

                {/* Top Items */}
                {activeTab === 'items' && (
                    <motion.div variants={item} className="glass-card p-6">
                        <h2 className="text-lg font-semibold mb-4">Most Purchased Items</h2>
                        {topItems.length > 0 ? (
                            <ResponsiveContainer width="100%" height={400}>
                                <BarChart data={topItems.slice(0, 10)} layout="vertical" margin={{ left: 80 }}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                                    <XAxis type="number" stroke="#666" fontSize={12} tickFormatter={(v) => `₹${v}`} />
                                    <YAxis dataKey="item_name" type="category" stroke="#666" fontSize={11} width={80} />
                                    <Tooltip {...tooltipStyle} formatter={(v) => `₹${v.toLocaleString()}`} />
                                    <Bar dataKey="total_spent" fill="#e63946" radius={[0, 6, 6, 0]} />
                                </BarChart>
                            </ResponsiveContainer>
                        ) : <EmptyState text="No item data yet" />}
                    </motion.div>
                )}

                {/* Store Visits */}
                {activeTab === 'stores' && (
                    <motion.div variants={item} className="glass-card overflow-hidden">
                        <div className="p-6 pb-0">
                            <h2 className="text-lg font-semibold mb-4">Store Visit Frequency</h2>
                        </div>
                        {storeFreq.length > 0 ? (
                            <table className="data-table">
                                <thead>
                                    <tr><th>Store</th><th>Visits</th><th>Total Spent</th><th>Avg Bill</th><th>Last Visit</th></tr>
                                </thead>
                                <tbody>
                                    {storeFreq.map((s, i) => (
                                        <tr key={i}>
                                            <td className="font-medium">{s.store_name}</td>
                                            <td>
                                                <span className="badge" style={{ background: 'rgba(230,57,70,0.12)', color: 'var(--accent-red)' }}>
                                                    {s.visit_count}
                                                </span>
                                            </td>
                                            <td className="font-semibold">₹{s.total_spent.toLocaleString()}</td>
                                            <td>₹{s.avg_bill.toLocaleString()}</td>
                                            <td style={{ color: 'var(--text-secondary)' }}>{s.last_visit || '—'}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        ) : <EmptyState text="No store data yet" />}
                    </motion.div>
                )}

                {/* Anomalies */}
                {activeTab === 'anomalies' && (
                    <motion.div variants={item} className="glass-card p-6">
                        <h2 className="text-lg font-semibold mb-4">Unusual Spending Detected</h2>
                        {anomalies.length > 0 ? (
                            <div className="space-y-3">
                                {anomalies.map((a, i) => (
                                    <div key={i} className="flex items-center gap-4 p-4 rounded-xl"
                                        style={{ background: 'rgba(230,57,70,0.06)', border: '1px solid rgba(230,57,70,0.15)' }}>
                                        <span className="text-2xl">⚠️</span>
                                        <div className="flex-1">
                                            <p className="font-medium">{a.store_name}</p>
                                            <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                                                {a.bill_date} · {a.reason}
                                            </p>
                                        </div>
                                        <span className="font-bold text-lg" style={{ color: 'var(--accent-red)' }}>
                                            ₹{a.total_amount.toLocaleString()}
                                        </span>
                                    </div>
                                ))}
                            </div>
                        ) : (
                            <div className="text-center py-12">
                                <span className="text-4xl">✅</span>
                                <p className="mt-3" style={{ color: 'var(--text-secondary)' }}>No unusual spending detected!</p>
                            </div>
                        )}
                    </motion.div>
                )}

                {/* Predictions */}
                {activeTab === 'predictions' && (
                    <motion.div variants={item} className="glass-card p-6">
                        <h2 className="text-lg font-semibold mb-4">Purchase Predictions</h2>
                        {predictions.length > 0 ? (
                            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                                {predictions.map((p, i) => (
                                    <div key={i} className="p-4 rounded-xl" style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid var(--border-glass)' }}>
                                        <p className="font-semibold text-sm mb-3">{p.item_name}</p>
                                        <div className="space-y-2">
                                            <div className="flex justify-between text-xs">
                                                <span style={{ color: 'var(--text-secondary)' }}>Next Purchase</span>
                                                <span style={{ color: 'var(--accent-red)' }}>{p.predicted_next_date || '—'}</span>
                                            </div>
                                            <div className="flex justify-between text-xs">
                                                <span style={{ color: 'var(--text-secondary)' }}>Avg Interval</span>
                                                <span>{p.avg_interval_days} days</span>
                                            </div>
                                            <div className="flex justify-between text-xs">
                                                <span style={{ color: 'var(--text-secondary)' }}>Confidence</span>
                                                <span style={{ color: p.confidence > 0.7 ? 'var(--accent-green)' : 'var(--accent-amber)' }}>
                                                    {(p.confidence * 100).toFixed(0)}%
                                                </span>
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        ) : <EmptyState text="Not enough data for predictions yet. Keep scanning bills!" />}
                    </motion.div>
                )}
            </motion.div>
        </div>
    );
}

function EmptyState({ text }) {
    return (
        <div className="text-center py-12">
            <p style={{ color: 'var(--text-secondary)' }}>{text}</p>
        </div>
    );
}
