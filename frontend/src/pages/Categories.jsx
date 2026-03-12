import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { getCategories, createCategory, deleteCategory } from '../services/api';
import toast from 'react-hot-toast';

const container = { hidden: { opacity: 0 }, show: { opacity: 1, transition: { staggerChildren: 0.06 } } };
const item = { hidden: { opacity: 0, scale: 0.95 }, show: { opacity: 1, scale: 1 } };

export default function Categories() {
    const [categories, setCategories] = useState([]);
    const [loading, setLoading] = useState(true);
    const [showModal, setShowModal] = useState(false);
    const [form, setForm] = useState({ name: '', icon: '📄', color: '#e63946' });

    const loadCategories = () => {
        getCategories()
            .then((r) => { setCategories(r.data); setLoading(false); })
            .catch(() => { setLoading(false); });
    };

    useEffect(loadCategories, []);

    const handleCreate = async () => {
        if (!form.name.trim()) return toast.error('Name is required');
        try {
            await createCategory(form);
            toast.success('Category created!');
            setShowModal(false);
            setForm({ name: '', icon: '📄', color: '#e63946' });
            loadCategories();
        } catch (e) {
            toast.error(e.response?.data?.detail || 'Failed to create');
        }
    };

    const handleDelete = async (id, name, isDefault) => {
        if (isDefault) return toast.error('Cannot delete default categories');
        if (!confirm(`Delete category "${name}"?`)) return;
        try {
            await deleteCategory(id);
            toast.success('Category deleted');
            loadCategories();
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
                    <h1 className="page-title">Categories</h1>
                    <p className="page-subtitle mb-0">Organize your bills by type</p>
                </div>
                <button className="btn-primary" onClick={() => setShowModal(true)}>
                    + New Category
                </button>
            </div>

            <motion.div variants={container} initial="hidden" animate="show"
                className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
                {categories.map((cat) => (
                    <motion.div key={cat.id} variants={item} className="glass-card p-5 group relative">
                        <div className="flex items-start justify-between">
                            <div className="w-12 h-12 rounded-xl flex items-center justify-center text-2xl mb-3"
                                style={{ background: `${cat.color}20` }}>
                                {cat.icon}
                            </div>
                            {!cat.is_default && (
                                <button
                                    onClick={() => handleDelete(cat.id, cat.name, cat.is_default)}
                                    className="opacity-0 group-hover:opacity-100 transition-opacity text-xs px-2 py-1 rounded-lg"
                                    style={{ background: 'rgba(230,57,70,0.12)', color: 'var(--accent-red)' }}
                                >
                                    Delete
                                </button>
                            )}
                        </div>
                        <h3 className="font-semibold text-base mb-1">{cat.name}</h3>
                        <div className="flex gap-4 mt-2">
                            <div>
                                <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>Bills</p>
                                <p className="font-semibold" style={{ color: cat.color }}>{cat.bill_count}</p>
                            </div>
                            <div>
                                <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>Spent</p>
                                <p className="font-semibold" style={{ color: cat.color }}>₹{cat.total_spent.toLocaleString()}</p>
                            </div>
                        </div>
                        <div className="absolute bottom-0 left-0 right-0 h-1 rounded-b-2xl" style={{ background: cat.color, opacity: 0.6 }} />
                    </motion.div>
                ))}
            </motion.div>

            {/* Create Modal */}
            {showModal && (
                <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4" onClick={() => setShowModal(false)}>
                    <motion.div
                        initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}
                        className="glass-card p-6 w-full max-w-md" onClick={(e) => e.stopPropagation()}>
                        <h2 className="text-lg font-bold mb-4">New Category</h2>
                        <div className="space-y-4">
                            <input className="input-field" placeholder="Category name" value={form.name}
                                onChange={(e) => setForm({ ...form, name: e.target.value })} />
                            <div className="flex gap-4">
                                <input className="input-field flex-1" placeholder="Icon (emoji)" value={form.icon}
                                    onChange={(e) => setForm({ ...form, icon: e.target.value })} />
                                <input type="color" value={form.color} className="w-12 h-12 rounded-xl cursor-pointer border-0"
                                    onChange={(e) => setForm({ ...form, color: e.target.value })} />
                            </div>
                            <div className="flex gap-3 pt-2">
                                <button className="btn-secondary flex-1" onClick={() => setShowModal(false)}>Cancel</button>
                                <button className="btn-primary flex-1" onClick={handleCreate}>Create</button>
                            </div>
                        </div>
                    </motion.div>
                </div>
            )}
        </div>
    );
}
