"use client";

import { useState, useEffect } from "react";
import {
  X,
  Sparkles,
  MapPin,
  Building2,
  UserCheck,
  Clock,
  AlertTriangle,
  CheckCircle2,
  Flame,
  Send,
  Check,
  RefreshCw,
  TrendingUp,
  Tag,
  FileText,
  Layers,
  ArrowRight,
  SlidersHorizontal,
  ShieldAlert,
  Calendar,
  Hourglass
} from "lucide-react";
import { AIAnalysisCard } from "./AIAnalysisCard";

interface TimelineEvent {
  id: string;
  complaint_id: string;
  action: string;
  description: string;
  actor: string;
  created_at: string;
}

interface SimilarMatch {
  id: string;
  complaint_text: string;
  location?: string;
  category?: string;
  department?: string;
  priority?: string;
  severity?: number;
  status: string;
  incident_id?: string;
  similarity: number;
  engine: string;
}

interface SLAMetrics {
  sla_state: string;
  escalation_status: string;
  is_escalated: boolean;
  is_overdue: boolean;
  time_remaining_seconds: number;
  time_remaining_formatted: string;
  percentage_remaining: number;
  deadline?: string;
}

interface ComplaintDetail {
  id: string;
  complaint_text: string;
  location?: string;
  category?: string;
  department?: string;
  priority?: string;
  severity?: number;
  sentiment?: string;
  summary?: string;
  recommended_action?: string;
  sla_hours?: number;
  deadline?: string;
  status: string;
  assigned_department?: string;
  assigned_officer?: string;
  incident_id?: string;
  escalation_status: string;
  sla_metrics?: SLAMetrics;
  reasoning: string[];
  is_fallback?: boolean;
  created_at: string;
  updated_at: string;
  resolved_at?: string;
  timeline?: TimelineEvent[];
}

interface Officer {
  id: string;
  name: string;
  department: string;
  email: string;
  status: string;
}

interface Department {
  id: string;
  name: string;
  description?: string;
  default_sla: number;
}

interface ComplaintDetailModalProps {
  complaintId: string;
  onClose: () => void;
  onUpdateSuccess?: () => void;
}

export function ComplaintDetailModal({ complaintId, onClose, onUpdateSuccess }: ComplaintDetailModalProps) {
  const [complaint, setComplaint] = useState<ComplaintDetail | null>(null);
  const [similarMatches, setSimilarMatches] = useState<SimilarMatch[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [officers, setOfficers] = useState<Officer[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Form states for Officer Actions
  const [selectedDept, setSelectedDept] = useState<string>("");
  const [selectedOfficer, setSelectedOfficer] = useState<string>("");
  const [assignNotes, setAssignNotes] = useState<string>("");

  const [selectedStatus, setSelectedStatus] = useState<string>("");
  const [statusNotes, setStatusNotes] = useState<string>("");

  const [resolutionNotes, setResolutionNotes] = useState<string>("");
  const [resolverName, setResolverName] = useState<string>("Rajesh Kumar");

  const [escalationReason, setEscalationReason] = useState<string>("");

  const [actionLoading, setActionLoading] = useState<boolean>(false);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"actions" | "analysis" | "similar" | "timeline">("actions");

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Fetch complaint
      const cRes = await fetch(`http://127.0.0.1:8000/api/complaints/${complaintId}`);
      if (!cRes.ok) throw new Error("Failed to load complaint");
      const cData: ComplaintDetail = await cRes.json();
      setComplaint(cData);
      setSelectedDept(cData.assigned_department || cData.department || "Water Supply");
      setSelectedOfficer(cData.assigned_officer || "Rajesh Kumar");
      setSelectedStatus(cData.status);

      // 2. Fetch similar complaints
      const sRes = await fetch(`http://127.0.0.1:8000/api/complaints/${complaintId}/similar`);
      if (sRes.ok) {
        const sData = await sRes.json();
        setSimilarMatches(sData.matches || []);
      }

      // 3. Fetch departments & officers
      const dRes = await fetch("http://127.0.0.1:8000/api/departments");
      if (dRes.ok) {
        setDepartments(await dRes.json());
      }

      const oRes = await fetch("http://127.0.0.1:8000/api/officers");
      if (oRes.ok) {
        setOfficers(await oRes.json());
      }
    } catch (err: any) {
      setError(err.message || "Failed to load complaint data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [complaintId]);

  // Handle Assignment
  const handleAssign = async () => {
    if (!selectedDept || !selectedOfficer) return;
    setActionLoading(true);
    setActionSuccess(null);
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/complaints/${complaintId}/assign`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          assigned_department: selectedDept,
          assigned_officer: selectedOfficer,
          notes: assignNotes || undefined
        })
      });
      if (!res.ok) throw new Error("Assignment failed");
      const updated = await res.json();
      setComplaint(updated);
      setActionSuccess(`Successfully assigned to ${selectedOfficer} (${selectedDept})`);
      onUpdateSuccess?.();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  // Handle Status Update
  const handleStatusUpdate = async () => {
    if (!selectedStatus) return;
    setActionLoading(true);
    setActionSuccess(null);
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/complaints/${complaintId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          status: selectedStatus,
          notes: statusNotes || undefined
        })
      });
      if (!res.ok) throw new Error("Status update failed");
      const updated = await res.json();
      setComplaint(updated);
      setActionSuccess(`Status transitioned to ${selectedStatus}`);
      onUpdateSuccess?.();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  // Handle Resolution
  const handleResolve = async () => {
    if (!resolutionNotes || resolutionNotes.trim().length < 5) {
      setError("Resolution notes are required (min 5 characters).");
      return;
    }
    setActionLoading(true);
    setActionSuccess(null);
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/complaints/${complaintId}/resolve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resolution_notes: resolutionNotes.trim(),
          officer_name: resolverName || "Rajesh Kumar"
        })
      });
      if (!res.ok) throw new Error("Resolution failed");
      const updated = await res.json();
      setComplaint(updated);
      setActionSuccess("Grievance marked RESOLVED with action report.");
      onUpdateSuccess?.();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  // Handle Escalation
  const handleEscalate = async () => {
    setActionLoading(true);
    setActionSuccess(null);
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/complaints/${complaintId}/escalate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          reason: escalationReason.trim() || undefined,
          officer_name: resolverName || "Rajesh Kumar"
        })
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || "Escalation failed");
      }
      const updated = await res.json();
      setComplaint(updated);
      setActionSuccess("Grievance successfully ESCALATED to Department Supervisor queue.");
      setEscalationReason("");
      onUpdateSuccess?.();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const formatDate = (isoStr?: string) => {
    if (!isoStr) return "N/A";
    try {
      return new Date(isoStr).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit"
      });
    } catch {
      return isoStr;
    }
  };

  const isOverdue = complaint?.sla_metrics?.is_overdue || complaint?.sla_metrics?.sla_state === "SLA_BREACHED";
  const isApproaching = complaint?.sla_metrics?.sla_state === "APPROACHING_SLA";
  const isEscalated = complaint?.escalation_status === "ESCALATED" || complaint?.sla_metrics?.is_escalated;
  const isResolved = complaint?.status === "RESOLVED" || complaint?.status === "CLOSED";

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-md flex items-center justify-center p-4 sm:p-6 overflow-y-auto animate-in fade-in duration-200">
      <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-4xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden relative">
        {/* Header */}
        <div className="p-6 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400 font-bold">
              ID
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-extrabold text-white tracking-tight">
                  Grievance Inspection & Operations
                </h2>
                <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono bg-slate-800 text-slate-400 border border-slate-700">
                  {complaintId.slice(0, 8)}...
                </span>
                {isEscalated && (
                  <span className="px-2.5 py-0.5 rounded-full text-[10px] font-extrabold bg-rose-500/20 text-rose-300 border border-rose-500/40 flex items-center gap-1 animate-pulse">
                    <Flame className="w-3 h-3 text-rose-400" />
                    ESCALATED
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-400">
                Created: {formatDate(complaint?.created_at)} · Department: {complaint?.department || complaint?.category || "General"}
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-2 rounded-xl bg-slate-800/80 hover:bg-slate-700 text-slate-400 hover:text-white transition cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto flex flex-col gap-6">
          {loading ? (
            <div className="flex flex-col items-center justify-center p-12 gap-3 text-slate-400">
              <RefreshCw className="w-7 h-7 animate-spin text-indigo-400" />
              <p className="text-sm font-medium">Loading complaint data & similar clusters...</p>
            </div>
          ) : error && !complaint ? (
            <div className="p-4 rounded-xl bg-rose-950/40 border border-rose-800 text-rose-300 text-sm">
              {error}
            </div>
          ) : complaint && (
            <>
              {/* Alert notification banner */}
              {actionSuccess && (
                <div className="p-3.5 rounded-2xl bg-emerald-950/40 border border-emerald-500/40 text-emerald-300 text-xs font-semibold flex items-center gap-2 animate-in slide-in-from-top duration-300">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                  <span>{actionSuccess}</span>
                </div>
              )}

              {/* SLA Breached Critical Warning Banner */}
              {isOverdue && !isResolved && (
                <div className="p-4 rounded-2xl bg-rose-950/60 border border-rose-500/60 text-rose-200 flex items-start gap-3 shadow-lg shadow-rose-950/40 animate-in fade-in duration-300">
                  <Flame className="w-5 h-5 text-rose-400 flex-shrink-0 mt-0.5 animate-bounce" />
                  <div className="flex flex-col gap-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-black uppercase tracking-wider text-rose-300">
                        SLA Deadline Breached · Automated Escalation Triggered
                      </span>
                    </div>
                    <p className="text-xs text-rose-200/90 leading-relaxed">
                      This grievance has surpassed its target {complaint.sla_hours || 48}h resolution window ({complaint.sla_metrics?.time_remaining_formatted || "Overdue"}). It has been elevated to priority supervisory dispatch.
                    </p>
                  </div>
                </div>
              )}

              {/* Citizen Original Text Card */}
              <div className="p-5 rounded-2xl bg-slate-950/80 border border-slate-800 flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <FileText className="w-3.5 h-3.5 text-indigo-400" />
                    Citizen Original Grievance
                  </span>
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-slate-800 text-slate-300 border border-slate-700">
                      {complaint.category}
                    </span>
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                      complaint.status === "RESOLVED"
                        ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
                        : complaint.status === "IN_PROGRESS"
                        ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                        : "bg-indigo-500/20 text-indigo-300 border-indigo-500/40"
                    }`}>
                      {complaint.status}
                    </span>
                  </div>
                </div>

                <p className="text-sm text-slate-100 font-medium leading-relaxed">
                  "{complaint.complaint_text}"
                </p>

                <div className="flex flex-wrap items-center gap-4 text-xs text-slate-400 pt-2 border-t border-slate-800/80">
                  <span className="flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-rose-400" />
                    {complaint.location || "Ward Area"}
                  </span>
                  <span className="flex items-center gap-1">
                    <Building2 className="w-3.5 h-3.5 text-indigo-400" />
                    {complaint.department || complaint.category || "Municipal Dept"}
                  </span>
                  {complaint.assigned_officer && (
                    <span className="flex items-center gap-1 text-indigo-300 font-medium">
                      <UserCheck className="w-3.5 h-3.5" />
                      Officer: {complaint.assigned_officer} ({complaint.assigned_department})
                    </span>
                  )}
                </div>
              </div>

              {/* SLA & Escalation Dashboard Card */}
              <div className={`p-4 rounded-2xl border flex flex-col gap-3.5 transition ${
                isOverdue && !isResolved
                  ? "bg-rose-950/30 border-rose-500/40 shadow-md shadow-rose-950/20"
                  : isApproaching && !isResolved
                  ? "bg-amber-950/30 border-amber-500/40"
                  : "bg-slate-950/70 border-slate-800"
              }`}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Clock className={`w-4 h-4 ${isOverdue ? "text-rose-400" : isApproaching ? "text-amber-400" : "text-indigo-400"}`} />
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-300">
                      SLA Performance & Time Window
                    </span>
                  </div>

                  <div className="flex items-center gap-2">
                    {/* SLA State Badge */}
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                      isResolved
                        ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/40"
                        : isOverdue
                        ? "bg-rose-500/20 text-rose-300 border-rose-500/40"
                        : isApproaching
                        ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                        : "bg-indigo-500/20 text-indigo-300 border-indigo-500/40"
                    }`}>
                      {isResolved
                        ? "RESOLVED"
                        : isOverdue
                        ? "SLA BREACHED"
                        : isApproaching
                        ? "APPROACHING SLA"
                        : "WITHIN SLA"}
                    </span>

                    {/* Escalation Status Badge */}
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                      isEscalated
                        ? "bg-rose-600/30 text-rose-300 border-rose-500/50"
                        : "bg-slate-800 text-slate-400 border-slate-700"
                    }`}>
                      {isEscalated ? "🚨 ESCALATED" : "STANDARD"}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="p-2.5 rounded-xl bg-slate-900/90 border border-slate-800/80">
                    <span className="text-[10px] text-slate-400 font-medium block">SLA Commitment</span>
                    <span className="text-slate-100 font-bold text-sm">{complaint.sla_hours || 48} Hours</span>
                  </div>

                  <div className="p-2.5 rounded-xl bg-slate-900/90 border border-slate-800/80">
                    <span className="text-[10px] text-slate-400 font-medium block">Target Deadline</span>
                    <span className="text-slate-100 font-semibold text-xs">{formatDate(complaint.deadline)}</span>
                  </div>

                  <div className="p-2.5 rounded-xl bg-slate-900/90 border border-slate-800/80">
                    <span className="text-[10px] text-slate-400 font-medium block">Time Metric</span>
                    <span className={`font-bold text-xs ${
                      isResolved
                        ? "text-emerald-400"
                        : isOverdue
                        ? "text-rose-400"
                        : isApproaching
                        ? "text-amber-400"
                        : "text-indigo-300"
                    }`}>
                      {complaint.sla_metrics?.time_remaining_formatted || "Calculating..."}
                    </span>
                  </div>

                  <div className="p-2.5 rounded-xl bg-slate-900/90 border border-slate-800/80">
                    <span className="text-[10px] text-slate-400 font-medium block">Resolution State</span>
                    <span className={`font-semibold text-xs ${complaint.resolved_at ? "text-emerald-400" : "text-slate-300"}`}>
                      {complaint.resolved_at ? `Resolved ${formatDate(complaint.resolved_at)}` : "Active / Pending"}
                    </span>
                  </div>
                </div>

                {/* SLA Countdown Progress Bar */}
                {!isResolved && (
                  <div className="flex flex-col gap-1 pt-1">
                    <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          isOverdue
                            ? "bg-rose-500 w-full animate-pulse"
                            : isApproaching
                            ? "bg-amber-500"
                            : "bg-indigo-500"
                        }`}
                        style={{ width: isOverdue ? "100%" : `${Math.max(5, complaint.sla_metrics?.percentage_remaining || 100)}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>

              {/* Sub-tabs */}
              <div className="flex gap-2 border-b border-slate-800 pb-2">
                <button
                  onClick={() => setActiveTab("actions")}
                  className={`px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-1.5 cursor-pointer ${
                    activeTab === "actions"
                      ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/30"
                      : "bg-slate-900 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <SlidersHorizontal className="w-3.5 h-3.5" />
                  <span>Officer Actions</span>
                </button>

                <button
                  onClick={() => setActiveTab("analysis")}
                  className={`px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-1.5 cursor-pointer ${
                    activeTab === "analysis"
                      ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/30"
                      : "bg-slate-900 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>AI Analysis</span>
                </button>

                <button
                  onClick={() => setActiveTab("similar")}
                  className={`px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-1.5 cursor-pointer ${
                    activeTab === "similar"
                      ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/30"
                      : "bg-slate-900 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <Layers className="w-3.5 h-3.5" />
                  <span>Similar Grievances ({similarMatches.length})</span>
                </button>

                <button
                  onClick={() => setActiveTab("timeline")}
                  className={`px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-1.5 cursor-pointer ${
                    activeTab === "timeline"
                      ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/30"
                      : "bg-slate-900 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <Clock className="w-3.5 h-3.5" />
                  <span>Timeline ({complaint.timeline?.length || 0})</span>
                </button>
              </div>

              {/* Tab 1: Officer Actions (Assign, Status, Resolve, Escalate) */}
              {activeTab === "actions" && (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  {/* Action 1: Assignment */}
                  <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-col justify-between gap-3">
                    <div className="flex flex-col gap-2">
                      <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-indigo-400">
                        <UserCheck className="w-4 h-4" />
                        <span>1. Assign Officer</span>
                      </div>

                      <label className="text-[11px] text-slate-400 font-medium">Department</label>
                      <select
                        value={selectedDept}
                        onChange={(e) => setSelectedDept(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2.5 py-1.5 text-slate-200 text-xs focus:ring-1 focus:ring-indigo-500"
                      >
                        {departments.map((d) => (
                          <option key={d.id} value={d.name}>{d.name}</option>
                        ))}
                      </select>

                      <label className="text-[11px] text-slate-400 font-medium">Assignee Officer</label>
                      <select
                        value={selectedOfficer}
                        onChange={(e) => setSelectedOfficer(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2.5 py-1.5 text-slate-200 text-xs focus:ring-1 focus:ring-indigo-500"
                      >
                        {officers.map((o) => (
                          <option key={o.id} value={o.name}>{o.name} ({o.department})</option>
                        ))}
                      </select>

                      <label className="text-[11px] text-slate-400 font-medium">Dispatcher Notes</label>
                      <input
                        type="text"
                        placeholder="e.g. Priority inspection"
                        value={assignNotes}
                        onChange={(e) => setAssignNotes(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2.5 py-1.5 text-slate-200 text-xs"
                      />
                    </div>

                    <button
                      onClick={handleAssign}
                      disabled={actionLoading}
                      className="mt-2 w-full py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold transition text-xs flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-50"
                    >
                      {actionLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
                      <span>Assign</span>
                    </button>
                  </div>

                  {/* Action 2: Status Transition */}
                  <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-col justify-between gap-3">
                    <div className="flex flex-col gap-2">
                      <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-400">
                        <Clock className="w-4 h-4" />
                        <span>2. Update Status</span>
                      </div>

                      <label className="text-[11px] text-slate-400 font-medium">New Status</label>
                      <select
                        value={selectedStatus}
                        onChange={(e) => setSelectedStatus(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2.5 py-1.5 text-slate-200 text-xs focus:ring-1 focus:ring-amber-500"
                      >
                        <option value="SUBMITTED">SUBMITTED</option>
                        <option value="ANALYZED">ANALYZED</option>
                        <option value="ASSIGNED">ASSIGNED</option>
                        <option value="IN_PROGRESS">IN_PROGRESS</option>
                        <option value="RESOLVED">RESOLVED</option>
                        <option value="CLOSED">CLOSED</option>
                      </select>

                      <label className="text-[11px] text-slate-400 font-medium">Transition Notes</label>
                      <input
                        type="text"
                        placeholder="e.g. Field crew deployed"
                        value={statusNotes}
                        onChange={(e) => setStatusNotes(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2.5 py-1.5 text-slate-200 text-xs"
                      />
                    </div>

                    <button
                      onClick={handleStatusUpdate}
                      disabled={actionLoading}
                      className="mt-2 w-full py-2 rounded-xl bg-amber-600 hover:bg-amber-500 text-white font-semibold transition text-xs flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-50"
                    >
                      {actionLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <TrendingUp className="w-3.5 h-3.5" />}
                      <span>Update Status</span>
                    </button>
                  </div>

                  {/* Action 3: Resolve Grievance */}
                  <div className="p-4 rounded-2xl bg-gradient-to-br from-emerald-950/30 to-slate-950 border border-emerald-500/30 flex flex-col justify-between gap-3">
                    <div className="flex flex-col gap-2">
                      <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-400">
                        <CheckCircle2 className="w-4 h-4" />
                        <span>3. Resolve Grievance</span>
                      </div>

                      <label className="text-[11px] text-slate-400 font-medium">Resolving Officer</label>
                      <input
                        type="text"
                        value={resolverName}
                        onChange={(e) => setResolverName(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2.5 py-1.5 text-slate-200 text-xs"
                      />

                      <label className="text-[11px] text-slate-400 font-medium">Action Report *</label>
                      <textarea
                        rows={2}
                        placeholder="Describe repair conducted..."
                        value={resolutionNotes}
                        onChange={(e) => setResolutionNotes(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2.5 py-1.5 text-slate-200 text-xs focus:ring-1 focus:ring-emerald-500"
                      />
                    </div>

                    <button
                      onClick={handleResolve}
                      disabled={actionLoading || isResolved}
                      className="mt-2 w-full py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-semibold transition text-xs flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-50"
                    >
                      {actionLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Check className="w-3.5 h-3.5" />}
                      <span>{isResolved ? "Resolved" : "Mark Resolved"}</span>
                    </button>
                  </div>

                  {/* Action 4: Escalation Management */}
                  <div className={`p-4 rounded-2xl border flex flex-col justify-between gap-3 ${
                    isEscalated
                      ? "bg-rose-950/40 border-rose-500/50"
                      : "bg-gradient-to-br from-rose-950/20 to-slate-950 border-slate-800"
                  }`}>
                    <div className="flex flex-col gap-2">
                      <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-rose-400">
                        <Flame className="w-4 h-4" />
                        <span>4. Escalation</span>
                      </div>

                      <label className="text-[11px] text-slate-400 font-medium">Escalation Reason</label>
                      <textarea
                        rows={2}
                        placeholder="e.g. Critical safety risk, overdue SLA"
                        value={escalationReason}
                        onChange={(e) => setEscalationReason(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2.5 py-1.5 text-slate-200 text-xs focus:ring-1 focus:ring-rose-500"
                      />
                      <p className="text-[10px] text-slate-500 leading-tight">
                        Dispatches priority alert to Municipal Supervisory Queue.
                      </p>
                    </div>

                    <button
                      onClick={handleEscalate}
                      disabled={actionLoading || isResolved}
                      className="mt-2 w-full py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-semibold transition text-xs flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-50 shadow-md shadow-rose-600/30"
                    >
                      {actionLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Flame className="w-3.5 h-3.5" />}
                      <span>{isEscalated ? "Re-Escalate" : "Escalate"}</span>
                    </button>
                  </div>
                </div>
              )}

              {/* Tab 2: AI Analysis */}
              {activeTab === "analysis" && (
                <div className="flex flex-col gap-4">
                  <AIAnalysisCard
                    category={complaint.category || "General"}
                    department={complaint.department || "Water Supply"}
                    priority={complaint.priority || "HIGH"}
                    severity={complaint.severity || 7}
                    sentiment={complaint.sentiment || "NEGATIVE"}
                    summary={complaint.summary || "Pending automated synthesis."}
                    recommended_action={complaint.recommended_action || "Dispatch investigation unit."}
                    sla_hours={complaint.sla_hours || 48}
                    reasoning={complaint.reasoning || []}
                    is_fallback={complaint.is_fallback}
                  />
                </div>
              )}

              {/* Tab 3: Similar Grievances */}
              {activeTab === "similar" && (
                <div className="flex flex-col gap-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-300">
                      Correlated Complaints in Same Semantic Cluster
                    </span>
                    <span className="text-xs text-slate-500">
                      Engine: pgvector Cosine Similarity
                    </span>
                  </div>

                  {similarMatches.length === 0 ? (
                    <div className="p-6 rounded-2xl bg-slate-950 border border-slate-800 text-center text-xs text-slate-500">
                      No other complaints matched above the 0.70 semantic similarity threshold.
                    </div>
                  ) : (
                    <div className="flex flex-col gap-2">
                      {similarMatches.map((sim, i) => (
                        <div
                          key={sim.id}
                          className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 hover:border-slate-700 transition flex items-center justify-between gap-3"
                        >
                          <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-lg bg-indigo-600/20 text-indigo-300 font-bold text-xs flex items-center justify-center">
                              #{i + 1}
                            </div>
                            <div className="flex flex-col">
                              <p className="text-xs text-slate-200 font-medium line-clamp-1">
                                {sim.complaint_text}
                              </p>
                              <span className="text-[10px] text-slate-500">
                                Location: {sim.location || "Ward Area"} · Dept: {sim.department || sim.category}
                              </span>
                            </div>
                          </div>

                          <div className="flex items-center gap-3">
                            <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                              {(sim.similarity * 100).toFixed(1)}% Match
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Tab 4: Chronological Timeline */}
              {activeTab === "timeline" && (
                <div className="flex flex-col gap-4">
                  <span className="text-xs font-bold text-slate-300">
                    Audit Log & Operational Event History
                  </span>

                  <div className="relative pl-6 border-l-2 border-slate-800 space-y-4">
                    {(complaint.timeline || []).map((t, idx) => (
                      <div key={t.id || idx} className="relative group">
                        {/* Timeline node */}
                        <div className={`absolute -left-[31px] top-1 w-3.5 h-3.5 rounded-full border-2 border-slate-900 ${
                          t.action === "COMPLAINT_RESOLVED"
                            ? "bg-emerald-500"
                            : t.action === "COMPLAINT_ESCALATED"
                            ? "bg-rose-500"
                            : t.action === "COMPLAINT_ASSIGNED"
                            ? "bg-indigo-500"
                            : "bg-slate-500"
                        }`} />

                        <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 flex flex-col gap-1">
                          <div className="flex items-center justify-between text-xs">
                            <span className={`font-bold ${
                              t.action === "COMPLAINT_RESOLVED"
                                ? "text-emerald-300"
                                : t.action === "COMPLAINT_ESCALATED"
                                ? "text-rose-400 font-extrabold"
                                : "text-slate-300"
                            }`}>
                              {t.action.replace(/_/g, " ")}
                            </span>
                            <span className="text-[10px] text-slate-500">{formatDate(t.created_at)}</span>
                          </div>
                          <p className="text-xs text-slate-300 leading-relaxed">
                            {t.description}
                          </p>
                          <span className="text-[10px] text-slate-500 italic mt-0.5">
                            Actor: {t.actor}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
