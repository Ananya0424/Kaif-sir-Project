import React, { useEffect, useRef, useState } from "react";
import { ArrowLeft, HeartHandshake, Sparkles, Volume2, ShieldAlert } from "lucide-react";
import type { ActiveLanguageOption, AIChatReply, ChildProfile, ChildSettings } from "../../types";
import { api } from "../../services/api";
import { speakResponse, stopSpeaking } from "../../services/voiceClient";
import { RobotMascot } from "../../components/mascots/RobotMascot";
import { VoiceBuddyBar } from "../../components/voice/VoiceBuddyBar";

interface MessageItem {
  id: string;
  role: "child" | "assistant";
  text: string;
  language: string;
  grammarTip?: string | null;
  hint?: string | null;
  showParentHelp?: boolean;
  providerMode?: string;
}

interface AIConversationScreenProps {
  child: ChildProfile;
  settings: ChildSettings;
  languages: ActiveLanguageOption[];
  isOffline: boolean;
  onChangeLanguage: (code: string) => void;
  onStarsUpdated: (delta: number) => void;
  onBack: () => void;
}

export const AIConversationScreen: React.FC<AIConversationScreenProps> = ({
  child,
  settings,
  languages,
  isOffline,
  onChangeLanguage,
  onStarsUpdated,
  onBack,
}) => {
  const isBlue = child.mascot === "blue_robot";
  const isLittle = child.age_group === "little_explorer";

  const starterText = isLittle
    ? `Hi ${child.name}! I am your blue robot friend! Ask me about dinosaurs, space, or tell me about your day!`
    : `Hello ${child.name}! I am your Super Explorer AI Buddy. Ask me a curious question, practise speaking English, or try a riddle together!`;

  const [messages, setMessages] = useState<MessageItem[]>([
    { id: "welcome", role: "assistant", text: starterText, language: settings.preferred_language },
  ]);
  const [followUps, setFollowUps] = useState<string[]>(
    isLittle
      ? ["What is a dinosaur?", "Tell me about the Sun", "I goed to school", "हिंदी में बात करो"]
      : ["What is a dinosaur?", "What is 6 x 4?", "What if humans could fly?", "I goed to school"]
  );
  const [isLoading, setIsLoading] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [lastReply, setLastReply] = useState(starterText);
  const [lastLocale, setLastLocale] = useState("en-IN");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [usageWarning, setUsageWarning] = useState<string | null>(null);
  const [newBadgeBanner, setNewBadgeBanner] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);
  const startedAtRef = useRef<number>(Date.now());

  useEffect(() => {
    api
      .startLearningSession(child.id, "ai-conversation-buddy", settings.preferred_language)
      .then((res) => setSessionId(res.session_id))
      .catch(() => {});

    return () => {
      stopSpeaking();
      if (sessionId) {
        const elapsed = Math.max(10, Math.round((Date.now() - startedAtRef.current) / 1000));
        api.completeLearningSession(sessionId, elapsed, 1, false).catch(() => {});
      }
    };
  }, [child.id]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const playSpeech = async (text: string, langCode: string) => {
    const langObj = languages.find((l) => l.code === langCode);
    const locale = langObj?.bcp47 || "en-IN";
    setLastLocale(locale);
    try {
      const synth = await api.voiceSpeak(child.id, text, langCode);
      speakResponse(
        synth,
        () => setIsSpeaking(true),
        () => setIsSpeaking(false)
      );
    } catch {
      speakResponse(
        { text, locale, rate: isLittle ? 0.88 : 0.94, pitch: 1.05 },
        () => setIsSpeaking(true),
        () => setIsSpeaking(false)
      );
    }
  };

  const handleSend = async (text: string) => {
    const childMsg: MessageItem = {
      id: `c-${Date.now()}`,
      role: "child",
      text,
      language: settings.preferred_language,
    };
    setMessages((prev) => [...prev, childMsg]);
    setIsLoading(true);
    setNewBadgeBanner(null);

    try {
      const res: AIChatReply = await api.aiChat({
        child_id: child.id,
        message: text,
        module_slug: "ai-conversation-buddy",
        language: settings.preferred_language,
        session_id: sessionId,
      });

      const assistantMsg: MessageItem = {
        id: `a-${Date.now()}`,
        role: "assistant",
        text: res.reply_text,
        language: res.reply_language,
        grammarTip: res.grammar_tip,
        hint: res.hint,
        showParentHelp: res.show_parent_help,
        providerMode: res.provider_mode,
      };
      setMessages((prev) => [...prev, assistantMsg]);
      setLastReply(res.reply_text);
      if (res.follow_up_prompts?.length) setFollowUps(res.follow_up_prompts);
      if (res.usage_warning) setUsageWarning(res.usage_warning);
      if (res.stars_awarded) onStarsUpdated(res.stars_awarded);
      if (res.new_badge) setNewBadgeBanner(`${res.new_badge.icon} New Badge Unlocked: ${res.new_badge.title}!`);

      if (settings.auto_read_aloud) {
        await playSpeech(res.reply_text, res.reply_language);
      }
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          role: "assistant",
          text: err?.message || "Oops! Let us check the Wi-Fi and try again soon.",
          language: "en-IN",
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div
      className={`min-h-screen flex flex-col ${
        isBlue ? "bg-gradient-to-b from-sky-100 to-white" : "bg-gradient-to-b from-orange-100 to-white"
      }`}
    >
      {/* Top Bar */}
      <header className="sticky top-0 z-20 bg-white/90 backdrop-blur border-b border-slate-200 px-4 py-3">
        <div className="max-w-4xl mx-auto flex items-center justify-between gap-3">
          <button
            type="button"
            onClick={() => {
              stopSpeaking();
              onBack();
            }}
            className="touch-btn inline-flex items-center gap-2 px-4 py-2 rounded-2xl bg-slate-100 hover:bg-slate-200 font-bold text-slate-700"
          >
            <ArrowLeft className="w-5 h-5" /> Home
          </button>
          <div className="flex items-center gap-2">
            <RobotMascot
              variant={child.mascot}
              size="sm"
              mood={isSpeaking ? "speaking" : isLoading ? "thinking" : "happy"}
            />
            <div>
              <h2 className="font-display font-bold text-lg sm:text-xl text-slate-900">
                Talk to My AI Buddy
              </h2>
              <p className="text-xs font-bold text-slate-500">
                {child.name} • English, Hindi &amp; Regional Voice Partner
              </p>
            </div>
          </div>
          <div className="w-10" />
        </div>
      </header>

      {/* Banners */}
      <div className="max-w-4xl w-full mx-auto px-4 pt-3 space-y-2">
        {usageWarning && (
          <div className="p-3 rounded-2xl bg-amber-100 border border-amber-300 text-amber-900 font-bold text-sm">
            ⏰ {usageWarning}
          </div>
        )}
        {newBadgeBanner && (
          <div className="p-3 rounded-2xl bg-emerald-100 border border-emerald-300 text-emerald-900 font-bold text-sm flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-emerald-600" /> {newBadgeBanner}
          </div>
        )}
      </div>

      {/* Chat Stream */}
      <main className="flex-1 max-w-4xl w-full mx-auto px-4 py-4 space-y-4 overflow-y-auto">
        {messages.map((m) => (
          <div key={m.id} className={`flex ${m.role === "child" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[88%] sm:max-w-[78%] rounded-3xl p-4 sm:p-5 shadow-md space-y-2 ${
                m.role === "child"
                  ? isBlue
                    ? "bg-blue-600 text-white rounded-br-md"
                    : "bg-orange-500 text-white rounded-br-md"
                  : "bg-white text-slate-800 border-2 border-slate-100 rounded-bl-md"
              }`}
            >
              <p className="text-base sm:text-lg font-semibold leading-relaxed">{m.text}</p>

              {m.grammarTip && (
                <div className="p-2.5 rounded-2xl bg-sky-50 border border-sky-200 text-sky-900 text-xs sm:text-sm font-bold">
                  ✨ Friendly English Tip: {m.grammarTip}
                </div>
              )}

              {m.hint && (
                <div className="p-2.5 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 text-xs sm:text-sm font-bold">
                  💡 Hint: {m.hint}
                </div>
              )}

              {m.showParentHelp && (
                <div className="p-3.5 rounded-2xl bg-rose-50 border-2 border-rose-300 text-rose-900 space-y-2">
                  <div className="flex items-center gap-2 font-extrabold text-sm">
                    <ShieldAlert className="w-5 h-5 text-rose-600" /> Talk to a Trusted Parent or Grown-Up
                  </div>
                  <p className="text-xs sm:text-sm font-semibold">
                    Please go show this tablet to Mummy, Papa, or a trusted adult right now. They love you and can help keep you safe.
                  </p>
                  <button
                    type="button"
                    onClick={() => playSpeech("Please go tell your Mummy, Papa, or a trusted grown-up right now so they can help you.", "en-IN")}
                    className="touch-btn inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-rose-600 text-white font-bold text-xs sm:text-sm"
                  >
                    <HeartHandshake className="w-4 h-4" /> Ask Parent for Help
                  </button>
                </div>
              )}

              {m.role === "assistant" && (
                <div className="flex items-center justify-between pt-1">
                  <button
                    type="button"
                    onClick={() => playSpeech(m.text, m.language)}
                    className="inline-flex items-center gap-1 text-xs font-extrabold text-blue-600 hover:underline"
                  >
                    <Volume2 className="w-4 h-4" /> Listen Again
                  </button>
                  {m.providerMode && (
                    <span className="text-[11px] font-bold text-slate-400 uppercase">
                      {m.providerMode === "mock" ? "Mock AI Mode" : m.providerMode}
                    </span>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}
        {isLoading && (
          <div className="inline-flex items-center gap-2 px-4 py-3 rounded-3xl bg-white shadow text-slate-600 font-bold text-sm">
            🤖 Thinking of a fun answer...
          </div>
        )}
        <div ref={endRef} />
      </main>

      {/* Quick Follow-Up Chips + Voice Bar */}
      <footer className="sticky bottom-0 bg-gradient-to-t from-white via-white/95 to-transparent pt-2 pb-4 px-4">
        <div className="max-w-4xl mx-auto space-y-2.5">
          <div className="flex flex-wrap gap-2">
            {followUps.map((chip) => (
              <button
                key={chip}
                type="button"
                disabled={isLoading}
                onClick={() => handleSend(chip)}
                className="touch-btn px-3.5 py-1.5 rounded-full bg-white border-2 border-sky-200 hover:border-sky-400 text-sky-900 font-bold text-xs sm:text-sm shadow-sm"
              >
                {chip}
              </button>
            ))}
          </div>

          <VoiceBuddyBar
            selectedLanguage={settings.preferred_language}
            languages={languages}
            onChangeLanguage={onChangeLanguage}
            onSendMessage={handleSend}
            isLoading={isLoading}
            isSpeaking={isSpeaking}
            lastReplyText={lastReply}
            onRepeatReply={() => playSpeech(lastReply, lastLocale === "hi-IN" ? "hi" : settings.preferred_language)}
            onStopSpeaking={() => setIsSpeaking(false)}
            subtitlesEnabled={settings.subtitles_enabled}
            isOffline={isOffline}
            accentColor={isBlue ? "blue" : "orange"}
          />
        </div>
      </footer>
    </div>
  );
};
