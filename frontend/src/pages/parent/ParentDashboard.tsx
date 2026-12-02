import React, { useEffect, useState } from "react";
import {
  ShieldCheck,
  Users,
  BarChart3,
  Sliders,
  Globe,
  AlertTriangle,
  Database,
  LogOut,
  PauseCircle,
  PlayCircle,
  Download,
  Trash2,
  CheckCircle2,
  Clock,
  Star,
  Plus,
} from "lucide-react";
import { api, clearParentToken } from "../../services/api";
import type { LanguageConfigResponse } from "../../types";
import { RobotMascot } from "../../components/mascots/RobotMascot";

type ParentTab =
  | "overview"
  | "profiles"
  | "analytics"
  | "controls"
  | "language_voice"
  | "safety"
  | "privacy";

const MODULE_LABELS: Record<string, string> = {
  "ai-conversation-buddy": "AI Conversation Buddy",
  "interactive-story-world": "Interactive Story World",
  "brain-maths-academy": "Brain & Maths Academy",
  "science-explorer": "Science Explorer",
  "english-language-academy": "English Language Academy",
  "general-knowledge-world": "General Knowledge World",
  "creativity-problem-solving": "Creativity & Problem Solving",
  "daily-growth-coach": "Daily Growth Coach",
};

interface ParentDashboardProps {
  onExit: () => void;
}

export const ParentDashboard: React.FC<ParentDashboardProps> = ({ onExit }) => {
  const [tab, setTab] = useState<ParentTab>("overview");
  const [dashboard, setDashboard] = useState<any>(null);
  const [langConfig, setLangConfig] = useState<LanguageConfigResponse | null>(null);
  const [selectedChildId, setSelectedChildId] = useState<string>("");
  const [weeklyStats, setWeeklyStats] = useState<any>(null);
  const [monthlyStats, setMonthlyStats] = useState<any>(null);
  const [voiceSettings, setVoiceSettings] = useState<any>(null);
  const [toast, setToast] = useState<string | null>(null);

  // Add child form state
  const [newChildName, setNewChildName] = useState("");
  const [newChildAge, setNewChildAge] = useState(6);

  const flash = (msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast(null), 4000);
  };

  const refreshAll = async () => {
    const [d, l] = await Promise.all([api.getParentDashboard(), api.getLanguages("parent")]);
    setDashboard(d);
    setLangConfig(l);
    if (!selectedChildId && d.children?.length) {
      setSelectedChildId(d.children[0].id);
    }
  };

  useEffect(() => {
    refreshAll().catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedChildId) return;
    Promise.all([
      api.getWeeklyProgress(selectedChildId),
      api.getMonthlyProgress(selectedChildId),
      api.getVoiceSettings(selectedChildId),
    ])
      .then(([w, m, v]) => {
        setWeeklyStats(w);
        setMonthlyStats(m);
        setVoiceSettings(v);
      })
      .catch(() => {});
  }, [selectedChildId]);

  const selectedChild = dashboard?.children?.find((c: any) => c.id === selectedChildId) || dashboard?.children?.[0];

  const handleTogglePause = async (child: any) => {
    const nextPaused = !child.controls.is_paused;
    await api.updateParentControls({
      child_id: child.id,
      is_paused: nextPaused,
      pause_reason: nextPaused ? "Paused by parent for family or outdoor time!" : "",
    });
    await refreshAll();
    flash(nextPaused ? `Paused ${child.name}'s app access.` : `Resumed ${child.name}'s app access.`);
  };

  const handleToggleModule = async (child: any, slug: string) => {
    const current: string[] = child.controls.enabled_modules || [];
    const next = current.includes(slug) ? current.filter((s) => s !== slug) : [...current, slug];
    await api.updateParentControls({ child_id: child.id, enabled_modules: next });
    await refreshAll();
    flash("Updated permitted learning modules.");
  };

  const handleUpdateLimit = async (childId: string, patch: Record<string, any>) => {
    await api.updateParentControls({ child_id: childId, ...patch });
    await refreshAll();
    flash("Parental controls saved.");
  };

  const handleRegionalLanguageChange = async (code: string) => {
    await api.updateLanguageSettings({ regional_language_code: code });
    await refreshAll();
    flash("Updated configurable regional Indian language!");
  };

  const handleVoiceUpdate = async (patch: Record<string, any>) => {
    if (!selectedChild) return;
    await api.updateVoiceSettings({ child_id: selectedChild.id, ...patch });
    const updated = await api.getVoiceSettings(selectedChild.id);
    setVoiceSettings(updated);
    flash("Voice preferences saved.");
  };

  const handleAcknowledgeAlert = async (eventId: string) => {
    await api.acknowledgeSafetyEvent(eventId);
    await refreshAll();
    flash("Safety alert marked as reviewed.");
  };

  const handleExport = async (child: any) => {
    const data = await api.exportChildData(child.id);
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `zak-ak-buddy-${child.name.toLowerCase()}-export.json`;
    a.click();
    URL.revokeObjectURL(url);
    flash(`Exported ${child.name}'s educational data as JSON.`);
  };

  const handleDeleteData = async (child: any, scope: "conversations" | "all_history") => {
    if (
      !window.confirm(
        `Are you sure you want to delete ${scope === "conversations" ? "stored chat logs" : "all learning history"} for ${child.name}?`
      )
    ) {
      return;
    }
    await api.deleteChildData(child.id, scope);
    await refreshAll();
    flash(`Deleted ${scope} for ${child.name}.`);
  };

  const handleAddChild = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newChildName.trim()) return;
    await api.createChild({
      name: newChildName.trim(),
      age: newChildAge,
      mascot: newChildAge <= 5 ? "blue_robot" : "orange_robot",
      device_label: "Samsung Galaxy Tab A9",
      learning_level: newChildAge <= 5 ? "starter" : "explorer",
    });
    setNewChildName("");
    await refreshAll();
    flash("New child profile created!");
  };

  if (!dashboard) {
    return (
      <div className="min-h-screen bg-slate-100 flex items-center justify-center font-bold text-slate-600">
        Loading Parent Command Centre...
      </div>
    );
  }

  const unackCount = (dashboard.safety_events || []).filter((e: any) => !e.acknowledged).length;

  return (
    <div className="min-h-screen bg-slate-100 text-slate-800">
      {/* Header */}
      <header className="bg-slate-900 text-white px-4 sm:px-6 py-4 shadow-md">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-amber-400 text-slate-900 flex items-center justify-center font-black">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-display font-bold text-xl sm:text-2xl leading-tight">
                Parent Command Centre
              </h1>
              <p className="text-xs text-slate-300 font-semibold">
                {dashboard.parent.full_name} ({dashboard.parent.email}) • ZAK &amp; AK AI Buddy
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => {
              clearParentToken();
              onExit();
            }}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-sm font-bold"
          >
            <LogOut className="w-4 h-4" /> Sign Out to Kids Screen
          </button>
        </div>
      </header>

      {/* Navigation Tabs */}
      <nav className="bg-white border-b border-slate-200 px-4 sm:px-6 overflow-x-auto">
        <div className="max-w-7xl mx-auto flex gap-1.5 py-2.5">
          {[
            { id: "overview", label: "Dashboard", icon: <BarChart3 className="w-4 h-4" /> },
            { id: "profiles", label: "Child Profiles", icon: <Users className="w-4 h-4" /> },
            { id: "analytics", label: "Analytics", icon: <BarChart3 className="w-4 h-4" /> },
            { id: "controls", label: "Usage Controls", icon: <Sliders className="w-4 h-4" /> },
            { id: "language_voice", label: "Language & Voice", icon: <Globe className="w-4 h-4" /> },
            {
              id: "safety",
              label: `Safety (${unackCount})`,
              icon: <AlertTriangle className="w-4 h-4" />,
            },
            { id: "privacy", label: "Data & Privacy", icon: <Database className="w-4 h-4" /> },
          ].map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id as ParentTab)}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl font-bold text-sm whitespace-nowrap transition-colors ${
                tab === t.id
                  ? "bg-slate-900 text-white"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {t.icon} {t.label}
            </button>
          ))}
        </div>
      </nav>

      <main className="max-w-7xl mx-auto p-4 sm:p-6 space-y-6">
        {toast && (
          <div className="p-3.5 rounded-2xl bg-emerald-100 border border-emerald-300 text-emerald-900 font-bold text-sm flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5" /> {toast}
          </div>
        )}

        {/* Child Selector Strip for child-specific tabs */}
        {["analytics", "controls", "language_voice", "privacy"].includes(tab) && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-extrabold uppercase text-slate-500 mr-1">Managing Child:</span>
            {dashboard.children.map((c: any) => (
              <button
                key={c.id}
                type="button"
                onClick={() => setSelectedChildId(c.id)}
                className={`px-4 py-2 rounded-2xl font-bold text-sm border-2 ${
                  selectedChild?.id === c.id
                    ? "bg-blue-600 text-white border-blue-600"
                    : "bg-white text-slate-700 border-slate-200"
                }`}
              >
                {c.name} (Age {c.age} • {c.profile_title})
              </button>
            ))}
          </div>
        )}

        {/* TAB 1: OVERVIEW */}
        {tab === "overview" && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {dashboard.children.map((c: any) => (
                <div key={c.id} className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-5">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex items-center gap-3">
                      <RobotMascot variant={c.mascot} size="sm" />
                      <div>
                        <h2 className="font-display font-bold text-2xl text-slate-900">
                          {c.name}{" "}
                          <span className="text-sm font-bold text-slate-500">
                            ({c.profile_title}, Age {c.age})
                          </span>
                        </h2>
                        <p className="text-xs font-semibold text-slate-500">{c.device_label}</p>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => handleTogglePause(c)}
                      className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl font-bold text-xs ${
                        c.controls.is_paused
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-rose-100 text-rose-800"
                      }`}
                    >
                      {c.controls.is_paused ? (
                        <>
                          <PlayCircle className="w-4 h-4" /> Resume
                        </>
                      ) : (
                        <>
                          <PauseCircle className="w-4 h-4" /> Pause Access
                        </>
                      )}
                    </button>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div className="p-3 rounded-2xl bg-sky-50">
                      <div className="text-xs font-bold text-sky-700 flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5" /> Today
                      </div>
                      <div className="font-display font-bold text-xl text-slate-900">
                        {c.daily_learning_minutes}m / {c.controls.daily_limit_minutes}m
                      </div>
                    </div>
                    <div className="p-3 rounded-2xl bg-violet-50">
                      <div className="text-xs font-bold text-violet-700">This Week</div>
                      <div className="font-display font-bold text-xl text-slate-900">
                        {c.weekly_learning_minutes}m
                      </div>
                    </div>
                    <div className="p-3 rounded-2xl bg-amber-50">
                      <div className="text-xs font-bold text-amber-700 flex items-center gap-1">
                        <Star className="w-3.5 h-3.5" /> Stars
                      </div>
                      <div className="font-display font-bold text-xl text-slate-900">{c.stars}</div>
                    </div>
                    <div className="p-3 rounded-2xl bg-emerald-50">
                      <div className="text-xs font-bold text-emerald-700">Words</div>
                      <div className="font-display font-bold text-xl text-slate-900">
                        {c.vocabulary_count}
                      </div>
                    </div>
                  </div>

                  {/* Subject Progress Mini Bars */}
                  <div className="space-y-2">
                    <div className="text-xs font-extrabold uppercase text-slate-500">Subject Progress</div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {c.subjects.slice(0, 6).map((s: any) => (
                        <div key={s.module_slug} className="space-y-1">
                          <div className="flex justify-between text-xs font-bold">
                            <span className="truncate text-slate-700">{s.short_title}</span>
                            <span className="text-slate-500">{Math.round(s.mastery_score)}%</span>
                          </div>
                          <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                            <div
                              className="h-full rounded-full bg-blue-500"
                              style={{ width: `${Math.max(8, Math.min(100, s.mastery_score))}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Active Language Summary Card */}
            <div className="bg-white rounded-3xl p-5 shadow-sm border border-slate-200 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="text-xs font-extrabold uppercase text-slate-500">Family Languages Active</div>
                <div className="font-bold text-slate-800 mt-1">
                  English (India) • हिन्दी (Hindi) •{" "}
                  <span className="text-blue-700">
                    {dashboard.language_settings.regional_language_name} (Configurable Regional Language)
                  </span>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setTab("language_voice")}
                className="px-4 py-2 rounded-xl bg-blue-50 text-blue-700 font-bold text-sm hover:bg-blue-100"
              >
                Change Regional Language →
              </button>
            </div>
          </div>
        )}

        {/* TAB 2: PROFILES */}
        {tab === "profiles" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {dashboard.children.map((c: any) => (
              <div key={c.id} className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-4">
                <div className="flex items-center gap-3">
                  <RobotMascot variant={c.mascot} size="sm" />
                  <div>
                    <h3 className="font-display font-bold text-xl">{c.name}</h3>
                    <p className="text-xs font-bold text-slate-500">
                      {c.profile_title} • Age {c.age} • Level: {c.learning_level}
                    </p>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <label className="space-y-1">
                    <span className="text-xs font-bold text-slate-500">Age</span>
                    <input
                      type="number"
                      min={3}
                      max={12}
                      defaultValue={c.age}
                      onBlur={(e) =>
                        api
                          .updateChild(c.id, { age: Number(e.target.value) })
                          .then(() => {
                            refreshAll();
                            flash(`Updated ${c.name}'s age.`);
                          })
                      }
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 font-bold"
                    />
                  </label>
                  <label className="space-y-1">
                    <span className="text-xs font-bold text-slate-500">Learning Level</span>
                    <select
                      defaultValue={c.learning_level}
                      onChange={(e) =>
                        api.updateChild(c.id, { learning_level: e.target.value }).then(() => {
                          refreshAll();
                          flash(`Updated ${c.name}'s learning level.`);
                        })
                      }
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 font-bold"
                    >
                      <option value="starter">Starter</option>
                      <option value="explorer">Explorer</option>
                      <option value="challenger">Challenger</option>
                    </select>
                  </label>
                </div>
              </div>
            ))}

            <form
              onSubmit={handleAddChild}
              className="bg-white rounded-3xl p-6 shadow-sm border-2 border-dashed border-slate-300 space-y-4"
            >
              <h3 className="font-display font-bold text-xl flex items-center gap-2">
                <Plus className="w-5 h-5 text-blue-600" /> Add Another Child Profile
              </h3>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="text"
                  required
                  value={newChildName}
                  onChange={(e) => setNewChildName(e.target.value)}
                  placeholder="Child name"
                  className="px-3.5 py-2.5 rounded-xl border border-slate-200 font-semibold"
                />
                <input
                  type="number"
                  min={3}
                  max={12}
                  value={newChildAge}
                  onChange={(e) => setNewChildAge(Number(e.target.value))}
                  className="px-3.5 py-2.5 rounded-xl border border-slate-200 font-semibold"
                />
              </div>
              <button
                type="submit"
                className="px-5 py-2.5 rounded-xl bg-blue-600 text-white font-bold text-sm"
              >
                Create Isolated Child Profile
              </button>
            </form>
          </div>
        )}

        {/* TAB 3: ANALYTICS */}
        {tab === "analytics" && selectedChild && (
          <div className="space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-2">
                <h3 className="font-display font-bold text-xl">Weekly Summary (Last 7 Days)</h3>
                <div className="grid grid-cols-2 gap-3 pt-2">
                  <div className="p-3 rounded-2xl bg-sky-50">
                    <div className="text-xs font-bold text-sky-700">Learning Time</div>
                    <div className="text-2xl font-display font-bold">{weeklyStats?.total_minutes ?? 0} min</div>
                  </div>
                  <div className="p-3 rounded-2xl bg-emerald-50">
                    <div className="text-xs font-bold text-emerald-700">Quiz Accuracy</div>
                    <div className="text-2xl font-display font-bold">{weeklyStats?.quiz_accuracy_percent ?? 0}%</div>
                  </div>
                  <div className="p-3 rounded-2xl bg-amber-50">
                    <div className="text-xs font-bold text-amber-700">Activities Done</div>
                    <div className="text-2xl font-display font-bold">{weeklyStats?.activities_completed ?? 0}</div>
                  </div>
                  <div className="p-3 rounded-2xl bg-violet-50">
                    <div className="text-xs font-bold text-violet-700">New Words</div>
                    <div className="text-2xl font-display font-bold">{weeklyStats?.new_vocabulary_count ?? 0}</div>
                  </div>
                </div>
              </div>

              <div className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-2">
                <h3 className="font-display font-bold text-xl">Monthly Summary (Last 30 Days)</h3>
                <div className="grid grid-cols-2 gap-3 pt-2">
                  <div className="p-3 rounded-2xl bg-slate-50">
                    <div className="text-xs font-bold text-slate-600">Total Minutes</div>
                    <div className="text-2xl font-display font-bold">{monthlyStats?.total_minutes ?? 0} min</div>
                  </div>
                  <div className="p-3 rounded-2xl bg-slate-50">
                    <div className="text-xs font-bold text-slate-600">Quizzes Taken</div>
                    <div className="text-2xl font-display font-bold">{monthlyStats?.quizzes_attempted ?? 0}</div>
                  </div>
                </div>
                <p className="text-xs font-semibold text-slate-500 pt-3">
                  Note: Analytics measure participation, practice consistency, and subject engagement. They are strictly educational summaries and not psychological or intelligence diagnoses.
                </p>
              </div>
            </div>

            <div className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-3">
              <h3 className="font-display font-bold text-xl">Subject-Wise Breakdown for {selectedChild.name}</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                      <th className="py-2">Module</th>
                      <th className="py-2">Activities</th>
                      <th className="py-2">Quizzes</th>
                      <th className="py-2">Minutes</th>
                      <th className="py-2">Progress</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedChild.subjects.map((s: any) => (
                      <tr key={s.module_slug} className="border-b border-slate-100">
                        <td className="py-2.5 font-bold">{s.module_name}</td>
                        <td className="py-2.5">{s.activities_completed}</td>
                        <td className="py-2.5">
                          {s.quizzes_correct}/{s.quizzes_taken}
                        </td>
                        <td className="py-2.5">{s.total_minutes}m</td>
                        <td className="py-2.5 font-bold text-blue-700">{Math.round(s.mastery_score)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* TAB 4: USAGE CONTROLS */}
        {tab === "controls" && selectedChild && (
          <div className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h3 className="font-display font-bold text-2xl">
                Parental Controls for {selectedChild.name}
              </h3>
              <button
                type="button"
                onClick={() => handleTogglePause(selectedChild)}
                className={`px-4 py-2.5 rounded-2xl font-bold text-sm ${
                  selectedChild.controls.is_paused
                    ? "bg-emerald-600 text-white"
                    : "bg-rose-600 text-white"
                }`}
              >
                {selectedChild.controls.is_paused ? "▶ Resume App Access" : "⏸ Pause App Immediately"}
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2">
                <label className="font-bold text-sm">
                  Daily Screen-Time Limit: {selectedChild.controls.daily_limit_minutes} minutes
                </label>
                <input
                  type="range"
                  min={10}
                  max={90}
                  step={5}
                  value={selectedChild.controls.daily_limit_minutes}
                  onChange={(e) =>
                    handleUpdateLimit(selectedChild.id, { daily_limit_minutes: Number(e.target.value) })
                  }
                  className="w-full accent-blue-600"
                />
              </div>

              <div className="space-y-2">
                <label className="font-bold text-sm">
                  Suggested Session Length: {selectedChild.controls.suggested_session_minutes} minutes
                </label>
                <input
                  type="range"
                  min={5}
                  max={30}
                  step={1}
                  value={selectedChild.controls.suggested_session_minutes}
                  onChange={(e) =>
                    handleUpdateLimit(selectedChild.id, {
                      suggested_session_minutes: Number(e.target.value),
                    })
                  }
                  className="w-full accent-amber-500"
                />
              </div>
            </div>

            <div className="flex flex-wrap gap-4">
              <label className="flex items-center gap-2.5 p-3.5 rounded-2xl bg-slate-50 font-bold text-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={selectedChild.controls.allow_microphone}
                  onChange={(e) =>
                    handleUpdateLimit(selectedChild.id, { allow_microphone: e.target.checked })
                  }
                  className="w-5 h-5 accent-blue-600"
                />
                Allow Push-to-Talk Microphone
              </label>

              <label className="flex items-center gap-2.5 p-3.5 rounded-2xl bg-slate-50 font-bold text-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={selectedChild.controls.strict_safety_mode}
                  onChange={(e) =>
                    handleUpdateLimit(selectedChild.id, { strict_safety_mode: e.target.checked })
                  }
                  className="w-5 h-5 accent-emerald-600"
                />
                Strict Child Safety Mode (Recommended)
              </label>
            </div>

            <div className="space-y-2">
              <div className="font-bold text-sm">Permitted Learning Modules</div>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-2.5">
                {Object.entries(MODULE_LABELS).map(([slug, label]) => {
                  const enabled = (selectedChild.controls.enabled_modules || []).includes(slug);
                  return (
                    <button
                      key={slug}
                      type="button"
                      onClick={() => handleToggleModule(selectedChild, slug)}
                      className={`p-3 rounded-2xl border-2 text-left font-bold text-xs sm:text-sm ${
                        enabled
                          ? "bg-emerald-50 border-emerald-400 text-emerald-900"
                          : "bg-slate-50 border-slate-200 text-slate-400 line-through"
                      }`}
                    >
                      {enabled ? "✓ " : "✕ "} {label}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {/* TAB 5: LANGUAGE & VOICE */}
        {tab === "language_voice" && langConfig && selectedChild && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-4">
              <h3 className="font-display font-bold text-xl">Multilingual Indian Language Settings</h3>
              <p className="text-sm text-slate-600 font-semibold">
                English (India) and Hindi (हिन्दी) are active alongside your configurable 3rd Regional Indian Language (currently{" "}
                <strong>{langConfig.active_configuration.regional_language_name}</strong>
                {langConfig.active_configuration.is_demo_default ? " — Demonstration Default" : ""}).
              </p>

              <label className="block space-y-1.5">
                <span className="text-xs font-extrabold uppercase text-slate-500">
                  Select Regional Indian Language (Extensible Catalogue)
                </span>
                <select
                  value={langConfig.active_configuration.regional_language_code}
                  onChange={(e) => handleRegionalLanguageChange(e.target.value)}
                  className="w-full px-4 py-3 rounded-2xl border-2 border-slate-200 font-bold"
                >
                  {langConfig.regional_catalog.map((lang) => (
                    <option key={lang.code} value={lang.code}>
                      {lang.name} ({lang.native_name}) {lang.demo_default ? "— Demo Default" : ""}
                    </option>
                  ))}
                </select>
              </label>

              <label className="flex items-center gap-3 p-3.5 rounded-2xl bg-slate-50 font-bold text-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={langConfig.active_configuration.allow_language_switching}
                  onChange={(e) =>
                    api
                      .updateLanguageSettings({ allow_language_switching: e.target.checked })
                      .then(() => {
                        refreshAll();
                        flash("Updated language switching preference.");
                      })
                  }
                  className="w-5 h-5 accent-blue-600"
                />
                Allow automatic language switching during conversations
              </label>
            </div>

            {voiceSettings && (
              <div className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-4">
                <h3 className="font-display font-bold text-xl">
                  Voicebot Settings for {selectedChild.name}
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  <label className="space-y-1">
                    <span className="text-xs font-extrabold uppercase text-slate-500">STT Provider</span>
                    <select
                      value={voiceSettings.stt_provider}
                      onChange={(e) => handleVoiceUpdate({ stt_provider: e.target.value })}
                      className="w-full px-3 py-2.5 rounded-xl border border-slate-200 font-bold text-sm"
                    >
                      <option value="auto">Auto (OpenAI Whisper / Browser)</option>
                      <option value="openai_whisper">OpenAI Whisper</option>
                      <option value="mock">Browser WebSpeech / Mock</option>
                    </select>
                  </label>
                  <label className="space-y-1">
                    <span className="text-xs font-extrabold uppercase text-slate-500">TTS Provider</span>
                    <select
                      value={voiceSettings.tts_provider}
                      onChange={(e) => handleVoiceUpdate({ tts_provider: e.target.value })}
                      className="w-full px-3 py-2.5 rounded-xl border border-slate-200 font-bold text-sm"
                    >
                      <option value="auto">Auto (OpenAI TTS / Browser)</option>
                      <option value="openai_tts">OpenAI TTS</option>
                      <option value="browser_webspeech">Browser Indian Voice</option>
                    </select>
                  </label>
                </div>

                <div className="space-y-1">
                  <label className="text-sm font-bold">
                    Speaking Speed: {voiceSettings.speaking_rate.toFixed(2)}× (0.85–0.95 recommended for young children)
                  </label>
                  <input
                    type="range"
                    min={0.7}
                    max={1.2}
                    step={0.02}
                    value={voiceSettings.speaking_rate}
                    onChange={(e) => handleVoiceUpdate({ speaking_rate: Number(e.target.value) })}
                    className="w-full accent-blue-600"
                  />
                </div>

                <div className="p-3.5 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs font-bold">
                  🎙️ Push-to-Talk Only: <strong>ON</strong> • Store Raw Voice Recordings: <strong>OFF</strong> (Privacy-by-design)
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 6: SAFETY ALERTS */}
        {tab === "safety" && (
          <div className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-display font-bold text-2xl">Child Safety Notifications</h3>
              <span className="text-xs font-bold text-slate-500">
                Normal chats are NOT spammed here — only safety filter triggers or distress alerts appear.
              </span>
            </div>

            {dashboard.safety_events.length === 0 ? (
              <div className="p-8 text-center rounded-2xl bg-emerald-50 text-emerald-800 font-bold">
                ✅ No safety alerts! Both children have been exploring safely.
              </div>
            ) : (
              <div className="space-y-3">
                {dashboard.safety_events.map((ev: any) => (
                  <div
                    key={ev.id}
                    className={`p-4 rounded-2xl border-2 flex flex-wrap items-center justify-between gap-3 ${
                      ev.severity === "high" || ev.severity === "critical"
                        ? "bg-rose-50 border-rose-300"
                        : "bg-amber-50 border-amber-200"
                    }`}
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="px-2.5 py-0.5 rounded-full bg-slate-900 text-white text-xs font-extrabold uppercase">
                          {ev.severity}
                        </span>
                        <span className="font-extrabold text-sm">
                          {ev.child_name} • {ev.category}
                        </span>
                      </div>
                      <p className="text-sm font-semibold text-slate-700">{ev.trigger_summary}</p>
                      <p className="text-xs text-slate-500">
                        Action taken: {ev.action_taken} • {new Date(ev.created_at).toLocaleString()}
                      </p>
                    </div>
                    {ev.acknowledged ? (
                      <span className="px-3 py-1.5 rounded-xl bg-emerald-100 text-emerald-800 font-bold text-xs">
                        ✓ Reviewed
                      </span>
                    ) : (
                      <button
                        type="button"
                        onClick={() => handleAcknowledgeAlert(ev.id)}
                        className="px-4 py-2 rounded-xl bg-slate-900 text-white font-bold text-xs"
                      >
                        Mark Reviewed
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 7: DATA & PRIVACY */}
        {tab === "privacy" && selectedChild && (
          <div className="space-y-5">
            <div className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-3">
              <h3 className="font-display font-bold text-xl">
                Parent Consent &amp; Child Privacy Notice (Indian DPDP Principles)
              </h3>
              <p className="text-sm font-semibold text-slate-600">{dashboard.privacy_notice}</p>
              <label className="inline-flex items-center gap-2.5 p-3 rounded-2xl bg-emerald-50 text-emerald-900 font-bold text-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={dashboard.parent.consent_accepted}
                  onChange={(e) =>
                    api.updateConsent(e.target.checked).then(() => {
                      refreshAll();
                      flash("Updated parental consent record.");
                    })
                  }
                  className="w-5 h-5 accent-emerald-600"
                />
                Verifiable Parental Consent Active
              </label>
            </div>

            <div className="bg-white rounded-3xl p-6 shadow-sm border border-slate-200 space-y-4">
              <h3 className="font-display font-bold text-xl">
                Data Retention, Export &amp; Deletion for {selectedChild.name}
              </h3>

              <div className="flex flex-wrap items-center gap-3">
                <label className="text-sm font-bold">Auto-Retention Period (Days):</label>
                <select
                  value={selectedChild.controls.data_retention_days}
                  onChange={(e) =>
                    handleUpdateLimit(selectedChild.id, {
                      data_retention_days: Number(e.target.value),
                    })
                  }
                  className="px-3 py-2 rounded-xl border border-slate-200 font-bold text-sm"
                >
                  <option value={7}>7 Days</option>
                  <option value={30}>30 Days (Default)</option>
                  <option value={90}>90 Days</option>
                  <option value={180}>180 Days</option>
                </select>
                <button
                  type="button"
                  onClick={() =>
                    api.runRetentionCleanup().then((r) => flash(`Cleaned ${r.removed_conversations} expired logs.`))
                  }
                  className="px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 font-bold text-sm"
                >
                  Run Cleanup Now
                </button>
              </div>

              <div className="flex flex-wrap gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => handleExport(selectedChild)}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-blue-600 text-white font-bold text-sm"
                >
                  <Download className="w-4 h-4" /> Export {selectedChild.name}'s Data (JSON)
                </button>
                <button
                  type="button"
                  onClick={() => handleDeleteData(selectedChild, "conversations")}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-amber-100 text-amber-900 font-bold text-sm"
                >
                  <Trash2 className="w-4 h-4" /> Delete Chat Logs
                </button>
                <button
                  type="button"
                  onClick={() => handleDeleteData(selectedChild, "all_history")}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-rose-100 text-rose-800 font-bold text-sm"
                >
                  <Trash2 className="w-4 h-4" /> Reset All Learning History
                </button>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
};
