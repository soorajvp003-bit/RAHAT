"use client";

import { useState, useEffect } from "react";
import {
  Building2,
  Users,
  AlertTriangle,
  Flame,
  CheckCircle2,
  Clock,
  TrendingUp,
  ShieldAlert,
  Search,
  Filter,
  RefreshCw,
  Sparkles,
  ChevronRight,
  FileText,
  SlidersHorizontal,
  ExternalLink,
  Layers,
  BarChart3,
  ListFilter
} from "lucide-react";
import { IncidentDetailView } from "./IncidentDetailView";
import { ComplaintDetailModal } from "./ComplaintDetailModal";

interface DashboardStats {
  total_complaints: number;
  pending: number;
  in_progress: number;
  resolved: number;
  high_priority: number;
  critical: number;
  escalated: number;
  total_incidents: number;
  active_incidents: number;
  departments_count: number;
  officers_count: number;
}

interface IncidentUrgencyFactors {
  severity_score: number;
  impact_score: number;
  trend_score: number;
  sla_score: number;
}

interface IncidentItem {
  id: string;
  title: string;
  department: string;
  severity: number;
  status: string;
  complaint_count: number;
  first_seen: string;
  last_seen: string;
  location_ward?: string;
  trend_pct: number;
  ai_brief?: any;
  urgency_score?: number;
  urgency_level?: string;
  why_urgent?: string;
  factors?: IncidentUrgencyFactors;
  emerging?: boolean;
  emerging_reason?: string;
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

interface ComplaintItem {
  id: string;
  complaint_text: string;
  location?: string;
  category?: string;
  department?: string;
  priority?: string;
  severity?: number;
  status: string;
  assigned_officer?: string;
  assigned_department?: string;
  incident_id?: string;
  escalation_status?: string;
  sla_hours?: number;
  deadline?: string;
  sla_metrics?: SLAMetrics;
  created_at: string;
}

export function OfficerDashboard() {
  const [activeTab, setActiveTab] = useState<"overview" | "incidents" | "complaints">("overview");
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [incidents, setIncidents] = useState<IncidentItem[]>([]);
  const [complaints, setComplaints] = useState<ComplaintItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);
  const [selectedComplaintId, setSelectedComplaintId] = useState<string | null>(null);

  // Filters
  const [deptFilter, setDeptFilter] = useState<string>("ALL");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [slaFilter, setSlaFilter] = useState<string>("ALL");
  const [incidentFilter, setIncidentFilter] = useState<"ALL" | "EMERGING" | "CRITICAL">("ALL");
  const [incidentSortBy, setIncidentSortBy] = useState<"urgency" | "complaints" | "recent">("urgency");
  const [searchQuery, setSearchQuery] = useState<string>("");

  const fetchDashboardData = async () => {
    setLoading(true);
    try {
      // 1. Fetch stats
      const sRes = await fetch("http://127.0.0.1:8000/api/dashboard/stats");
      if (sRes.ok) {
        setStats(await sRes.json());
      }

      // 2. Fetch incidents with urgency sorting
      const iRes = await fetch("http://127.0.0.1:8000/api/incidents?limit=50&sort_by=urgency");
      if (iRes.ok) {
        const iData = await iRes.json();
        setIncidents(iData.incidents || []);
      }

      // 3. Fetch complaints
      const cRes = await fetch("http://127.0.0.1:8000/api/complaints?limit=100");
      if (cRes.ok) {
        const cData = await cRes.json();
        setComplaints(cData.complaints || []);
      }
    } catch (err) {
      console.error("Failed to load dashboard data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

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

  // If inspecting an incident detail
  if (selectedIncidentId) {
    return (
      <>
        <IncidentDetailView
          incidentId={selectedIncidentId}
          onBack={() => setSelectedIncidentId(null)}
          onSelectComplaint={(cId) => setSelectedComplaintId(cId)}
        />
        {selectedComplaintId && (
          <ComplaintDetailModal
            complaintId={selectedComplaintId}
            onClose={() => setSelectedComplaintId(null)}
            onUpdateSuccess={fetchDashboardData}
          />
        )}
      </>
    );
  }

  // Filter complaints
  const filteredComplaints = complaints.filter((c) => {
    if (deptFilter !== "ALL" && (c.department || c.category) !== deptFilter) return false;
    if (statusFilter !== "ALL" && c.status !== statusFilter) return false;
    if (slaFilter === "ESCALATED" && !(c.escalation_status === "ESCALATED" || c.sla_metrics?.is_escalated)) return false;
    if (slaFilter === "BREACHED" && !(c.sla_metrics?.sla_state === "SLA_BREACHED" || c.sla_metrics?.is_overdue)) return false;
    if (slaFilter === "APPROACHING" && c.sla_metrics?.sla_state !== "APPROACHING_SLA") return false;
    if (slaFilter === "WITHIN_SLA" && c.sla_metrics?.sla_state !== "WITHIN_SLA") return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const matchText = c.complaint_text.toLowerCase().includes(q);
      const matchId = c.id.toLowerCase().includes(q);
      const matchLoc = (c.location || "").toLowerCase().includes(q);
      return matchText || matchId || matchLoc;
    }
    return true;
  });

  // Top Critical Incident (Ward 14 centerpiece demo)
  const topCriticalIncident = incidents.find((i) => (i.location_ward?.includes("Ward 14") || i.title.includes("Ward 14"))) || incidents[0];

  return (
    <div className="flex flex-col gap-6 max-w-7xl mx-auto pb-12 animate-in fade-in duration-300">
      {/* Dashboard Top Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-6 rounded-3xl bg-slate-900/90 border border-slate-800 backdrop-blur-md shadow-xl">
        <div className="flex items-center gap-3.5">
          <div className="w-12 h-12 rounded-2xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
            <Building2 className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl sm:text-2xl font-black text-white tracking-tight">
                Municipal Operations Command
              </h1>
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
                LIVE
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Officer Console · Rajesh Kumar (Water Supply & Urban Infrastructure)
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 self-stretch sm:self-auto">
          <button
            onClick={fetchDashboardData}
            disabled={loading}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold flex items-center gap-2 transition cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-indigo-400" : ""}`} />
            <span>Refresh Sync</span>
          </button>
        </div>
      </div>

      {/* KPI STATISTICS CARDS */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <span className="text-[11px] font-medium text-slate-400 uppercase tracking-wider block">Total Grievances</span>
          <div className="text-2xl font-black text-white mt-1">{stats?.total_complaints ?? complaints.length}</div>
          <span className="text-[10px] text-slate-500 block mt-0.5">Across 8 Departments</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <span className="text-[11px] font-medium text-amber-400 uppercase tracking-wider block">Pending</span>
          <div className="text-2xl font-black text-amber-300 mt-1">{stats?.pending ?? 0}</div>
          <span className="text-[10px] text-slate-500 block mt-0.5">Submitted / Analyzed</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <span className="text-[11px] font-medium text-indigo-400 uppercase tracking-wider block">In Progress</span>
          <div className="text-2xl font-black text-indigo-300 mt-1">{stats?.in_progress ?? 0}</div>
          <span className="text-[10px] text-slate-500 block mt-0.5">Assigned & Deployed</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <span className="text-[11px] font-medium text-emerald-400 uppercase tracking-wider block">Resolved</span>
          <div className="text-2xl font-black text-emerald-300 mt-1">{stats?.resolved ?? 0}</div>
          <span className="text-[10px] text-slate-500 block mt-0.5">Action Reports Logged</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <span className="text-[11px] font-medium text-rose-400 uppercase tracking-wider block">Critical Severity</span>
          <div className="text-2xl font-black text-rose-300 mt-1">{stats?.critical ?? 0}</div>
          <span className="text-[10px] text-slate-500 block mt-0.5">Urgent Risk Score</span>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <span className="text-[11px] font-medium text-purple-400 uppercase tracking-wider block">Active Clusters</span>
          <div className="text-2xl font-black text-purple-300 mt-1">{stats?.active_incidents ?? incidents.length}</div>
          <span className="text-[10px] text-slate-500 block mt-0.5">Grouped Incidents</span>
        </div>

        <button
          onClick={() => {
            setActiveTab("complaints");
            setSlaFilter("ESCALATED");
          }}
          className={`p-4 rounded-2xl border transition text-left cursor-pointer ${
            (stats?.escalated ?? 0) > 0
              ? "bg-rose-950/40 border-rose-500/50 hover:bg-rose-950/60 shadow-lg shadow-rose-950/30"
              : "bg-slate-900/80 border-slate-800"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium text-rose-400 uppercase tracking-wider block">SLA Breached</span>
            {(stats?.escalated ?? 0) > 0 && <Flame className="w-3.5 h-3.5 text-rose-400 animate-bounce" />}
          </div>
          <div className="text-2xl font-black text-rose-300 mt-1">{stats?.escalated ?? 0}</div>
          <span className="text-[10px] text-rose-300/80 block mt-0.5">Escalated Queue →</span>
        </button>
      </div>

      {/* Main Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-800 pb-3">
        <button
          onClick={() => setActiveTab("overview")}
          className={`px-5 py-2.5 rounded-2xl text-xs sm:text-sm font-bold transition flex items-center gap-2 cursor-pointer ${
            activeTab === "overview"
              ? "bg-indigo-600 text-white shadow-lg shadow-indigo-600/30"
              : "bg-slate-900 text-slate-400 hover:text-slate-200"
          }`}
        >
          <BarChart3 className="w-4 h-4" />
          <span>Operational Overview</span>
        </button>

        <button
          onClick={() => setActiveTab("incidents")}
          className={`px-5 py-2.5 rounded-2xl text-xs sm:text-sm font-bold transition flex items-center gap-2 cursor-pointer ${
            activeTab === "incidents"
              ? "bg-indigo-600 text-white shadow-lg shadow-indigo-600/30"
              : "bg-slate-900 text-slate-400 hover:text-slate-200"
          }`}
        >
          <Layers className="w-4 h-4" />
          <span>Incident Clusters ({incidents.length})</span>
        </button>

        <button
          onClick={() => setActiveTab("complaints")}
          className={`px-5 py-2.5 rounded-2xl text-xs sm:text-sm font-bold transition flex items-center gap-2 cursor-pointer ${
            activeTab === "complaints"
              ? "bg-indigo-600 text-white shadow-lg shadow-indigo-600/30"
              : "bg-slate-900 text-slate-400 hover:text-slate-200"
          }`}
        >
          <FileText className="w-4 h-4" />
          <span>Grievance Reports ({complaints.length})</span>
        </button>
      </div>

      {/* TAB 1: OPERATIONAL OVERVIEW */}
      {activeTab === "overview" && (
        <div className="flex flex-col gap-6">
          {/* THE HIGHLIGHTED CRITICAL INCIDENT CARD (WARD 14 DEMO CENTERPIECE CALLOUT) */}
          {topCriticalIncident && (
            <div className="p-6 sm:p-8 rounded-3xl bg-gradient-to-r from-rose-950/40 via-slate-900 to-indigo-950/40 border border-rose-500/40 shadow-2xl flex flex-col md:flex-row items-start md:items-center justify-between gap-6 relative overflow-hidden">
              <div className="absolute top-0 right-0 w-80 h-80 bg-rose-500/10 blur-[100px] rounded-full pointer-events-none" />

              <div className="flex flex-col gap-3 max-w-2xl relative z-10">
                <div className="flex flex-wrap items-center gap-2.5">
                  <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-black bg-rose-500/30 text-rose-200 border border-rose-500/50 uppercase tracking-wide animate-pulse">
                    <Flame className="w-3.5 h-3.5 text-rose-400" />
                    Major Incident Detected ({topCriticalIncident.complaint_count} Grievances)
                  </span>

                  {/* Urgency Score & Level Badge */}
                  {topCriticalIncident.urgency_score !== undefined && (
                    <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-extrabold bg-rose-950/80 text-rose-300 border border-rose-500/60 shadow-lg shadow-rose-950/40">
                      <ShieldAlert className="w-3.5 h-3.5 text-rose-400" />
                      <span>Urgency: {topCriticalIncident.urgency_score}/100</span>
                      <span className="opacity-80">({topCriticalIncident.urgency_level || "CRITICAL"})</span>
                    </span>
                  )}

                  {/* Emerging Incident Badge */}
                  {topCriticalIncident.emerging && (
                    <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-black bg-amber-500/20 text-amber-300 border border-amber-500/50 animate-bounce">
                      <span>⚡ EMERGING INCIDENT</span>
                    </span>
                  )}

                  <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                    {topCriticalIncident.department}
                  </span>
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30 flex items-center gap-1">
                    <TrendingUp className="w-3 h-3" />
                    +{topCriticalIncident.trend_pct}% in 48h
                  </span>
                </div>

                <div>
                  <h2 className="text-xl sm:text-2xl font-black text-white tracking-tight">
                    {topCriticalIncident.title}
                  </h2>
                  <p className="text-xs sm:text-sm text-slate-300 mt-1 leading-relaxed">
                    RAHAT pgvector clustering grouped {topCriticalIncident.complaint_count} distinct citizen submissions into this central incident. Automated resolution brief & field dispatch recommended.
                  </p>
                  {topCriticalIncident.why_urgent && (
                    <p className="text-xs text-amber-300/90 mt-1 font-medium bg-amber-950/30 border border-amber-500/20 px-3 py-1.5 rounded-xl">
                      <span className="font-bold text-amber-400">Intelligence Rationale: </span>
                      {topCriticalIncident.why_urgent}
                    </p>
                  )}
                </div>

                <div className="flex items-center gap-4 text-xs text-slate-400">
                  <span>First reported: {formatDate(topCriticalIncident.first_seen)}</span>
                  <span>·</span>
                  <span>Latest activity: {formatDate(topCriticalIncident.last_seen)}</span>
                </div>
              </div>

              <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 w-full md:w-auto relative z-10">
                <button
                  onClick={() => setSelectedIncidentId(topCriticalIncident.id)}
                  className="px-6 py-3.5 rounded-2xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-sm shadow-xl shadow-indigo-600/30 flex items-center justify-center gap-2 transition cursor-pointer"
                >
                  <Sparkles className="w-4 h-4 text-amber-300" />
                  <span>Open AI Resolution Brief</span>
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}

          {/* Quick Incidents Cluster Grid */}
          <div className="flex flex-col gap-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Layers className="w-4 h-4 text-indigo-400" />
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-300">
                  Active Incident Clusters ({incidents.length})
                </h3>
              </div>
              <button
                onClick={() => setActiveTab("incidents")}
                className="text-xs font-semibold text-indigo-400 hover:text-indigo-300 transition flex items-center gap-1"
              >
                <span>View all clusters</span>
                <ChevronRight className="w-3 h-3" />
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {incidents.slice(0, 6).map((inc) => (
                <div
                  key={inc.id}
                  onClick={() => setSelectedIncidentId(inc.id)}
                  className="p-5 rounded-2xl bg-slate-900/70 border border-slate-800 hover:border-indigo-500/50 hover:bg-slate-800/50 transition cursor-pointer group flex flex-col justify-between gap-4 shadow-lg"
                >
                  <div className="flex flex-col gap-2.5">
                    <div className="flex items-center justify-between gap-1 flex-wrap">
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                        {inc.department}
                      </span>
                      <div className="flex items-center gap-1.5">
                        {inc.emerging && (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-amber-500/20 text-amber-300 border border-amber-500/40">
                            ⚡ EMERGING
                          </span>
                        )}
                        {inc.urgency_score !== undefined && (
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-extrabold border ${
                            inc.urgency_score >= 80
                              ? "bg-rose-500/20 text-rose-300 border-rose-500/40"
                              : inc.urgency_score >= 60
                              ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                              : inc.urgency_score >= 40
                              ? "bg-indigo-500/20 text-indigo-300 border-indigo-500/40"
                              : "bg-slate-800 text-slate-300 border-slate-700"
                          }`}>
                            Urgency {inc.urgency_score}
                          </span>
                        )}
                      </div>
                    </div>

                    <h4 className="text-sm font-bold text-white group-hover:text-indigo-300 transition line-clamp-1">
                      {inc.title}
                    </h4>

                    <p className="text-xs text-slate-400 line-clamp-2">
                      {inc.ai_brief?.explanation || "Clustered grievance reports under active municipal investigation."}
                    </p>
                  </div>

                  <div className="flex items-center justify-between pt-3 border-t border-slate-800 text-xs text-slate-400">
                    <div className="flex items-center gap-1.5 font-semibold text-slate-300">
                      <FileText className="w-3.5 h-3.5 text-indigo-400" />
                      <span>{inc.complaint_count} Grievances</span>
                    </div>

                    <div className="flex items-center gap-1 text-emerald-400 font-bold text-[11px]">
                      <Sparkles className="w-3 h-3 text-amber-300" />
                      <span>AI Brief Ready</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: ALL INCIDENTS VIEW */}
      {activeTab === "incidents" && (
        <div className="flex flex-col gap-5">
          {/* Incident Filters & Sorting Toolbar */}
          <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800 flex flex-wrap items-center justify-between gap-3 shadow-md">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Filter:</span>
              <button
                onClick={() => setIncidentFilter("ALL")}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer ${
                  incidentFilter === "ALL"
                    ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/30"
                    : "bg-slate-950 text-slate-400 hover:text-white border border-slate-800"
                }`}
              >
                All Clusters ({incidents.length})
              </button>
              <button
                onClick={() => setIncidentFilter("EMERGING")}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer flex items-center gap-1 ${
                  incidentFilter === "EMERGING"
                    ? "bg-amber-600 text-white shadow-md shadow-amber-600/30"
                    : "bg-slate-950 text-amber-400 hover:text-amber-300 border border-slate-800"
                }`}
              >
                <span>⚡ Emerging Only</span>
                <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-amber-500/20">
                  {incidents.filter((i) => i.emerging).length}
                </span>
              </button>
              <button
                onClick={() => setIncidentFilter("CRITICAL")}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer flex items-center gap-1 ${
                  incidentFilter === "CRITICAL"
                    ? "bg-rose-600 text-white shadow-md shadow-rose-600/30"
                    : "bg-slate-950 text-rose-400 hover:text-rose-300 border border-slate-800"
                }`}
              >
                <span>🚨 Critical Urgency</span>
                <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-rose-500/20">
                  {incidents.filter((i) => (i.urgency_score || 0) >= 80).length}
                </span>
              </button>
            </div>

            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-slate-400">Sort By:</span>
              <select
                value={incidentSortBy}
                onChange={(e) => setIncidentSortBy(e.target.value as any)}
                className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-1.5 text-slate-200 text-xs font-semibold"
              >
                <option value="urgency">🔥 Urgency Score (High to Low)</option>
                <option value="complaints">👥 Complaint Count</option>
                <option value="recent">⏱️ Recently Active</option>
              </select>
            </div>
          </div>

          {/* Incidents Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {incidents
              .filter((inc) => {
                if (incidentFilter === "EMERGING") return inc.emerging;
                if (incidentFilter === "CRITICAL") return (inc.urgency_score || 0) >= 80;
                return true;
              })
              .sort((a, b) => {
                if (incidentSortBy === "urgency") return (b.urgency_score || 0) - (a.urgency_score || 0);
                if (incidentSortBy === "complaints") return b.complaint_count - a.complaint_count;
                if (incidentSortBy === "recent") return new Date(b.last_seen).getTime() - new Date(a.last_seen).getTime();
                return 0;
              })
              .map((inc) => (
                <div
                  key={inc.id}
                  onClick={() => setSelectedIncidentId(inc.id)}
                  className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 hover:border-indigo-500/50 transition cursor-pointer flex flex-col justify-between gap-4 shadow-xl group"
                >
                  <div className="flex flex-col gap-3">
                    <div className="flex items-center justify-between gap-1 flex-wrap">
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                        {inc.department}
                      </span>
                      <div className="flex items-center gap-1.5 flex-wrap">
                        {inc.emerging && (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-amber-500/20 text-amber-300 border border-amber-500/40">
                            ⚡ EMERGING
                          </span>
                        )}
                        {inc.urgency_score !== undefined && (
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-extrabold border ${
                            inc.urgency_score >= 80
                              ? "bg-rose-500/20 text-rose-300 border-rose-500/40"
                              : inc.urgency_score >= 60
                              ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                              : "bg-slate-800 text-slate-300 border-slate-700"
                          }`}>
                            Urgency {inc.urgency_score}/100 ({inc.urgency_level})
                          </span>
                        )}
                      </div>
                    </div>

                    <h3 className="text-base font-bold text-white group-hover:text-indigo-300 transition">
                      {inc.title}
                    </h3>

                    <p className="text-xs text-slate-300 leading-relaxed line-clamp-3">
                      {inc.ai_brief?.explanation || "Municipal incident group aggregating citizen grievances."}
                    </p>

                    {inc.why_urgent && (
                      <div className="p-2.5 rounded-xl bg-slate-950/90 border border-slate-800 text-[11px] text-slate-300">
                        <span className="font-bold text-amber-400 block mb-0.5">Urgency Rationale:</span>
                        <span className="line-clamp-2">{inc.why_urgent}</span>
                      </div>
                    )}
                  </div>

                  <div className="flex items-center justify-between pt-3 border-t border-slate-800 text-xs">
                    <span className="text-slate-400 font-medium">{inc.complaint_count} Related Complaints</span>
                    <span className="text-indigo-400 font-bold group-hover:translate-x-1 transition flex items-center gap-1">
                      <span>Inspect Brief</span>
                      <ChevronRight className="w-3.5 h-3.5" />
                    </span>
                  </div>
                </div>
              ))}
          </div>
        </div>
      )}

      {/* TAB 3: GRIEVANCE REPORTS MANAGEMENT TABLE */}
      {activeTab === "complaints" && (
        <div className="p-6 rounded-3xl bg-slate-900/80 border border-slate-800 flex flex-col gap-5 shadow-xl">
          {/* Table Filter Controls */}
          <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
              <input
                type="text"
                placeholder="Search grievances, ID, location..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-2 text-slate-200 text-xs focus:ring-1 focus:ring-indigo-500"
              />
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              <select
                value={deptFilter}
                onChange={(e) => setDeptFilter(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-slate-300 text-xs"
              >
                <option value="ALL">All Departments</option>
                <option value="Water Supply">Water Supply</option>
                <option value="Roads & Infrastructure">Roads & Infrastructure</option>
                <option value="Sanitation & Waste Management">Sanitation & Waste</option>
                <option value="Street Lighting">Street Lighting</option>
                <option value="Electricity & Power">Electricity & Power</option>
                <option value="Public Health & Safety">Public Health</option>
                <option value="Drainage & Sewage">Drainage & Sewage</option>
                <option value="Parks & Environment">Parks & Environment</option>
              </select>

              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-slate-300 text-xs"
              >
                <option value="ALL">All Statuses</option>
                <option value="SUBMITTED">SUBMITTED</option>
                <option value="ANALYZED">ANALYZED</option>
                <option value="ASSIGNED">ASSIGNED</option>
                <option value="IN_PROGRESS">IN_PROGRESS</option>
                <option value="RESOLVED">RESOLVED</option>
                <option value="CLOSED">CLOSED</option>
              </select>

              <select
                value={slaFilter}
                onChange={(e) => setSlaFilter(e.target.value)}
                className={`border rounded-xl px-3 py-2 text-xs font-semibold ${
                  slaFilter === "ESCALATED" || slaFilter === "BREACHED"
                    ? "bg-rose-950/60 border-rose-500/60 text-rose-300"
                    : "bg-slate-950 border-slate-800 text-slate-300"
                }`}
              >
                <option value="ALL">All SLA States</option>
                <option value="ESCALATED">🚨 Escalated / Breached</option>
                <option value="APPROACHING">⚠️ Approaching SLA (&lt;25%)</option>
                <option value="WITHIN_SLA">⏱️ Within SLA</option>
              </select>
            </div>
          </div>

          {/* Complaints Table */}
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-950/70 text-slate-400 uppercase text-[10px] tracking-wider border-b border-slate-800">
                <tr>
                  <th className="py-3.5 px-4 rounded-l-xl">ID</th>
                  <th className="py-3.5 px-4">Grievance Report</th>
                  <th className="py-3.5 px-4">Department</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">SLA Performance</th>
                  <th className="py-3.5 px-4">Officer Assigned</th>
                  <th className="py-3.5 px-4">Created</th>
                  <th className="py-3.5 px-4 text-right rounded-r-xl">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/50">
                {filteredComplaints.map((comp) => {
                  const isOverdue = comp.sla_metrics?.is_overdue || comp.sla_metrics?.sla_state === "SLA_BREACHED";
                  const isApproaching = comp.sla_metrics?.sla_state === "APPROACHING_SLA";
                  const isEscalated = comp.escalation_status === "ESCALATED" || comp.sla_metrics?.is_escalated;
                  const isResolved = comp.status === "RESOLVED" || comp.status === "CLOSED";

                  return (
                    <tr
                      key={comp.id}
                      onClick={() => setSelectedComplaintId(comp.id)}
                      className={`hover:bg-slate-800/40 transition group cursor-pointer ${
                        isEscalated && !isResolved ? "bg-rose-950/10" : ""
                      }`}
                    >
                      <td className="py-3.5 px-4 font-mono text-[11px] text-slate-400 group-hover:text-indigo-300">
                        {comp.id.slice(0, 8)}...
                      </td>
                      <td className="py-3.5 px-4 max-w-xs">
                        <div className="flex items-center gap-1.5">
                          {isEscalated && !isResolved && (
                            <Flame className="w-3.5 h-3.5 text-rose-400 flex-shrink-0 animate-pulse" />
                          )}
                          <p className="truncate font-medium text-slate-200">{comp.complaint_text}</p>
                        </div>
                      </td>
                      <td className="py-3.5 px-4 text-slate-300 font-medium">
                        {comp.department || comp.category}
                      </td>
                      <td className="py-3.5 px-4">
                        <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                          comp.status === "RESOLVED"
                            ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/30"
                            : comp.status === "IN_PROGRESS"
                            ? "bg-amber-500/20 text-amber-300 border-amber-500/30"
                            : "bg-slate-800 text-slate-300 border-slate-700"
                        }`}>
                          {comp.status}
                        </span>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="flex items-center gap-1.5">
                          {isResolved ? (
                            <span className="px-2 py-0.5 rounded-md text-[10px] font-semibold bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                              Resolved
                            </span>
                          ) : isOverdue ? (
                            <span className="px-2 py-0.5 rounded-md text-[10px] font-extrabold bg-rose-500/20 text-rose-300 border border-rose-500/40 flex items-center gap-1">
                              <Flame className="w-3 h-3 text-rose-400" />
                              {comp.sla_metrics?.time_remaining_formatted || "Overdue"}
                            </span>
                          ) : isApproaching ? (
                            <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30 flex items-center gap-1">
                              <Clock className="w-3 h-3 text-amber-400" />
                              {comp.sla_metrics?.time_remaining_formatted || "Approaching"}
                            </span>
                          ) : (
                            <span className="px-2 py-0.5 rounded-md text-[10px] font-medium bg-slate-800 text-slate-300 border border-slate-700">
                              {comp.sla_metrics?.time_remaining_formatted || `${comp.sla_hours || 48}h window`}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="py-3.5 px-4 text-slate-300">
                        {comp.assigned_officer ? (
                          <span className="text-indigo-300 font-medium">{comp.assigned_officer}</span>
                        ) : (
                          <span className="text-slate-500 italic">Unassigned</span>
                        )}
                      </td>
                      <td className="py-3.5 px-4 text-[11px] text-slate-500">
                        {formatDate(comp.created_at)}
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setSelectedComplaintId(comp.id);
                          }}
                          className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-indigo-300 text-xs font-semibold transition"
                        >
                          Inspect
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Complaint Detail Operations Modal */}
      {selectedComplaintId && (
        <ComplaintDetailModal
          complaintId={selectedComplaintId}
          onClose={() => setSelectedComplaintId(null)}
          onUpdateSuccess={fetchDashboardData}
        />
      )}
    </div>
  );
}
