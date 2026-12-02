import React, { useEffect, useState } from "react";
import type {
  ActiveLanguageOption,
  AIStatusResponse,
  ChildProfile,
  ChildSettings,
  LearningModuleItem,
} from "./types";
import {
  api,
  clearChildSession,
  getChildToken,
  getParentToken,
  getSavedChildProfile,
  setChildSession,
} from "./services/api";
import { WelcomeScreen } from "./pages/child/WelcomeScreen";
import { ChildHomeDashboard, type ChildRoute } from "./pages/child/ChildHomeDashboard";
import { AchievementsScreen } from "./pages/child/AchievementsScreen";
import { ChildSettingsScreen } from "./pages/child/ChildSettingsScreen";
import { AIConversationScreen } from "./pages/modules/AIConversationScreen";
import { StoryTimeScreen } from "./pages/modules/StoryTimeScreen";
import { MathsGamesScreen } from "./pages/modules/MathsGamesScreen";
import { ScienceExplorerScreen } from "./pages/modules/ScienceExplorerScreen";
import { EnglishAcademyScreen } from "./pages/modules/EnglishAcademyScreen";
import { GeneralKnowledgeScreen } from "./pages/modules/GeneralKnowledgeScreen";
import { BrainGamesScreen } from "./pages/modules/BrainGamesScreen";
import { CreativeThinkingScreen } from "./pages/modules/CreativeThinkingScreen";
import { DailyChallengeScreen } from "./pages/modules/DailyChallengeScreen";
import { ParentLoginScreen } from "./pages/parent/ParentLoginScreen";
import { ParentDashboard } from "./pages/parent/ParentDashboard";

type AppView = "welcome" | "child" | "parent_login" | "parent_dashboard";

const DEFAULT_LANGUAGES: ActiveLanguageOption[] = [
  { code: "en-IN", name: "Indian English", native_name: "English (India)", bcp47: "en-IN", category: "primary" },
  { code: "hi", name: "Hindi", native_name: "हिन्दी", bcp47: "hi-IN", category: "secondary" },
  { code: "pa", name: "Punjabi", native_name: "ਪੰਜਾਬੀ", bcp47: "pa-IN", category: "regional" },
];

const DEFAULT_SETTINGS = (childId: string): ChildSettings => ({
  child_id: childId,
  preferred_language: "en-IN",
  secondary_language: "hi",
  subtitles_enabled: true,
  auto_read_aloud: true,
  hint_first_mode: true,
  sound_effects_enabled: true,
  difficulty_level: 1,
});

export function App() {
  const [view, setView] = useState<AppView>("welcome");
  const [childRoute, setChildRoute] = useState<ChildRoute>("home");
  const [profiles, setProfiles] = useState<ChildProfile[]>([]);
  const [aiStatus, setAiStatus] = useState<AIStatusResponse | null>(null);
  const [activeChild, setActiveChild] = useState<ChildProfile | null>(null);
  const [childSettings, setChildSettings] = useState<ChildSettings | null>(null);
  const [modules, setModules] = useState<LearningModuleItem[]>([]);
  const [languages, setLanguages] = useState<ActiveLanguageOption[]>(DEFAULT_LANGUAGES);
  const [welcomeError, setWelcomeError] = useState<string | null>(null);
  const [loadingProfileId, setLoadingProfileId] = useState<string | null>(null);
  const [isOffline, setIsOffline] = useState<boolean>(!navigator.onLine);
  const [offlineReady, setOfflineReady] = useState<boolean>(false);

  const loadWelcomeData = () => {
    api
      .getProfilesPreview()
      .then((res) => setProfiles(res.profiles))
      .catch(() => {});
    api
      .getAIStatus()
      .then(setAiStatus)
      .catch(() => {});
  };

  useEffect(() => {
    loadWelcomeData();

    // Restore independent child session on tablet reload
    const savedProfile = getSavedChildProfile();
    if (getChildToken() && savedProfile) {
      hydrateChild(savedProfile);
    } else if (getParentToken()) {
      setView("parent_dashboard");
    }

    const onOnline = () => {
      setIsOffline(false);
      const current = getSavedChildProfile();
      if (current && getChildToken()) {
        api.syncOfflineQueue(current.id).catch(() => {});
      }
    };
    const onOffline = () => setIsOffline(true);

    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  const hydrateChild = async (profile: ChildProfile) => {
    setActiveChild(profile);
    setChildSettings(DEFAULT_SETTINGS(profile.id));
    setOfflineReady(!!api.getCachedOfflinePack(profile.id));
    setView("child");
    setChildRoute("home");

    try {
      const [freshChild, settings, mods, langs] = await Promise.all([
        api.getChild(profile.id),
        api.getChildSettings(profile.id),
        api.getModules(profile.id),
        api.getLanguages("child"),
      ]);
      setActiveChild(freshChild);
      setChildSettings(settings);
      setModules(mods.modules);
      if (langs.active_languages?.length) setLanguages(langs.active_languages);
      api.syncOfflineQueue(profile.id).catch(() => {});
    } catch {
      // Keep offline cached state if offline
    }
  };

  const handleSelectChild = async (profile: ChildProfile) => {
    setWelcomeError(null);
    setLoadingProfileId(profile.id);
    try {
      const session = await api.startChildSession(profile.id);
      setChildSession(session.access_token, profile);
      await hydrateChild(profile);
    } catch (err: any) {
      setWelcomeError(err?.message || "Could not start this profile right now.");
    } finally {
      setLoadingProfileId(null);
    }
  };

  const handleUpdateChildSettings = async (patch: Partial<ChildSettings>) => {
    if (!activeChild || !childSettings) return;
    const merged = { ...childSettings, ...patch };
    setChildSettings(merged);
    try {
      const saved = await api.updateChildSettings(activeChild.id, patch);
      setChildSettings(saved);
    } catch {
      // keep optimistic state
    }
  };

  const handleStarsUpdated = (delta: number) => {
    setActiveChild((prev) => (prev ? { ...prev, stars: prev.stars + delta } : prev));
  };

  const handleDownloadOffline = async () => {
    if (!activeChild) return;
    try {
      await api.downloadOfflinePack(activeChild.id);
      setOfflineReady(true);
    } catch {
      // ignore
    }
  };

  if (view === "parent_login") {
    return (
      <ParentLoginScreen
        onSuccess={() => setView("parent_dashboard")}
        onBack={() => {
          loadWelcomeData();
          setView("welcome");
        }}
      />
    );
  }

  if (view === "parent_dashboard") {
    return (
      <ParentDashboard
        onExit={() => {
          loadWelcomeData();
          setView("welcome");
        }}
      />
    );
  }

  if (view === "child" && activeChild && childSettings) {
    const goHome = () => setChildRoute("home");

    switch (childRoute) {
      case "ai-conversation-buddy":
        return (
          <AIConversationScreen
            child={activeChild}
            settings={childSettings}
            languages={languages}
            isOffline={isOffline}
            onChangeLanguage={(code) => handleUpdateChildSettings({ preferred_language: code })}
            onStarsUpdated={handleStarsUpdated}
            onBack={goHome}
          />
        );
      case "interactive-story-world":
        return (
          <StoryTimeScreen
            child={activeChild}
            isOffline={isOffline}
            onStarsUpdated={handleStarsUpdated}
            onBack={goHome}
          />
        );
      case "brain-maths-academy":
        return (
          <MathsGamesScreen
            child={activeChild}
            isOffline={isOffline}
            onStarsUpdated={handleStarsUpdated}
            onBack={goHome}
          />
        );
      case "science-explorer":
        return (
          <ScienceExplorerScreen
            child={activeChild}
            isOffline={isOffline}
            onStarsUpdated={handleStarsUpdated}
            onBack={goHome}
          />
        );
      case "english-language-academy":
        return (
          <EnglishAcademyScreen
            child={activeChild}
            isOffline={isOffline}
            onStarsUpdated={handleStarsUpdated}
            onBack={goHome}
          />
        );
      case "general-knowledge-world":
        return (
          <GeneralKnowledgeScreen
            child={activeChild}
            isOffline={isOffline}
            onStarsUpdated={handleStarsUpdated}
            onBack={goHome}
          />
        );
      case "brain-games":
        return (
          <BrainGamesScreen
            child={activeChild}
            isOffline={isOffline}
            onStarsUpdated={handleStarsUpdated}
            onBack={goHome}
          />
        );
      case "creativity-problem-solving":
        return (
          <CreativeThinkingScreen
            child={activeChild}
            isOffline={isOffline}
            onStarsUpdated={handleStarsUpdated}
            onBack={goHome}
          />
        );
      case "daily-growth-coach":
        return (
          <DailyChallengeScreen
            child={activeChild}
            isOffline={isOffline}
            onStarsUpdated={handleStarsUpdated}
            onBack={goHome}
          />
        );
      case "achievements":
        return <AchievementsScreen child={activeChild} onBack={goHome} />;
      case "settings":
        return (
          <ChildSettingsScreen
            child={activeChild}
            settings={childSettings}
            languages={languages}
            onUpdate={handleUpdateChildSettings}
            onBack={goHome}
          />
        );
      default:
        return (
          <ChildHomeDashboard
            child={activeChild}
            modules={modules}
            isOffline={isOffline}
            offlineReady={offlineReady}
            onNavigate={setChildRoute}
            onSwitchProfile={() => {
              clearChildSession();
              setActiveChild(null);
              loadWelcomeData();
              setView("welcome");
            }}
            onDownloadOffline={handleDownloadOffline}
          />
        );
    }
  }

  return (
    <WelcomeScreen
      profiles={profiles}
      aiStatus={aiStatus}
      onSelectChild={handleSelectChild}
      onOpenParentLogin={() => setView("parent_login")}
      errorMsg={welcomeError}
      loadingId={loadingProfileId}
    />
  );
}

export default App;
