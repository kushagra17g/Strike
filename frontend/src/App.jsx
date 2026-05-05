import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Dashboard from './components/Dashboard';
import ActiveScan from './components/ActiveScan';
import Triage from './components/Triage';
import { ShieldAlert } from 'lucide-react';

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-slate-900 text-slate-200 font-sans flex flex-col">
        {/* Navbar */}
        <nav className="border-b border-slate-700 bg-slate-800 p-4 shadow-lg flex items-center justify-between">
            <div className="flex items-center space-x-3 text-emerald-400">
                <ShieldAlert className="w-8 h-8" />
                <h1 className="text-2xl font-black tracking-tight">AUTOSTRIKE</h1>
            </div>
            <div className="text-sm font-semibold text-slate-400">V1.0</div>
        </nav>
        
        {/* Main Content */}
        <main className="flex-grow p-8 max-w-7xl w-full mx-auto">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/scan/:scanId" element={<ActiveScan />} />
            <Route path="/triage/:scanId" element={<Triage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
export default App;
