import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { AlertTriangle, CheckCircle, TerminalSquare } from 'lucide-react';

export default function Dashboard() {
  const [target, setTarget] = useState('');
  const [health, setHealth] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    axios.get('http://localhost:8000/api/health')
      .then(res => setHealth(res.data))
      .catch(err => setError('Backend unreachable. Is FastAPI running?'));
  }, []);

  const handleStart = async (e) => {
    e.preventDefault();
    if (!health?.all_found) {
        setError('Toolchain incomplete. Please run setup_toolchain.sh and refresh.');
        return;
    }
    setError('');
    setLoading(true);
    try {
        const res = await axios.post('http://localhost:8000/api/scan/start', {
            target_url: target,
            scan_depth: 'full',
            enabled_phases: ['recon', 'discovery', 'active']
        });
        navigate(`/scan/${res.data.scan_id}`);
    } catch (err) {
        const errorDetail = err.response?.data?.detail;
        const errorMessage = (typeof errorDetail === 'object' && errorDetail.error) ? errorDetail.error : (errorDetail || 'Failed to start scan.');
        setError(errorMessage);
    } finally {
        setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-8 animate-in fade-in text-slate-200">
      
      {/* Target Setup */}
      <div className="bg-slate-800 p-8 rounded-xl border border-slate-700 shadow-2xl relative overflow-hidden">
        <div className="absolute top-0 left-0 w-full h-1 bg-emerald-500"></div>
        <h2 className="text-2xl font-bold mb-2 flex items-center space-x-2">
            <TerminalSquare className="w-6 h-6 text-emerald-400" />
            <span>New Scan</span>
        </h2>
        <p className="text-slate-400 mb-6 text-sm">Target a domain or IP for automated penetration testing.</p>
        <form onSubmit={handleStart} className="space-y-4">
          <div>
            <input 
              type="text" 
              required
              value={target}
              onChange={e => setTarget(e.target.value)}
              placeholder="e.g., example.com"
              className="w-full bg-slate-900 border border-slate-600 rounded-lg p-3 text-white focus:outline-none focus:ring-2 focus:ring-emerald-500 font-mono"
            />
          </div>
          <button 
            type="submit" 
            disabled={loading || !health?.all_found}
            className="w-full bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-bold py-3 px-4 rounded-lg transition-colors focus:outline-none focus:ring-4 focus:ring-emerald-500/20"
          >
            {loading ? 'Initializing...' : (!health ? 'CHECKING TOOLCHAIN...' : (health.all_found ? 'ENTER THE MATRIX' : 'TOOLCHAIN INCOMPLETE'))}
          </button>
        </form>
        {error && (
            <div className="mt-4 p-3 bg-red-900/30 border border-red-800 text-red-400 rounded-lg text-sm font-semibold flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4" />
                <span>{error}</span>
            </div>
        )}
      </div>

      {/* Preflight Check */}
      <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 shadow-xl">
        <h3 className="text-lg font-bold mb-4">Preflight Health Check</h3>
        {health ? (
            <div className="grid grid-cols-2 gap-3">
                {Object.entries(health.tools).map(([tool, data]) => (
                    <div key={tool} className="flex items-center justify-between bg-slate-900 p-3 rounded border border-slate-700">
                        <span className="font-mono text-sm">{tool}</span>
                        {data.status === 'found' ? (
                            <CheckCircle className="w-5 h-5 text-emerald-400" />
                        ) : (
                            <AlertTriangle className="w-5 h-5 text-red-500" />
                        )}
                    </div>
                ))}
            </div>
        ) : (
            <div className="text-slate-500 animate-pulse text-sm">Checking toolchain...</div>
        )}
      </div>
    </div>
  );
}
