import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import { HiOutlineMenu } from 'react-icons/hi';

export default function Layout() {
    const [sidebarOpen, setSidebarOpen] = useState(false);

    return (
        <div className="flex min-h-screen">
            <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

            <div className="main-content flex-1">
                {/* Mobile header */}
                <header className="md:hidden flex items-center gap-4 p-4 border-b" style={{ borderColor: 'var(--border-glass)' }}>
                    <button
                        onClick={() => setSidebarOpen(true)}
                        className="p-2 rounded-lg"
                        style={{ background: 'var(--bg-glass)' }}
                    >
                        <HiOutlineMenu className="text-xl" />
                    </button>
                    <h1 className="text-lg font-bold gradient-text">SmartBill</h1>
                </header>

                {/* Page content */}
                <main>
                    <Outlet />
                </main>
            </div>
        </div>
    );
}
