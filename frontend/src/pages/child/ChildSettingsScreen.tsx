import React from "react";
import { ArrowLeft, Volume2, Subtitles, Sparkles, Lock, Globe } from "lucide-react";
import type { ActiveLanguageOption, ChildProfile, ChildSettings } from "../../types";

interface ChildSettingsScreenProps {
  child: ChildProfile;
  settings: ChildSettings;
  languages: ActiveLanguageOption[];
  onUpdate: (patch: Partial<ChildSettings>) => void;
  onBack: () => void;
}

export const ChildSettingsScreen: React.FC<ChildSettingsScreenProps> = ({
  child,
  settings,
  languages,
  onUpdate,
  onBack,
}) => {
  return (
    <div className="min-h-screen bg-gradient-to-b from-sky-50 to-white p-4 sm:p-6">
      <div className="max-w-2xl mx-auto space-y-5">
        <div className="flex items-center justify-between">
          <button
            type="button"
            onClick={onBack}
            className="touch-btn inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white shadow font-bold text-slate-700"
          >
            <ArrowLeft className="w-5 h-5" /> Home
          </button>
          <h2 className="font-display font-bold text-2xl text-slate-900">My Buddy Settings</h2>
        </div>

        <div className="card-playful p-6 space-y-5">
          <div>
            <label className="flex items-center gap-2 font-display font-bold text-lg text-slate-800 mb-2">
              <Globe className="w-5 h-5 text-sky-500" /> Preferred Speaking Language
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              {languages.map((l) => (
                <button
                  key={l.code}
                  type="button"
                  onClick={() => onUpdate({ preferred_language: l.code })}
                  className={`touch-btn p-3 rounded-2xl border-2 font-bold text-center ${
                    settings.preferred_language === l.code
                      ? "bg-blue-600 text-white border-blue-600"
                      : "bg-slate-50 text-slate-700 border-slate-200"
                  }`}
                >
                  <div>{l.native_name}</div>
                  <div className="text-xs opacity-80">{l.name}</div>
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-3 pt-2 border-t border-slate-100">
            {[
              {
                key: "subtitles_enabled" as const,
                label: "Show Captions While AI Buddy Speaks",
                icon: <Subtitles className="w-5 h-5 text-violet-500" />,
              },
              {
                key: "auto_read_aloud" as const,
                label: "Read Answers Out Loud Automatically",
                icon: <Volume2 className="w-5 h-5 text-emerald-500" />,
              },
              {
                key: "hint_first_mode" as const,
                label: "Give Friendly Hints Before Answers",
                icon: <Sparkles className="w-5 h-5 text-amber-500" />,
              },
            ].map((item) => (
              <label
                key={item.key}
                className="flex items-center justify-between p-4 rounded-2xl bg-slate-50 cursor-pointer"
              >
                <span className="flex items-center gap-3 font-bold text-slate-800">
                  {item.icon} {item.label}
                </span>
                <input
                  type="checkbox"
                  checked={settings[item.key]}
                  onChange={(e) => onUpdate({ [item.key]: e.target.checked })}
                  className="w-6 h-6 accent-blue-600 rounded"
                />
              </label>
            ))}
          </div>

          <div className="p-4 rounded-2xl bg-slate-100 text-slate-600 text-sm font-semibold flex items-center gap-3">
            <Lock className="w-5 h-5 text-slate-500 shrink-0" />
            <span>
              Daily screen-time limits ({child.daily_limit_minutes || 30} mins), safety controls, and regional language catalogue can only be changed by Mummy or Papa in the Parent Command Centre.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
