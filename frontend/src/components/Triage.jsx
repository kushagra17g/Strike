import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import axios from 'axios';
import { generatePDF } from '../utils/pdfGenerator';
import { Download, Target, Shield } from 'lucide-react';

export default function Triage() {
  const { scanId } = useParams();
  const [findings, setFindings] = useState([]);
  const [selected, setSelected] = useState(null);
  const [triage, setTriage] = useState(null);
  const [triageLoading, setTriageLoading] = useState(false);

  useEffect(() => {
    axios.get(`http://localhost:8000/api/scan/results?scan_id=${scanId}`)
      .then(res => setFindings(res.data.findings || []))
      .catch(err => console.error(err));
  }, [scanId]);

  useEffect(() => {
    if (selected) {
      setTriage(null);
      setTriageLoading(true);
      axios.get(`http://localhost:8000/api/findings/${selected.finding_id}/triage`)
        .then(res => setTriage(res.data))
        .catch(err => console.error(err))
        .finally(() => setTriageLoading(false));
    }
  }, [selected]);

  const counts = {
      CRITICAL: findings.filter(f => f.severity === 'CRITICAL').length,
      HIGH: findings.filter(f => f.severity === 'HIGH').length,
      MEDIUM: findings.filter(f => f.severity === 'MEDIUM').length,
      LOW: findings.filter(f => f.severity === 'LOW').length,
      INFO: findings.filter(f => f.severity === 'INFO').length,
  };

  const getColor = (sev) => {
      switch(sev) {
          case 'CRITICAL': return 'text-red-500 bg-red-500/10 border-red-500/20';
          case 'HIGH': return 'text-orange-500 bg-orange-500/10 border-orange-500/20';
          case 'MEDIUM': return 'text-yellow-500 bg-yellow-500/10 border-yellow-500/20';
          case 'LOW': return 'text-blue-500 bg-blue-500/10 border-blue-500/20';
          default: return 'text-slate-400 bg-slate-800 border-slate-700';
      }
  };

  const getDot = (sev) => {
    switch(sev) {
        case 'CRITICAL': return 'bg-red-500';
        case 'HIGH': return 'bg-orange-500';
        case 'MEDIUM': return 'bg-yellow-500';
        case 'LOW': return 'bg-blue-500';
        default: return 'bg-slate-500';
    }
  }

  return (
    <div className="space-y-6 animate-in fade-in relative">
        <div className="flex items-center justify-between bg-slate-800 p-4 rounded-xl border border-slate-700 shadow-lg">
            <h2 className="text-2xl font-bold flex items-center space-x-2">
                <Target className="w-6 h-6 text-emerald-400" />
                <span>Vulnerability Triage <span className="text-sm font-mono text-slate-500 ml-2">{scanId}</span></span>
            </h2>
            <button 
                onClick={() => generatePDF(scanId, findings)}
                className="flex items-center space-x-2 bg-slate-900 border border-slate-600 hover:border-emerald-500 hover:text-emerald-400 px-4 py-2 rounded-lg font-semibold transition-all shadow-sm"
            >
                <Download className="w-4 h-4" />
                <span>Export PDF</span>
            </button>
        </div>

        <div className="grid grid-cols-5 gap-4">
            {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO'].map(sev => (
                <div key={sev} className={`p-4 rounded-xl border ${getColor(sev)} flex flex-col items-center justify-center shadow-lg transform hover:scale-105 transition-transform duration-200`}>
                    <div className="text-sm font-bold opacity-80 tracking-widest">{sev}</div>
                    <div className="text-4xl font-black mt-1">{counts[sev]}</div>
                </div>
            ))}
        </div>

        <div className="grid grid-cols-3 gap-6">
            <div className="col-span-2 bg-slate-800 border border-slate-700 rounded-xl overflow-hidden shadow-xl h-[600px] flex flex-col">
                <div className="overflow-y-auto flex-grow custom-scrollbar">
                    <table className="w-full text-left text-sm">
                        <thead className="bg-slate-900 sticky top-0 z-10 shadow-md">
                            <tr>
                                <th className="p-4 font-semibold text-slate-300">Severity</th>
                                <th className="p-4 font-semibold text-slate-300">Title</th>
                                <th className="p-4 font-semibold text-slate-300">Endpoint</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-700/50">
                            {findings.map((f, i) => (
                                <tr 
                                    key={i} 
                                    onClick={() => setSelected(f)}
                                    className={`cursor-pointer transition-colors ${selected === f ? 'bg-slate-700' : 'hover:bg-slate-700/50'}`}
                                >
                                    <td className="p-4">
                                        <span className="flex items-center space-x-2">
                                            <span className={`w-3 h-3 rounded-full ${getDot(f.severity)} shadow-[0_0_8px_rgba(0,0,0,0.5)]`}></span>
                                            <span className="font-semibold tracking-wide">{f.severity}</span>
                                        </span>
                                    </td>
                                    <td className="p-4 text-slate-200 font-medium">{f.title}</td>
                                    <td className="p-4 text-slate-400 font-mono truncate max-w-[200px]">{f.endpoint}</td>
                                </tr>
                            ))}
                            {findings.length === 0 && (
                                <tr>
                                    <td colSpan={3} className="p-12 text-center text-slate-500 font-medium">No findings reported in this scan.</td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            </div>

            <div className="col-span-1 bg-slate-800 border border-slate-700 rounded-xl p-6 shadow-xl h-[600px] overflow-y-auto custom-scrollbar">
                {selected ? (
                    <div className="space-y-6 animate-in slide-in-from-right-4 duration-300">
                        <div>
                            <span className={`inline-block px-2 py-1 rounded text-xs font-black tracking-widest mb-2 ${getColor(selected.severity)} shadow-sm`}>
                                {selected.severity}
                            </span>
                            <h3 className="text-xl font-bold leading-tight">{selected.title}</h3>
                        </div>
                        
                        <div>
                            <div className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-1.5 flex items-center"><Target className="w-3 h-3 mr-1"/> Target Endpoint</div>
                            <div className="font-mono text-xs bg-slate-900 p-2 rounded text-emerald-400 break-all border border-slate-700 shadow-inner">{selected.endpoint}</div>
                        </div>

                        <div>
                            <div className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-1.5 flex items-center"><Shield className="w-3 h-3 mr-1"/> Description</div>
                            <div className="text-sm text-slate-300 leading-relaxed bg-slate-900/50 p-3 rounded border border-slate-700/50">{selected.description || 'No description provided.'}</div>
                        </div>

                        {/* AI Triage Block */}
                        <div className="bg-emerald-900/20 border border-emerald-500/30 rounded-xl p-4 space-y-3 relative overflow-hidden">
                            <div className="absolute top-0 right-0 p-2 opacity-10">
                                <Shield className="w-12 h-12 text-emerald-400" />
                            </div>
                            <div className="text-xs font-black text-emerald-400 uppercase tracking-widest flex items-center">
                                <span className="w-2 h-2 bg-emerald-400 rounded-full mr-2 animate-pulse"></span>
                                AI Security Expert Analysis
                            </div>
                            
                            {triageLoading ? (
                                <div className="text-xs text-emerald-400/50 animate-pulse">Analyzing vulnerability complexity...</div>
                            ) : triage ? (
                                <>
                                    <div className="text-sm text-slate-200 leading-relaxed italic">"{triage.ai_explanation}"</div>
                                    <div className="pt-2">
                                        <div className="text-[10px] font-bold text-emerald-500/80 uppercase mb-1">Impact Assessment</div>
                                        <div className="text-xs text-slate-400">{triage.impact}</div>
                                    </div>
                                    <div className="pt-2">
                                        <div className="text-[10px] font-bold text-emerald-500/80 uppercase mb-1">Remediation Plan</div>
                                        <div className="text-xs text-emerald-400 font-semibold bg-emerald-900/40 p-2 rounded border border-emerald-500/20">{triage.remediation_plan}</div>
                                    </div>
                                </>
                            ) : (
                                <div className="text-xs text-slate-500 italic">No AI analysis available for this finding.</div>
                            )}
                        </div>

                        <div>
                            <div className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-1.5">Original Remediation</div>
                            <div className="text-sm text-slate-300 leading-relaxed">{selected.remediation || 'No remediation provided.'}</div>
                        </div>

                        {(selected.proof_request || selected.proof_response) && (
                            <div>
                                <div className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-1.5">Proof of Concept</div>
                                <div className="bg-black/60 p-3 rounded font-mono text-xs text-slate-400 border border-slate-700 break-all whitespace-pre-wrap max-h-64 overflow-y-auto custom-scrollbar shadow-inner">
                                    {selected.proof_request && <div className="text-blue-300">{selected.proof_request}</div>}
                                    {selected.proof_response && <div className="mt-3 pt-3 border-t border-slate-800 text-purple-300">{selected.proof_response}</div>}
                                </div>
                            </div>
                        )}
                        
                        <div className="pt-4 border-t border-slate-700 flex justify-between text-xs text-slate-500 font-mono">
                            <span>Src: <span className="text-emerald-400">{selected.source_tools?.join(', ') || 'unknown'}</span></span>
                            {selected.cve_id && <span>CVE: <span className="text-red-400">{selected.cve_id}</span></span>}
                        </div>
                    </div>
                ) : (
                    <div className="h-full flex flex-col items-center justify-center text-slate-500 space-y-4">
                        <Shield className="w-16 h-16 opacity-20" />
                        <p className="font-medium text-slate-400">Select a finding to view details</p>
                    </div>
                )}
            </div>
        </div>
        <style dangerouslySetInnerHTML={{__html: `
            .custom-scrollbar::-webkit-scrollbar { width: 6px; }
            .custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
            .custom-scrollbar::-webkit-scrollbar-thumb { background: #334155; border-radius: 10px; }
            @keyframes stripes { 100% { background-position: 1rem 0; } }
        `}} />
    </div>
  );
}
