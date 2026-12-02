import React from "react";

interface RobotMascotProps {
  variant: "blue_robot" | "orange_robot";
  mood?: "happy" | "listening" | "speaking" | "thinking" | "celebrating";
  size?: "sm" | "md" | "lg";
  className?: string;
}

export const RobotMascot: React.FC<RobotMascotProps> = ({
  variant,
  mood = "happy",
  size = "md",
  className = "",
}) => {
  const isBlue = variant === "blue_robot";

  const sizeClass =
    size === "sm" ? "w-16 h-16" : size === "lg" ? "w-40 h-40" : "w-28 h-28";

  const primary = isBlue ? "#3B82F6" : "#F97316";
  const primaryDark = isBlue ? "#1D4ED8" : "#C2410C";
  const primaryLight = isBlue ? "#93C5FD" : "#FDBA74";
  const visorBg = isBlue ? "#0F172A" : "#1E1B4B";
  const eyeGlow = isBlue ? "#38BDF8" : "#FDE047";
  const accent = isBlue ? "#FDE047" : "#38BDF8";

  return (
    <div
      className={`relative inline-flex items-center justify-center ${sizeClass} ${className}`}
      aria-label={isBlue ? "Little Explorer Blue Robot" : "Super Explorer Orange Robot"}
    >
      {mood === "listening" && (
        <span
          className="absolute inset-0 rounded-full animate-pulse-ring"
          style={{ backgroundColor: `${primary}44` }}
        />
      )}
      {mood === "speaking" && (
        <span
          className="absolute -inset-1 rounded-full border-4 animate-ping opacity-40"
          style={{ borderColor: accent }}
        />
      )}

      <svg
        viewBox="0 0 180 180"
        className={`w-full h-full drop-shadow-md ${mood === "celebrating" ? "animate-bounce" : "animate-float-slow"}`}
      >
        <defs>
          <linearGradient id={`body-${variant}`} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor={primaryLight} />
            <stop offset="55%" stopColor={primary} />
            <stop offset="100%" stopColor={primaryDark} />
          </linearGradient>
          <linearGradient id={`head-${variant}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="100%" stopColor={isBlue ? "#DBEAFE" : "#FFEDD5"} />
          </linearGradient>
        </defs>

        {/* Antenna */}
        <line x1="90" y1="16" x2="90" y2="38" stroke={primaryDark} strokeWidth="6" strokeLinecap="round" />
        <circle cx="90" cy="14" r="9" fill={accent} stroke={primaryDark} strokeWidth="3" />

        {/* Ears / Headphones */}
        <rect x="18" y="66" width="16" height="34" rx="8" fill={primary} stroke={primaryDark} strokeWidth="3" />
        <rect x="146" y="66" width="16" height="34" rx="8" fill={primary} stroke={primaryDark} strokeWidth="3" />

        {/* Rounded Head */}
        <rect
          x="32"
          y="36"
          width="116"
          height="84"
          rx="32"
          fill={`url(#head-${variant})`}
          stroke={primary}
          strokeWidth="5"
        />

        {/* Expressive Visor */}
        <rect x="46" y="52" width="88" height="44" rx="18" fill={visorBg} />

        {/* Eyes */}
        {mood === "celebrating" ? (
          <>
            <path d="M62 76 Q71 64 80 76" stroke={eyeGlow} strokeWidth="5" fill="none" strokeLinecap="round" />
            <path d="M100 76 Q109 64 118 76" stroke={eyeGlow} strokeWidth="5" fill="none" strokeLinecap="round" />
          </>
        ) : (
          <>
            <circle cx="71" cy="73" r={mood === "listening" ? "10" : "8"} fill={eyeGlow} />
            <circle cx="68" cy="70" r="2.8" fill="#FFFFFF" />
            <circle cx="109" cy="73" r={mood === "listening" ? "10" : "8"} fill={eyeGlow} />
            <circle cx="106" cy="70" r="2.8" fill="#FFFFFF" />
          </>
        )}

        {/* Cute rosy cheeks */}
        <circle cx="52" cy="104" r="5" fill="#FDA4AF" opacity="0.7" />
        <circle cx="128" cy="104" r="5" fill="#FDA4AF" opacity="0.7" />

        {/* Mouth */}
        {mood === "speaking" ? (
          <ellipse cx="90" cy="105" rx="13" ry="7" fill={primaryDark} />
        ) : mood === "thinking" ? (
          <line x1="78" y1="106" x2="102" y2="103" stroke={primaryDark} strokeWidth="5" strokeLinecap="round" />
        ) : (
          <path d="M74 102 Q90 116 106 102" stroke={primaryDark} strokeWidth="5" fill="none" strokeLinecap="round" />
        )}

        {/* Friendly Rounded Body */}
        <rect
          x="50"
          y="124"
          width="80"
          height="46"
          rx="20"
          fill={`url(#body-${variant})`}
          stroke={primaryDark}
          strokeWidth="3"
        />

        {/* Chest Emblem (Heart for Little Explorer, Star for Super Explorer) */}
        {isBlue ? (
          <path
            d="M90 156 C90 156 76 147 76 139 C76 134 81 132 85 135 L90 139 L95 135 C99 132 104 134 104 139 C104 147 90 156 90 156 Z"
            fill={accent}
          />
        ) : (
          <polygon
            points="90,131 94,141 105,141 96,147 99,157 90,151 81,157 84,147 75,141 86,141"
            fill={accent}
          />
        )}

        {/* Little Waving Arms */}
        <path d="M48 136 Q28 130 24 146" stroke={primary} strokeWidth="10" strokeLinecap="round" fill="none" />
        <path d="M132 136 Q152 126 158 140" stroke={primary} strokeWidth="10" strokeLinecap="round" fill="none" />
      </svg>
    </div>
  );
};
