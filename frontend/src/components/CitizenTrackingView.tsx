"use client";

import { useState, useEffect } from "react";
import { Search, Clock, MapPin, Tag, Shield, Calendar, AlertTriangle, ArrowLeft, Brain, RefreshCw } from "lucide-react";
import { AIAnalysisCard } from "@/components/AIAnalysisCard";

interface TimelineEvent {
  id: string;
  complaint_id: string;
  action: string;
  description: string;
  actor: string;
  created_at: string;
}

interface ComplaintDetails {
  id: string;
  complaint_text: string;
  location: string | null;
  category: string | null;
  department: string | null;
  priority: string | null;
  severity: number | null;
  sentiment: string | null;
  summary: string | null;
  recommended_action: string | null;
  sla_hours: number;
  deadline: string | null;
  status: string;
  assigned_department: string | null;
  assigned_officer: string | null;
  incident_id: string | null;
  escalation_status: string;
  reasoning?: string[];
  is_fallback?: boolean;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  timeline: TimelineEvent[];
}

interface CitizenTrackingViewProps {
  initialId?: string;
  onBackToSubmit?: () => void;
}

export function CitizenTrackingView({ initialId = "", onBackToSubmit }: CitizenTrackingViewProps) {
  const [searchId, setSearchId] = useState(initialId);
  const [complaint, setComplaint] = useState<ComplaintDetails | null>(null);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

  const fetchComplaint = async (idToFetch: string) => {
    if (!idToFetch.trim()) {
      setError("Please enter a valid Complaint ID.");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const res = await fetch(`${apiBaseUrl}/api/complaints/${idToFetch.trim()}`);
      if (!res.ok) {
        if (res.status === 404) {
          throw new Error("Complaint not found. Please verify the ID.");
        }
        throw new Error(`Server returned error ${res.status}`);
      }

      const data: ComplaintDetails = await res.json();
      setComplaint(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to fetch complaint");
      setComplaint(null);
    } finally {
      setLoading(false);
    }
  };

  const reanalyzeComplaint = async () => {
    if (!complaint?.id) return;
    setAnalyzing(true);
    setError(null);
    try {
      const res = await fetch(`${apiBaseUrl}/api/complaints/${complaint.id}/analyze`, {
        method: "POST",
      });
      if (!res.ok) {
        throw new Error(`Analysis failed with status ${res.status}`);
      }
      const updated = await res.json();
      setComplaint(updated);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Re-analysis failed");
    } finally {
      setAnalyzing(false);
    }
  };

  useEffect(() => {
    if (initialId) {
      setSearchId(initialId);
      fetchComplaint(initialId);
    }
  }, [initialId]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    fetchComplaint(searchId);
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "RESOLVED":
      case "CLOSED":
        return "bg-emerald-500/15 border-emerald-500/30 text-emerald-400";
      case "IN_PROGRESS":
      case "ASSIGNED":
        return "bg-amber-500/15 border-amber-500/30 text-amber-400";
      case "ANALYZED":
        return "bg-indigo-500/15 border-indigo-500/30 text-indigo-400";
      default:
        return "bg-slate-700/40 border-slate-600 text-slate-300";
    }
  };

  return (
    <div className="w-full flex flex-col gap-6">
      {/* Search Bar Card */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-6 backdrop-blur-xl shadow-2xl flex flex-col gap-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-slate-100">Track Grievance Status</h2>
            <p className="text-xs text-slate-400">Enter your Complaint UUID to view resolution progress.</p>
          </div>
          {onBackToSubmit && (
            <button
              onClick={onBackToSubmit}
              className="text-xs text-indigo-400 hover:text-indigo-300 flex items-center gap-1 transition cursor-pointer"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back to Form</span>
            </button>
          )}
        </div>

        <form onSubmit={handleSearch} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              id="tracking-id-input"
              type="text"
              value={searchId}
              onChange={(e) => setSearchId(e.target.value)}
              placeholder="e.g. 34472a6f-d00f-4746-9923-f2136736a977"
              className="w-full rounded-xl bg-slate-950/60 border border-slate-800 focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 pl-10 pr-3 py-2.5 text-xs sm:text-sm font-mono text-slate-200 placeholder-slate-600 outline-none transition"
            />
          </div>
          <button
            id="search-tracking-btn"
            type="submit"
            disabled={loading}
            className="px-5 py-2.5 rounded-xl bg-indigo-500 hover:bg-indigo-600 disabled:opacity-50 text-white font-medium text-xs sm:text-sm transition flex items-center gap-1.5 shrink-0 cursor-pointer"
          >
            {loading ? "Searching..." : "Track"}
          </button>
        </form>

        {error && (
          <div className="rounded-xl bg-rose-500/10 border border-rose-500/20 p-3 text-rose-300 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {/* Complaint Detail Card */}
      {complaint && (
        <div className="flex flex-col gap-6 animate-in fade-in duration-300">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-6 sm:p-8 backdrop-blur-xl shadow-2xl flex flex-col gap-6">
            {/* Header Row */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
              <div className="flex flex-col gap-1">
                <span className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">Complaint ID</span>
                <span className="font-mono text-xs sm:text-sm text-slate-200 font-bold">{complaint.id}</span>
              </div>
              <div className="flex items-center gap-2">
                <span className={`px-3 py-1 rounded-full text-xs font-semibold border ${getStatusBadge(complaint.status)}`}>
                  {complaint.status}
                </span>
                <span className="px-3 py-1 rounded-full text-xs font-semibold bg-slate-800 border border-slate-700 text-slate-300">
                  {complaint.escalation_status.replace("_", " ")}
                </span>
                <button
                  id="reanalyze-btn"
                  onClick={reanalyzeComplaint}
                  disabled={analyzing}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-indigo-400 border border-slate-700 transition text-xs flex items-center gap-1 cursor-pointer disabled:opacity-50"
                  title="Re-run AI Analysis"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${analyzing ? "animate-spin" : ""}`} />
                  <span className="hidden sm:inline">Re-analyze</span>
                </button>
              </div>
            </div>

            {/* Complaint Text */}
            <div className="flex flex-col gap-2">
              <span className="text-xs font-semibold text-slate-400">Issue Reported</span>
              <p className="p-4 rounded-xl bg-slate-950/60 border border-slate-800/80 text-sm text-slate-200 leading-relaxed">
                {complaint.complaint_text}
              </p>
            </div>

            {/* Details Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-slate-800/40 border border-slate-800 flex flex-col gap-1">
                <span className="text-slate-400 flex items-center gap-1.5">
                  <MapPin className="w-3.5 h-3.5 text-indigo-400" />
                  Location
                </span>
                <span className="font-medium text-slate-200">{complaint.location || "Not specified"}</span>
              </div>

              <div className="p-3 rounded-xl bg-slate-800/40 border border-slate-800 flex flex-col gap-1">
                <span className="text-slate-400 flex items-center gap-1.5">
                  <Tag className="w-3.5 h-3.5 text-indigo-400" />
                  Category
                </span>
                <span className="font-medium text-slate-200">{complaint.category || "General"}</span>
              </div>

              <div className="p-3 rounded-xl bg-slate-800/40 border border-slate-800 flex flex-col gap-1">
                <span className="text-slate-400 flex items-center gap-1.5">
                  <Shield className="w-3.5 h-3.5 text-indigo-400" />
                  Department
                </span>
                <span className="font-medium text-slate-200">{complaint.department || complaint.assigned_department || "Pending Analysis"}</span>
              </div>

              <div className="p-3 rounded-xl bg-slate-800/40 border border-slate-800 flex flex-col gap-1">
                <span className="text-slate-400 flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5 text-indigo-400" />
                  SLA Window
                </span>
                <span className="font-medium text-slate-200">{complaint.sla_hours} hours</span>
              </div>
            </div>

            {/* AI Analysis Section */}
            {(complaint.summary || complaint.priority) && (
              <AIAnalysisCard
                category={complaint.category}
                department={complaint.department}
                priority={complaint.priority}
                severity={complaint.severity}
                sentiment={complaint.sentiment}
                summary={complaint.summary}
                recommended_action={complaint.recommended_action}
                sla_hours={complaint.sla_hours}
                reasoning={complaint.reasoning}
                is_fallback={complaint.is_fallback}
              />
            )}

            {/* Timeline Section */}
            <div className="flex flex-col gap-4 border-t border-slate-800/80 pt-5">
              <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2">
                <Calendar className="w-4 h-4 text-indigo-400" />
                <span>Grievance History & Timeline</span>
              </h3>

              <div className="flex flex-col gap-4 relative pl-4 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-800">
                {complaint.timeline && complaint.timeline.length > 0 ? (
                  complaint.timeline.map((evt, idx) => (
                    <div key={evt.id || idx} className="relative flex items-start gap-3">
                      <div className={`w-4 h-4 rounded-full border-2 border-slate-900 absolute -left-4 top-0.5 ${
                        evt.actor === "GEMINI_AI" ? "bg-indigo-400" : "bg-emerald-400"
                      }`} />
                      <div className="flex flex-col gap-0.5">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-semibold text-indigo-300">{evt.action.replace("_", " ")}</span>
                          <span className="text-[10px] text-slate-500 font-mono">
                            {new Date(evt.created_at).toLocaleString()}
                          </span>
                        </div>
                        <p className="text-xs text-slate-300">{evt.description}</p>
                        <span className="text-[10px] text-slate-500">By: {evt.actor}</span>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="text-xs text-slate-500">No timeline entries yet.</div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
