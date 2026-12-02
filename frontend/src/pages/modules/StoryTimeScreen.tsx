import React, { useEffect, useState } from "react";
import { ArrowLeft, Volume2, VolumeX, Sparkles, BookOpen, RotateCcw } from "lucide-react";
import type { ChildProfile, LessonItem } from "../../types";
import { api } from "../../services/api";
import { speakResponse, stopSpeaking } from "../../services/voiceClient";

interface StoryTimeScreenProps {
  child: ChildProfile;
  isOffline: boolean;
  onStarsUpdated: (delta: number) => void;
  onBack: () => void;
}

export const StoryTimeScreen: React.FC<StoryTimeScreenProps> = ({
  child,
  isOffline,
  onStarsUpdated,
  onBack,
}) => {
  const [stories, setStories] = useState<LessonItem[]>([]);
  const [selectedStory, setSelectedStory] = useState<LessonItem | null>(null);
  const [nodeKey, setNodeKey] = useState<string>("start");
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [celebration, setCelebration] = useState<string | null>(null);
  const [childEnding, setChildEnding] = useState("");
  const [aiEndingPraise, setAiEndingPraise] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.getLessons("interactive-story-world", child.age_group);
        setStories(res.lessons);
      } catch {
        const cached = api.getCachedOfflinePack(child.id);
        if (cached?.lessons) {
          setStories(cached.lessons.filter((l: any) => l.module_slug === "interactive-story-world"));
        }
      }
    };
    load();
    return () => stopSpeaking();
  }, [child.id, child.age_group]);

  const readNode = (text: string) => {
    speakResponse(
      { text, locale: "en-IN", rate: child.age <= 5 ? 0.88 : 0.94, pitch: 1.06 },
      () => setIsSpeaking(true),
      () => setIsSpeaking(false)
    );
  };

  const openStory = (story: LessonItem) => {
    setSelectedStory(story);
    setNodeKey("start");
    setCelebration(null);
    setAiEndingPraise(null);
    setChildEnding("");
    const startText = story.content?.nodes?.start?.text;
    if (startText) readNode(startText);
  };

  const chooseBranch = async (nextKey: string) => {
    stopSpeaking();
    setNodeKey(nextKey);
    const node = selectedStory?.content?.nodes?.[nextKey];
    if (node?.text) readNode(node.text);

    if (node && (!node.choices || node.choices.length === 0)) {
      const title = selectedStory?.title || "Interactive Story";
      if (isOffline) {
        api.queueOfflineProgress(child.id, {
          module_slug: "interactive-story-world",
          activity_type: "story_completed",
          title,
          effort_stars: 3,
          duration_seconds: 180,
        });
        onStarsUpdated(3);
        setCelebration("Story Complete! +3 Stars saved offline!");
      } else {
        try {
          const res = await api.logActivity({
            child_id: child.id,
            module_slug: "interactive-story-world",
            activity_type: "story_completed",
            title,
            effort_stars: 3,
          });
          onStarsUpdated(res.stars_awarded);
          setCelebration(
            res.new_badge
              ? `Story Complete! +${res.stars_awarded} Stars & Badge: ${res.new_badge.title}!`
              : `Wonderful reading, ${child.name}! +${res.stars_awarded} Stars!`
          );
        } catch {
          // ignore
        }
      }
    }
  };

  const handleShareIdea = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!childEnding.trim()) return;
    if (isOffline) {
      setAiEndingPraise(`What a creative idea, ${child.name}! You have a wonderful imagination!`);
      return;
    }
    try {
      const res = await api.aiChat({
        child_id: child.id,
        message: `In the story "${selectedStory?.title}", my idea is: ${childEnding}`,
        module_slug: "interactive-story-world",
        lesson_context: selectedStory?.title,
      });
      setAiEndingPraise(res.reply_text);
      readNode(res.reply_text);
    } catch {
      setAiEndingPraise(`Amazing answer, ${child.name}! I love how you imagined that!`);
    }
  };

  const currentNode = selectedStory?.content?.nodes?.[nodeKey];

  return (
    <div className="min-h-screen bg-gradient-to-b from-violet-100 via-purple-50 to-white p-4 sm:p-6">
      <div className="max-w-4xl mx-auto space-y-5">
        <div className="flex items-center justify-between">
          <button
            type="button"
            onClick={() => {
              stopSpeaking();
              if (selectedStory) setSelectedStory(null);
              else onBack();
            }}
            className="touch-btn inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white shadow font-bold text-slate-700"
          >
            <ArrowLeft className="w-5 h-5" /> {selectedStory ? "All Stories" : "Home"}
          </button>
          <h2 className="font-display font-bold text-2xl text-purple-900 flex items-center gap-2">
            <BookOpen className="w-6 h-6 text-purple-600" /> Interactive Story World
          </h2>
        </div>

        {!selectedStory ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {stories.map((st) => (
              <button
                key={st.id}
                type="button"
                onClick={() => openStory(st)}
                className="touch-btn card-playful p-6 text-left hover:border-purple-300 space-y-3"
              >
                <div className="flex items-center justify-between">
                  <span className="px-3 py-1 rounded-full bg-purple-100 text-purple-700 font-extrabold text-xs">
                    {st.content?.category || "Original Story"}
                  </span>
                  <span className="text-4xl">{st.content?.emoji || "📖"}</span>
                </div>
                <h3 className="font-display font-bold text-2xl text-slate-900">{st.title}</h3>
                <p className="text-sm font-semibold text-slate-600">{st.summary}</p>
                <div className="text-sm font-extrabold text-purple-600">Tap to Begin Story →</div>
              </button>
            ))}
          </div>
        ) : (
          <div className="card-playful p-6 sm:p-8 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <span className="px-3 py-1 rounded-full bg-purple-100 text-purple-700 font-extrabold text-xs">
                  {selectedStory.content?.category}
                </span>
                <h3 className="font-display font-bold text-2xl sm:text-3xl text-slate-900 mt-1">
                  {selectedStory.content?.emoji} {selectedStory.title}
                </h3>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => (isSpeaking ? (stopSpeaking(), setIsSpeaking(false)) : readNode(currentNode?.text || ""))}
                  className="touch-btn inline-flex items-center gap-1.5 px-4 py-2.5 rounded-2xl bg-purple-600 text-white font-bold text-sm"
                >
                  {isSpeaking ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                  {isSpeaking ? "Stop" : "Read Aloud"}
                </button>
                <button
                  type="button"
                  onClick={() => openStory(selectedStory)}
                  className="touch-btn p-2.5 rounded-2xl bg-slate-100 text-slate-700"
                  title="Restart story"
                >
                  <RotateCcw className="w-5 h-5" />
                </button>
              </div>
            </div>

            <div className="p-6 rounded-3xl bg-purple-50 border-2 border-purple-200 text-slate-800 text-lg sm:text-xl font-semibold leading-relaxed">
              {currentNode?.text}
            </div>

            {currentNode?.choices?.length > 0 ? (
              <div className="space-y-3">
                <div className="font-display font-bold text-lg text-purple-800">
                  What happens next? You choose! ✨
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {currentNode.choices.map((ch: any) => (
                    <button
                      key={ch.next}
                      type="button"
                      onClick={() => chooseBranch(ch.next)}
                      className="touch-btn p-5 rounded-3xl bg-gradient-to-r from-violet-500 to-purple-600 text-white font-display font-bold text-lg text-left shadow-lg hover:from-violet-600 hover:to-purple-700"
                    >
                      👉 {ch.label}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                {celebration && (
                  <div className="p-4 rounded-2xl bg-emerald-100 border border-emerald-300 text-emerald-900 font-extrabold flex items-center gap-2">
                    <Sparkles className="w-5 h-5" /> {celebration}
                  </div>
                )}

                {selectedStory.content?.moral && (
                  <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 font-bold">
                    💛 Story Moral: {selectedStory.content.moral}
                  </div>
                )}

                {currentNode?.comprehension_question && (
                  <form onSubmit={handleShareIdea} className="p-5 rounded-3xl bg-sky-50 border border-sky-200 space-y-3">
                    <div className="font-display font-bold text-lg text-sky-900">
                      🤔 Thinking Question: {currentNode.comprehension_question}
                    </div>
                    <div className="flex gap-2">
                      <input
                        type="text"
                        value={childEnding}
                        onChange={(e) => setChildEnding(e.target.value)}
                        placeholder="Share your answer or invent a new ending..."
                        className="flex-1 px-4 py-3 rounded-2xl border-2 border-sky-200 bg-white font-semibold"
                      />
                      <button
                        type="submit"
                        className="touch-btn px-5 py-3 rounded-2xl bg-sky-600 text-white font-bold"
                      >
                        Share!
                      </button>
                    </div>
                    {aiEndingPraise && (
                      <div className="p-3 rounded-2xl bg-white text-sky-900 font-bold text-sm">
                        🤖 {aiEndingPraise}
                      </div>
                    )}
                  </form>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
