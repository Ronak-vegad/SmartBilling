import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { semanticSearch } from '../services/api';
import { HiOutlineSearch, HiOutlineLightningBolt } from 'react-icons/hi';

const SAMPLE_QUERIES = [
    "When did I buy Basmati rice last?",
    "Show all electricity bills above 2000 rupees",
    "How much did I spend on milk in January?",
    "My biggest grocery bill this month",
    "DMart purchases last week",
    "All pharmacy bills",
];

export default function Search() {
    const [query, setQuery] = useState('');
    const [results, setResults] = useState(null);
    const [loading, setLoading] = useState(false);

    const handleSearch = async (searchQuery) => {
        const q = searchQuery || query;
        if (!q.trim()) return;
        setLoading(true);

        try {
            const res = await semanticSearch(q);
            setResults(res.data);
        } catch {
            setResults([]);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="page-container">
            <h1 className="page-title">Smart Search</h1>
            <p className="page-subtitle">Ask anything about your bills using natural language</p>

            {/* Search Bar */}
            <div className="glass-card p-2 mb-6 flex items-center gap-2">
                <HiOutlineSearch className="text-xl ml-3" style={{ color: 'var(--text-secondary)' }} />
                <input
                    className="flex-1 bg-transparent border-0 outline-none py-3 px-2 text-base"
                    style={{ color: 'var(--text-primary)' }}
                    placeholder="Ask about your expenses..."
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                />
                <button className="btn-primary" onClick={() => handleSearch()} disabled={loading}>
                    {loading ? <div className="ai-spinner" style={{ width: '20px', height: '20px', borderWidth: '2px' }} /> : 'Search'}
                </button>
            </div>

            {/* Quick Queries */}
            {!results && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                    <div className="flex items-center gap-2 mb-3">
                        <HiOutlineLightningBolt style={{ color: 'var(--accent-amber)' }} />
                        <span className="text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Try these examples</span>
                    </div>
                    <div className="flex flex-wrap gap-2">
                        {SAMPLE_QUERIES.map((sq, i) => (
                            <button key={i}
                                onClick={() => { setQuery(sq); handleSearch(sq); }}
                                className="px-4 py-2 rounded-xl text-sm transition-all hover:scale-105"
                                style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)' }}>
                                {sq}
                            </button>
                        ))}
                    </div>
                </motion.div>
            )}

            {/* Results */}
            <AnimatePresence>
                {results !== null && (
                    <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="mt-6">
                        <div className="flex items-center justify-between mb-4">
                            <h2 className="text-lg font-semibold">
                                Results <span className="text-sm font-normal" style={{ color: 'var(--text-secondary)' }}>({results.length})</span>
                            </h2>
                            <button className="text-sm" style={{ color: 'var(--accent-red)' }}
                                onClick={() => { setResults(null); setQuery(''); }}>
                                Clear
                            </button>
                        </div>

                        {results.length > 0 ? (
                            <div className="space-y-3">
                                {results.map((r, i) => (
                                    <motion.div key={i} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }}
                                        transition={{ delay: i * 0.05 }}
                                        className="glass-card p-5 flex items-center gap-4">
                                        <div className="w-10 h-10 rounded-xl flex items-center justify-center text-lg"
                                            style={{ background: 'rgba(230,57,70,0.1)' }}>
                                            📄
                                        </div>
                                        <div className="flex-1 min-w-0">
                                            <p className="font-medium">{r.store_name || 'Unknown Store'}</p>
                                            <p className="text-xs truncate" style={{ color: 'var(--text-secondary)' }}>
                                                {r.bill_date || 'No date'} · {r.matched_text || 'No items'}
                                            </p>
                                        </div>
                                        <div className="text-right">
                                            <p className="font-bold" style={{ color: 'var(--accent-red)' }}>₹{r.total_amount.toLocaleString()}</p>
                                            <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                                                {(r.relevance_score * 100).toFixed(0)}% match
                                            </p>
                                        </div>
                                    </motion.div>
                                ))}
                            </div>
                        ) : (
                            <div className="glass-card p-12 text-center">
                                <span className="text-4xl mb-3 block">🔍</span>
                                <p style={{ color: 'var(--text-secondary)' }}>No matching bills found. Try a different query!</p>
                            </div>
                        )}
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
}
