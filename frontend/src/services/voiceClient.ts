import type { SpeechSynthesisMeta } from "../types";

let activeAudioEl: HTMLAudioElement | null = null;

/** Immediately stops any currently playing AI speech (supports child interrupting AI speech). */
export function stopSpeaking(): void {
  if (activeAudioEl) {
    activeAudioEl.pause();
    activeAudioEl.currentTime = 0;
    activeAudioEl = null;
  }
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}

/** Picks the warmest matching Indian English, Hindi, or regional browser voice when using Web Speech TTS. */
function pickFriendlyVoice(locale: string): SpeechSynthesisVoice | null {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return null;
  const voices = window.speechSynthesis.getVoices();
  if (!voices.length) return null;

  const exact = voices.find((v) => v.lang.toLowerCase() === locale.toLowerCase());
  if (exact) return exact;

  const prefix = locale.split("-")[0].toLowerCase();
  const byPrefix = voices.find((v) => v.lang.toLowerCase().startsWith(prefix));
  if (byPrefix) return byPrefix;

  const indianEn = voices.find((v) => v.lang.toLowerCase().includes("in"));
  if (indianEn) return indianEn;

  return voices[0] || null;
}

/**
 * Plays speech returned by backend VoiceEngine:
 * - If backend returned OpenAI MP3 audio_base64, plays the studio MP3 directly.
 * - Otherwise uses on-device Indian English / Hindi / Regional Web Speech Synthesis.
 */
export function speakResponse(
  meta: SpeechSynthesisMeta | { text: string; locale?: string; rate?: number; pitch?: number },
  onStart?: () => void,
  onEnd?: () => void
): void {
  stopSpeaking();

  if ("audio_base64" in meta && meta.audio_base64 && !meta.use_browser_tts) {
    try {
      const audio = new Audio(`data:${meta.mime_type};base64,${meta.audio_base64}`);
      activeAudioEl = audio;
      audio.onplay = () => onStart?.();
      audio.onended = () => {
        activeAudioEl = null;
        onEnd?.();
      };
      audio.onerror = () => {
        activeAudioEl = null;
        onEnd?.();
      };
      audio.play().catch(() => {
        activeAudioEl = null;
        onEnd?.();
      });
      return;
    } catch {
      // Fall back to browser speech synthesis
    }
  }

  const text = "captions" in meta ? meta.captions : meta.text;
  const locale = "bcp47_locale" in meta ? meta.bcp47_locale : meta.locale || "en-IN";
  const rate = ("speaking_rate" in meta ? meta.speaking_rate : meta.rate) ?? 0.92;
  const pitch = ("pitch" in meta ? meta.pitch : undefined) ?? 1.05;

  if (typeof window === "undefined" || !("speechSynthesis" in window)) {
    onEnd?.();
    return;
  }

  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = locale;
  utterance.rate = rate;
  utterance.pitch = pitch;
  const voice = pickFriendlyVoice(locale);
  if (voice) utterance.voice = voice;

  utterance.onstart = () => onStart?.();
  utterance.onend = () => onEnd?.();
  utterance.onerror = () => onEnd?.();
  window.speechSynthesis.speak(utterance);
}

export interface BrowserSpeechCapture {
  stop: () => void;
}

/**
 * Push-to-talk speech recognition combining browser Web Speech Recognition (instant on Chrome/Samsung Tab A9)
 * with optional MediaRecorder audio capture for OpenAI Whisper backend transcription.
 */
export function startBrowserSpeechRecognition(
  bcp47Locale: string,
  callbacks: {
    onInterim?: (text: string) => void;
    onResult: (transcript: string) => void;
    onError: (friendlyMessage: string) => void;
    onEnd?: () => void;
  }
): BrowserSpeechCapture | null {
  const w = window as any;
  const SpeechRecognitionCtor = w.SpeechRecognition || w.webkitSpeechRecognition;
  if (!SpeechRecognitionCtor) {
    return null;
  }

  const recognition = new SpeechRecognitionCtor();
  recognition.lang = bcp47Locale || "en-IN";
  recognition.interimResults = true;
  recognition.continuous = false;
  recognition.maxAlternatives = 1;

  let finalTranscript = "";
  let finished = false;

  const timeoutId = window.setTimeout(() => {
    if (!finished) {
      recognition.stop();
    }
  }, 12000);

  recognition.onresult = (event: any) => {
    let interim = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const piece = event.results[i][0].transcript;
      if (event.results[i].isFinal) {
        finalTranscript += piece;
      } else {
        interim += piece;
      }
    }
    if (interim) callbacks.onInterim?.(interim);
  };

  recognition.onerror = (event: any) => {
    window.clearTimeout(timeoutId);
    finished = true;
    const code = event?.error;
    if (code === "not-allowed" || code === "service-not-allowed") {
      callbacks.onError("Please allow Microphone access on your tablet so AI Buddy can hear you! You can also type below.");
    } else if (code === "no-speech") {
      callbacks.onError("I didn't hear any voice that time. Try speaking a little closer to the tablet, or type below!");
    } else if (code === "network") {
      callbacks.onError("Voice listening needs internet. You can type your message or explore offline stories!");
    } else {
      callbacks.onError("Oops, it was a bit noisy! Tap the microphone and try again, or type your question.");
    }
    callbacks.onEnd?.();
  };

  recognition.onend = () => {
    window.clearTimeout(timeoutId);
    if (!finished) {
      finished = true;
      const cleaned = finalTranscript.trim();
      if (cleaned) {
        callbacks.onResult(cleaned);
      } else {
        callbacks.onError("I didn't catch that clearly. Try again or type below!");
      }
      callbacks.onEnd?.();
    }
  };

  try {
    recognition.start();
  } catch {
    window.clearTimeout(timeoutId);
    return null;
  }

  return {
    stop: () => {
      window.clearTimeout(timeoutId);
      try {
        recognition.stop();
      } catch {
        // ignore
      }
    },
  };
}
