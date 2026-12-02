import React from "react";
import {
  Mic,
  BookOpen,
  Calculator,
  Rocket,
  MessageCircle,
  Globe2,
  Brain,
  Sparkles,
  HeartHandshake,
  Trophy,
  Star,
  Settings,
  LogOut,
  WifiOff,
  DownloadCloud,
} from "lucide-react";
import type { ChildProfile, LearningModuleItem } from "../../types";
import { RobotMascot } from "../../components/mascots/RobotMascot";

export type ChildRoute =
  | "home"
  | "ai-conversation-buddy"
  | "interactive-story-world"
  | "brain-maths-academy"
  | "science-explorer"
  | "english-language-academy"
  | "general-knowledge-world"
  | "brain-games"
  | "creativity-problem-solving"
  | "daily-growth-coach"
  | "achievements"
  | "settings";

interface ChildHomeDashboardProps {
  child: ChildProfile;
  modules: LearningModuleItem[];
  isOffline: boolean;
  offlineReady: boolean;
  onNavigate: (route: ChildRoute) => void;
  onSwitchProfile: () => void;
  onDownloadOffline: () => void;
}

const HOME_TILES: Array<{
  route: ChildRoute;
  moduleSlug?: string;
  label: string;
  subtitle5: string;
  subtitle7: string;
  emoji: string;
  bg: string;
  icon: React.ReactNode;
}> = [
  {
    route: "ai-conversation-buddy",
    moduleSlug: "ai-conversation-buddy",
    label: "Talk to My AI Buddy",
    subtitle5: "Speak & ask anything!",
    subtitle7: "Multilingual voice chat",
    emoji: "🎙️",
    bg: "from-sky-400 to-blue-600",
    icon: <Mic className="w-7 h-7" />,
  },
  {
    route: "interactive-story-world",
    moduleSlug: "interactive-story-world",
    label: "Story Time",
    subtitle5: "Pick what happens next!",
    subtitle7: "Interactive adventures",
    emoji: "📖",
    bg: "from-violet-400 to-purple-600",
    icon: <BookOpen className="w-7 h-7" />,
  },
  {
    route: "brain-maths-academy",
    moduleSlug: "brain-maths-academy",
    label: "Maths Games",
    subtitle5: "Counting & shapes!",
    subtitle7: "Mental maths & puzzles",
    emoji: "🧮",
    bg: "from-amber-400 to-orange-500",
    icon: <Calculator className="w-7 h-7" />,
  },
  {
    route: "science-explorer",
    moduleSlug: "science-explorer",
    label: "Science Explorer",
    subtitle5: "Planets & dinosaurs!",
    subtitle7: "Experiments & nature",
    emoji: "🚀",
    bg: "from-emerald-400 to-teal-600",
    icon: <Rocket className="w-7 h-7" />,
  },
  {
    route: "english-language-academy",
    moduleSlug: "english-language-academy",
    label: "English Speaking",
    subtitle5: "Phonics & fun words!",
    subtitle7: "Speaking & grammar",
    emoji: "🗣️",
    bg: "from-rose-400 to-pink-600",
    icon: <MessageCircle className="w-7 h-7" />,
  },
  {
    route: "general-knowledge-world",
    moduleSlug: "general-knowledge-world",
    label: "General Knowledge",
    subtitle5: "Animals & India quiz!",
    subtitle7: "Daily 5-question quiz",
    emoji: "🌍",
    bg: "from-teal-400 to-cyan-600",
    icon: <Globe2 className="w-7 h-7" />,
  },
  {
    route: "brain-games",
    label: "Brain Games",
    subtitle5: "Match & colour patterns!",
    subtitle7: "Memory & logic challenge",
    emoji: "🧩",
    bg: "from-indigo-400 to-blue-600",
    icon: <Brain className="w-7 h-7" />,
  },
  {
    route: "creativity-problem-solving",
    moduleSlug: "creativity-problem-solving",
    label: "Creative Thinking",
    subtitle5: "Fun 'What if?' games!",
    subtitle7: "Riddles & inventions",
    emoji: "💡",
    bg: "from-fuchsia-400 to-purple-600",
    icon: <Sparkles className="w-7 h-7" />,
  },
  {
    route: "daily-growth-coach",
    moduleSlug: "daily-growth-coach",
    label: "Daily Challenge",
    subtitle5: "Kindness & good habits!",
    subtitle7: "Growth missions",
    emoji: "💛",
    bg: "from-orange-400 to-red-500",
    icon: <HeartHandshake className="w-7 h-7" />,
  },
  {
    route: "achievements",
    label: "My Achievements",
    subtitle5: "See your shiny badges!",
    subtitle7: "Stars & milestones",
    emoji: "🏆",
    bg: "from-yellow-400 to-amber-500",
    icon: <Trophy className="w-7 h-7" />,
  },
];

export const ChildHomeDashboard: React.FC<ChildHomeDashboardProps> = ({
  child,
  modules,
  isOffline,
  offlineReady,
  onNavigate,
  onSwitchProfile,
  onDownloadOffline,
}) => {
  const isBlue = child.mascot === "blue_robot";
  const isLittle = child.age_group === "little_explorer";
  const enabledMap = new Map(modules.map((m) => [m.slug, m.enabled]));

  const visibleTiles = HOME_TILES.filter((t) => {
    if (!t.moduleSlug) return true;
    const enabled = enabledMap.get(t.moduleSlug);
    return enabled !== false;
  });

  const greeting = isLittle
    ? `Hi ${child.name}! Let's play and learn! 🌈`
    : `Welcome back, Super Explorer ${child.name}! Ready to discover? 🚀`;

  return (
    <div
      className={`min-h-screen pb-8 ${
        isBlue
          ? "bg-gradient-to-b from-sky-100 via-blue-50 to-white"
          : "bg-gradient-to-b from-amber-100 via-orange-50 to-white"
      }`}
    >
      {/* Tablet-friendly Sticky Header */}
      <header className="sticky top-0 z-20 bg-white/90 backdrop-blur-md border-b border-slate-200/80 px-4 py-3 shadow-sm">
        <div className="max-w-6xl mx-auto flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <RobotMascot variant={child.mascot} size="sm" mood="happy" />
            <div>
              <div className="flex items-center gap-2">
                <span className="font-display font-bold text-lg sm:text-xl text-slate-900">
                  Kids AI Buddy
                </span>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-extrabold text-white ${
                    isBlue ? "bg-blue-500" : "bg-orange-500"
                  }`}
                >
                  {child.name} • {child.profile_title}
                </span>
              </div>
              <p className="text-xs sm:text-sm font-bold text-slate-600">{greeting}</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => onNavigate("achievements")}
              className="touch-btn inline-flex items-center gap-1.5 px-3.5 py-2 rounded-2xl bg-amber-100 border border-amber-300 text-amber-800 font-extrabold text-sm"
            >
              <Star className="w-4 h-4 fill-amber-400 text-amber-500" />
              {child.stars}
            </button>
            <button
              type="button"
              onClick={() => onNavigate("settings")}
              className="touch-btn p-2.5 rounded-2xl bg-slate-100 hover:bg-slate-200 text-slate-700"
              aria-label="Child Settings"
            >
              <Settings className="w-5 h-5" />
            </button>
            <button
              type="button"
              onClick={onSwitchProfile}
              className="touch-btn inline-flex items-center gap-1.5 px-3 py-2 rounded-2xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-xs sm:text-sm"
            >
              <LogOut className="w-4 h-4" /> Switch
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 pt-5 space-y-6">
        {isOffline && (
          <div className="flex items-center gap-3 p-4 rounded-3xl bg-amber-100 border-2 border-amber-300 text-amber-900 font-bold">
            <WifiOff className="w-6 h-6 shrink-0" />
            <div>
              <div className="text-sm sm:text-base">Offline Mode Active!</div>
              <div className="text-xs sm:text-sm font-semibold">
                Cloud AI voice chat will return when Wi-Fi connects. You can still play Story Time, Brain Games, and cached quizzes!
              </div>
            </div>
          </div>
        )}

        {/* Prominent Voice Hero Banner with Big Microphone Button */}
        <section
          className={`rounded-[2rem] p-5 sm:p-7 text-white shadow-xl flex flex-col sm:flex-row items-center justify-between gap-5 ${
            isBlue
              ? "bg-gradient-to-r from-blue-600 via-sky-500 to-cyan-500"
              : "bg-gradient-to-r from-orange-500 via-amber-500 to-rose-500"
          }`}
        >
          <div className="flex items-center gap-4 text-center sm:text-left">
            <div className="hidden sm:block bg-white/20 rounded-3xl p-2">
              <RobotMascot variant={child.mascot} size="md" mood="happy" />
            </div>
            <div className="space-y-1">
              <h2 className="font-display font-bold text-2xl sm:text-3xl">
                {isLittle ? "Tap the Big Mic to Talk! 🎙️" : "Ask Your AI Learning Buddy Anything! 🎙️"}
              </h2>
              <p className="text-white/90 font-semibold text-sm sm:text-base max-w-md">
                Speak in English, हिन्दी, or your regional language! Session tip: {child.suggested_session_minutes || 10} playful minutes, then go play outside!
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onNavigate("ai-conversation-buddy")}
            className="touch-btn shrink-0 flex items-center gap-3 px-7 py-5 rounded-full bg-white text-blue-700 font-display font-bold text-xl shadow-2xl hover:bg-sky-50"
          >
            <span className="w-12 h-12 rounded-full bg-gradient-to-br from-rose-500 to-pink-600 text-white flex items-center justify-center shadow-md">
              <Mic className="w-7 h-7" />
            </span>
            <span>Talk Now!</span>
          </button>
        </section>

        {/* 10 Core Touch-Friendly Learning Tiles (Responsive 2-col Portrait, 3-5 col Landscape) */}
        <section>
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-display font-bold text-xl sm:text-2xl text-slate-800">
              Choose an Adventure
            </h3>
            {!isOffline && (
              <button
                type="button"
                onClick={onDownloadOffline}
                className="touch-btn inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white border border-slate-200 text-slate-600 font-bold text-xs shadow-sm hover:bg-slate-50"
              >
                <DownloadCloud className="w-4 h-4 text-sky-600" />
                {offlineReady ? "Offline Pack Ready ✓" : "Save Offline Stories"}
              </button>
            )}
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            {visibleTiles.map((tile) => (
              <button
                key={tile.route}
                type="button"
                onClick={() => onNavigate(tile.route)}
                className={`touch-btn group rounded-3xl p-4 sm:p-5 text-left text-white bg-gradient-to-br ${tile.bg} shadow-lg hover:shadow-xl flex flex-col justify-between min-h-[146px] sm:min-h-[164px]`}
              >
                <div className="flex items-center justify-between">
                  <span className="w-12 h-12 rounded-2xl bg-white/25 backdrop-blur-sm flex items-center justify-center">
                    {tile.icon}
                  </span>
                  <span className="text-3xl group-hover:scale-110 transition-transform">{tile.emoji}</span>
                </div>
                <div className="mt-3">
                  <div className="font-display font-bold text-lg sm:text-xl leading-tight">
                    {tile.label}
                  </div>
                  <div className="text-xs sm:text-sm text-white/90 font-semibold mt-0.5">
                    {isLittle ? tile.subtitle5 : tile.subtitle7}
                  </div>
                </div>
              </button>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
};
