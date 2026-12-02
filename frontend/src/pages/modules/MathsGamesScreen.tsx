import React, { useEffect, useState } from "react";
import { ArrowLeft, Lightbulb, Calculator, Sparkles, Volume2 } from "lucide-react";
import type { ChildProfile, QuizQuestionItem } from "../../types";
import { api } from "../../services/api";
import { speakResponse, stopSpeaking } from "../../services/voiceClient";

interface MathsGamesScreenProps {
  child: ChildProfile;
  isOffline: boolean;
  onStarsUpdated: (delta: number) => void;
  onBack: () => void;
}

export const MathsGamesScreen: React.FC<MathsGamesScreenProps> = ({
  child,
  isOffline,
  onStarsUpdated,
  onBack,
}) => {
  const [questions, setQuestions] = useState<QuizQuestionItem[]>([]);
  const [idx, setIdx] = useState(0);
  const [showHint, setShowHint] = useState(false);
  const [hintsUsed, setHintsUsed] = useState(0);
  const [feedback, setFeedback] = useState<{ ok: boolean; msg: string; answer?: string | null } | null>(null);
  const [badgeMsg, setBadgeMsg] = useState<string | null>(null);
  const [score, setScore] = useState(0);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.getQuizzes(child.id, "brain-maths-academy", 6);
        setQuestions(res.questions);
      } catch {
        const cached = api.getCachedOfflinePack(child.id);
        if (cached?.quizzes) {
          setQuestions(cached.quizzes.filter((q: any) => q.module_slug === "brain-maths-academy"));
        }
      }
    };
    load();
    return () => stopSpeaking();
  }, [child.id]);

  const current = questions[idx];

  const handleAnswer = async (option: string) => {
    if (!current) return;
    if (isOffline && current.correct_answer) {
      const ok = option.toLowerCase() === current.correct_answer.toLowerCase();
      if (ok) setScore((s) => s + 1);
      setFeedback({
        ok,
        msg: ok
          ? `Brilliant work, ${child.name}! ${current.explanation_text || ""}`
          : `Great try! Here is a hint: ${current.hint_text}`,
      });
      onStarsUpdated(ok ? 3 : 1);
      api.queueOfflineProgress(child.id, {
        module_slug: "brain-maths-academy",
        activity_type: "offline_maths_quiz",
        title: current.category,
        effort_stars: ok ? 3 : 1,
        duration_seconds: 30,
      });
      return;
    }

    try {
      const res = await api.submitQuiz({
        child_id: child.id,
        question_id: current.id,
        selected_answer: option,
        hints_used: hintsUsed,
        time_taken_seconds: 15,
      });
      if (res.is_correct) setScore((s) => s + 1);
      setFeedback({ ok: res.is_correct, msg: res.encouragement, answer: res.correct_answer });
      onStarsUpdated(res.stars_awarded);
      if (res.new_badge) setBadgeMsg(`${res.new_badge.icon} Badge Unlocked: ${res.new_badge.title}!`);
      speakResponse({ text: res.encouragement, locale: "en-IN", rate: 0.92 });
    } catch {
      setFeedback({ ok: false, msg: "Let us try that again!" });
    }
  };

  const nextQuestion = () => {
    stopSpeaking();
    setFeedback(null);
    setShowHint(false);
    setHintsUsed(0);
    setIdx((prev) => (prev + 1 < questions.length ? prev + 1 : 0));
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-amber-100 via-orange-50 to-white p-4 sm:p-6">
      <div className="max-w-3xl mx-auto space-y-5">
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
          <h2 className="font-display font-bold text-2xl text-amber-900 flex items-center gap-2">
            <Calculator className="w-6 h-6 text-amber-600" /> Brain &amp; Maths Academy
          </h2>
          <span className="px-3 py-1.5 rounded-full bg-white font-extrabold text-amber-700 text-sm shadow-sm">
            Solved: {score}
          </span>
        </div>

        {badgeMsg && (
          <div className="p-4 rounded-2xl bg-emerald-100 border border-emerald-300 text-emerald-900 font-extrabold flex items-center gap-2">
            <Sparkles className="w-5 h-5" /> {badgeMsg}
          </div>
        )}

        {current ? (
          <div className="card-playful p-6 sm:p-8 space-y-6">
            <div className="flex items-center justify-between">
              <span className="px-3.5 py-1 rounded-full bg-amber-100 text-amber-800 font-extrabold text-xs uppercase">
                {current.category} • Puzzle {idx + 1} of {questions.length}
              </span>
              <button
                type="button"
                onClick={() => speakResponse({ text: current.question_text, locale: "en-IN", rate: 0.9 })}
                className="touch-btn inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-sky-100 text-sky-800 font-bold text-xs"
              >
                <Volume2 className="w-4 h-4" /> Read Question
              </button>
            </div>

            <p className="font-display font-bold text-2xl sm:text-3xl text-slate-900 leading-snug">
              {current.question_text}
            </p>

            {/* Hint-First Support */}
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => {
                  setShowHint(true);
                  setHintsUsed((h) => h + 1);
                  speakResponse({ text: `Hint: ${current.hint_text}`, locale: "en-IN", rate: 0.9 });
                }}
                className="touch-btn inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-yellow-100 hover:bg-yellow-200 text-amber-900 font-bold text-sm"
              >
                <Lightbulb className="w-5 h-5 text-amber-600" /> Need a Friendly Hint?
              </button>
            </div>

            {showHint && (
              <div className="p-4 rounded-2xl bg-yellow-50 border-2 border-yellow-200 text-amber-900 font-bold">
                💡 Hint: {current.hint_text}
              </div>
            )}

            <div className="grid grid-cols-2 gap-4">
              {current.options.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  onClick={() => handleAnswer(opt)}
                  className="touch-btn p-5 rounded-3xl border-2 border-amber-200 bg-gradient-to-b from-white to-amber-50 hover:border-amber-500 font-display font-bold text-xl sm:text-2xl text-slate-800 shadow-sm"
                >
                  {opt}
                </button>
              ))}
            </div>

            {feedback && (
              <div
                className={`p-5 rounded-3xl border-2 space-y-3 ${
                  feedback.ok
                    ? "bg-emerald-50 border-emerald-300 text-emerald-900"
                    : "bg-sky-50 border-sky-300 text-sky-900"
                }`}
              >
                <div className="font-bold text-base sm:text-lg">{feedback.msg}</div>
                <button
                  type="button"
                  onClick={nextQuestion}
                  className="touch-btn px-6 py-3 rounded-2xl bg-amber-500 hover:bg-amber-600 text-white font-display font-bold text-lg shadow"
                >
                  Next Maths Puzzle →
                </button>
              </div>
            )}
          </div>
        ) : (
          <div className="card-playful p-8 text-center font-bold text-slate-600">
            Loading Maths Puzzles...
          </div>
        )}
      </div>
    </div>
  );
};
