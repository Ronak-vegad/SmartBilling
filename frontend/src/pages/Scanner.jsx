import { useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useDropzone } from 'react-dropzone';
import { uploadBill, confirmBill, getCategories, createCategory } from '../services/api';
import toast from 'react-hot-toast';
import { useEffect } from 'react';
import { HiOutlineUpload, HiOutlineCheck, HiOutlineX, HiOutlineRefresh, HiOutlinePlus } from 'react-icons/hi';

export default function Scanner() {
    const [step, setStep] = useState('upload'); // upload | processing | review | done
    const [file, setFile] = useState(null);
    const [preview, setPreview] = useState(null);
    const [ocrResult, setOcrResult] = useState(null);
    const [editData, setEditData] = useState(null);
    const [categories, setCategories] = useState([]);
    const [showNewCategory, setShowNewCategory] = useState(false);
    const [newCatName, setNewCatName] = useState('');
    const [newCatIcon, setNewCatIcon] = useState('📄');

    const loadCategories = () => {
        getCategories().then((r) => setCategories(r.data)).catch(() => { });
    };

    useEffect(loadCategories, []);

    const onDrop = useCallback(async (acceptedFiles) => {
        const f = acceptedFiles[0];
        if (!f) return;
        setFile(f);
        setPreview(URL.createObjectURL(f));
        setStep('processing');

        try {
            const res = await uploadBill(f);
            setOcrResult(res.data);
            setEditData({
                ...res.data.extracted_data,
                raw_ocr_text: res.data.raw_ocr_text,
                ai_structured: res.data.extracted_data,
                ai_warnings: res.data.warnings,
                pdf_path: res.data.pdf_path,
                category_id: null,
            });
            setStep('review');
        } catch (e) {
            toast.error('Processing failed: ' + (e.response?.data?.detail || e.message));
            setStep('upload');
        }
    }, []);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: { 'image/*': ['.jpeg', '.jpg', '.png', '.webp', '.tiff'], 'application/pdf': ['.pdf'] },
        maxFiles: 1,
        maxSize: 20 * 1024 * 1024,
    });

    const handleCreateCategory = async () => {
        if (!newCatName.trim()) return toast.error('Category name is required');
        try {
            const res = await createCategory({ name: newCatName, icon: newCatIcon, color: '#e63946' });
            toast.success('Category created!');
            loadCategories();
            // Auto-select the new category
            if (editData) {
                setEditData({ ...editData, category_id: res.data.id });
            }
            setShowNewCategory(false);
            setNewCatName('');
            setNewCatIcon('📄');
        } catch (e) {
            toast.error(e.response?.data?.detail || 'Failed to create category');
        }
    };

    const handleConfirm = async () => {
        if (!editData.category_id) {
            toast.error('Please select a category before saving');
            return;
        }

        try {
            const paymentMethod = editData.payment_method && editData.payment_method !== 'null'
                ? editData.payment_method : null;

            const aiWarnings = Array.isArray(editData.ai_warnings)
                ? editData.ai_warnings.map(w => typeof w === 'string' ? w : JSON.stringify(w))
                : [];

            const payload = {
                store_name: editData.store_name || null,
                store_address: editData.store_address || null,
                bill_date: editData.date || null,
                bill_time: editData.time || null,
                payment_method: paymentMethod,
                subtotal: parseFloat(editData.subtotal) || 0,
                tax_amount: parseFloat(editData.tax_amount) || 0,
                discount: parseFloat(editData.discount) || 0,
                total_amount: parseFloat(editData.total_amount) || 0,
                gst_breakdown: editData.gst_breakdown,
                category_id: editData.category_id ? parseInt(editData.category_id) : null,
                items: (editData.items || []).map((item) => ({
                    item_name: item.item_name || 'Unknown Item',
                    quantity: parseFloat(item.quantity) || 1,
                    unit_price: parseFloat(item.unit_price) || 0,
                    total_price: parseFloat(item.total_price) || 0,
                    category_tag: item.category_tag || null,
                    brand: item.brand || null,
                })),
                raw_ocr_text: editData.raw_ocr_text || null,
                ai_structured: editData.ai_structured || null,
                ai_warnings: aiWarnings,
                pdf_path: editData.pdf_path || null,
            };

            await confirmBill(payload);
            toast.success('Bill saved successfully!');
            setStep('done');
        } catch (e) {
            let errorMsg = 'Unknown error';
            const detail = e.response?.data?.detail;
            if (typeof detail === 'string') {
                errorMsg = detail;
            } else if (Array.isArray(detail)) {
                errorMsg = detail.map(d => d.msg || JSON.stringify(d)).join('; ');
            } else if (detail) {
                errorMsg = JSON.stringify(detail);
            } else {
                errorMsg = e.message;
            }
            toast.error('Failed to save: ' + errorMsg);
        }
    };

    const handleReset = () => {
        setStep('upload');
        setFile(null);
        setPreview(null);
        setOcrResult(null);
        setEditData(null);
        setShowNewCategory(false);
    };

    return (
        <div className="page-container">
            <h1 className="page-title">Bill Scanner</h1>
            <p className="page-subtitle">Upload a bill to extract and analyze data with AI</p>

            <AnimatePresence mode="wait">
                {/* STEP 1: Upload */}
                {step === 'upload' && (
                    <motion.div key="upload" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -20 }}>
                        <div {...getRootProps()} className={`drop-zone ${isDragActive ? 'active' : ''}`}>
                            <input {...getInputProps()} />
                            <HiOutlineUpload className="text-5xl mx-auto mb-4" style={{ color: 'var(--accent-red)' }} />
                            <p className="text-lg font-semibold mb-2">
                                {isDragActive ? 'Drop your bill here...' : 'Drag & drop your bill'}
                            </p>
                            <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
                                Supports JPEG, PNG, WEBP, TIFF, PDF • Max 20MB
                            </p>
                        </div>
                    </motion.div>
                )}

                {/* STEP 2: Processing */}
                {step === 'processing' && (
                    <motion.div key="processing" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                        className="glass-card p-12 text-center">
                        <div className="ai-spinner mx-auto mb-6" />
                        <h2 className="text-xl font-bold mb-2 gradient-text">AI Processing</h2>
                        <p style={{ color: 'var(--text-secondary)' }}>Running OCR and extracting data...</p>
                        <div className="flex justify-center gap-8 mt-6">
                            <div className="text-center">
                                <div className="w-3 h-3 rounded-full mx-auto mb-2" style={{ background: 'var(--accent-red)', animation: 'pulse 1.5s infinite' }} />
                                <span className="text-xs" style={{ color: 'var(--text-secondary)' }}>OCR</span>
                            </div>
                            <div className="text-center">
                                <div className="w-3 h-3 rounded-full mx-auto mb-2" style={{ background: '#ffffff', animation: 'pulse 1.5s infinite 0.5s' }} />
                                <span className="text-xs" style={{ color: 'var(--text-secondary)' }}>LLM Extract</span>
                            </div>
                            <div className="text-center">
                                <div className="w-3 h-3 rounded-full mx-auto mb-2" style={{ background: 'var(--accent-green)', animation: 'pulse 1.5s infinite 1s' }} />
                                <span className="text-xs" style={{ color: 'var(--text-secondary)' }}>Validate</span>
                            </div>
                        </div>
                    </motion.div>
                )}

                {/* STEP 3: Review */}
                {step === 'review' && editData && (
                    <motion.div key="review" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
                        {/* Warnings */}
                        {ocrResult?.warnings?.length > 0 && (
                            <div className="mb-5 p-4 rounded-xl" style={{ background: 'rgba(240,165,0,0.08)', border: '1px solid rgba(240,165,0,0.2)' }}>
                                <p className="font-semibold text-sm mb-2" style={{ color: 'var(--accent-amber)' }}>⚠️ Warnings</p>
                                {ocrResult.warnings.map((w, i) => (
                                    <p key={i} className="text-[13px] leading-relaxed" style={{ color: 'var(--text-secondary)' }}>• {w}</p>
                                ))}
                            </div>
                        )}

                        {/* ── Category Selection (Prominent) ── */}
                        <div className="glass-card p-5 mb-5">
                            <div className="flex items-center justify-between mb-3">
                                <h2 className="text-base font-bold">
                                    📂 Select Category
                                    {!editData.category_id && (
                                        <span className="text-xs font-normal ml-2" style={{ color: 'var(--accent-red)' }}>Required</span>
                                    )}
                                </h2>
                                <button
                                    onClick={() => setShowNewCategory(!showNewCategory)}
                                    className="text-xs px-3 py-1.5 rounded-lg flex items-center gap-1"
                                    style={{ background: 'rgba(255,255,255,0.06)', color: 'var(--text-secondary)' }}
                                >
                                    <HiOutlinePlus className="text-sm" /> New Category
                                </button>
                            </div>

                            {/* Category Grid */}
                            <div className="flex flex-wrap gap-2">
                                {categories.map((cat) => (
                                    <button
                                        key={cat.id}
                                        onClick={() => setEditData({ ...editData, category_id: cat.id })}
                                        className="px-4 py-2 rounded-xl text-sm font-medium transition-all"
                                        style={{
                                            background: editData.category_id == cat.id
                                                ? 'var(--gradient-primary)' : 'rgba(255,255,255,0.05)',
                                            color: editData.category_id == cat.id ? '#fff' : 'var(--text-primary)',
                                            border: `1px solid ${editData.category_id == cat.id ? 'transparent' : 'var(--border-glass)'}`,
                                        }}
                                    >
                                        {cat.icon} {cat.name}
                                    </button>
                                ))}
                            </div>

                            {/* Inline New Category */}
                            <AnimatePresence>
                                {showNewCategory && (
                                    <motion.div
                                        initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }}
                                        className="overflow-hidden"
                                    >
                                        <div className="flex items-center gap-2 mt-3 pt-3" style={{ borderTop: '1px solid var(--border-glass)' }}>
                                            <input
                                                className="input-field flex-none"
                                                style={{ width: '50px' }}
                                                value={newCatIcon}
                                                onChange={(e) => setNewCatIcon(e.target.value)}
                                                placeholder="📄"
                                            />
                                            <input
                                                className="input-field flex-1"
                                                value={newCatName}
                                                onChange={(e) => setNewCatName(e.target.value)}
                                                placeholder="Category name..."
                                                onKeyDown={(e) => e.key === 'Enter' && handleCreateCategory()}
                                            />
                                            <button className="btn-primary" onClick={handleCreateCategory}>Add</button>
                                        </div>
                                    </motion.div>
                                )}
                            </AnimatePresence>
                        </div>

                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                            {/* Left: Bill Details */}
                            <div className="glass-card p-6">
                                <h2 className="text-base font-bold mb-5">Bill Details</h2>
                                <div className="space-y-4">
                                    <div>
                                        <label className="text-xs font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>Store Name</label>
                                        <input className="input-field" value={editData.store_name || ''}
                                            onChange={(e) => setEditData({ ...editData, store_name: e.target.value })} />
                                    </div>
                                    <div className="grid grid-cols-2 gap-4">
                                        <div>
                                            <label className="text-xs font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>Date</label>
                                            <input type="date" className="input-field" value={editData.date || ''}
                                                onChange={(e) => setEditData({ ...editData, date: e.target.value })} />
                                        </div>
                                        <div>
                                            <label className="text-xs font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>Time</label>
                                            <input type="time" className="input-field" value={editData.time || ''}
                                                onChange={(e) => setEditData({ ...editData, time: e.target.value })} />
                                        </div>
                                    </div>
                                    <div>
                                        <label className="text-xs font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>Payment Method</label>
                                        <input className="input-field" value={editData.payment_method || ''}
                                            onChange={(e) => setEditData({ ...editData, payment_method: e.target.value })} />
                                    </div>
                                    <div className="grid grid-cols-3 gap-4">
                                        <div>
                                            <label className="text-xs font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>Subtotal</label>
                                            <input type="number" className="input-field" value={editData.subtotal || 0}
                                                onChange={(e) => setEditData({ ...editData, subtotal: parseFloat(e.target.value) || 0 })} />
                                        </div>
                                        <div>
                                            <label className="text-xs font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>Tax</label>
                                            <input type="number" className="input-field" value={editData.tax_amount || 0}
                                                onChange={(e) => setEditData({ ...editData, tax_amount: parseFloat(e.target.value) || 0 })} />
                                        </div>
                                        <div>
                                            <label className="text-xs font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>Total</label>
                                            <input type="number" className="input-field font-bold" value={editData.total_amount || 0}
                                                onChange={(e) => setEditData({ ...editData, total_amount: parseFloat(e.target.value) || 0 })} />
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Right: Items */}
                            <div className="glass-card p-6">
                                <h2 className="text-base font-bold mb-5">
                                    Items <span className="text-sm font-normal" style={{ color: 'var(--text-secondary)' }}>({(editData.items || []).length})</span>
                                </h2>
                                <div className="space-y-2 max-h-[400px] overflow-y-auto pr-2">
                                    {(editData.items || []).map((item, idx) => (
                                        <div key={idx} className="flex items-center gap-3 p-3 rounded-xl" style={{ background: 'rgba(255,255,255,0.03)' }}>
                                            <div className="flex-1 min-w-0">
                                                <p className="font-medium text-[14px] truncate">{item.item_name}</p>
                                                {item.brand && <p className="text-xs mt-0.5" style={{ color: 'var(--text-secondary)' }}>{item.brand}</p>}
                                            </div>
                                            <span className="text-xs whitespace-nowrap" style={{ color: 'var(--text-secondary)' }}>×{item.quantity}</span>
                                            <span className="font-semibold text-[14px] whitespace-nowrap" style={{ color: 'var(--accent-red)' }}>₹{item.total_price}</span>
                                        </div>
                                    ))}
                                    {(editData.items || []).length === 0 && (
                                        <p className="text-center py-8 text-sm" style={{ color: 'var(--text-secondary)' }}>No items extracted</p>
                                    )}
                                </div>
                            </div>
                        </div>

                        {/* OCR Raw Text (collapsible) */}
                        <details className="glass-card p-4 mt-5">
                            <summary className="cursor-pointer font-medium text-sm" style={{ color: 'var(--text-secondary)' }}>
                                📝 Raw OCR Text (confidence: {ocrResult?.confidence || 0}%)
                            </summary>
                            <pre className="mt-3 p-4 rounded-xl text-xs whitespace-pre-wrap overflow-x-auto leading-relaxed"
                                style={{ background: 'rgba(0,0,0,0.4)', color: 'var(--text-secondary)' }}>
                                {ocrResult?.raw_ocr_text || 'No text'}
                            </pre>
                        </details>

                        {/* Actions */}
                        <div className="flex gap-3 mt-6 justify-end">
                            <button className="btn-secondary" onClick={handleReset}>
                                <HiOutlineX className="mr-1" /> Discard
                            </button>
                            <button className="btn-primary" onClick={handleConfirm}>
                                <HiOutlineCheck className="mr-1" /> Confirm & Save
                            </button>
                        </div>
                    </motion.div>
                )}

                {/* STEP 4: Done */}
                {step === 'done' && (
                    <motion.div key="done" initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }}
                        className="glass-card p-12 text-center">
                        <div className="text-5xl mb-4">✅</div>
                        <h2 className="text-xl font-bold mb-2">Bill Saved!</h2>
                        <p className="mb-6" style={{ color: 'var(--text-secondary)' }}>
                            Your bill has been processed and saved to the database.
                        </p>
                        <button className="btn-primary" onClick={handleReset}>
                            <HiOutlineRefresh className="mr-1" /> Scan Another Bill
                        </button>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
}
