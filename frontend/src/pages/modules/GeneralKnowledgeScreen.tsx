import React, { useEffect, useState } from "react";
import { ArrowLeft, Globe2, Lightbulb, Volume2, Trophy } from "lucide-react";
import type { ChildProfile, QuizQuestionItem } from "../../types";
import { api } from "../../services/api";
import { speakResponse, stopSpeaking } from "../../services/voiceClient";

interface GeneralKnowledgeScreenProps {
  child: ChildProfile;
  isOffline: boolean;
  onStarsUpdated: (delta: number) => void;
  onBack: () => void;
}

export const GeneralKnowledgeScreen: React.FC<GeneralKnowledgeScreenProps> = ({
  child,
  isOffline,
  onStarsUpdated,
  onBack,
}) => {
  const [questions, setQuestions] = useState<QuizQuestionItem[]>([]);
  const [idx, setIdx] = useState(0);
  const [showHint, setShowHint] = useState(false);
  const [hintsUsed, setHintsUsed] = useState(0);
  const [result, setResult] = useState<{ ok: boolean; msg: string } | null>(null);
  const [completed, setCompleted] = useState(false);
  const [correctCount, setCorrectCount] = useState(0);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.getQuizzes(child.id, "general-knowledge-world", 5);
        setQuestions(res.questions);
      } catch {
        const cached = api.getCachedOfflinePack(child.id);
        if (cached?.quizzes) {
          setQuestions(cached.quizzes.filter((q: any) => q.module_slug === "general-knowledge-world").slice(0, 5));
        }
      }
    };
    load();
    return () => stopSpeaking();
  }, [child.id]);

  const current = questions[idx];

  const handleSelect = async (opt: string) => {
    if (!current || result) return;
    if (isOffline && current.correct_answer) {
      const ok = opt.toLowerCase() === current.correct_answer.toLowerCase();
      if (ok) setCorrectCount((c) => c + 1);
      setResult({ ok, msg: ok ? `Great! ${current.explanation_text || ""}` : `Good try! ${current.hint_text}` });
      onStarsUpdated(ok ? 3 : 1);
      return;
    }

    try {
      const res = await api.submitQuiz({
        child_id: child.id,
        question_id: current.id,
        selected_answer: opt,
        hints_used: hintsUsed,
        time_taken_seconds: 12,
      });
      if (res.is_correct) setCorrectCount((c) => c + 1);
      setResult({ ok: res.is_correct, msg: res.encouragement });
      onStarsUpdated(res.stars_awarded);
      speakResponse({ text: res.encouragement, locale: "en-IN", rate: 0.92 });
    } catch {
      setResult({ ok: false, msg: "Great try! Let us move to the next fun fact." });
    }
  };

  const handleNext = () => {
    stopSpeaking();
    setResult(null);
    setShowHint(false);
    setHintsUsed(0);
    if (idx + 1 >= questions.length) {
      setCompleted(true);
    } else {
      setIdx((i) => i + 1);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-teal-100 via-cyan-50 to-white p-4 sm:p-6">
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
          <h2 className="font-display font-bold text-2xl text-teal-900 flex items-center gap-2">
            <Globe2 className="w-6 h-6 text-teal-600" /> General Knowledge World
          </h2>
          <span className="px-3 py-1 rounded-full bg-white font-extrabold text-teal-700 text-sm shadow-sm">
            5-Q Daily Quiz
          </span>
        </div>

        {completed ? (
          <div className="card-playful p-8 text-center space-y-4">
            <Trophy className="w-16 h-16 text-amber-500 mx-auto" />
            <h3 className="font-display font-bold text-3xl text-slate-900">
              Wonderful Exploring, {child.name}! 🌍
            </h3>
            <p className="text-lg font-bold text-teal-800">
              You got {correctCount} out of {questions.length} verified fun facts right — and earned stars for every single try!
            </p>
            <button
              type="button"
              onClick={() => {
                setIdx(0);
                setCorrectCount(0);
                setCompleted(false);
              }}
              className="touch-btn px-6 py-3.5 rounded-2xl bg-teal-600 text-white font-display font-bold text-lg shadow"
            >
              Play Again! 🔄
            </button>
          </div>
        ) : current ? (
          <div className="card-playful p-6 sm:p-8 space-y-6">
            <div className="flex items-center justify-between">
              <span className="px-3 py-1 rounded-full bg-teal-100 text-teal-800 font-extrabold text-xs uppercase">
                {current.category} • Question {idx + 1} / {questions.length}
              </span>
              <button
                type="button"
                onClick={() => speakResponse({ text: current.question_text, locale: "en-IN", rate: 0.92 })}
                className="touch-btn inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-sky-100 text-sky-800 font-bold text-xs"
              >
                <Volume2 className="w-4 h-4" /> Listen
              </button>
            </div>

            <h3 className="font-display font-bold text-2xl sm:text-3xl text-slate-900">
              {current.question_text}
            </h3>

            <button
              type="button"
              onClick={() => {
                setShowHint(true);
                setHintsUsed((h) => h + 1);
              }}
              className="touch-btn inline-flex items-center gap-1.5 px-4 py-2 rounded-2xl bg-amber-100 text-amber-900 font-bold text-sm"
            >
              <Lightbulb className="w-4 h-4" /> Show Hint
            </button>

            {showHint && (
              <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 font-bold">
                💡 {current.hint_text}
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              {current.options.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  disabled={!!result}
                  onClick={() => handleSelect(opt)}
                  className="touch-btn p-4 rounded-3xl border-2 border-teal-200 bg-teal-50/40 hover:border-teal-500 font-display font-bold text-xl text-slate-800 disabled:opacity-75"
                >
                  {opt}
                </button>
              ))}
            </div>

            {result && (
              <div
                className={`p-5 rounded-3xl border-2 space-y-3 ${
                  result.ok ? "bg-emerald-50 border-emerald-300 text-emerald-950" : "bg-sky-50 border-sky-300 text-sky-950"
                }`}
              >
                <div className="font-bold text-base sm:text-lg">{result.msg}</div>
                <button
                  type="button"
                  onClick={handleNext}
                  className="touch-btn px-6 py-3 rounded-2xl bg-teal-600 text-white font-display font-bold text-lg"
                >
                  {idx + 1 >= questions.length ? "See My Score 🏆" : "Next Question →"}
                </button>
              </div>
            )}
          </div>
        ) : (
          <div className="card-playful p-8 text-center font-bold text-slate-600">
            Loading General Knowledge Quiz...
          </div>
        )}
      </div>
    </div>
  );
};
