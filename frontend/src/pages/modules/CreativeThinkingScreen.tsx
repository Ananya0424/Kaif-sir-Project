import React, { useEffect, useState } from "react";
import { ArrowLeft, Sparkles, Lightbulb, Eye } from "lucide-react";
import type { ChildProfile, LessonItem } from "../../types";
import { api } from "../../services/api";
import { speakResponse, stopSpeaking } from "../../services/voiceClient";

interface CreativeThinkingScreenProps {
  child: ChildProfile;
  isOffline: boolean;
  onStarsUpdated: (delta: number) => void;
  onBack: () => void;
}

export const CreativeThinkingScreen: React.FC<CreativeThinkingScreenProps> = ({
  child,
  isOffline,
  onStarsUpdated,
  onBack,
}) => {
  const [lesson, setLesson] = useState<LessonItem | null>(null);
  const [promptIdx, setPromptIdx] = useState(0);
  const [idea, setIdea] = useState("");
  const [aiFeedback, setAiFeedback] = useState<string | null>(null);
  const [riddleIdx, setRiddleIdx] = useState(0);
  const [showRiddleHint, setShowRiddleHint] = useState(false);
  const [showRiddleAnswer, setShowRiddleAnswer] = useState(false);

  useEffect(() => {
    api
      .getLessons("creativity-problem-solving", child.age_group)
      .then((res) => {
        if (res.lessons.length) setLesson(res.lessons[0]);
      })
      .catch(() => {
        const cached = api.getCachedOfflinePack(child.id);
        const found = cached?.lessons?.find((l: any) => l.module_slug === "creativity-problem-solving");
        if (found) setLesson(found);
      });
    return () => stopSpeaking();
  }, [child.id, child.age_group]);

  const hypotheticals: string[] = lesson?.content?.hypotheticals || [
    "What would happen if humans could fly like birds?",
  ];
  const riddles: Array<{ riddle: string; hint: string; answer: string }> = lesson?.content?.riddles || [];
  const currentPrompt = hypotheticals[promptIdx % hypotheticals.length];
  const currentRiddle = riddles[riddleIdx % Math.max(1, riddles.length)];

  const shareIdea = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!idea.trim()) return;
    if (isOffline) {
      setAiFeedback(`What a super imaginative idea, ${child.name}! Tell Mummy or Papa about it too!`);
      onStarsUpdated(2);
      setIdea("");
      return;
    }
    try {
      const res = await api.aiChat({
        child_id: child.id,
        message: `My idea for "${currentPrompt}" is: ${idea}`,
        module_slug: "creativity-problem-solving",
      });
      setAiFeedback(res.reply_text);
      speakResponse({ text: res.reply_text, locale: "en-IN", rate: 0.92 });
      onStarsUpdated(res.stars_awarded + 1);
      setIdea("");
    } catch {
      setAiFeedback(`Wonderful creative thinking, ${child.name}!`);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-fuchsia-100 via-purple-50 to-white p-4 sm:p-6">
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
          <h2 className="font-display font-bold text-2xl text-fuchsia-900 flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-fuchsia-600" /> Creativity &amp; Problem Solving
          </h2>
        </div>

        {/* Big "What If?" Imagination Studio */}
        <section className="card-playful p-6 sm:p-8 space-y-4">
          <div className="flex items-center justify-between">
            <span className="px-3 py-1 rounded-full bg-fuchsia-100 text-fuchsia-800 font-extrabold text-xs uppercase">
              Big Imagination Studio
            </span>
            <button
              type="button"
              onClick={() => {
                setPromptIdx((i) => i + 1);
                setAiFeedback(null);
              }}
              className="touch-btn px-3.5 py-1.5 rounded-full bg-fuchsia-50 text-fuchsia-700 font-bold text-xs"
            >
              Another "What If?" →
            </button>
          </div>

          <h3 className="font-display font-bold text-2xl sm:text-3xl text-slate-900">
            💭 {currentPrompt}
          </h3>
          <p className="text-sm font-bold text-slate-500">
            There is no single right answer! Imagine your own amazing world and explain your idea.
          </p>

          <form onSubmit={shareIdea} className="space-y-3">
            <textarea
              rows={3}
              value={idea}
              onChange={(e) => setIdea(e.target.value)}
              placeholder="Write or dictate your creative idea here..."
              className="w-full p-4 rounded-2xl border-2 border-fuchsia-200 bg-fuchsia-50/30 font-semibold text-base"
            />
            <button
              type="submit"
              disabled={!idea.trim()}
              className="touch-btn px-6 py-3.5 rounded-2xl bg-gradient-to-r from-fuchsia-500 to-purple-600 text-white font-display font-bold text-lg shadow disabled:opacity-40"
            >
              Share My Idea! ✨
            </button>
          </form>

          {aiFeedback && (
            <div className="p-4 rounded-2xl bg-purple-50 border border-purple-200 text-purple-950 font-bold">
              🤖 {aiFeedback}
            </div>
          )}
        </section>

        {/* Brain-Tickling Riddle Box (Hint Before Answer!) */}
        {currentRiddle && (
          <section className="card-playful p-6 space-y-4">
            <div className="flex items-center justify-between">
              <span className="px-3 py-1 rounded-full bg-amber-100 text-amber-800 font-extrabold text-xs uppercase">
                Fun Riddle Challenge
              </span>
              <button
                type="button"
                onClick={() => {
                  setRiddleIdx((i) => i + 1);
                  setShowRiddleHint(false);
                  setShowRiddleAnswer(false);
                }}
                className="touch-btn px-3.5 py-1.5 rounded-full bg-amber-50 text-amber-800 font-bold text-xs"
              >
                Next Riddle →
              </button>
            </div>

            <p className="font-display font-bold text-xl sm:text-2xl text-slate-900">
              🧩 {currentRiddle.riddle}
            </p>

            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => setShowRiddleHint(true)}
                className="touch-btn inline-flex items-center gap-1.5 px-4 py-2.5 rounded-2xl bg-amber-100 text-amber-900 font-bold text-sm"
              >
                <Lightbulb className="w-4 h-4" /> Step 1: See a Hint
              </button>
              <button
                type="button"
                disabled={!showRiddleHint}
                onClick={() => setShowRiddleAnswer(true)}
                className="touch-btn inline-flex items-center gap-1.5 px-4 py-2.5 rounded-2xl bg-slate-800 text-white font-bold text-sm disabled:opacity-40"
              >
                <Eye className="w-4 h-4" /> Step 2: Reveal Answer
              </button>
            </div>

            {showRiddleHint && (
              <div className="p-3.5 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 font-bold">
                💡 Hint: {currentRiddle.hint}
              </div>
            )}
            {showRiddleAnswer && (
              <div className="p-3.5 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-900 font-extrabold">
                🎉 Answer: {currentRiddle.answer}!
              </div>
            )}
          </section>
        )}
      </div>
    </div>
  );
};
