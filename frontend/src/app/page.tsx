"use client";

import { useState } from "react";
import { PlusCircle, Search, Sparkles, Building2, Shield, UserCheck, LayoutDashboard } from "lucide-react";
import { CitizenComplaintForm } from "@/components/CitizenComplaintForm";
import { CitizenTrackingView } from "@/components/CitizenTrackingView";
import { OfficerDashboard } from "@/components/OfficerDashboard";

export default function Home() {
  const [portalMode, setPortalMode] = useState<"citizen" | "officer">("officer");
  const [activeCitizenTab, setActiveCitizenTab] = useState<"submit" | "track">("submit");
  const [trackedId, setTrackedId] = useState<string>("");

  const handleComplaintCreated = (complaintId: string) => {
    setTrackedId(complaintId);
    setActiveCitizenTab("track");
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center justify-start p-3 sm:p-6 lg:p-8 antialiased selection:bg-indigo-500 selection:text-white relative overflow-x-hidden">
      {/* Dynamic Ambient Background Glows */}
      <div className="fixed top-0 left-1/2 -translate-x-1/2 w-[900px] h-[400px] bg-indigo-600/10 blur-[150px] rounded-full pointer-events-none" />
      <div className="fixed bottom-0 right-0 w-[500px] h-[300px] bg-purple-600/5 blur-[120px] rounded-full pointer-events-none" />

      <div className="relative z-10 max-w-7xl w-full flex flex-col gap-6 py-2">
        {/* Universal Top Header */}
        <header className="flex flex-col sm:flex-row items-center justify-between gap-4 pb-4 border-b border-slate-900">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center text-indigo-400 shadow-md">
              <Building2 className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl sm:text-2xl font-black tracking-tight bg-gradient-to-r from-white via-slate-200 to-indigo-300 bg-clip-text text-transparent">
                  RAHAT
                </h1>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                  v0.6 · Grievance Intelligence
                </span>
              </div>
              <p className="text-slate-400 text-xs hidden sm:block">
                Redressal and Assistance Hub for Accountable Tracking
              </p>
            </div>
          </div>

          {/* Master Portal Switcher */}
          <div className="p-1 rounded-2xl bg-slate-900 border border-slate-800 flex gap-1 shadow-xl">
            <button
              id="mode-officer"
              onClick={() => setPortalMode("officer")}
              className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-extrabold transition flex items-center gap-2 cursor-pointer ${
                portalMode === "officer"
                  ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/30"
                  : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
              }`}
            >
              <LayoutDashboard className="w-4 h-4" />
              <span>Officer Command Center</span>
            </button>

            <button
              id="mode-citizen"
              onClick={() => setPortalMode("citizen")}
              className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-extrabold transition flex items-center gap-2 cursor-pointer ${
                portalMode === "citizen"
                  ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/30"
                  : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
              }`}
            >
              <UserCheck className="w-4 h-4" />
              <span>Citizen Grievance Portal</span>
            </button>
          </div>
        </header>

        {/* View Mode Switching */}
        {portalMode === "officer" ? (
          /* OFFICER DASHBOARD & OPERATIONS CENTER */
          <OfficerDashboard />
        ) : (
          /* CITIZEN GRIEVANCE PORTAL */
          <div className="max-w-3xl w-full mx-auto flex flex-col gap-6">
            {/* Citizen Sub-Tabs */}
            <div className="flex items-center justify-center">
              <div className="p-1 rounded-2xl bg-slate-900 border border-slate-800 flex gap-1 shadow-lg">
                <button
                  id="tab-submit"
                  onClick={() => setActiveCitizenTab("submit")}
                  className={`px-5 py-2.5 rounded-xl text-xs sm:text-sm font-semibold transition flex items-center gap-2 cursor-pointer ${
                    activeCitizenTab === "submit"
                      ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/30"
                      : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
                  }`}
                >
                  <PlusCircle className="w-4 h-4" />
                  <span>File Grievance</span>
                </button>

                <button
                  id="tab-track"
                  onClick={() => setActiveCitizenTab("track")}
                  className={`px-5 py-2.5 rounded-xl text-xs sm:text-sm font-semibold transition flex items-center gap-2 cursor-pointer ${
                    activeCitizenTab === "track"
                      ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/30"
                      : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
                  }`}
                >
                  <Search className="w-4 h-4" />
                  <span>Track Grievance</span>
                </button>
              </div>
            </div>

            {/* Citizen Tab Content */}
            <div className="w-full">
              {activeCitizenTab === "submit" ? (
                <CitizenComplaintForm onComplaintCreated={handleComplaintCreated} />
              ) : (
                <CitizenTrackingView
                  initialId={trackedId}
                  onBackToSubmit={() => setActiveCitizenTab("submit")}
                />
              )}
            </div>
          </div>
        )}

        {/* Footer info */}
        <footer className="mt-8 border-t border-slate-900 pt-4 flex flex-col sm:flex-row items-center justify-between text-[11px] text-slate-500 gap-2">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-500 inline-block animate-ping" />
            <span>RAHAT · Redressal and Assistance Hub for Accountable Tracking</span>
          </div>
          <span className="font-mono text-slate-400">Phase 6: Officer Command Center & AI Resolution Brief</span>
        </footer>
      </div>
    </main>
  );
}
