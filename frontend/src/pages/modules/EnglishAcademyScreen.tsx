import React, { useEffect, useState } from "react";
import { ArrowLeft, Volume2, Mic, BookMarked, Sparkles } from "lucide-react";
import type { ChildProfile, LessonItem } from "../../types";
import { api } from "../../services/api";
import { speakResponse, startBrowserSpeechRecognition, stopSpeaking } from "../../services/voiceClient";

interface EnglishAcademyScreenProps {
  child: ChildProfile;
  isOffline: boolean;
  onStarsUpdated: (delta: number) => void;
  onBack: () => void;
}

export const EnglishAcademyScreen: React.FC<EnglishAcademyScreenProps> = ({
  child,
  isOffline,
  onStarsUpdated,
  onBack,
}) => {
  const [lesson, setLesson] = useState<LessonItem | null>(null);
  const [vocab, setVocab] = useState<any[]>([]);
  const [spokenSentence, setSpokenSentence] = useState("");
  const [coachReply, setCoachReply] = useState<string | null>(null);
  const [grammarTip, setGrammarTip] = useState<string | null>(null);
  const [isListening, setIsListening] = useState(false);

  const loadVocab = () => {
    api.getVocabulary(child.id).then((r) => setVocab(r.words)).catch(() => {});
  };

  useEffect(() => {
    api
      .getLessons("english-language-academy", child.age_group)
      .then((res) => {
        if (res.lessons.length) setLesson(res.lessons[0]);
      })
      .catch(() => {
        const cached = api.getCachedOfflinePack(child.id);
        const found = cached?.lessons?.find((l: any) => l.module_slug === "english-language-academy");
        if (found) setLesson(found);
      });
    loadVocab();
    return () => stopSpeaking();
  }, [child.id, child.age_group]);

  const practiceCard = async (card: any) => {
    speakResponse({ text: `${card.word}. ${card.phrase}`, locale: "en-IN", rate: 0.88 });
    if (!isOffline) {
      try {
        const res = await api.addVocabulary(child.id, card.word, card.sound, card.phrase, "en-IN");
        onStarsUpdated(res.stars_awarded);
        loadVocab();
      } catch {
        // ignore
      }
    }
  };

  const evaluateEnglish = async (sentence: string) => {
    if (!sentence.trim()) return;
    if (isOffline) {
      setCoachReply(`Well done speaking English, ${child.name}! You said: "${sentence}".`);
      return;
    }
    try {
      const res = await api.aiChat({
        child_id: child.id,
        message: sentence,
        module_slug: "english-language-academy",
      });
      setCoachReply(res.reply_text);
      setGrammarTip(res.grammar_tip || null);
      onStarsUpdated(res.stars_awarded);
      speakResponse({ text: res.reply_text, locale: "en-IN", rate: 0.9 });
    } catch {
      setCoachReply("Wonderful effort! Try another English sentence!");
    }
  };

  const handleVoicePractice = () => {
    setIsListening(true);
    const cap = startBrowserSpeechRecognition("en-IN", {
      onResult: (t) => {
        setIsListening(false);
        setSpokenSentence(t);
        evaluateEnglish(t);
      },
      onError: (msg) => {
        setIsListening(false);
        setCoachReply(msg);
      },
      onEnd: () => setIsListening(false),
    });
    if (!cap) {
      setIsListening(false);
      setCoachReply("Type your English sentence below and I will coach you kindly!");
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-rose-100 via-pink-50 to-white p-4 sm:p-6">
      <div className="max-w-5xl mx-auto space-y-6">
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
          <div className="text-right">
            <h2 className="font-display font-bold text-2xl text-rose-900">
              🗣️ English Language Academy
            </h2>
            <p className="text-xs font-bold text-rose-700">
              {lesson?.content?.level || (child.age <= 5 ? "Age 5 Level" : "Age 7 Level")}
            </p>
          </div>
        </div>

        {/* Phonics & Word Sound Cards */}
        <section className="space-y-3">
          <h3 className="font-display font-bold text-xl text-slate-800">
            Tap a Card to Hear &amp; Practise Pronunciation!
          </h3>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {(lesson?.content?.phonics_cards || []).map((card: any) => (
              <button
                key={card.word}
                type="button"
                onClick={() => practiceCard(card)}
                className="touch-btn card-playful p-4 text-left hover:border-rose-400 space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className="text-3xl">{card.emoji}</span>
                  <Volume2 className="w-5 h-5 text-rose-500" />
                </div>
                <div className="font-display font-bold text-2xl text-rose-700">{card.word}</div>
                <div className="text-xs font-extrabold text-slate-500">{card.sound}</div>
                <div className="text-xs font-bold text-slate-700">"{card.phrase}"</div>
              </button>
            ))}
          </div>
        </section>

        {/* Friendly Spoken English & Gentle Grammar Coach */}
        <section className="card-playful p-6 space-y-4">
          <h3 className="font-display font-bold text-xl text-rose-900 flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-rose-500" /> Friendly Speaking &amp; Grammar Coach
          </h3>
          <div className="flex flex-wrap gap-2">
            {(lesson?.content?.speaking_prompts || []).map((p: string) => (
              <span key={p} className="px-3.5 py-1.5 rounded-full bg-rose-50 text-rose-800 font-bold text-xs sm:text-sm">
                💬 {p}
              </span>
            ))}
          </div>

          <div className="flex flex-col sm:flex-row gap-3">
            <button
              type="button"
              onClick={handleVoicePractice}
              className={`touch-btn inline-flex items-center justify-center gap-2 px-5 py-3.5 rounded-2xl text-white font-display font-bold text-lg shadow ${
                isListening ? "bg-rose-600 animate-pulse" : "bg-gradient-to-r from-rose-500 to-pink-500"
              }`}
            >
              <Mic className="w-5 h-5" /> {isListening ? "Listening..." : "Speak English"}
            </button>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                evaluateEnglish(spokenSentence);
              }}
              className="flex flex-1 gap-2"
            >
              <input
                type="text"
                value={spokenSentence}
                onChange={(e) => setSpokenSentence(e.target.value)}
                placeholder='Try typing e.g. "I goed to school" or any sentence!'
                className="flex-1 px-4 py-3 rounded-2xl border-2 border-rose-200 bg-rose-50/30 font-semibold"
              />
              <button
                type="submit"
                className="touch-btn px-5 py-3 rounded-2xl bg-rose-600 text-white font-bold"
              >
                Check
              </button>
            </form>
          </div>

          {coachReply && (
            <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-950 font-bold space-y-1">
              <div>🤖 {coachReply}</div>
              {grammarTip && <div className="text-xs text-sky-800">✨ Tip: {grammarTip}</div>}
            </div>
          )}
        </section>

        {/* Personal Vocabulary Bank */}
        <section className="card-playful p-6 space-y-3">
          <h3 className="font-display font-bold text-xl text-slate-800 flex items-center gap-2">
            <BookMarked className="w-5 h-5 text-sky-600" /> {child.name}'s Word Treasure Box ({vocab.length} Words)
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
            {vocab.map((v) => (
              <div key={v.id} className="p-3.5 rounded-2xl bg-sky-50 border border-sky-200">
                <div className="font-display font-bold text-lg text-sky-900 capitalize">{v.word}</div>
                <div className="text-xs font-semibold text-slate-600">{v.meaning}</div>
                <div className="text-xs font-bold text-sky-700 mt-1">Practised {v.practice_count}× ⭐</div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
};
