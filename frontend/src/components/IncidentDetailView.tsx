"use client";

import { useState, useEffect } from "react";
import {
  AlertTriangle,
  Flame,
  TrendingUp,
  Clock,
  MapPin,
  Building2,
  CheckCircle2,
  Users,
  Sparkles,
  ArrowLeft,
  FileText,
  ChevronRight,
  RefreshCw,
  ShieldAlert,
  HelpCircle,
  Tag,
  ExternalLink
} from "lucide-react";

interface AIResolutionBrief {
  explanation?: string;
  recommended_action?: string;
  common_keywords?: string[];
  evidence_samples?: string[];
  location?: string;
  complaint_count?: number;
  trend_pct?: number;
}

interface IncidentUrgencyFactors {
  severity_score: number;
  impact_score: number;
  trend_score: number;
  sla_score: number;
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
  created_at: string;
  sla_hours?: number;
  deadline?: string;
  escalation_status?: string;
  sla_metrics?: SLAMetrics;
}

interface IncidentData {
  id: string;
  title: string;
  department: string;
  severity: number;
  status: string;
  complaint_count: number;
  first_seen: string;
  last_seen: string;
  location_ward?: string;
  ai_brief?: AIResolutionBrief;
  trend_pct: number;
  urgency_score?: number;
  urgency_level?: string;
  why_urgent?: string;
  factors?: IncidentUrgencyFactors;
  emerging?: boolean;
  emerging_reason?: string;
  complaints?: ComplaintItem[];
}

interface IncidentDetailViewProps {
  incidentId: string;
  onBack: () => void;
  onSelectComplaint: (complaintId: string) => void;
}

export function IncidentDetailView({ incidentId, onBack, onSelectComplaint }: IncidentDetailViewProps) {
  const [incident, setIncident] = useState<IncidentData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchIncidentDetail = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/incidents/${incidentId}`);
      if (!res.ok) {
        throw new Error(`Failed to load incident (${res.status})`);
      }
      const data = await res.json();
      setIncident(data);
    } catch (err: any) {
      setError(err.message || "Failed to fetch incident details.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIncidentDetail();
  }, [incidentId]);

  const formatDate = (isoStr?: string) => {
    if (!isoStr) return "N/A";
    try {
      const d = new Date(isoStr);
      return d.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit"
      });
    } catch {
      return isoStr;
    }
  };

  const getSeverityBadge = (severity: number) => {
    if (severity >= 8) {
      return (
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-rose-500/20 text-rose-300 border border-rose-500/40">
          <ShieldAlert className="w-3.5 h-3.5" /> CRITICAL (Severity {severity}/10)
        </span>
      );
    }
    if (severity >= 6) {
      return (
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-amber-500/20 text-amber-300 border border-amber-500/40">
          <AlertTriangle className="w-3.5 h-3.5" /> HIGH (Severity {severity}/10)
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
        <CheckCircle2 className="w-3.5 h-3.5" /> MODERATE (Severity {severity}/10)
      </span>
    );
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center p-16 gap-4 text-slate-400">
        <RefreshCw className="w-8 h-8 animate-spin text-indigo-400" />
        <p className="text-sm font-medium">Synthesizing AI Resolution Brief & cluster data...</p>
      </div>
    );
  }

  if (error || !incident) {
    return (
      <div className="p-8 rounded-2xl bg-rose-950/30 border border-rose-800 text-rose-200 flex flex-col gap-4">
        <div className="flex items-center gap-3">
          <AlertTriangle className="w-6 h-6 text-rose-400" />
          <h3 className="font-bold text-lg">Failed to Load Incident</h3>
        </div>
        <p className="text-sm text-rose-300">{error || "Incident not found"}</p>
        <button
          onClick={onBack}
          className="self-start px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-semibold transition"
        >
          Return to Incidents
        </button>
      </div>
    );
  }

  const brief = incident.ai_brief || {};
  const isCritical = incident.severity >= 8 || incident.complaint_count >= 10;

  return (
    <div className="flex flex-col gap-6 w-full animate-in fade-in duration-300">
      {/* Top Bar with Navigation */}
      <div className="flex items-center justify-between">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 text-xs sm:text-sm font-medium transition cursor-pointer"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Incidents List
        </button>

        <div className="flex items-center gap-2">
          <button
            onClick={fetchIncidentDetail}
            className="p-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-400 hover:text-slate-200 text-xs transition cursor-pointer"
            title="Refresh Incident Details"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <span className="font-mono text-[11px] text-slate-500 bg-slate-900/60 px-2.5 py-1 rounded-lg border border-slate-800">
            ID: {incident.id.slice(0, 8)}...
          </span>
        </div>
      </div>

      {/* Incident Hero Card (DEMO CENTERPIECE BANNER) */}
      <div className={`p-6 sm:p-8 rounded-3xl border relative overflow-hidden shadow-2xl ${
        isCritical
          ? "bg-gradient-to-br from-slate-900 via-rose-950/20 to-slate-950 border-rose-500/40 shadow-rose-950/30"
          : "bg-gradient-to-br from-slate-900 via-indigo-950/20 to-slate-950 border-indigo-500/40 shadow-indigo-950/30"
      }`}>
        <div className="absolute top-0 right-0 w-96 h-96 bg-rose-500/10 blur-[120px] rounded-full pointer-events-none" />

        <div className="flex flex-col gap-5 relative z-10">
          {/* Tag row */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-slate-800 text-slate-200 border border-slate-700">
                <Building2 className="w-3.5 h-3.5 text-indigo-400" />
                {incident.department}
              </span>
              {getSeverityBadge(incident.severity)}
              <span className="px-3 py-1 rounded-full text-xs font-semibold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                Status: {incident.status}
              </span>
            </div>

            {/* Live trend velocity */}
            {incident.trend_pct > 0 && (
              <div className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-rose-500/20 text-rose-300 border border-rose-500/40 text-xs font-extrabold animate-pulse">
                <TrendingUp className="w-4 h-4 text-rose-400" />
                <span>+{incident.trend_pct}% Surge in 48-72h</span>
              </div>
            )}
          </div>

          {/* Title */}
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <span>{isCritical ? "🚨" : "📌"}</span>
              <span>{incident.title}</span>
            </h1>
            {incident.location_ward && (
              <p className="text-slate-400 text-sm flex items-center gap-1.5 mt-1.5">
                <MapPin className="w-4 h-4 text-rose-400" />
                <span>{incident.location_ward}</span>
              </p>
            )}
          </div>

          {/* Metrics Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t border-slate-800/80">
            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800">
              <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                <Users className="w-3.5 h-3.5 text-indigo-400" />
                Grievances Clustered
              </div>
              <div className="text-2xl font-black text-white mt-1">
                {incident.complaint_count}
              </div>
              <div className="text-[10px] text-slate-500 mt-0.5">Aggregated into 1 Incident</div>
            </div>

            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800">
              <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                <Flame className="w-3.5 h-3.5 text-rose-400" />
                Incident Severity
              </div>
              <div className="text-2xl font-black text-rose-300 mt-1">
                {incident.severity}/10
              </div>
              <div className="text-[10px] text-slate-500 mt-0.5">Automated Risk Score</div>
            </div>

            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800">
              <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-emerald-400" />
                First Detected
              </div>
              <div className="text-sm font-bold text-slate-200 mt-1 truncate">
                {formatDate(incident.first_seen)}
              </div>
              <div className="text-[10px] text-slate-500 mt-0.5">Initial Citizen Report</div>
            </div>

            <div className="p-3.5 rounded-2xl bg-slate-900/80 border border-slate-800">
              <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                <RefreshCw className="w-3.5 h-3.5 text-amber-400" />
                Latest Influx
              </div>
              <div className="text-sm font-bold text-slate-200 mt-1 truncate">
                {formatDate(incident.last_seen)}
              </div>
              <div className="text-[10px] text-slate-500 mt-0.5">Most Recent Citizen Report</div>
            </div>
          </div>
        </div>
      </div>

      {/* EMERGING INCIDENT ALERT BANNER (If Triggered) */}
      {incident.emerging && (
        <div className="p-5 rounded-3xl bg-gradient-to-r from-amber-950/60 via-slate-900 to-amber-950/60 border border-amber-500/50 shadow-xl flex items-center justify-between gap-4 animate-in slide-in-from-top-2 duration-300">
          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-2xl bg-amber-500/20 border border-amber-500/40 flex items-center justify-center text-amber-300 animate-bounce">
              <TrendingUp className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-black text-amber-300 uppercase tracking-wider">
                  ⚡ Emerging Incident Detected
                </span>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-500/20 text-amber-200 border border-amber-500/30">
                  ACCELERATING VELOCITY
                </span>
              </div>
              <p className="text-xs sm:text-sm text-slate-200 font-medium mt-0.5">
                {incident.emerging_reason || "Rapid influx of correlated citizen complaints detected within a short time window."}
              </p>
            </div>
          </div>
          <span className="hidden sm:inline-block px-3 py-1.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs font-bold whitespace-nowrap">
            Priority Field Triage
          </span>
        </div>
      )}

      {/* INCIDENT INTELLIGENCE & URGENCY SCORE CARD */}
      <div className="p-6 sm:p-8 rounded-3xl bg-slate-900/90 border border-slate-800 shadow-xl flex flex-col gap-6 relative overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-rose-600/20 border border-rose-500/40 flex items-center justify-center text-rose-400 shadow-inner">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg sm:text-xl font-extrabold text-white tracking-tight">
                  Incident Urgency Intelligence
                </h2>
                <span className={`px-2.5 py-0.5 rounded-full text-xs font-black border ${
                  (incident.urgency_score || 0) >= 80
                    ? "bg-rose-500/20 text-rose-300 border-rose-500/40"
                    : (incident.urgency_score || 0) >= 60
                    ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
                    : (incident.urgency_score || 0) >= 40
                    ? "bg-indigo-500/20 text-indigo-300 border-indigo-500/40"
                    : "bg-slate-800 text-slate-300 border-slate-700"
                }`}>
                  {incident.urgency_level || "CRITICAL"} PRIORITY
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Deterministic 0–100 urgency score calculated from severity, citizen report impact, trend velocity, and SLA breach risk
              </p>
            </div>
          </div>

          <div className="flex items-baseline gap-1.5 px-4 py-2 rounded-2xl bg-slate-950 border border-slate-800 shadow-inner">
            <span className="text-3xl font-black text-white">{incident.urgency_score ?? 0}</span>
            <span className="text-xs text-slate-500 font-bold">/ 100</span>
          </div>
        </div>

        {/* 4-Factor Breakdown Progress Bars */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Factor 1: Severity (40 pts) */}
          <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-col gap-2">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400 font-medium">1. Severity Weight (40%)</span>
              <span className="text-rose-300 font-bold">{incident.factors?.severity_score ?? 0} / 40 pts</span>
            </div>
            <div className="w-full bg-slate-900 h-2 rounded-full overflow-hidden">
              <div
                className="bg-rose-500 h-full rounded-full transition-all duration-500"
                style={{ width: `${((incident.factors?.severity_score ?? 0) / 40) * 100}%` }}
              />
            </div>
            <span className="text-[10px] text-slate-500">Based on {incident.severity}/10 severity index</span>
          </div>

          {/* Factor 2: Citizen Report Impact (25 pts) */}
          <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-col gap-2">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400 font-medium">2. Citizen Reports (25%)</span>
              <span className="text-indigo-300 font-bold">{incident.factors?.impact_score ?? 0} / 25 pts</span>
            </div>
            <div className="w-full bg-slate-900 h-2 rounded-full overflow-hidden">
              <div
                className="bg-indigo-500 h-full rounded-full transition-all duration-500"
                style={{ width: `${((incident.factors?.impact_score ?? 0) / 25) * 100}%` }}
              />
            </div>
            <span className="text-[10px] text-slate-500">Logarithmic volume curve ({incident.complaint_count} reports)</span>
          </div>

          {/* Factor 3: Growth & Trend (15 pts) */}
          <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-col gap-2">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400 font-medium">3. Trend Velocity (15%)</span>
              <span className="text-amber-300 font-bold">{incident.factors?.trend_score ?? 0} / 15 pts</span>
            </div>
            <div className="w-full bg-slate-900 h-2 rounded-full overflow-hidden">
              <div
                className="bg-amber-500 h-full rounded-full transition-all duration-500"
                style={{ width: `${((incident.factors?.trend_score ?? 0) / 15) * 100}%` }}
              />
            </div>
            <span className="text-[10px] text-slate-500">+{incident.trend_pct}% growth in 48-72h</span>
          </div>

          {/* Factor 4: SLA Breach Risk (20 pts) */}
          <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-col gap-2">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400 font-medium">4. SLA Breach Risk (20%)</span>
              <span className="text-emerald-300 font-bold">{incident.factors?.sla_score ?? 0} / 20 pts</span>
            </div>
            <div className="w-full bg-slate-900 h-2 rounded-full overflow-hidden">
              <div
                className="bg-emerald-500 h-full rounded-full transition-all duration-500"
                style={{ width: `${((incident.factors?.sla_score ?? 0) / 20) * 100}%` }}
              />
            </div>
            <span className="text-[10px] text-slate-500">Live active grievance deadline ratio</span>
          </div>
        </div>

        {/* Why Urgent Explanation */}
        {incident.why_urgent && (
          <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800/80 flex items-start gap-3">
            <HelpCircle className="w-4 h-4 text-indigo-400 flex-shrink-0 mt-0.5" />
            <div className="text-xs text-slate-300 leading-relaxed">
              <span className="font-bold text-white">Why this incident is urgent: </span>
              <span>{incident.why_urgent}</span>
            </div>
          </div>
        )}
      </div>

      {/* AI RESOLUTION BRIEF CARD — THE DEMO CENTERPIECE */}
      <div className="p-6 sm:p-8 rounded-3xl bg-slate-900/90 border border-indigo-500/30 shadow-xl flex flex-col gap-6 relative overflow-hidden">
        {/* Glow */}
        <div className="absolute -right-16 -top-16 w-64 h-64 bg-indigo-500/10 blur-[100px] rounded-full pointer-events-none" />

        {/* Section Header */}
        <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center text-indigo-400 shadow-inner">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg sm:text-xl font-extrabold text-white tracking-tight">
                AI Resolution Brief
              </h2>
              <p className="text-xs text-slate-400">
                Synthesized intelligence from {incident.complaint_count} citizen grievance reports
              </p>
            </div>
          </div>

          <span className="px-3 py-1 rounded-full text-[11px] font-semibold bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
            Autonomous Cluster Synthesis
          </span>
        </div>

        {/* 4 Pillars of Resolution Brief */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {/* Pillar 1: What is Happening */}
          <div className="p-5 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-col gap-2.5">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-indigo-400">
              <FileText className="w-4 h-4" />
              <span>What is Happening</span>
            </div>
            <p className="text-sm text-slate-200 leading-relaxed">
              {brief.explanation || `Localized issue affecting ${incident.location_ward || incident.department}. Cluster analysis indicates widespread disruption across the sector.`}
            </p>
          </div>

          {/* Pillar 2: Recommended Action */}
          <div className="p-5 rounded-2xl bg-gradient-to-br from-indigo-950/40 to-slate-950 border border-indigo-500/30 flex flex-col gap-2.5">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-400">
              <CheckCircle2 className="w-4 h-4" />
              <span>Recommended Municipal Action</span>
            </div>
            <p className="text-sm text-slate-100 font-medium leading-relaxed">
              {brief.recommended_action || "Dispatch immediate inspection team and notify sector supervisor for priority remediation."}
            </p>
          </div>

          {/* Pillar 3: Common Keywords & Evidence */}
          <div className="p-5 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-col gap-3">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-400">
              <Tag className="w-4 h-4" />
              <span>Extracted Keywords & Signals</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {(brief.common_keywords || ["outage", "ward", "urgent", "disruption", "pipes"]).map((kw, i) => (
                <span
                  key={i}
                  className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 text-slate-300 text-xs font-medium"
                >
                  #{kw}
                </span>
              ))}
            </div>
          </div>

          {/* Pillar 4: Real Evidence Samples from Citizens */}
          <div className="p-5 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-col gap-3">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-rose-400">
              <Users className="w-4 h-4" />
              <span>Citizen Evidence Quotes</span>
            </div>
            <div className="flex flex-col gap-2">
              {(brief.evidence_samples || []).slice(0, 3).map((quote, idx) => (
                <div
                  key={idx}
                  className="p-2.5 rounded-xl bg-slate-900/60 border border-slate-800/80 text-xs text-slate-300 italic flex items-start gap-2"
                >
                  <span className="text-slate-600 font-serif text-base leading-none">“</span>
                  <span>{quote}</span>
                </div>
              ))}
              {(!brief.evidence_samples || brief.evidence_samples.length === 0) && (
                <p className="text-xs text-slate-500 italic">No direct quotes recorded.</p>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* UNDERLYING COMPLAINTS LIST */}
      <div className="p-6 sm:p-8 rounded-3xl bg-slate-900/80 border border-slate-800 flex flex-col gap-5">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <span>Underlying Grievance Reports</span>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-800 text-indigo-300 border border-slate-700">
                {incident.complaints?.length || 0}
              </span>
            </h3>
            <p className="text-xs text-slate-400">
              Click any citizen complaint to inspect individual AI analysis, similar matches, and assignment controls
            </p>
          </div>
        </div>

        {/* Complaints Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/70 text-slate-400 uppercase text-[10px] tracking-wider border-b border-slate-800">
              <tr>
                <th className="py-3 px-4 rounded-l-xl">Complaint ID</th>
                <th className="py-3 px-4">Citizen Report</th>
                <th className="py-3 px-4">Location</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">SLA Performance</th>
                <th className="py-3 px-4">Created</th>
                <th className="py-3 px-4 text-right rounded-r-xl">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {(incident.complaints || []).map((comp) => {
                const isOverdue = comp.sla_metrics?.is_overdue || comp.sla_metrics?.sla_state === "SLA_BREACHED";
                const isApproaching = comp.sla_metrics?.sla_state === "APPROACHING_SLA";
                const isEscalated = comp.escalation_status === "ESCALATED" || comp.sla_metrics?.is_escalated;
                const isResolved = comp.status === "RESOLVED" || comp.status === "CLOSED";

                return (
                  <tr
                    key={comp.id}
                    className={`hover:bg-slate-800/40 transition group cursor-pointer ${
                      isEscalated && !isResolved ? "bg-rose-950/10" : ""
                    }`}
                    onClick={() => onSelectComplaint(comp.id)}
                  >
                    <td className="py-3.5 px-4 font-mono text-[11px] text-slate-400 group-hover:text-indigo-300">
                      {comp.id.slice(0, 8)}...
                    </td>
                    <td className="py-3.5 px-4 max-w-xs sm:max-w-md">
                      <div className="flex items-center gap-1.5">
                        {isEscalated && !isResolved && (
                          <Flame className="w-3.5 h-3.5 text-rose-400 flex-shrink-0 animate-pulse" />
                        )}
                        <p className="truncate font-medium text-slate-200">
                          {comp.complaint_text}
                        </p>
                      </div>
                    </td>
                    <td className="py-3.5 px-4 text-slate-400">
                      {comp.location || "Ward 14"}
                    </td>
                    <td className="py-3.5 px-4">
                      <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${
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
                    </td>
                    <td className="py-3.5 px-4 text-slate-500 text-[11px]">
                      {formatDate(comp.created_at)}
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          onSelectComplaint(comp.id);
                        }}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-indigo-600/20 hover:bg-indigo-600 text-indigo-300 hover:text-white text-[11px] font-semibold transition cursor-pointer"
                      >
                        <span>Inspect</span>
                        <ChevronRight className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
