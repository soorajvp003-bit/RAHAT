"use client";

import { Sparkles, Shield, AlertCircle, Clock, CheckCircle2, Zap, Brain, ArrowRight } from "lucide-react";

interface AIAnalysisCardProps {
  category?: string | null;
  department?: string | null;
  priority?: string | null;
  severity?: number | null;
  sentiment?: string | null;
  summary?: string | null;
  recommended_action?: string | null;
  sla_hours?: number | null;
  reasoning?: string[] | null;
  is_fallback?: boolean | null;
}

export function AIAnalysisCard({
  category,
  department,
  priority,
  severity,
  sentiment,
  summary,
  recommended_action,
  sla_hours,
  reasoning = [],
  is_fallback = false,
}: AIAnalysisCardProps) {
  if (!summary && !priority && !severity) {
    return null;
  }

  const getPriorityStyle = (p?: string | null) => {
    switch (p) {
      case "CRITICAL":
        return "bg-rose-500/20 text-rose-300 border-rose-500/40";
      case "HIGH":
        return "bg-amber-500/20 text-amber-300 border-amber-500/40";
      case "MEDIUM":
        return "bg-blue-500/20 text-blue-300 border-blue-500/40";
      case "LOW":
        return "bg-emerald-500/20 text-emerald-300 border-emerald-500/40";
      default:
        return "bg-slate-700/40 text-slate-300 border-slate-600";
    }
  };

  const getSentimentStyle = (s?: string | null) => {
    switch (s) {
      case "HIGHLY_NEGATIVE":
        return "text-rose-400 bg-rose-500/10 border-rose-500/20";
      case "NEGATIVE":
        return "text-amber-400 bg-amber-500/10 border-amber-500/20";
      case "POSITIVE":
        return "text-emerald-400 bg-emerald-500/10 border-emerald-500/20";
      default:
        return "text-slate-400 bg-slate-800/40 border-slate-700";
    }
  };

  const severityScore = severity ?? 5;
  const severityPercentage = Math.min(Math.max(severityScore * 10, 10), 100);
  const severityColor =
    severityScore >= 8
      ? "from-amber-500 to-rose-500"
      : severityScore >= 5
      ? "from-blue-500 to-amber-500"
      : "from-emerald-500 to-blue-500";

  return (
    <div className="w-full rounded-2xl border border-indigo-500/30 bg-gradient-to-b from-indigo-950/30 to-slate-900/90 p-5 sm:p-6 backdrop-blur-xl shadow-2xl flex flex-col gap-5">
      {/* Header Badge */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-indigo-500/20 pb-4">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-indigo-500/20 border border-indigo-500/30 text-indigo-400">
            <Brain className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h4 className="text-sm font-bold text-slate-100 flex items-center gap-1.5">
                <span>Gemini Grievance Intelligence</span>
                <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
              </h4>
              {is_fallback && (
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/40">
                  Demo Fallback Active
                </span>
              )}
            </div>
            <p className="text-[11px] text-slate-400">Automated triage, SLA classification, & action briefing</p>
          </div>
        </div>

        {/* Priority & Sentiment Pills */}
        <div className="flex items-center gap-2">
          {priority && (
            <span className={`px-2.5 py-1 rounded-lg text-xs font-bold border uppercase tracking-wider ${getPriorityStyle(priority)}`}>
              {priority} Priority
            </span>
          )}
          {sentiment && (
            <span className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold border ${getSentimentStyle(sentiment)}`}>
              {sentiment.replace("_", " ")}
            </span>
          )}
        </div>
      </div>

      {/* Severity Meter & SLA */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Severity Slider View */}
        <div className="p-3.5 rounded-xl bg-slate-950/60 border border-slate-800 flex flex-col gap-2">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold text-slate-300 flex items-center gap-1.5">
              <Zap className="w-3.5 h-3.5 text-amber-400" />
              Severity Score
            </span>
            <span className="font-mono font-bold text-slate-200">
              <span className="text-base text-indigo-400">{severityScore}</span>/10
            </span>
          </div>
          <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
            <div
              className={`h-full rounded-full bg-gradient-to-r ${severityColor} transition-all duration-500`}
              style={{ width: `${severityPercentage}%` }}
            />
          </div>
        </div>

        {/* Target Department & SLA */}
        <div className="p-3.5 rounded-xl bg-slate-950/60 border border-slate-800 flex items-center justify-between text-xs">
          <div className="flex flex-col gap-0.5">
            <span className="text-slate-400 flex items-center gap-1">
              <Shield className="w-3.5 h-3.5 text-indigo-400" />
              Assigned Dept
            </span>
            <span className="font-semibold text-slate-200">{department || category || "General"}</span>
          </div>
          <div className="flex flex-col items-end gap-0.5">
            <span className="text-slate-400 flex items-center gap-1">
              <Clock className="w-3.5 h-3.5 text-indigo-400" />
              SLA Window
            </span>
            <span className="font-semibold text-emerald-400 font-mono">{sla_hours || 48} Hours</span>
          </div>
        </div>
      </div>

      {/* Executive Summary */}
      {summary && (
        <div className="flex flex-col gap-1.5">
          <span className="text-xs font-semibold text-slate-300">Executive Summary</span>
          <p className="text-xs sm:text-sm text-slate-200 bg-slate-950/40 p-3 rounded-xl border border-slate-800/80 leading-relaxed">
            {summary}
          </p>
        </div>
      )}

      {/* Recommended Action */}
      {recommended_action && (
        <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/20 p-3.5 flex flex-col gap-1 text-xs">
          <div className="font-bold text-emerald-400 flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4" />
            <span>Recommended Municipal Action</span>
          </div>
          <p className="text-slate-200 pl-5 leading-relaxed">{recommended_action}</p>
        </div>
      )}

      {/* Reasoning Points */}
      {reasoning && reasoning.length > 0 && (
        <div className="flex flex-col gap-2 border-t border-slate-800/80 pt-3">
          <span className="text-xs font-semibold text-slate-400">AI Diagnostic Reasoning</span>
          <ul className="flex flex-col gap-1.5 text-xs text-slate-300">
            {reasoning.map((point, index) => (
              <li key={index} className="flex items-start gap-2">
                <ArrowRight className="w-3 h-3 text-indigo-400 shrink-0 mt-0.5" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
