import React, { useRef, useState } from "react";
import { Mic, MicOff, Volume2, VolumeX, RotateCcw, Send, Globe, AlertCircle, WifiOff } from "lucide-react";
import type { ActiveLanguageOption } from "../../types";
import { startBrowserSpeechRecognition, stopSpeaking, type BrowserSpeechCapture } from "../../services/voiceClient";

interface VoiceBuddyBarProps {
  selectedLanguage: string;
  languages: ActiveLanguageOption[];
  onChangeLanguage: (code: string) => void;
  onSendMessage: (text: string) => Promise<void>;
  isLoading: boolean;
  isSpeaking: boolean;
  lastReplyText: string;
  onRepeatReply: () => void;
  onStopSpeaking: () => void;
  subtitlesEnabled: boolean;
  isOffline: boolean;
  placeholder?: string;
  accentColor?: "blue" | "orange";
}

export const VoiceBuddyBar: React.FC<VoiceBuddyBarProps> = ({
  selectedLanguage,
  languages,
  onChangeLanguage,
  onSendMessage,
  isLoading,
  isSpeaking,
  lastReplyText,
  onRepeatReply,
  onStopSpeaking,
  subtitlesEnabled,
  isOffline,
  placeholder = "Or type your question here...",
  accentColor = "blue",
}) => {
  const [isListening, setIsListening] = useState(false);
  const [interimText, setInterimText] = useState("");
  const [inputText, setInputText] = useState("");
  const [voiceWarning, setVoiceWarning] = useState<string | null>(null);
  const captureRef = useRef<BrowserSpeechCapture | null>(null);

  const activeLangObj = languages.find((l) => l.code === selectedLanguage) || {
    code: "en-IN",
    name: "Indian English",
    native_name: "English",
    bcp47: "en-IN",
    category: "primary",
  };

  const handleToggleMic = () => {
    setVoiceWarning(null);
    if (isOffline) {
      setVoiceWarning("You are offline! Cloud AI voice chat needs internet, but you can still enjoy cached stories and brain games.");
      return;
    }

    if (isListening) {
      captureRef.current?.stop();
      setIsListening(false);
      return;
    }

    // Interrupt AI speech immediately if the child wants to talk
    if (isSpeaking) {
      stopSpeaking();
      onStopSpeaking();
    }

    setInterimText("");
    const capture = startBrowserSpeechRecognition(activeLangObj.bcp47, {
      onInterim: (t) => setInterimText(t),
      onResult: async (transcript) => {
        setIsListening(false);
        setInterimText("");
        if (transcript.trim()) {
          await onSendMessage(transcript.trim());
        }
      },
      onError: (msg) => {
        setIsListening(false);
        setInterimText("");
        setVoiceWarning(msg);
      },
      onEnd: () => {
        setIsListening(false);
      },
    });

    if (!capture) {
      setVoiceWarning(
        "Voice listening is not supported in this browser tab. Please type your question below or open Kids AI Buddy in Chrome on your Samsung Galaxy Tab A9!"
      );
      return;
    }

    captureRef.current = capture;
    setIsListening(true);
  };

  const handleSubmitText = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = inputText.trim();
    if (!cleaned || isLoading) return;
    if (isOffline) {
      setVoiceWarning("You are offline right now. Try cached stories or offline Brain Games!");
      return;
    }
    setVoiceWarning(null);
    setInputText("");
    await onSendMessage(cleaned);
  };

  const micBtnColor = isListening
    ? "bg-rose-500 hover:bg-rose-600 shadow-rose-300"
    : accentColor === "blue"
    ? "bg-gradient-to-br from-sky-400 to-blue-600 hover:from-sky-500 hover:to-blue-700 shadow-blue-300"
    : "bg-gradient-to-br from-amber-400 to-orange-600 hover:from-amber-500 hover:to-orange-700 shadow-orange-300";

  return (
    <div className="card-playful p-4 space-y-3">
      {/* Language Switcher + Speech Controls Row */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-500 mr-1">
            <Globe className="w-4 h-4 text-sky-500" /> Language:
          </span>
          {languages.map((lang) => {
            const active = lang.code === selectedLanguage;
            return (
              <button
                key={lang.code}
                type="button"
                onClick={() => onChangeLanguage(lang.code)}
                className={`touch-btn px-3 py-1.5 rounded-full text-xs sm:text-sm font-bold transition-colors ${
                  active
                    ? "bg-blue-600 text-white shadow-sm"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {lang.native_name}
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-2">
          {lastReplyText && (
            <button
              type="button"
              onClick={onRepeatReply}
              className="touch-btn inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-amber-100 text-amber-800 font-bold text-xs sm:text-sm hover:bg-amber-200"
              title="Repeat AI Buddy's last answer"
            >
              <RotateCcw className="w-4 h-4" /> Repeat
            </button>
          )}
          {isSpeaking && (
            <button
              type="button"
              onClick={() => {
                stopSpeaking();
                onStopSpeaking();
              }}
              className="touch-btn inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-rose-100 text-rose-700 font-bold text-xs sm:text-sm hover:bg-rose-200"
            >
              <VolumeX className="w-4 h-4" /> Stop
            </button>
          )}
        </div>
      </div>

      {/* Live Visual Status: Listening or Speaking + Subtitles */}
      {isListening && (
        <div className="flex items-center justify-center gap-3 py-2 px-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-700 font-bold">
          <div className="flex items-end gap-1 h-5">
            <span className="w-1.5 h-3 bg-rose-500 rounded-full animate-wave-bar" />
            <span className="w-1.5 h-5 bg-rose-500 rounded-full animate-wave-bar [animation-delay:150ms]" />
            <span className="w-1.5 h-4 bg-rose-500 rounded-full animate-wave-bar [animation-delay:300ms]" />
            <span className="w-1.5 h-5 bg-rose-500 rounded-full animate-wave-bar [animation-delay:450ms]" />
          </div>
          <span>{interimText ? `"${interimText}"` : `Listening in ${activeLangObj.name}... Tap mic when done!`}</span>
        </div>
      )}

      {isSpeaking && subtitlesEnabled && lastReplyText && (
        <div className="flex items-start gap-2.5 p-3 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-900">
          <Volume2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5 animate-pulse" />
          <div className="text-sm sm:text-base font-semibold leading-relaxed">
            <span className="text-xs uppercase tracking-wider text-emerald-600 font-extrabold block">
              AI Buddy is speaking (Captions)
            </span>
            {lastReplyText}
          </div>
        </div>
      )}

      {voiceWarning && (
        <div className="flex items-start gap-2 p-3 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 text-xs sm:text-sm font-semibold">
          {isOffline ? <WifiOff className="w-4 h-4 shrink-0 mt-0.5" /> : <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />}
          <span>{voiceWarning}</span>
        </div>
      )}

      {/* Main Push-To-Talk Mic + Text Input Fallback */}
      <div className="flex flex-col sm:flex-row items-center gap-3">
        <button
          type="button"
          onClick={handleToggleMic}
          disabled={isLoading}
          aria-label={isListening ? "Stop listening" : "Tap to speak to AI Buddy"}
          className={`touch-btn relative shrink-0 flex items-center justify-center gap-2.5 px-6 py-4 rounded-full text-white font-display font-bold text-lg shadow-lg ${micBtnColor} disabled:opacity-60 w-full sm:w-auto`}
        >
          {isListening && (
            <span className="absolute inset-0 rounded-full bg-rose-400 animate-pulse-ring pointer-events-none" />
          )}
          {isListening ? <MicOff className="w-6 h-6" /> : <Mic className="w-6 h-6" />}
          <span>{isListening ? "Tap to Finish" : "Push to Talk"}</span>
        </button>

        <form onSubmit={handleSubmitText} className="flex items-center gap-2 w-full">
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder={placeholder}
            disabled={isLoading}
            className="flex-1 px-4 py-3.5 rounded-2xl border-2 border-slate-200 focus:border-blue-400 focus:outline-none text-base font-semibold bg-slate-50"
          />
          <button
            type="submit"
            disabled={isLoading || !inputText.trim()}
            className="touch-btn p-3.5 rounded-2xl bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-40 shadow-md"
            aria-label="Send message"
          >
            <Send className="w-5 h-5" />
          </button>
        </form>
      </div>
    </div>
  );
};
