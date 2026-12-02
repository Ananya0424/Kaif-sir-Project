import React, { useEffect, useState } from "react";
import { ArrowLeft, Star, Award } from "lucide-react";
import type { AchievementBadge, ChildProfile } from "../../types";
import { api } from "../../services/api";
import { RobotMascot } from "../../components/mascots/RobotMascot";

const ALL_POSSIBLE_BADGES = [
  { code: "first_english_convo", title: "First English Conversation", icon: "🗣️", hint: "Talk with AI Buddy in English!" },
  { code: "maths_star", title: "Maths Star", icon: "🧮", hint: "Try Maths Games puzzles!" },
  { code: "curious_scientist", title: "Curious Scientist", icon: "🔬", hint: "Explore Science Explorer!" },
  { code: "story_explorer", title: "Story Explorer", icon: "📖", hint: "Finish an interactive story!" },
  { code: "creative_thinker", title: "Creative Thinker", icon: "💡", hint: "Share an imagination idea!" },
  { code: "good_habits_champion", title: "Good Habits Champion", icon: "🌟", hint: "Complete a Daily Challenge!" },
  { code: "vocabulary_master", title: "Vocabulary Master", icon: "📚", hint: "Learn 5 new words in English Academy!" },
  { code: "gk_explorer", title: "General Knowledge Explorer", icon: "🌍", hint: "Play a General Knowledge quiz!" },
];

export const AchievementsScreen: React.FC<{ child: ChildProfile; onBack: () => void }> = ({
  child,
  onBack,
}) => {
  const [badges, setBadges] = useState<AchievementBadge[]>([]);
  const [totalStars, setTotalStars] = useState(child.stars);

  useEffect(() => {
    api
      .getChildAchievements(child.id)
      .then((res) => {
        setBadges(res.achievements);
        setTotalStars(res.total_stars);
      })
      .catch(() => {});
  }, [child.id]);

  const earnedSet = new Set(badges.map((b) => b.badge_code));

  return (
    <div className="min-h-screen bg-gradient-to-b from-amber-50 to-white p-4 sm:p-6">
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <button
            type="button"
            onClick={onBack}
            className="touch-btn inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white shadow font-bold text-slate-700"
          >
            <ArrowLeft className="w-5 h-5" /> Home
          </button>
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-amber-100 text-amber-800 font-extrabold">
            <Star className="w-5 h-5 fill-amber-400 text-amber-500" /> {totalStars} Stars Earned
          </div>
        </div>

        <div className="card-playful p-6 flex flex-col sm:flex-row items-center gap-5 bg-gradient-to-r from-yellow-100 to-amber-100">
          <RobotMascot variant={child.mascot} mood="celebrating" size="md" />
          <div>
            <h2 className="font-display font-bold text-3xl text-amber-900">
              {child.name}'s Trophy Shelf! 🏆
            </h2>
            <p className="text-amber-800 font-semibold mt-1">
              Every star celebrates your curiosity, kindness, and effort — there is no rush and no competition!
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {ALL_POSSIBLE_BADGES.map((b) => {
            const isEarned = earnedSet.has(b.code);
            return (
              <div
                key={b.code}
                className={`p-5 rounded-3xl border-2 flex items-center gap-4 ${
                  isEarned
                    ? "bg-white border-amber-300 shadow-md"
                    : "bg-slate-50 border-slate-200 opacity-75"
                }`}
              >
                <div
                  className={`w-16 h-16 rounded-2xl flex items-center justify-center text-3xl shrink-0 ${
                    isEarned ? "bg-amber-100" : "bg-slate-200 grayscale"
                  }`}
                >
                  {b.icon}
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-display font-bold text-lg text-slate-900">{b.title}</h3>
                    {isEarned && <Award className="w-5 h-5 text-amber-500" />}
                  </div>
                  <p className="text-sm font-semibold text-slate-600">
                    {isEarned ? "Unlocked! Wonderful effort!" : b.hint}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
