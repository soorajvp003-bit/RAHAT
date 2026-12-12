"use client";

import { useState } from "react";
import { Send, CheckCircle, Copy, ArrowRight, AlertCircle, MapPin, Tag, Sparkles, Wand2 } from "lucide-react";
import { AIAnalysisCard } from "@/components/AIAnalysisCard";

interface CitizenComplaintFormProps {
  onComplaintCreated: (complaintId: string) => void;
}

interface CreatedComplaintData {
  id: string;
  complaint_text: string;
  location?: string | null;
  category?: string | null;
  department?: string | null;
  priority?: string | null;
  severity?: number | null;
  sentiment?: string | null;
  summary?: string | null;
  recommended_action?: string | null;
  sla_hours?: number | null;
  reasoning?: string[];
  is_fallback?: boolean;
}

export function CitizenComplaintForm({ onComplaintCreated }: CitizenComplaintFormProps) {
  const [complaintText, setComplaintText] = useState("");
  const [location, setLocation] = useState("");
  const [category, setCategory] = useState("Street Lighting");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createdComplaint, setCreatedComplaint] = useState<CreatedComplaintData | null>(null);
  const [copied, setCopied] = useState(false);

  const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

  const categories = [
    "Street Lighting",
    "Water Supply",
    "Roads & Infrastructure",
    "Sanitation & Waste Management",
    "Electricity & Power",
    "Public Health & Safety",
    "Drainage & Sewage",
    "Parks & Environment"
  ];

  const demoText = "The street lights near the central bus stand have not been working for the last two weeks. The area becomes very dark at night and people feel unsafe.";

  const loadDemoComplaint = () => {
    setComplaintText(demoText);
    setLocation("Central Bus Stand");
    setCategory("Street Lighting");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!complaintText.trim() || complaintText.trim().length < 5) {
      setError("Please describe the issue in at least 5 characters.");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const res = await fetch(`${apiBaseUrl}/api/complaints`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          complaint_text: complaintText.trim(),
          location: location.trim() || undefined,
          category: category || undefined,
        }),
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || `Server returned error ${res.status}`);
      }

      const data: CreatedComplaintData = await res.json();
      setCreatedComplaint(data);
      setComplaintText("");
      setLocation("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to submit complaint");
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = () => {
    if (createdComplaint?.id) {
      navigator.clipboard.writeText(createdComplaint.id);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="w-full flex flex-col gap-6">
      {createdComplaint ? (
        <div className="flex flex-col gap-6 animate-in fade-in duration-300">
          {/* Success Banner Card */}
          <div className="rounded-2xl border border-emerald-500/30 bg-emerald-950/20 p-6 sm:p-8 backdrop-blur-xl flex flex-col items-center text-center gap-5 shadow-2xl">
            <div className="w-14 h-14 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
              <CheckCircle className="w-8 h-8" />
            </div>

            <div className="flex flex-col gap-1.5">
              <h3 className="text-xl font-bold text-slate-100">Grievance Registered & Analyzed</h3>
              <p className="text-xs sm:text-sm text-slate-400 max-w-md">
                Your complaint has been processed by the Gemini AI triage pipeline and assigned an SLA priority.
              </p>
            </div>

            {/* Tracking ID Box */}
            <div className="w-full max-w-md p-3.5 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-between gap-3">
              <div className="flex flex-col items-start overflow-hidden">
                <span className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">Complaint Tracking ID</span>
                <span className="font-mono text-xs sm:text-sm text-emerald-400 font-bold truncate">{createdComplaint.id}</span>
              </div>
              <button
                onClick={copyToClipboard}
                className="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition flex items-center gap-1.5 text-xs shrink-0 cursor-pointer"
                title="Copy ID"
              >
                <Copy className="w-3.5 h-3.5" />
                <span>{copied ? "Copied!" : "Copy"}</span>
              </button>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-col sm:flex-row gap-3 w-full max-w-md">
              <button
                id="track-new-complaint-btn"
                onClick={() => onComplaintCreated(createdComplaint.id)}
                className="flex-1 py-3 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-semibold text-sm transition flex items-center justify-center gap-2 shadow-lg shadow-emerald-500/20 cursor-pointer"
              >
                <span>View Live Tracker</span>
                <ArrowRight className="w-4 h-4" />
              </button>
              <button
                onClick={() => setCreatedComplaint(null)}
                className="py-3 px-4 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 font-medium text-sm transition border border-slate-700 cursor-pointer"
              >
                Submit Another
              </button>
            </div>
          </div>

          {/* AI Analysis Card */}
          <AIAnalysisCard
            category={createdComplaint.category}
            department={createdComplaint.department}
            priority={createdComplaint.priority}
            severity={createdComplaint.severity}
            sentiment={createdComplaint.sentiment}
            summary={createdComplaint.summary}
            recommended_action={createdComplaint.recommended_action}
            sla_hours={createdComplaint.sla_hours}
            reasoning={createdComplaint.reasoning}
            is_fallback={createdComplaint.is_fallback}
          />
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="rounded-2xl border border-slate-800 bg-slate-900/80 p-6 sm:p-8 backdrop-blur-xl flex flex-col gap-5 shadow-2xl">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
            <div>
              <h2 className="text-xl font-bold text-slate-100">Submit a Civic Grievance</h2>
              <p className="text-xs text-slate-400">
                AI analyzes your complaint in real-time, assigning severity & routing to departments.
              </p>
            </div>

            {/* Quick Demo Pre-fill Button */}
            <button
              type="button"
              id="load-demo-btn"
              onClick={loadDemoComplaint}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 text-xs font-medium transition cursor-pointer self-start sm:self-auto"
            >
              <Wand2 className="w-3.5 h-3.5 text-indigo-400" />
              <span>Fill Rehearsed Demo Complaint</span>
            </button>
          </div>

          {error && (
            <div className="rounded-xl bg-rose-500/10 border border-rose-500/20 p-3.5 flex items-center gap-2.5 text-rose-300 text-xs">
              <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Grievance Text */}
          <div className="flex flex-col gap-2">
            <label htmlFor="complaint-text" className="text-xs font-semibold text-slate-300 flex items-center justify-between">
              <span>Issue Description <span className="text-rose-400">*</span></span>
              <span className="text-[11px] text-slate-500 font-normal">Min. 5 characters</span>
            </label>
            <textarea
              id="complaint-text"
              required
              rows={4}
              value={complaintText}
              onChange={(e) => setComplaintText(e.target.value)}
              placeholder="e.g., The street lights near the central bus stand have not been working for the last two weeks..."
              className="w-full rounded-xl bg-slate-950/60 border border-slate-800 focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 p-3.5 text-sm text-slate-200 placeholder-slate-500 transition resize-none outline-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Location */}
            <div className="flex flex-col gap-2">
              <label htmlFor="complaint-location" className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-indigo-400" />
                <span>Location / Landmark</span>
              </label>
              <input
                id="complaint-location"
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="e.g., Central Bus Stand"
                className="w-full rounded-xl bg-slate-950/60 border border-slate-800 focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 p-3 text-sm text-slate-200 placeholder-slate-500 transition outline-none"
              />
            </div>

            {/* Category */}
            <div className="flex flex-col gap-2">
              <label htmlFor="complaint-category" className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                <Tag className="w-3.5 h-3.5 text-indigo-400" />
                <span>Initial Category (AI will refine)</span>
              </label>
              <select
                id="complaint-category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full rounded-xl bg-slate-950/60 border border-slate-800 focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 p-3 text-sm text-slate-200 transition outline-none cursor-pointer"
              >
                {categories.map((cat) => (
                  <option key={cat} value={cat} className="bg-slate-900 text-slate-200">
                    {cat}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <button
            id="submit-complaint-btn"
            type="submit"
            disabled={loading}
            className="w-full py-3 px-4 rounded-xl bg-indigo-500 hover:bg-indigo-600 disabled:opacity-50 text-white font-semibold text-sm transition flex items-center justify-center gap-2 shadow-lg shadow-indigo-500/25 active:scale-[0.99] cursor-pointer mt-2"
          >
            {loading ? (
              <div className="flex items-center gap-2">
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                <span>Processing AI Triage & Analysis...</span>
              </div>
            ) : (
              <>
                <Sparkles className="w-4 h-4 text-indigo-200" />
                <span>Submit & Run AI Analysis</span>
              </>
            )}
          </button>
        </form>
      )}
    </div>
  );
}
