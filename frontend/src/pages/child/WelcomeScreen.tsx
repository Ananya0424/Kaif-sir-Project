import React from "react";
import { ShieldCheck, Sparkles, Star, Lock, AlertTriangle } from "lucide-react";
import type { AIStatusResponse, ChildProfile } from "../../types";
import { RobotMascot } from "../../components/mascots/RobotMascot";

interface WelcomeScreenProps {
  profiles: ChildProfile[];
  aiStatus: AIStatusResponse | null;
  onSelectChild: (profile: ChildProfile) => void;
  onOpenParentLogin: () => void;
  errorMsg: string | null;
  loadingId: string | null;
}

export const WelcomeScreen: React.FC<WelcomeScreenProps> = ({
  profiles,
  aiStatus,
  onSelectChild,
  onOpenParentLogin,
  errorMsg,
  loadingId,
}) => {
  return (
    <div className="min-h-screen bg-gradient-to-b from-sky-100 via-blue-50 to-amber-50 flex flex-col justify-between p-4 sm:p-8">
      {/* Top Bar */}
      <header className="max-w-5xl w-full mx-auto flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-blue-500 to-sky-400 text-white flex items-center justify-center shadow-md font-display font-bold text-2xl">
            ✨
          </div>
          <div>
            <h1 className="font-display font-bold text-2xl sm:text-3xl text-blue-900 leading-tight">
              Kids AI Buddy
            </h1>
            <p className="text-xs sm:text-sm font-bold text-sky-700 tracking-wide">
              ZAK &amp; AK AI Buddy • Think. Speak. Explore. Create. Learn.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onOpenParentLogin}
          className="touch-btn inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-slate-800 text-white font-bold text-sm shadow-md hover:bg-slate-900"
        >
          <Lock className="w-4 h-4 text-amber-300" />
          Parent Command Centre
        </button>
      </header>

      {/* Main Profile Chooser */}
      <main className="max-w-5xl w-full mx-auto my-6 space-y-6">
        <div className="text-center space-y-2">
          <span className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full bg-white/90 text-blue-700 font-bold text-xs sm:text-sm shadow-sm">
            <Sparkles className="w-4 h-4 text-amber-500" /> Who is learning today? Tap your robot friend!
          </span>
          <h2 className="font-display font-bold text-3xl sm:text-4xl text-slate-900">
            Choose Your Explorer Profile
          </h2>
        </div>

        {errorMsg && (
          <div className="max-w-xl mx-auto flex items-center gap-2 p-4 rounded-2xl bg-amber-100 border-2 border-amber-300 text-amber-900 font-bold text-sm">
            <AlertTriangle className="w-5 h-5 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-4xl mx-auto">
          {profiles.map((child) => {
            const isBlue = child.mascot === "blue_robot";
            const isBusy = loadingId === child.id;
            return (
              <button
                key={child.id}
                type="button"
                disabled={isBusy}
                onClick={() => onSelectChild(child)}
                className={`touch-btn group relative text-left p-6 sm:p-8 rounded-[2rem] border-4 transition-all shadow-xl hover:shadow-2xl ${
                  isBlue
                    ? "bg-gradient-to-br from-sky-50 via-blue-50 to-indigo-100 border-blue-300 hover:border-blue-500"
                    : "bg-gradient-to-br from-amber-50 via-orange-50 to-rose-100 border-orange-300 hover:border-orange-500"
                }`}
              >
                <div className="flex items-center justify-between gap-4">
                  <div className="space-y-1.5">
                    <span
                      className={`inline-block px-3 py-1 rounded-full text-xs font-extrabold uppercase tracking-wider text-white ${
                        isBlue ? "bg-blue-500" : "bg-orange-500"
                      }`}
                    >
                      {child.profile_title} • Age {child.age}
                    </span>
                    <h3 className="font-display font-bold text-3xl sm:text-4xl text-slate-900">
                      {child.name}
                    </h3>
                    <p className="text-sm font-bold text-slate-600">{child.device_label}</p>
                    <div className="inline-flex items-center gap-1.5 mt-2 px-3 py-1 rounded-full bg-white/90 text-amber-600 font-extrabold text-sm shadow-sm">
                      <Star className="w-4 h-4 fill-amber-400 text-amber-500" />
                      {child.stars} Learning Stars
                    </div>
                  </div>
                  <RobotMascot variant={child.mascot} mood={isBusy ? "celebrating" : "happy"} size="lg" />
                </div>

                {child.is_paused ? (
                  <div className="mt-4 px-4 py-2 rounded-xl bg-rose-100 text-rose-700 font-bold text-sm">
                    ⏸️ Paused by Parent right now
                  </div>
                ) : (
                  <div
                    className={`mt-5 w-full py-3.5 rounded-2xl text-center font-display font-bold text-lg text-white shadow-md ${
                      isBlue
                        ? "bg-gradient-to-r from-blue-500 to-sky-500 group-hover:from-blue-600 group-hover:to-sky-600"
                        : "bg-gradient-to-r from-orange-500 to-amber-500 group-hover:from-orange-600 group-hover:to-amber-600"
                    }`}
                  >
                    {isBusy ? "Starting Adventure..." : `Let's Explore, ${child.name}! 🚀`}
                  </div>
                )}
              </button>
            );
          })}
        </div>
      </main>

      {/* Transparent Safety & AI Mode Footer */}
      <footer className="max-w-5xl w-full mx-auto flex flex-col sm:flex-row items-center justify-between gap-2 text-xs font-bold text-slate-500 pt-4 border-t border-sky-200/70">
        <div className="inline-flex items-center gap-1.5 text-emerald-700">
          <ShieldCheck className="w-4 h-4" />
          100% Child-Safe • No Ads • No Purchases • Push-to-Talk Only • Zero Raw Audio Stored
        </div>
        {aiStatus && (
          <div className="px-3 py-1 rounded-full bg-white/80 text-slate-600 border border-slate-200">
            AI Mode: <span className="text-blue-700 uppercase">{aiStatus.ai_mode}</span>
            {!aiStatus.openai_configured && " (Educational Mock + Browser Voice)"}
          </div>
        )}
      </footer>
    </div>
  );
};
