import React, { useEffect, useState } from "react";
import { ArrowLeft, Rocket, ShieldCheck, Volume2, Sparkles } from "lucide-react";
import type { ChildProfile, LessonItem } from "../../types";
import { api } from "../../services/api";
import { speakResponse, stopSpeaking } from "../../services/voiceClient";

interface ScienceExplorerScreenProps {
  child: ChildProfile;
  isOffline: boolean;
  onStarsUpdated: (delta: number) => void;
  onBack: () => void;
}

export const ScienceExplorerScreen: React.FC<ScienceExplorerScreenProps> = ({
  child,
  isOffline,
  onStarsUpdated,
  onBack,
}) => {
  const [lessons, setLessons] = useState<LessonItem[]>([]);
  const [active, setActive] = useState<LessonItem | null>(null);
  const [question, setQuestion] = useState("");
  const [aiReply, setAiReply] = useState<string | null>(null);
  const [celebrate, setCelebrate] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.getLessons("science-explorer", child.age_group);
        setLessons(res.lessons);
        if (res.lessons.length) setActive(res.lessons[0]);
      } catch {
        const cached = api.getCachedOfflinePack(child.id);
        const sci = cached?.lessons?.filter((l: any) => l.module_slug === "science-explorer") || [];
        setLessons(sci);
        if (sci.length) setActive(sci[0]);
      }
    };
    load();
    return () => stopSpeaking();
  }, [child.id, child.age_group]);

  const askScientist = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || isOffline) return;
    try {
      const res = await api.aiChat({
        child_id: child.id,
        message: question,
        module_slug: "science-explorer",
        lesson_context: active?.title,
      });
      setAiReply(res.reply_text);
      speakResponse({ text: res.reply_text, locale: "en-IN", rate: 0.92 });
      setQuestion("");
      onStarsUpdated(res.stars_awarded);
    } catch {
      setAiReply("Let us check the Wi-Fi and ask our AI Scientist again!");
    }
  };

  const markExplored = async () => {
    if (!active) return;
    if (!isOffline) {
      const res = await api.logActivity({
        child_id: child.id,
        module_slug: "science-explorer",
        activity_type: "science_lesson",
        title: active.title,
        effort_stars: 3,
      });
      onStarsUpdated(res.stars_awarded);
      setCelebrate(`Awesome exploring! +${res.stars_awarded} Stars!`);
    } else {
      onStarsUpdated(3);
      setCelebrate("Awesome exploring! +3 Stars!");
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-emerald-100 via-teal-50 to-white p-4 sm:p-6">
      <div className="max-w-5xl mx-auto space-y-5">
        <div className="flex items-center justify-between">
          <button
            type="button"
            onClick={() => {
              stopSpeaking();
              onBack();
            }}
            className="touch-btn inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white shadow font-bold text-slate-700"
          >
            <ArrowLeft className="w-5 h-5" /> Home
          </button>
          <h2 className="font-display font-bold text-2xl text-emerald-900 flex items-center gap-2">
            <Rocket className="w-6 h-6 text-emerald-600" /> Science Explorer Lab
          </h2>
        </div>

        {/* Topic Selector Pills */}
        <div className="flex flex-wrap gap-2.5">
          {lessons.map((l) => (
            <button
              key={l.id}
              type="button"
              onClick={() => {
                setActive(l);
                setCelebrate(null);
              }}
              className={`touch-btn px-4 py-2.5 rounded-2xl font-bold text-sm shadow-sm ${
                active?.id === l.id
                  ? "bg-emerald-600 text-white"
                  : "bg-white text-emerald-900 border border-emerald-200"
              }`}
            >
              {l.content?.emoji || "🔬"} {l.title}
            </button>
          ))}
        </div>

        {active && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Fun Facts Card */}
            <div className="card-playful p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-display font-bold text-2xl text-slate-900">
                  {active.content?.emoji} {active.title}
                </h3>
                <button
                  type="button"
                  onClick={() =>
                    speakResponse({
                      text: `${active.title}. ${(active.content?.facts || []).join(" ")}`,
                      locale: "en-IN",
                      rate: 0.92,
                    })
                  }
                  className="touch-btn p-2.5 rounded-full bg-emerald-100 text-emerald-700"
                  title="Read science facts aloud"
                >
                  <Volume2 className="w-5 h-5" />
                </button>
              </div>
              <p className="text-sm font-semibold text-slate-600">{active.summary}</p>
              <ul className="space-y-2.5">
                {(active.content?.facts || []).map((f: string, i: number) => (
                  <li key={i} className="p-3.5 rounded-2xl bg-emerald-50 border border-emerald-200 font-bold text-emerald-950 text-sm sm:text-base">
                    🌟 {f}
                  </li>
                ))}
              </ul>
              <button
                type="button"
                onClick={markExplored}
                className="touch-btn w-full py-3.5 rounded-2xl bg-emerald-600 hover:bg-emerald-700 text-white font-display font-bold text-lg shadow"
              >
                I Learned This! Claim +3 Stars ⭐
              </button>
              {celebrate && (
                <div className="p-3 rounded-2xl bg-amber-100 text-amber-900 font-extrabold text-sm flex items-center gap-2">
                  <Sparkles className="w-4 h-4" /> {celebrate}
                </div>
              )}
            </div>

            {/* 100% Safe Home Experiment Card */}
            {active.content?.safe_experiment && (
              <div className="card-playful p-6 space-y-4 border-teal-200">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-display font-bold text-xl text-teal-900">
                    🧪 Safe Experiment: {active.content.safe_experiment.title}
                  </h3>
                </div>

                {active.content.safe_experiment.adult_supervision_required && (
                  <div className="p-3.5 rounded-2xl bg-amber-50 border-2 border-amber-300 text-amber-900 font-extrabold text-xs sm:text-sm flex items-start gap-2">
                    <ShieldCheck className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
                    <div>
                      ADULT SUPERVISION REQUIRED: {active.content.safe_experiment.safety_note}
                    </div>
                  </div>
                )}

                <div>
                  <div className="font-extrabold text-xs uppercase text-slate-500 mb-1.5">Safe Materials Needed</div>
                  <div className="flex flex-wrap gap-2">
                    {active.content.safe_experiment.materials.map((m: string) => (
                      <span key={m} className="px-3 py-1 rounded-full bg-teal-50 text-teal-800 font-bold text-xs">
                        ✓ {m}
                      </span>
                    ))}
                  </div>
                </div>

                <ol className="space-y-2 list-decimal list-inside font-semibold text-slate-700 text-sm sm:text-base">
                  {active.content.safe_experiment.steps.map((s: string, i: number) => (
                    <li key={i} className="p-2.5 rounded-xl bg-slate-50">{s}</li>
                  ))}
                </ol>
              </div>
            )}
          </div>
        )}

        {/* Ask AI Scientist Box */}
        <form onSubmit={askScientist} className="card-playful p-5 space-y-3">
          <div className="font-display font-bold text-lg text-emerald-900">
            🔭 Ask Your AI Science Buddy a Question!
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              disabled={isOffline}
              placeholder={isOffline ? "Ask AI Scientist when back online..." : "e.g., Why do stars twinkle? What is a dinosaur?"}
              className="flex-1 px-4 py-3 rounded-2xl border-2 border-emerald-200 bg-emerald-50/40 font-semibold"
            />
            <button
              type="submit"
              disabled={isOffline || !question.trim()}
              className="touch-btn px-5 py-3 rounded-2xl bg-emerald-600 text-white font-bold disabled:opacity-40"
            >
              Ask!
            </button>
          </div>
          {aiReply && (
            <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-950 font-bold">
              🤖 {aiReply}
            </div>
          )}
        </form>
      </div>
    </div>
  );
};
