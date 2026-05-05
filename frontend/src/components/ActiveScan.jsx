import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Activity, Clock } from 'lucide-react';

export default function ActiveScan() {
  const { scanId } = useParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState(null);
  const [logs, setLogs] = useState([]);
  const logsEndRef = useRef(null);

  useEffect(() => {
    const interval = setInterval(() => {
        axios.get(`http://localhost:8000/api/scan/status?scan_id=${scanId}`)
            .then(res => {
                setStatus(res.data);
                if (res.data.status === 'completed' || res.data.status === 'done' || res.data.status === 'failed') {
                    navigate(`/triage/${scanId}`);
                }
            })
            .catch(err => console.error(err));
    }, 2000);
    return () => clearInterval(interval);
  }, [scanId, navigate]);

  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/logs?scan_id=${scanId}`);
    ws.onmessage = (event) => {
        const log = JSON.parse(event.data);
        setLogs(prev => [...prev.slice(-100), log]);
    };
    return () => ws.close();
  }, [scanId]);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  const getLogColor = (severity) => {
      switch(severity) {
          case 'INFO': return 'text-slate-300';
          case 'WARN': return 'text-yellow-400';
          case 'ERROR': return 'text-red-500';
          case 'FINDING': return 'text-emerald-400 font-bold';
          default: return 'text-slate-300';
      }
  };

  return (
    <div className="space-y-6 animate-in fade-in">
        <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 shadow-xl flex items-center justify-between">
            <div>
                <h2 className="text-xl font-bold flex items-center space-x-2">
                    <Activity className="w-6 h-6 text-emerald-400 animate-pulse" />
                    <span>Active Scan: <span className="font-mono text-sm opacity-80">{scanId}</span></span>
                </h2>
                <div className="text-sm text-slate-400 mt-1">Current Phase: <span className="text-white uppercase font-bold">{status?.phase || 'INITIALIZING'}</span></div>
            </div>
            <div className="text-right">
                <div className="text-3xl font-black text-emerald-400">{status?.progress || 0}%</div>
            </div>
        </div>

        <div className="w-full bg-slate-800 rounded-full h-4 border border-slate-700 overflow-hidden shadow-inner">
            <div 
                className="bg-emerald-500 h-4 transition-all duration-1000 ease-out relative overflow-hidden"
                style={{ width: `${status?.progress || 0}%` }}
            >
                <div className="absolute top-0 right-0 bottom-0 left-0 bg-[linear-gradient(45deg,rgba(255,255,255,.15)_25%,transparent_25%,transparent_50%,rgba(255,255,255,.15)_50%,rgba(255,255,255,.15)_75%,transparent_75%,transparent)] bg-[length:1rem_1rem] animate-[stripes_1s_linear_infinite]"></div>
            </div>
        </div>

        <div className="bg-black/90 rounded-xl border border-slate-700 shadow-2xl p-4 font-mono text-sm h-[500px] overflow-y-auto flex flex-col">
            <div className="text-slate-500 mb-4 flex items-center space-x-2 border-b border-slate-800 pb-2">
                <Clock className="w-4 h-4" />
                <span>Live Telemetry Stream</span>
            </div>
            <div className="flex-grow space-y-1">
                {logs.map((log, i) => (
                    <div key={i} className="flex hover:bg-white/5 px-2 py-0.5 rounded transition-colors duration-75">
                        <span className="text-slate-600 mr-3 w-20 flex-shrink-0">[{log.tool}]</span>
                        <span className={`${getLogColor(log.severity)} whitespace-pre-wrap break-all leading-snug`}>
                            {log.message}
                        </span>
                    </div>
                ))}
                <div ref={logsEndRef} />
            </div>
        </div>
    </div>
  );
}
