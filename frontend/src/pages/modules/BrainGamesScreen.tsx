import React, { useMemo, useState } from "react";
import { ArrowLeft, Brain, RotateCcw, Sparkles } from "lucide-react";
import type { ChildProfile } from "../../types";
import { api } from "../../services/api";

interface BrainGamesScreenProps {
  child: ChildProfile;
  isOffline: boolean;
  onStarsUpdated: (delta: number) => void;
  onBack: () => void;
}

const SYMBOLS_AGE5 = ["🐘", "🥭", "🚀", "🌈"];
const SYMBOLS_AGE7 = ["🪐", "🦕", "🦚", "🧭", "🎨", "🔬"];

function createDeck(symbols: string[]) {
  const doubled = [...symbols, ...symbols].map((emoji, i) => ({
    id: `${i}-${emoji}`,
    emoji,
    matched: false,
  }));
  for (let i = doubled.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [doubled[i], doubled[j]] = [doubled[j], doubled[i]];
  }
  return doubled;
}

export const BrainGamesScreen: React.FC<BrainGamesScreenProps> = ({
  child,
  isOffline,
  onStarsUpdated,
  onBack,
}) => {
  const symbols = useMemo(
    () => (child.age_group === "little_explorer" ? SYMBOLS_AGE5 : SYMBOLS_AGE7),
    [child.age_group]
  );
  const [cards, setCards] = useState(() => createDeck(symbols));
  const [flipped, setFlipped] = useState<number[]>([]);
  const [moves, setMoves] = useState(0);
  const [won, setWon] = useState(false);

  const resetGame = () => {
    setCards(createDeck(symbols));
    setFlipped([]);
    setMoves(0);
    setWon(false);
  };

  const handleFlip = (index: number) => {
    if (flipped.length === 2 || flipped.includes(index) || cards[index].matched) return;

    const nextFlipped = [...flipped, index];
    setFlipped(nextFlipped);

    if (nextFlipped.length === 2) {
      setMoves((m) => m + 1);
      const [first, second] = nextFlipped;
      if (cards[first].emoji === cards[second].emoji) {
        const updated = cards.map((c, idx) =>
          idx === first || idx === second ? { ...c, matched: true } : c
        );
        setCards(updated);
        setFlipped([]);

        if (updated.every((c) => c.matched)) {
          setWon(true);
          onStarsUpdated(3);
          if (isOffline) {
            api.queueOfflineProgress(child.id, {
              module_slug: "brain-maths-academy",
              activity_type: "offline_memory_game",
              title: "Memory Pattern Match",
              effort_stars: 3,
              duration_seconds: 90,
            });
          } else {
            api
              .logActivity({
                child_id: child.id,
                module_slug: "brain-maths-academy",
                activity_type: "memory_game",
                title: "Memory Pattern Match",
                effort_stars: 3,
              })
              .catch(() => {});
          }
        }
      } else {
        window.setTimeout(() => setFlipped([]), 700);
      }
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-indigo-100 via-blue-50 to-white p-4 sm:p-6">
      <div className="max-w-3xl mx-auto space-y-5">
        <div className="flex items-center justify-between">
          <button
            type="button"
            onClick={onBack}
            className="touch-btn inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white shadow font-bold text-slate-700"
          >
            <ArrowLeft className="w-5 h-5" /> Home
          </button>
          <h2 className="font-display font-bold text-2xl text-indigo-900 flex items-center gap-2">
            <Brain className="w-6 h-6 text-indigo-600" /> Brain Games (Works Offline!)
          </h2>
          <button
            type="button"
            onClick={resetGame}
            className="touch-btn inline-flex items-center gap-1.5 px-3 py-2 rounded-2xl bg-white shadow font-bold text-indigo-700 text-sm"
          >
            <RotateCcw className="w-4 h-4" /> Restart
          </button>
        </div>

        <div className="card-playful p-6 space-y-5">
          <div className="flex items-center justify-between">
            <p className="font-bold text-slate-700">
              Flip two tiles to match the friendly picture pairs!
            </p>
            <span className="px-3 py-1 rounded-full bg-indigo-100 text-indigo-800 font-extrabold text-sm">
              Moves: {moves}
            </span>
          </div>

          <div
            className={`grid gap-4 ${
              child.age_group === "little_explorer" ? "grid-cols-4" : "grid-cols-4"
            }`}
          >
            {cards.map((card, i) => {
              const isOpen = card.matched || flipped.includes(i);
              return (
                <button
                  key={card.id}
                  type="button"
                  onClick={() => handleFlip(i)}
                  className={`touch-btn aspect-square rounded-3xl text-4xl sm:text-5xl flex items-center justify-center shadow-md border-4 transition-all ${
                    card.matched
                      ? "bg-emerald-100 border-emerald-400"
                      : isOpen
                      ? "bg-white border-indigo-400"
                      : "bg-gradient-to-br from-indigo-500 to-blue-600 border-indigo-300 text-white"
                  }`}
                >
                  {isOpen ? card.emoji : "❓"}
                </button>
              );
            })}
          </div>

          {won && (
            <div className="p-5 rounded-3xl bg-emerald-100 border-2 border-emerald-300 text-emerald-900 font-extrabold flex flex-wrap items-center justify-between gap-3">
              <span className="flex items-center gap-2 text-lg">
                <Sparkles className="w-6 h-6 text-amber-500" />
                Super Brain Power, {child.name}! You matched every pair in {moves} moves! +3 Stars ⭐
              </span>
              <button
                type="button"
                onClick={resetGame}
                className="touch-btn px-5 py-2.5 rounded-2xl bg-emerald-600 text-white font-bold"
              >
                Play Again
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
