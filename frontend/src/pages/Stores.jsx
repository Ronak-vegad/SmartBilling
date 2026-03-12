import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { getStores, createStore, deleteStore, getStoreSuggestions, getCategories } from '../services/api';
import toast from 'react-hot-toast';

export default function Stores() {
    const [stores, setStores] = useState([]);
    const [suggestions, setSuggestions] = useState([]);
    const [categories, setCategories] = useState([]);
    const [loading, setLoading] = useState(true);
    const [showModal, setShowModal] = useState(false);
    const [form, setForm] = useState({ name: '', address: '', category_id: '' });

    const loadStores = () => {
        Promise.all([
            getStores().catch(() => ({ data: [] })),
            getStoreSuggestions().catch(() => ({ data: [] })),
            getCategories().catch(() => ({ data: [] })),
        ]).then(([s, sg, c]) => {
            setStores(s.data);
            setSuggestions(sg.data);
            setCategories(c.data);
            setLoading(false);
        });
    };

    useEffect(loadStores, []);

    const handleCreate = async () => {
        if (!form.name.trim()) return toast.error('Name is required');
        try {
            await createStore({ ...form, category_id: form.category_id ? parseInt(form.category_id) : null });
            toast.success('Store created!');
            setShowModal(false);
            setForm({ name: '', address: '', category_id: '' });
            loadStores();
        } catch (e) {
            toast.error('Failed to create');
        }
    };

    const handleDelete = async (id, name) => {
        if (!confirm(`Delete store "${name}"?`)) return;
        try {
            await deleteStore(id);
            toast.success('Store deleted');
            loadStores();
        } catch (e) {
            toast.error('Failed to delete');
        }
    };

    if (loading) {
        return (
            <div className="page-container flex items-center justify-center min-h-[60vh]">
                <div className="ai-spinner" />
            </div>
        );
    }

    return (
        <div className="page-container">
            <div className="flex items-center justify-between mb-8">
                <div>
                    <h1 className="page-title">Stores</h1>
                    <p className="page-subtitle mb-0">Manage your favorite stores</p>
                </div>
                <button className="btn-primary" onClick={() => setShowModal(true)}>+ Add Store</button>
            </div>

            {/* Store Table */}
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="glass-card overflow-hidden mb-8">
                {stores.length > 0 ? (
                    <table className="data-table">
                        <thead>
                            <tr>
                                <th>Store</th>
                                <th>Category</th>
                                <th>Bills</th>
                                <th>Last Visit</th>
                                <th></th>
                            </tr>
                        </thead>
                        <tbody>
                            {stores.map((store) => (
                                <tr key={store.id}>
                                    <td>
                                        <div>
                                            <p className="font-medium">{store.name}</p>
                                            {store.address && (
                                                <p className="text-xs mt-0.5" style={{ color: 'var(--text-secondary)' }}>{store.address}</p>
                                            )}
                                        </div>
                                    </td>
                                    <td>
                                        <span className="badge" style={{ background: 'rgba(255,255,255,0.06)', color: '#ccc' }}>
                                            {store.category_name || 'Uncategorized'}
                                        </span>
                                    </td>
                                    <td className="font-semibold">{store.bill_count}</td>
                                    <td style={{ color: 'var(--text-secondary)' }}>
                                        {store.last_visit ? new Date(store.last_visit).toLocaleDateString() : '—'}
                                    </td>
                                    <td>
                                        <button onClick={() => handleDelete(store.id, store.name)}
                                            className="text-xs px-3 py-1 rounded-lg" style={{ color: 'var(--accent-red)' }}>
                                            Delete
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                ) : (
                    <p className="text-center py-12" style={{ color: 'var(--text-secondary)' }}>
                        No stores yet. They'll be created automatically when you scan bills!
                    </p>
                )}
            </motion.div>

            {/* Suggestions */}
            {suggestions.length > 0 && (
                <div>
                    <h2 className="text-lg font-semibold mb-4">Suggested Stores</h2>
                    <div className="flex flex-wrap gap-2">
                        {suggestions.map((s, i) => (
                            <button key={i}
                                onClick={() => { setForm({ name: s.name, address: '', category_id: '' }); setShowModal(true); }}
                                className="px-4 py-2 rounded-xl text-sm font-medium transition-all hover:scale-105"
                                style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)' }}>
                                {s.name} <span style={{ color: 'var(--text-secondary)' }}>· {s.category}</span>
                            </button>
                        ))}
                    </div>
                </div>
            )}

            {/* Create Modal */}
            {showModal && (
                <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4" onClick={() => setShowModal(false)}>
                    <motion.div initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}
                        className="glass-card p-6 w-full max-w-md" onClick={(e) => e.stopPropagation()}>
                        <h2 className="text-lg font-bold mb-4">Add Store</h2>
                        <div className="space-y-4">
                            <input className="input-field" placeholder="Store name" value={form.name}
                                onChange={(e) => setForm({ ...form, name: e.target.value })} />
                            <input className="input-field" placeholder="Address (optional)" value={form.address}
                                onChange={(e) => setForm({ ...form, address: e.target.value })} />
                            <select className="input-field" value={form.category_id}
                                onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
                                <option value="">Select category</option>
                                {categories.map((c) => <option key={c.id} value={c.id}>{c.icon} {c.name}</option>)}
                            </select>
                            <div className="flex gap-3 pt-2">
                                <button className="btn-secondary flex-1" onClick={() => setShowModal(false)}>Cancel</button>
                                <button className="btn-primary flex-1" onClick={handleCreate}>Add Store</button>
                            </div>
                        </div>
                    </motion.div>
                </div>
            )}
        </div>
    );
}
