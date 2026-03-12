import { NavLink, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
    HiOutlineHome,
    HiOutlineTag,
    HiOutlineOfficeBuilding,
    HiOutlineCamera,
    HiOutlineChartBar,
    HiOutlineSearch,
    HiOutlineCog,
} from 'react-icons/hi';

const navItems = [
    { path: '/', icon: HiOutlineHome, label: 'Dashboard' },
    { path: '/categories', icon: HiOutlineTag, label: 'Categories' },
    { path: '/stores', icon: HiOutlineOfficeBuilding, label: 'Stores' },
    { path: '/scanner', icon: HiOutlineCamera, label: 'Bill Scanner' },
    { path: '/analytics', icon: HiOutlineChartBar, label: 'Analytics' },
    { path: '/search', icon: HiOutlineSearch, label: 'Search' },
    { path: '/settings', icon: HiOutlineCog, label: 'Settings' },
];

export default function Sidebar({ isOpen, onClose }) {
    const location = useLocation();

    return (
        <>
            {/* Mobile overlay */}
            {isOpen && (
                <div
                    className="fixed inset-0 bg-black/50 z-40 md:hidden"
                    onClick={onClose}
                />
            )}

            <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
                {/* Logo */}
                <div className="mb-8 px-2">
                    <div className="flex items-center gap-3">
                        <div
                            className="w-10 h-10 rounded-xl flex items-center justify-center text-lg"
                            style={{ background: 'var(--gradient-primary)' }}
                        >
                            💰
                        </div>
                        <div>
                            <h1 className="text-base font-bold" style={{ color: 'var(--text-primary)' }}>
                                SmartBill
                            </h1>
                            <p className="text-[11px]" style={{ color: 'var(--text-secondary)' }}>
                                AI Expense Intelligence
                            </p>
                        </div>
                    </div>
                </div>

                {/* Navigation */}
                <nav className="flex flex-col gap-1 flex-1">
                    {navItems.map((item) => (
                        <NavLink
                            key={item.path}
                            to={item.path}
                            onClick={onClose}
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? 'active' : ''}`
                            }
                        >
                            <item.icon className="text-lg" />
                            <span>{item.label}</span>
                            {location.pathname === item.path && (
                                <motion.div
                                    layoutId="sidebar-indicator"
                                    className="absolute left-0 w-[3px] h-6 rounded-r-full"
                                    style={{ background: 'var(--accent-red)' }}
                                    transition={{ type: 'spring', stiffness: 300, damping: 30 }}
                                />
                            )}
                        </NavLink>
                    ))}
                </nav>

                {/* Footer */}
                <div className="mt-auto pt-4 border-t" style={{ borderColor: 'var(--border-glass)' }}>
                    <p className="text-[11px] px-4" style={{ color: 'var(--text-secondary)' }}>
                        Powered by AI • v1.0.0
                    </p>
                </div>
            </aside>
        </>
    );
}
