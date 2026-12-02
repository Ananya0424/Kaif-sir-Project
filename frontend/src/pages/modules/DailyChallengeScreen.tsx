import React, { useEffect, useState } from "react";
import { ArrowLeft, HeartHandshake, CheckCircle2, Sparkles } from "lucide-react";
import type { ChildProfile, LessonItem } from "../../types";
import { api } from "../../services/api";
import { speakResponse, stopSpeaking } from "../../services/voiceClient";

interface DailyChallengeScreenProps {
  child: ChildProfile;
  isOffline: boolean;
  onStarsUpdated: (delta: number) => void;
  onBack: () => void;
}

export const DailyChallengeScreen: React.FC<DailyChallengeScreenProps> = ({
  child,
  isOffline,
  onStarsUpdated,
  onBack,
}) => {
  const [challenge, setChallenge] = useState<any>(null);
  const [habitsLesson, setHabitsLesson] = useState<LessonItem | null>(null);
  const [doneIds, setDoneIds] = useState<Record<string, boolean>>({});
  const [praise, setPraise] = useState<string | null>(null);

  useEffect(() => {
    api.getDailyChallenge(child.id).then(setChallenge).catch(() => {});
    api
      .getLessons("daily-growth-coach", child.age_group)
      .then((res) => {
        if (res.lessons.length) setHabitsLesson(res.lessons[0]);
      })
      .catch(() => {
        const cached = api.getCachedOfflinePack(child.id);
        const found = cached?.lessons?.find((l: any) => l.module_slug === "daily-growth-coach");
        if (found) setHabitsLesson(found);
      });
    return () => stopSpeaking();
  }, [child.id, child.age_group]);

  const completeMission = async (id: string, title: string, stars = 3) => {
    if (doneIds[id]) return;
    setDoneIds((prev) => ({ ...prev, [id]: true }));
    const msg = `Shabash ${child.name}! You completed "${title}" with kindness and effort! +${stars} Stars!`;
    setPraise(msg);
    speakResponse({ text: msg, locale: "en-IN", rate: 0.92 });
    onStarsUpdated(stars);

    if (!isOffline) {
      api
        .logActivity({
          child_id: child.id,
          module_slug: "daily-growth-coach",
          activity_type: "daily_growth_mission",
          title,
          effort_stars: stars,
        })
        .catch(() => {});
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-orange-100 via-amber-50 to-white p-4 sm:p-6">
      <div className="max-w-4xl mx-auto space-y-6">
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
          <h2 className="font-display font-bold text-2xl text-orange-900 flex items-center gap-2">
            <HeartHandshake className="w-6 h-6 text-orange-600" /> Daily Growth Coach
          </h2>
        </div>

        <div className="card-playful p-5 bg-gradient-to-r from-orange-500 to-amber-500 text-white">
          <h3 className="font-display font-bold text-2xl">
            {challenge?.title || "Today's Joyful Learning & Kindness Missions"}
          </h3>
          <p className="text-white/95 font-semibold text-sm sm:text-base mt-1">
            No pressure and no streaks — we celebrate kindness, effort, outdoor play, and family time!
          </p>
        </div>

        {praise && (
          <div className="p-4 rounded-2xl bg-emerald-100 border border-emerald-300 text-emerald-900 font-extrabold flex items-center gap-2">
            <Sparkles className="w-5 h-5" /> {praise}
          </div>
        )}

        {/* Daily Learning Tasks */}
        {challenge?.tasks && (
          <section className="space-y-3">
            <h3 className="font-display font-bold text-xl text-slate-800">Today's Mini Challenges</h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              {challenge.tasks.map((t: any) => {
                const done = !!doneIds[t.id];
                return (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => completeMission(t.id, t.title, t.stars)}
                    className={`touch-btn card-playful p-5 text-left space-y-2 border-2 ${
                      done ? "border-emerald-400 bg-emerald-50" : "border-orange-200 hover:border-orange-400"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-3xl">{t.emoji}</span>
                      {done ? (
                        <CheckCircle2 className="w-6 h-6 text-emerald-600" />
                      ) : (
                        <span className="px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 font-extrabold text-xs">
                          +{t.stars} ⭐
                        </span>
                      )}
                    </div>
                    <div className="font-display font-bold text-lg text-slate-900">{t.title}</div>
                    <div className="text-xs font-extrabold text-orange-600">
                      {done ? "Completed! Well done!" : "Tap when done!"}
                    </div>
                  </button>
                );
              })}
            </div>
          </section>
        )}

        {/* Good Habits, Hygiene, Manners & Gratitude */}
        <section className="space-y-3">
          <h3 className="font-display font-bold text-xl text-slate-800">Good Habits &amp; Kindness Missions</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {(habitsLesson?.content?.missions || []).map((m: any) => {
              const done = !!doneIds[m.id];
              return (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => completeMission(m.id, m.title, 2)}
                  className={`touch-btn card-playful p-5 text-left flex items-start gap-4 border-2 ${
                    done ? "border-emerald-400 bg-emerald-50" : "border-amber-200 hover:border-orange-400"
                  }`}
                >
                  <span className="text-4xl shrink-0">{m.emoji}</span>
                  <div className="space-y-1">
                    <span className="text-[11px] font-extrabold uppercase tracking-wider text-orange-600">
                      {m.category}
                    </span>
                    <div className="font-display font-bold text-lg text-slate-900">{m.title}</div>
                    <p className="text-sm font-semibold text-slate-600">{m.prompt}</p>
                    <div className="text-xs font-extrabold text-emerald-700 pt-1">
                      {done ? "✓ Completed! Great habit!" : "Tap to celebrate doing this! +2 ⭐"}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </section>
      </div>
    </div>
  );
};
