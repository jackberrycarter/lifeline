/* Visual Workout Guide tab for Lifeline (uses Lifeline's api(), logWorkoutSegment(), toast(), currentPerson) */
(function () {
  const STOIC_PROMPTS = [
    "Focus only on what is in your control today; let the rest pass like weather.",
    "Do the next right thing calmly — steady effort beats rushing every time.",
    "Meet today's friction with patience; a calm mind is stronger than anger.",
    "Discipline is choosing what you want most over what is easiest right now.",
    "Be fully present with the people in front of you today — nothing else needs your worry.",
    "Small daily habits quietly build the strength you'll thank yourself for next year.",
    "Rest is part of the work; breathe slow, recover well, and move forward steady."
  ];

  const SVGS = {
    warmup: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Arm circles and torso twist warm-up">
        <g transform="translate(82, 10)">
          <path d="M -52 38 A 14 14 0 1 1 -52 62" fill="none" stroke="#f97316" stroke-width="2.6" stroke-dasharray="4 3"/>
          <polygon points="-52,33 -57,41 -47,41" fill="#f97316"/>
          <path d="M 52 38 A 14 14 0 1 0 52 62" fill="none" stroke="#f97316" stroke-width="2.6" stroke-dasharray="4 3"/>
          <polygon points="52,33 47,41 57,41" fill="#f97316"/>
          <circle cx="0" cy="18" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 15 Q 0 3 11 15" fill="#64748b"/>
          <rect x="-15" y="33" width="30" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="-15" cy="40" r="6" fill="#ef4444" opacity="0.45"/>
          <circle cx="15" cy="40" r="6" fill="#ef4444" opacity="0.45"/>
          <line x1="-15" y1="42" x2="-48" y2="48" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="15" y1="42" x2="48" y2="48" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <path d="M -15 74 L 15 74 L 18 96 L 3 96 L 0 85 L -3 96 L -18 96 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="96" x2="-10" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="9" y1="96" x2="10" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <ellipse cx="-11" cy="126" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="11" cy="126" rx="8" ry="4" fill="#475569"/>
        </g>
        <g transform="translate(236, 10)">
          <path d="M -28 58 Q 0 70 28 58" fill="none" stroke="#14b8a6" stroke-width="2.6"/>
          <polygon points="31,56 23,54 27,63" fill="#14b8a6"/>
          <polygon points="-31,56 -23,54 -27,63" fill="#14b8a6"/>
          <circle cx="0" cy="18" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 15 Q 0 3 11 15" fill="#64748b"/>
          <rect x="-14" y="33" width="28" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M -14 43 L -26 52 L -6 54" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 14 43 L 26 52 L 6 54" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -14 74 L 14 74 L 18 96 L 3 96 L 0 85 L -3 96 L -18 96 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-10" y1="96" x2="-16" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="10" y1="96" x2="16" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <ellipse cx="-17" cy="126" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="17" cy="126" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    psvr2: `
      <svg viewBox="0 0 320 148" role="img" aria-label="PSVR2 cardio active stance">
        <path d="M 60 40 Q 74 28 92 32" fill="none" stroke="#38bdf8" stroke-width="3" stroke-linecap="round"/>
        <path d="M 52 54 Q 68 46 82 48" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" opacity="0.7"/>
        <path d="M 260 40 Q 246 28 228 32" fill="none" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
        <path d="M 268 54 Q 252 46 238 48" fill="none" stroke="#f97316" stroke-width="2.5" stroke-linecap="round" opacity="0.7"/>
        <g transform="translate(160, 8)">
          <circle cx="0" cy="22" r="13" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -12 18 Q 0 6 12 18" fill="#64748b"/>
          <rect x="-15" y="14" width="30" height="12" rx="6" fill="#f8fafc" stroke="#1e293b" stroke-width="2.2"/>
          <rect x="-11" y="17" width="22" height="6" rx="3" fill="#0f172a"/>
          <rect x="-16" y="38" width="32" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="4" cy="52" r="7" fill="#ef4444" opacity="0.45"/>
          <path d="M -16 47 L -38 58 L -48 40" fill="none" stroke="#e2b99b" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="-50" cy="36" r="10" fill="none" stroke="#f8fafc" stroke-width="3.5"/>
          <circle cx="-50" cy="36" r="10" fill="none" stroke="#334155" stroke-width="1"/>
          <line x1="-50" y1="36" x2="-50" y2="44" stroke="#1e293b" stroke-width="4" stroke-linecap="round"/>
          <path d="M 16 47 L 40 52 L 50 32" fill="none" stroke="#e2b99b" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="52" cy="28" r="10" fill="none" stroke="#f8fafc" stroke-width="3.5"/>
          <circle cx="52" cy="28" r="10" fill="none" stroke="#334155" stroke-width="1"/>
          <line x1="52" y1="28" x2="52" y2="36" stroke="#1e293b" stroke-width="4" stroke-linecap="round"/>
          <path d="M -16 78 L 16 78 L 22 100 L 4 100 L 0 88 L -4 100 L -22 100 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <path d="M -12 100 L -22 114 L -18 128" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 12 100 L 22 114 L 18 128" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <ellipse cx="-19" cy="131" rx="9" ry="4" fill="#475569"/>
          <ellipse cx="19" cy="131" rx="9" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    kb_halo: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Kettlebell halo 15 lb">
        <g transform="translate(160, 10)">
          <ellipse cx="0" cy="24" rx="48" ry="15" fill="none" stroke="#f97316" stroke-width="2.6" stroke-dasharray="6 4"/>
          <polygon points="-48,19 -53,28 -43,27" fill="#f97316"/>
          <polygon points="48,19 43,27 53,28" fill="#f97316"/>
          <circle cx="0" cy="22" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 18 Q 0 6 11 18" fill="#64748b"/>
          <rect x="-17" y="37" width="34" height="46" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <rect x="-10" y="54" width="20" height="24" rx="4" fill="#ef4444" opacity="0.38"/>
          <circle cx="-17" cy="43" r="6" fill="#ef4444" opacity="0.45"/>
          <circle cx="17" cy="43" r="6" fill="#ef4444" opacity="0.45"/>
          <path d="M -17 44 L -26 60 L -11 54" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 17 44 L 26 60 L 11 54" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -10 58 L -10 49 Q 0 44 10 49 L 10 58" fill="none" stroke="#0f172a" stroke-width="4" stroke-linecap="round"/>
          <circle cx="0" cy="43" r="11" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="0" y="47" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="bold">15</text>
          <path d="M -17 82 L 17 82 L 20 104 L 3 104 L 0 92 L -3 104 L -20 104 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-10" y1="104" x2="-12" y2="126" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="10" y1="104" x2="12" y2="126" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="-13" cy="129" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="13" cy="129" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    plank: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Forearm plank on mat">
        <line x1="60" y1="52" x2="258" y2="95" stroke="#14b8a6" stroke-width="2" stroke-dasharray="5 4"/>
        <text x="165" y="45" text-anchor="middle" fill="#14b8a6" font-size="12" font-weight="bold">STRAIGHT LINE</text>
        <rect x="28" y="116" width="264" height="12" rx="6" fill="#3b82f6" opacity="0.85"/>
        <path d="M 94 74 L 94 112 L 64 112" fill="none" stroke="#e2b99b" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="64" cy="70" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 55 62 Q 67 54 75 66" fill="#64748b"/>
        <path d="M 78 65 L 166 79 L 162 96 L 76 82 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="132" cy="84" rx="22" ry="7" fill="#ef4444" opacity="0.48" transform="rotate(9 132 84)"/>
        <path d="M 164 78 L 204 86 L 200 101 L 160 95 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="201" y1="93" x2="256" y2="108" stroke="#e2b99b" stroke-width="10" stroke-linecap="round"/>
        <path d="M 255 104 L 263 115 L 252 115 Z" fill="#475569"/>
      </svg>`,

    pushup: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Pushup form">
        <rect x="28" y="118" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <path d="M 92 72 L 88 114 L 78 114" fill="none" stroke="#e2b99b" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="66" cy="56" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 57 48 Q 69 40 77 52" fill="#64748b"/>
        <path d="M 80 56 L 168 78 L 162 95 L 75 74 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="105" cy="71" rx="14" ry="7" fill="#ef4444" opacity="0.5" transform="rotate(14 105 71)"/>
        <path d="M 165 78 L 205 88 L 200 103 L 160 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="202" y1="95" x2="258" y2="112" stroke="#e2b99b" stroke-width="9.5" stroke-linecap="round"/>
        <path d="M 257 107 L 265 117 L 254 117 Z" fill="#475569"/>
        <path d="M 122 44 L 122 26" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
        <polygon points="122,20 116,30 128,30" fill="#f97316"/>
      </svg>`,

    goblet_squat: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Goblet squat 30 lb">
        <g transform="translate(160, 12)">
          <circle cx="0" cy="20" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 16 Q 0 4 11 16" fill="#64748b"/>
          <rect x="-16" y="34" width="32" height="40" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M -16 42 L -24 56 L -10 54" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 16 42 L 24 56 L 10 54" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="0" cy="54" r="12" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="0" y="58" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="bold">30</text>
          <path d="M -18 72 L 18 72 L 32 96 L 14 98 L 0 84 L -14 98 L -32 96 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
          <ellipse cx="-22" cy="86" rx="10" ry="6" fill="#ef4444" opacity="0.45"/>
          <ellipse cx="22" cy="86" rx="10" ry="6" fill="#ef4444" opacity="0.45"/>
          <line x1="-26" y1="96" x2="-24" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="26" y1="96" x2="24" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <ellipse cx="-26" cy="126" rx="10" ry="4.5" fill="#475569"/>
          <ellipse cx="26" cy="126" rx="10" ry="4.5" fill="#475569"/>
        </g>
      </svg>`,

    overhead_press: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Single-arm overhead press 30 lb">
        <g transform="translate(160, 12)">
          <path d="M 38 48 L 38 14" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
          <polygon points="38,8 32,18 44,18" fill="#f97316"/>
          <circle cx="0" cy="34" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -10 31 Q 0 21 10 31" fill="#64748b"/>
          <rect x="-15" y="47" width="30" height="40" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="15" cy="52" r="6" fill="#ef4444" opacity="0.5"/>
          <line x1="-15" y1="54" x2="-28" y2="74" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="15" y1="52" x2="18" y2="14" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="18" cy="6" r="11" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="18" y="10" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">30</text>
          <path d="M -15 86 L 15 86 L 18 106 L 3 106 L 0 95 L -3 106 L -18 106 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="106" x2="-11" y2="128" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="9" y1="106" x2="11" y2="128" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <ellipse cx="-12" cy="131" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="12" cy="131" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    tricep_ext: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Overhead tricep extension 15 lb">
        <g transform="translate(160, 12)">
          <circle cx="0" cy="34" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -10 31 Q 0 21 10 31" fill="#64748b"/>
          <rect x="-15" y="47" width="30" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M -15 53 L -19 26 L -8 12" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 15 53 L 19 26 L 8 12" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
          <ellipse cx="-18" cy="36" rx="5" ry="9" fill="#ef4444" opacity="0.45"/>
          <ellipse cx="18" cy="36" rx="5" ry="9" fill="#ef4444" opacity="0.45"/>
          <circle cx="0" cy="8" r="10" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="0" y="12" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">15</text>
          <path d="M -15 88 L 15 88 L 18 108 L 3 108 L 0 97 L -3 108 L -18 108 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="108" x2="-10" y2="128" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="9" y1="108" x2="10" y2="128" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <ellipse cx="-11" cy="131" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="11" cy="131" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    situp: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Bent-knee situp on mat">
        <rect x="28" y="118" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <path d="M 185 46 Q 158 34 140 50" fill="none" stroke="#f97316" stroke-width="2.6"/>
        <polygon points="135,54 146,53 140,44" fill="#f97316"/>
        <circle cx="204" cy="54" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 195 48 Q 207 40 215 52" fill="#64748b"/>
        <path d="M 194 66 L 154 106 L 138 96 L 178 58 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="164" cy="86" rx="14" ry="7" fill="#ef4444" opacity="0.48" transform="rotate(-40 164 86)"/>
        <path d="M 186 70 L 168 78 L 180 86" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M 152 104 L 116 74 L 106 86 L 136 114 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="112" y1="80" x2="86" y2="114" stroke="#e2b99b" stroke-width="9" stroke-linecap="round"/>
        <ellipse cx="80" cy="116" rx="10" ry="4.5" fill="#475569"/>
      </svg>`,

    kb_row: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Single-arm kettlebell row 30 lb">
        <g transform="translate(152, 10)">
          <path d="M 24 88 L 24 58" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
          <polygon points="24,52 18,62 30,62" fill="#f97316"/>
          <circle cx="38" cy="28" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M 29 22 Q 41 14 49 26" fill="#64748b"/>
          <path d="M 26 36 L -28 52 L -22 70 L 32 54 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <ellipse cx="2" cy="52" rx="16" ry="6" fill="#ef4444" opacity="0.48" transform="rotate(-16 2 52)"/>
          <line x1="22" y1="50" x2="26" y2="82" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M 6 48 L -6 66 L 2 84" fill="none" stroke="#e2b99b" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="2" cy="96" r="12" fill="#1e293b" stroke="#0f172a" stroke-width="1.5"/>
          <text x="2" y="100" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="bold">30</text>
          <path d="M -28 52 L -8 68 L -18 92 L -36 86 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="26" y1="82" x2="24" y2="124" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="-26" y1="88" x2="-48" y2="124" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <ellipse cx="26" cy="127" rx="10" ry="4.5" fill="#475569"/>
          <ellipse cx="-50" cy="127" rx="10" ry="4.5" fill="#475569"/>
        </g>
      </svg>`,

    kb_swing: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Two-hand kettlebell swing 30 lb">
        <g transform="translate(82, 12)">
          <circle cx="16" cy="30" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M 8 40 L -24 62 L -16 76 L 16 54 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="6" y1="54" x2="-6" y2="92" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="-8" cy="100" r="10" fill="#1e293b"/>
          <text x="-8" y="104" text-anchor="middle" fill="#f8fafc" font-size="9" font-weight="bold">30</text>
          <path d="M -24 62 L -6 74 L -12 96 L -28 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <line x1="-18" y1="94" x2="-12" y2="122" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="-10" cy="125" rx="9" ry="4" fill="#475569"/>
        </g>
        <path d="M 122 72 L 154 72" stroke="#f97316" stroke-width="3" stroke-linecap="round"/>
        <polygon points="160,72 150,66 150,78" fill="#f97316"/>
        <g transform="translate(212, 12)">
          <circle cx="0" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-12" y="32" width="24" height="42" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="10" y1="42" x2="54" y2="42" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="64" cy="42" r="11" fill="#1e293b"/>
          <text x="64" y="46" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">30</text>
          <path d="M -12 73 L 12 73 L 14 96 L -14 96 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <ellipse cx="-6" cy="84" rx="8" ry="6" fill="#ef4444" opacity="0.48"/>
          <line x1="-2" y1="96" x2="-2" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <ellipse cx="2" cy="125" rx="10" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    kb_curl: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Kettlebell bicep curl 15 lb">
        <g transform="translate(160, 10)">
          <path d="M 38 78 A 22 22 0 0 0 34 46" fill="none" stroke="#f97316" stroke-width="2.8"/>
          <polygon points="31,42 30,52 39,47" fill="#f97316"/>
          <circle cx="0" cy="18" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 15 Q 0 3 11 15" fill="#64748b"/>
          <rect x="-15" y="33" width="30" height="44" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="-15" y1="42" x2="-20" y2="76" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <path d="M 15 42 L 18 66 L 26 48" fill="none" stroke="#e2b99b" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="20" cy="54" r="6" fill="#ef4444" opacity="0.5"/>
          <circle cx="28" cy="40" r="10" fill="#1e293b"/>
          <text x="28" y="44" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">15</text>
          <path d="M -15 76 L 15 76 L 18 98 L 3 98 L 0 87 L -3 98 L -18 98 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="98" x2="-10" y2="124" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="9" y1="98" x2="10" y2="124" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="-11" cy="128" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="11" cy="128" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    treadmill: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Flat treadmill brisk walk">
        <rect x="64" y="122" width="194" height="12" rx="6" fill="#334155"/>
        <line x1="234" y1="122" x2="246" y2="56" stroke="#475569" stroke-width="7" stroke-linecap="round"/>
        <path d="M 222 58 L 258 46" stroke="#1e293b" stroke-width="9" stroke-linecap="round"/>
        <text x="148" y="132" text-anchor="middle" fill="#5eb0ff" font-size="10" font-weight="bold">FLAT 0% INCLINE</text>
        <g transform="translate(154, 8)">
          <circle cx="8" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -2 15 Q 9 5 18 15" fill="#64748b"/>
          <path d="M 0 32 L 22 34 L 16 74 L -6 72 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="8" cy="48" r="6" fill="#ef4444" opacity="0.45"/>
          <path d="M 10 42 L 28 56 L 40 48" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 4 42 L -16 58 L -26 52" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -6 72 L 16 74 L 24 94 L -14 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="12" y1="92" x2="32" y2="112" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="-6" y1="92" x2="-26" y2="112" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="36" cy="114" rx="9" ry="4" fill="#475569"/>
          <ellipse cx="-28" cy="114" rx="9" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    suitcase_carry: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Kettlebell suitcase carry 30 lb">
        <g transform="translate(160, 10)">
          <line x1="-36" y1="36" x2="36" y2="36" stroke="#14b8a6" stroke-width="2" stroke-dasharray="4 3"/>
          <text x="0" y="10" text-anchor="middle" fill="#14b8a6" font-size="11" font-weight="bold">SHOULDERS LEVEL</text>
          <circle cx="0" cy="24" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-15" y="38" width="30" height="42" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <rect x="-14" y="52" width="8" height="24" rx="3" fill="#ef4444" opacity="0.5"/>
          <line x1="-15" y1="44" x2="-24" y2="76" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="15" y1="44" x2="22" y2="82" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="24" cy="94" r="11" fill="#1e293b"/>
          <text x="24" y="98" text-anchor="middle" fill="#f8fafc" font-size="10" font-weight="bold">30</text>
          <path d="M -15 79 L 15 79 L 18 100 L 3 100 L 0 90 L -3 100 L -18 100 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-9" y1="100" x2="-12" y2="126" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="9" y1="100" x2="12" y2="126" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <ellipse cx="-13" cy="129" rx="8" ry="4" fill="#475569"/>
          <ellipse cx="13" cy="129" rx="8" ry="4" fill="#475569"/>
        </g>
      </svg>`,

    cooldown: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Cross-body shoulder stretch and Child's Pose">
        <g transform="translate(76, 8)">
          <circle cx="0" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -10 15 Q 0 5 10 15" fill="#64748b"/>
          <rect x="-14" y="32" width="28" height="40" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <circle cx="-13" cy="39" r="6" fill="#ef4444" opacity="0.45"/>
          <line x1="-13" y1="40" x2="26" y2="42" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M 14 40 L 18 56 L 6 44" fill="none" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -14 71 L 14 71 L 17 92 L 3 92 L 0 82 L -3 92 L -17 92 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <line x1="-8" y1="92" x2="-9" y2="112" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round"/>
          <line x1="8" y1="92" x2="9" y2="112" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round"/>
          <text x="0" y="132" text-anchor="middle" fill="currentColor" font-size="12" font-weight="bold">Shoulder 30s</text>
        </g>
        <g transform="translate(222, 8)">
          <rect x="-70" y="102" width="144" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
          <path d="M 12 96 L 44 96 L 34 72 Q 18 68 8 82 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <path d="M 16 74 Q -8 68 -28 84 L -24 96 L 14 94 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <ellipse cx="-6" cy="82" rx="14" ry="5" fill="#ef4444" opacity="0.35"/>
          <circle cx="-34" cy="91" r="10" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <line x1="-24" y1="88" x2="-60" y2="98" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <text x="2" y="132" text-anchor="middle" fill="currentColor" font-size="12" font-weight="bold">Child's Pose 45s</text>
        </g>
      </svg>`,

    meditation: `
      <svg viewBox="0 0 180 144" style="max-width:165px" role="img" aria-label="Seated meditation posture">
        <circle cx="90" cy="64" r="50" fill="none" stroke="#14b8a6" stroke-width="1.6" opacity="0.25"/>
        <circle cx="90" cy="64" r="36" fill="none" stroke="#14b8a6" stroke-width="1.6" opacity="0.45"/>
        <rect x="26" y="122" width="128" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <circle cx="90" cy="30" r="13" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 78 26 Q 90 14 102 26" fill="#64748b"/>
        <path d="M 84 31 Q 86 33 88 31" fill="none" stroke="#334155" stroke-width="1.6" stroke-linecap="round"/>
        <path d="M 92 31 Q 94 33 96 31" fill="none" stroke="#334155" stroke-width="1.6" stroke-linecap="round"/>
        <rect x="74" y="46" width="32" height="46" rx="10" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <path d="M 74 90 Q 48 94 46 112 Q 64 122 90 118 Q 116 122 134 112 Q 132 94 106 90 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <path d="M 74 56 L 56 84 L 62 104" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M 106 56 L 124 84 L 118 104" fill="none" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>`,

    yoga_mountain: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Mountain Breath pose">
        <rect x="78" y="128" width="164" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <g transform="translate(160, 8)">
          <circle cx="0" cy="18" r="12" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <path d="M -11 15 Q 0 3 11 15" fill="#64748b"/>
          <rect x="-15" y="32" width="30" height="44" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <ellipse cx="0" cy="58" rx="9" ry="12" fill="#ef4444" opacity="0.38"/>
          <line x1="-15" y1="40" x2="-22" y2="78" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="15" y1="40" x2="22" y2="78" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <path d="M -15 75 L 15 75 L 17 97 L 3 97 L 0 86 L -3 97 L -17 97 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="-8" y1="97" x2="-8" y2="120" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="8" y1="97" x2="8" y2="120" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
        </g>
      </svg>`,

    yoga_warrior1: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Warrior I pose">
        <rect x="46" y="128" width="228" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <g transform="translate(160, 6)">
          <line x1="-4" y1="46" x2="-4" y2="10" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <line x1="6" y1="46" x2="6" y2="10" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <circle cx="0" cy="34" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-12" y="46" width="24" height="36" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M -14 82 L 16 82 L 34 102 L 12 104 L -2 92 L -22 106 L -32 98 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="26" y1="100" x2="26" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="-24" y1="100" x2="-52" y2="122" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
        </g>
      </svg>`,

    yoga_warrior2: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Warrior II pose">
        <rect x="42" y="128" width="236" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <g transform="translate(160, 10)">
          <circle cx="0" cy="20" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-14" y="34" width="28" height="40" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="-68" y1="44" x2="68" y2="44" stroke="#e2b99b" stroke-width="7.5" stroke-linecap="round"/>
          <path d="M -16 74 L 16 74 L 40 96 L 20 98 L 0 86 L -22 98 L -38 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <line x1="34" y1="95" x2="36" y2="118" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="-30" y1="94" x2="-56" y2="118" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
        </g>
      </svg>`,

    yoga_low_lunge: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Low lunge pose">
        <rect x="42" y="126" width="236" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <rect x="114" y="118" width="38" height="8" rx="4" fill="#94a3b8"/>
        <g transform="translate(160, 10)">
          <circle cx="0" cy="22" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-13" y="36" width="26" height="40" rx="8" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="4" y1="50" x2="10" y2="74" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M -14 76 L 14 76 L 38 92 L 26 102 L 2 88 L -18 112 L -32 106 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.8"/>
          <ellipse cx="-8" cy="92" rx="8" ry="6" fill="#ef4444" opacity="0.5"/>
          <line x1="34" y1="94" x2="34" y2="116" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
          <line x1="-26" y1="112" x2="-62" y2="114" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
        </g>
      </svg>`,

    yoga_downdog: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Downward dog pose">
        <rect x="34" y="122" width="252" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <line x1="88" y1="118" x2="148" y2="48" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round"/>
        <path d="M 134 62 L 172 34 L 184 48 L 146 76 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <circle cx="122" cy="78" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 172 34 L 204 72 L 190 82 L 164 48 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="198" y1="76" x2="224" y2="118" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round"/>
        <ellipse cx="208" cy="92" rx="7" ry="14" fill="#ef4444" opacity="0.45" transform="rotate(-28 208 92)"/>
      </svg>`,

    yoga_sphinx: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Sphinx pose">
        <rect x="28" y="118" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <path d="M 100 84 L 100 114 L 70 114" fill="none" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="88" cy="60" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 96 74 Q 130 100 170 102 L 170 114 L 94 110 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="136" cy="98" rx="16" ry="5" fill="#ef4444" opacity="0.45" transform="rotate(14 136 98)"/>
        <rect x="168" y="100" width="42" height="14" rx="5" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="210" y1="110" x2="266" y2="113" stroke="#e2b99b" stroke-width="9" stroke-linecap="round"/>
      </svg>`,

    yoga_bridge: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Glute bridge pose">
        <rect x="28" y="118" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <circle cx="72" cy="106" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <path d="M 86 106 L 166 72 L 172 88 L 94 116 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <path d="M 166 72 L 214 68 L 216 84 L 170 88 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <ellipse cx="188" cy="78" rx="16" ry="7" fill="#ef4444" opacity="0.5"/>
        <line x1="214" y1="76" x2="232" y2="115" stroke="#e2b99b" stroke-width="9" stroke-linecap="round"/>
        <line x1="94" y1="114" x2="176" y2="114" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round"/>
      </svg>`,

    yoga_twist: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Supine spinal twist">
        <rect x="28" y="114" width="264" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <circle cx="88" cy="96" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <line x1="88" y1="90" x2="128" y2="66" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
        <path d="M 98 96 L 166 92 L 166 110 L 98 110 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="146" cy="100" rx="14" ry="6" fill="#ef4444" opacity="0.45"/>
        <path d="M 164 90 L 204 86 L 200 108 L 164 110 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <line x1="200" y1="104" x2="262" y2="110" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round"/>
        <path d="M 192 92 L 214 72 L 234 94" fill="none" stroke="#e2b99b" stroke-width="8.5" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>`,

    yoga_child: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Child's Pose">
        <rect x="34" y="114" width="252" height="10" rx="5" fill="#3b82f6" opacity="0.85"/>
        <path d="M 188 108 L 234 108 L 222 78 Q 202 72 184 90 Z" fill="#1e3a5f" stroke="#334155" stroke-width="2"/>
        <path d="M 194 80 Q 160 72 132 94 L 138 108 L 190 106 Z" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
        <ellipse cx="164" cy="92" rx="18" ry="6" fill="#ef4444" opacity="0.4"/>
        <circle cx="122" cy="100" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
        <line x1="136" y1="98" x2="82" y2="109" stroke="#e2b99b" stroke-width="8" stroke-linecap="round"/>
      </svg>`,

    stretch_standing: `
      <svg viewBox="0 0 320 148" role="img" aria-label="Standing upper body stretches">
        <g transform="translate(94, 8)">
          <circle cx="4" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-14" y="32" width="28" height="42" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <path d="M 14 40 L 22 24 L 8 14" fill="none" stroke="#e2b99b" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
          <line x1="-14" y1="42" x2="-18" y2="78" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M -14 73 L 14 73 L 17 94 L 3 94 L 0 84 L -3 94 L -17 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <line x1="-8" y1="94" x2="-9" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="8" y1="94" x2="9" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
        </g>
        <g transform="translate(226, 8)">
          <circle cx="0" cy="18" r="11" fill="#e2b99b" stroke="#334155" stroke-width="2"/>
          <rect x="-14" y="32" width="28" height="42" rx="7" fill="#cbd5e1" stroke="#334155" stroke-width="2"/>
          <line x1="-14" y1="40" x2="26" y2="42" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <path d="M 14 40 L 18 56 L 6 44" fill="none" stroke="#e2b99b" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M -14 73 L 14 73 L 17 94 L 3 94 L 0 84 L -3 94 L -17 94 Z" fill="#1e3a5f" stroke="#334155" stroke-width="1.6"/>
          <line x1="-8" y1="94" x2="-9" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
          <line x1="8" y1="94" x2="9" y2="122" stroke="#e2b99b" stroke-width="7" stroke-linecap="round"/>
        </g>
      </svg>`
  };

  let wgWeekData = null;
  let wgSelectedDate = null;
  let wgStoicOffset = 0;

  // Timer state
  let timerSec = 45;
  let timerInit = 45;
  let timerHandle = null;
  let soundOn = true;
  let audioCtx = null;

  // Breath pacer state
  let breathHandle = null;
  let breathTick = 0;

  function wgEsc(s) {
    return String(s ?? '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function stateKey(dateStr) {
    const p = (typeof currentPerson !== 'undefined' && currentPerson) ? currentPerson : 'default';
    return `lifeline_wg_${p}_${dateStr}`;
  }
  function getDayState(dateStr) {
    try { return JSON.parse(localStorage.getItem(stateKey(dateStr)) || '{}'); }
    catch { return {}; }
  }
  function setDayState(dateStr, obj) {
    try { localStorage.setItem(stateKey(dateStr), JSON.stringify(obj)); } catch {}
  }

  function primeAudio() {
    if (!soundOn) return;
    try {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === 'suspended') audioCtx.resume();
    } catch {}
  }
  function beep(freq, dur, vol = 0.16, delay = 0) {
    if (!soundOn) return;
    try {
      primeAudio();
      const t = audioCtx.currentTime + delay;
      const osc = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      osc.type = 'sine';
      osc.frequency.value = freq;
      g.gain.setValueAtTime(0.001, t);
      g.gain.exponentialRampToValueAtTime(vol, t + 0.02);
      g.gain.exponentialRampToValueAtTime(0.001, t + dur);
      osc.connect(g); g.connect(audioCtx.destination);
      osc.start(t); osc.stop(t + dur + 0.03);
    } catch {}
  }
  function finishChime() {
    beep(523.25, 0.35, 0.22, 0.00);
    beep(659.25, 0.35, 0.22, 0.16);
    beep(783.99, 0.55, 0.25, 0.32);
  }
  function fmtTime(s) {
    return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
  }

  let wgLbIndex = -1;
  let wgLbItems = [];
  let wgLbKeyBound = false;

  function syncTimerDom() {
    const dig = document.getElementById('wgTimerDigits');
    const tog = document.getElementById('wgTimerToggle');
    const snd = document.getElementById('wgSoundBtn');
    const txt = fmtTime(timerSec);
    const isWarn = timerHandle !== null && timerSec > 0 && timerSec <= 5;
    const isDone = timerSec === 0;
    if (dig) {
      dig.textContent = txt;
      dig.classList.toggle('warn', isWarn);
      dig.classList.toggle('done', isDone);
    }
    if (tog) tog.textContent = timerHandle ? 'Pause' : 'Start';
    if (snd) snd.textContent = soundOn ? '🔔 On' : '🔕 Off';
    const lbDig = document.getElementById('wgLbDigits');
    const lbTog = document.getElementById('wgLbToggle');
    if (lbDig) {
      lbDig.textContent = txt;
      lbDig.classList.toggle('warn', isWarn);
      lbDig.classList.toggle('done', isDone);
    }
    if (lbTog) lbTog.textContent = timerHandle ? 'Pause' : 'Start';
  }

  function wgStartPreset(sec, label, sub) {
    if (timerHandle) { clearInterval(timerHandle); timerHandle = null; }
    timerSec = sec;
    timerInit = sec;
    const lbl = document.getElementById('wgTimerLabel');
    const sEl = document.getElementById('wgTimerSub');
    if (lbl) lbl.textContent = label;
    if (sEl) sEl.textContent = sub || 'Breathe steady';
    syncTimerDom();
    wgToggleTimer();
  }

  function wgToggleTimer() {
    if (timerHandle) {
      clearInterval(timerHandle);
      timerHandle = null;
      syncTimerDom();
      return;
    }
    if (timerSec <= 0) timerSec = timerInit;
    primeAudio();
    timerHandle = setInterval(() => {
      if (timerSec > 0) {
        timerSec -= 1;
        if (timerSec > 0 && timerSec <= 3) beep(440, 0.12, 0.14);
        syncTimerDom();
      }
      if (timerSec === 0) {
        clearInterval(timerHandle);
        timerHandle = null;
        const sEl = document.getElementById('wgTimerSub');
        if (sEl) sEl.textContent = 'Done! Nice work.';
        syncTimerDom();
        finishChime();
      }
    }, 1000);
    syncTimerDom();
  }

  function wgResetTimer() {
    if (timerHandle) { clearInterval(timerHandle); timerHandle = null; }
    timerSec = timerInit;
    syncTimerDom();
  }

  function wgAddTimer(delta) {
    timerSec += delta;
    timerInit = Math.max(timerInit, timerSec);
    syncTimerDom();
  }

  function wgToggleSound() {
    soundOn = !soundOn;
    syncTimerDom();
    if (soundOn) beep(660, 0.12, 0.12);
  }

  function stopBreath() {
    if (breathHandle) { clearInterval(breathHandle); breathHandle = null; }
  }

  function wgToggleBreath() {
    const btn = document.getElementById('wgBreathBtn');
    const ring = document.getElementById('wgBreathRing');
    if (!btn || !ring) return;
    if (breathHandle) {
      stopBreath();
      btn.textContent = 'Start Pacer';
      ring.style.transform = 'scale(1)';
      ring.innerHTML = '4 in<br>6 out';
      return;
    }
    breathTick = 0;
    btn.textContent = 'Stop Pacer';
    breathHandle = setInterval(() => {
      const rEl = document.getElementById('wgBreathRing');
      if (!rEl) { stopBreath(); return; }
      const sec = (breathTick % 100) / 10;
      if (sec < 4) {
        rEl.style.transform = `scale(${(0.84 + (sec / 4) * 0.44).toFixed(2)})`;
        rEl.innerHTML = `Inhale<br>${Math.ceil(4 - sec)}`;
      } else {
        rEl.style.transform = `scale(${(1.28 - ((sec - 4) / 6) * 0.44).toFixed(2)})`;
        rEl.innerHTML = `Exhale<br>${Math.ceil(10 - sec)}`;
      }
      breathTick += 1;
    }, 100);
  }

  function ensureShell() {
    const host = document.getElementById('view-guide');
    if (!host || host.dataset.built) return;
    host.innerHTML = `
      <div class="wg-box">
        <div class="wg-top-row">
          <div>
            <div class="wg-kicker" id="wgWeekRange">Weekly Visual Workout Guide</div>
            <h2 class="wg-heading">Visual Workout Guide</h2>
          </div>
          <div class="wg-nav-btns">
            <button class="wg-btn" id="wgPrevBtn">← Prev Week</button>
            <button class="wg-btn wg-btn-primary" id="wgTodayBtn">Today</button>
            <button class="wg-btn" id="wgNextBtn">Next Week →</button>
            <button class="wg-btn" id="wgCalBtn">Calendar View</button>
          </div>
        </div>
        <div class="wg-week-strip" id="wgWeekStrip"></div>
      </div>

      <div class="wg-timer-bar">
        <div class="wg-timer-left">
          <div id="wgTimerDigits" class="wg-timer-digits">00:45</div>
          <div>
            <div id="wgTimerLabel" class="wg-timer-label">Ready — tap any exercise timer below</div>
            <div id="wgTimerSub" class="wg-timer-sub">3-2-1 beeps + chime when finished</div>
          </div>
        </div>
        <div class="wg-btn-group">
          <button class="wg-btn wg-btn-primary" id="wgTimerToggle">Start</button>
          <button class="wg-btn" id="wgTimerPlus">+15s</button>
          <button class="wg-btn" id="wgTimerReset">Reset</button>
          <button class="wg-btn" id="wgSoundBtn">🔔 On</button>
        </div>
      </div>

      <div class="wg-box wg-day-banner" id="wgDayBanner"></div>
      <div id="wgGroupBanners"></div>
      <div class="wg-grid" id="wgCardsGrid"></div>

      <div class="wg-box wg-safety">
        <div class="wg-safety-main">EXHALE ON EVERY PUSH, STAND &amp; PRESS — NEVER HOLD YOUR BREATH</div>
        <div class="wg-safety-sub">HYDRATE • LIFT &amp; LOWER WEIGHTS WITH A FLAT SPINE • STAND UP SLOWLY FROM THE MAT</div>
      </div>
    `;
    document.getElementById('wgPrevBtn').addEventListener('click', () => wgWeekData && window.renderVisualGuide(wgWeekData.prev_week));
    document.getElementById('wgTodayBtn').addEventListener('click', () => { wgSelectedDate = null; window.renderVisualGuide(null); });
    document.getElementById('wgNextBtn').addEventListener('click', () => wgWeekData && window.renderVisualGuide(wgWeekData.next_week));
    document.getElementById('wgCalBtn').addEventListener('click', () => { if (typeof switchNav === 'function') switchNav('workout'); });
    document.getElementById('wgTimerToggle').addEventListener('click', wgToggleTimer);
    document.getElementById('wgTimerPlus').addEventListener('click', () => wgAddTimer(15));
    document.getElementById('wgTimerReset').addEventListener('click', wgResetTimer);
    document.getElementById('wgSoundBtn').addEventListener('click', wgToggleSound);
    host.dataset.built = '1';
    syncTimerDom();
  }

  async function logCardToLifeline(dateStr, rawActivity, durationMin, plannedId, editFirst) {
    if (typeof logWorkoutSegment !== 'function' || typeof currentPerson === 'undefined' || !currentPerson) return;
    let act = rawActivity;
    if (editFirst) {
      const updated = window.prompt('Log what you actually hit (edit sets/reps so next week scales from it):', rawActivity);
      if (updated === null) return;
      act = updated.trim() || rawActivity;
    }
    const ok = await logWorkoutSegment(currentPerson, dateStr, act, durationMin || 5);
    if (!ok) return;
    if (plannedId) {
      try {
        await api(`/api/planned-exercise?person=${encodeURIComponent(currentPerson)}&id=${plannedId}`, { method: 'DELETE' });
      } catch {}
    }
    if (typeof toast === 'function') toast(`Logged ${act}`);
    if (typeof diaryDate !== 'undefined' && diaryDate && diaryDate.value === dateStr && typeof refreshToday === 'function') {
      refreshToday();
    }
    await window.renderVisualGuide(wgWeekData ? wgWeekData.week_start : null);
  }

  const WG_IMG_VER = '20261227-hd4';
  const wgImgUrl = slug => `/exercises/${wgEsc(slug || 'warmup')}.webp?v=${WG_IMG_VER}`;

  function renderView() {
    if (!wgWeekData) return;
    const first = wgWeekData.days[0];
    const last = wgWeekData.days[6];
    document.getElementById('wgWeekRange').textContent =
      `${first.month_short} ${first.day_num} – ${last.month_short} ${last.day_num} • Synced with Lifeline`;

    // 7-day strip
    const strip = document.getElementById('wgWeekStrip');
    strip.innerHTML = wgWeekData.days.map(d => {
      const active = d.date === wgSelectedDate;
      const st = getDayState(d.date);
      const checked = d.cards.filter(c => c.logged || st[`card_${c.num}`]).length;
      const allDone = d.card_count > 0 && checked >= d.card_count;
      const badge = d.is_today
        ? `<span class="wg-today-pill">Today</span>`
        : ((d.source === 'logged' || allDone) ? `<span class="wg-logged-tick">✓</span>` : '');
      return `
        <button class="wg-day-tab ${active ? 'active' : ''}" data-wg-day="${d.date}">
          <div class="wg-day-head"><span>${d.weekday_short} ${d.day_num}</span>${badge}</div>
          <div class="wg-day-short">${wgEsc(d.short)}</div>
          <div class="wg-day-meta"><span>~${d.total_min} min</span><span>${checked}/${d.card_count}</span></div>
        </button>`;
    }).join('');
    strip.querySelectorAll('[data-wg-day]').forEach(btn => {
      btn.addEventListener('click', () => {
        stopBreath();
        wgSelectedDate = btn.dataset.wgDay;
        renderView();
      });
    });

    const day = wgWeekData.days.find(d => d.date === wgSelectedDate) || wgWeekData.days[0];
    const st = getDayState(day.date);
    const doneCount = day.cards.filter(c => c.logged || st[`card_${c.num}`]).length;
    const pct = day.card_count ? Math.round((doneCount / day.card_count) * 100) : 0;

    let srcLabel = 'Planned in Lifeline';
    let srcCls = 'wg-src-planned';
    if (day.source === 'logged') { srcLabel = 'Logged in Lifeline'; srcCls = 'wg-src-logged'; }
    else if (day.source === 'mixed') { srcLabel = 'In Progress • Lifeline'; srcCls = 'wg-src-planned'; }
    else if (day.source === 'split') { srcLabel = 'Standard Weekly Split'; srcCls = 'wg-src-split'; }

    document.getElementById('wgDayBanner').innerHTML = `
      <div>
        <span class="wg-source-pill ${srcCls}">${srcLabel}</span>
        <h3 class="wg-day-title">${day.weekday_name}, ${day.month_short} ${day.day_num} — ${wgEsc(day.theme)}</h3>
        <div class="wg-day-sub">~${day.total_min} min total • ${wgEsc(day.equipment)}</div>
      </div>
      <div class="wg-prog-wrap">
        <div>
          <div style="font-size:0.78rem; color:var(--muted); font-weight:700;">Checked</div>
          <div class="wg-prog-num">${doneCount} / ${day.card_count}</div>
        </div>
        <div class="wg-prog-track"><div class="wg-prog-fill" style="width:${pct}%"></div></div>
        <button class="wg-btn wg-btn-sm" id="wgResetChecks">Reset</button>
      </div>
    `;
    document.getElementById('wgResetChecks').addEventListener('click', () => {
      setDayState(day.date, {});
      renderView();
    });

    // Multi-pose group log banner (Yoga 9-pose / 12-stretch)
    const grpHost = document.getElementById('wgGroupBanners');
    const groups = day.group_actions || [];
    grpHost.innerHTML = groups.map((g, idx) => `
      <div class="wg-group-banner">
        <div>
          <strong>${wgEsc(g.label)}</strong>
          <div style="font-size:0.86rem; color:var(--muted);">Tap through the poses below, then log the whole session in Lifeline with one tap.</div>
        </div>
        ${g.logged
          ? `<span class="wg-badge wg-badge-logged" style="margin:0; font-size:0.9rem;">✓ Logged in Lifeline</span>`
          : `<button class="wg-btn wg-btn-ok" data-wg-grp-log="${idx}">✓ Log Full Session in Lifeline</button>`}
      </div>
    `).join('');
    grpHost.querySelectorAll('[data-wg-grp-log]').forEach(btn => {
      btn.addEventListener('click', () => {
        const g = groups[parseInt(btn.dataset.wgGrpLog, 10)];
        if (g) logCardToLifeline(day.date, g.raw_activity, g.duration_min, g.planned_id, false);
      });
    });

    // Render exercise cards + build ordered full-screen playlist
    const dayIdx = new Date(day.date + 'T12:00:00').getDay();
    const stoicText = STOIC_PROMPTS[(dayIdx + wgStoicOffset) % STOIC_PROMPTS.length];
    wgLbItems = [];

    const grid = document.getElementById('wgCardsGrid');
    grid.innerHTML = day.cards.map((c, cIdx) => {
      const isDone = Boolean(c.logged || st[`card_${c.num}`]);
      const svg = SVGS[c.icon] || SVGS.warmup;
      const badgeCls = c.badge_tone === 'calm' ? 'wg-badge-calm' : 'wg-badge-work';
      const loggedBadge = c.logged ? `<span class="wg-badge wg-badge-logged">✓ Logged</span>` : '';

      const actionBtns = c.logged
        ? `<span class="wg-badge wg-badge-logged" style="margin:0;">✓ Logged</span>`
        : (c.group_member
            ? `<button class="wg-btn wg-btn-sm ${isDone ? 'wg-btn-ok' : ''}" data-wg-check="${c.num}">${isDone ? '✓ Done' : 'Done'}</button>`
            : `<div class="wg-btn-group">
                 <button class="wg-btn wg-btn-sm" data-wg-edit="${cIdx}" title="Edit actual sets/reps & log">✎</button>
                 <button class="wg-btn wg-btn-sm wg-btn-ok" data-wg-log="${cIdx}">✓ Log</button>
               </div>`);

      const pacerHtml = c.is_meditation ? `
        <div class="wg-pacer">
          <div class="wg-pacer-stage"><div id="wgBreathRing" class="wg-pacer-ring">4 in<br>6 out</div></div>
          <button id="wgBreathBtn" class="wg-btn wg-btn-sm">Start Pacer</button>
        </div>` : '';

      const chipsHtml = (c.chips && c.chips.length)
        ? `<div class="wg-chips">${c.chips.map(ch => `<span class="wg-chip">${wgEsc(ch)}</span>`).join('')}</div>`
        : '';

      const stoicHtml = c.is_meditation ? `
        <div class="wg-stoic">
          <span><strong>Stoic intention:</strong> ${wgEsc(stoicText)}</span>
          <button class="wg-btn wg-btn-sm" id="wgNextStoic" style="flex-shrink:0;">Next</button>
        </div>` : '';

      const setsHtml = (c.sets && c.sets.length)
        ? `<div class="wg-btn-group">${c.sets.map((sLbl, sIdx) => {
            const sDone = Boolean(c.logged || st[`set_${c.num}_${sIdx}`]);
            return `<button class="wg-btn wg-btn-sm ${sDone ? 'wg-btn-ok' : ''}" data-wg-set="${c.num}:${sIdx}:${c.sets.length}">${sDone ? '✓ ' : ''}${wgEsc(sLbl)}</button>`;
          }).join('')}</div>`
        : '<div></div>';

      const timersHtml = (c.timers && c.timers.length)
        ? `<div class="wg-btn-group">${c.timers.map((t, tIdx) => `
            <button class="wg-btn wg-btn-sm ${t.primary ? 'wg-btn-primary' : ''}" data-wg-timer="${cIdx}:${tIdx}">
              ⏱ ${wgEsc(t.label)}
            </button>`).join('')}</div>`
        : '';

      const hasSubsteps = Array.isArray(c.substeps) && c.substeps.length > 0;
      let subDoneCount = 0;
      let substepsHtml = '';
      if (hasSubsteps) {
        const subCards = c.substeps.map((sub, subIdx) => {
          const checks = (sub.checks && sub.checks.length) ? sub.checks : ['Done'];
          const allSubDone = c.logged || checks.every((_, bIdx) => Boolean(st[`sub_${c.num}_${subIdx}_${bIdx}`]));
          if (allSubDone) subDoneCount += 1;
          const lbIdx = wgLbItems.length;
          wgLbItems.push({
            kind: 'sub',
            cIdx,
            cardNum: c.num,
            subIdx,
            groupTitle: c.title,
            title: sub.title,
            badge: sub.hold,
            badgeTone: 'calm',
            icon: sub.icon || 'warmup',
            cues: sub.cues || [],
            checks,
            timers: sub.timers || [],
            logged: Boolean(c.logged),
            date: day.date,
          });
          const subChecksHtml = checks.map((lbl, bIdx) => {
            const bDone = Boolean(c.logged || st[`sub_${c.num}_${subIdx}_${bIdx}`]);
            return `<button class="wg-btn wg-btn-sm ${bDone ? 'wg-btn-ok' : ''}" data-wg-subcheck="${c.num}:${subIdx}:${bIdx}:${checks.length}:${c.substeps.length}">${bDone ? '✓ ' : ''}${wgEsc(lbl)}</button>`;
          }).join('');
          const subTimersHtml = (sub.timers || []).map((t, tIdx) => `
            <button class="wg-btn wg-btn-sm wg-btn-primary" data-wg-subtimer="${cIdx}:${subIdx}:${tIdx}">
              ⏱ ${wgEsc(t.label)}
            </button>`).join('');
          return `
            <div class="wg-subcard ${allSubDone ? 'is-done' : ''}">
              <div class="wg-subcard-top">
                <div class="wg-subcard-head">
                  <h5 class="wg-subcard-title">${subIdx + 1}. ${wgEsc(sub.title)}</h5>
                  <span class="wg-badge wg-badge-calm wg-sub-badge">${wgEsc(sub.hold)}</span>
                </div>
                <div class="wg-subart wg-zoomable" data-wg-open-lb="${lbIdx}" title="Click for full-screen view (← → arrows to step through)">
                  <img class="wg-subart-img" src="${wgImgUrl(sub.icon)}" alt="${wgEsc(sub.title)}">
                  <span class="wg-zoom-hint" aria-hidden="true">⤢</span>
                </div>
                <ul class="wg-subcues">${(sub.cues || []).map(x => `<li>${wgEsc(x)}</li>`).join('')}</ul>
              </div>
              <div class="wg-subfoot">
                <div class="wg-btn-group">${subChecksHtml}</div>
                <div class="wg-btn-group">${subTimersHtml}</div>
              </div>
            </div>`;
        }).join('');
        substepsHtml = `
          ${c.subtitle ? `<p class="wg-subtitle">${wgEsc(c.subtitle)}</p>` : ''}
          <div class="wg-substeps-grid">${subCards}</div>`;
      }

      const subProgHtml = hasSubsteps
        ? `<div class="wg-subprog"><strong>${subDoneCount} / ${c.substeps.length}</strong> stretches completed${subDoneCount === c.substeps.length && !c.logged ? ' — ready to Log!' : ''}</div>`
        : setsHtml;

      const hasIcon = Boolean(c.icon);
      let cardLbIdx = -1;
      if (!hasSubsteps) {
        cardLbIdx = wgLbItems.length;
        wgLbItems.push({
          kind: 'card',
          cIdx,
          cardNum: c.num,
          groupTitle: day.theme,
          title: c.title,
          badge: c.badge,
          badgeTone: c.badge_tone || 'work',
          icon: c.icon || '',
          cues: c.cues || [],
          sets: c.sets || [],
          timers: c.timers || [],
          logged: Boolean(c.logged),
          groupMember: Boolean(c.group_member),
          rawActivity: c.raw_activity,
          durationMin: c.duration_min,
          plannedId: c.planned_id,
          isMeditation: Boolean(c.is_meditation),
          stoicText,
          date: day.date,
        });
      }

      const artHtml = hasIcon
        ? (() => {
            const imgHtml = `<img class="wg-art-img" src="${wgImgUrl(c.icon)}" alt="${wgEsc(c.title)}">`;
            const artContent = c.is_meditation
              ? `<div class="wg-art-img-frame wg-zoomable" data-wg-open-lb="${cardLbIdx}" title="Click for full-screen view (← → arrows to step through)">${imgHtml}<span class="wg-zoom-hint" aria-hidden="true">⤢</span></div>${pacerHtml}`
              : `${imgHtml}<span class="wg-zoom-hint" aria-hidden="true">⤢</span>`;
            return `<div class="wg-art ${c.is_meditation ? 'wg-art-meditation' : 'wg-zoomable'}" ${c.is_meditation ? '' : `data-wg-open-lb="${cardLbIdx}" title="Click for full-screen view (← → arrows to step through)"`}>${artContent}</div>`;
          })()
        : `<div class="wg-art wg-art-textonly wg-zoomable" data-wg-open-lb="${cardLbIdx}" title="Click for full-screen view (← → arrows to step through)"><div class="wg-art-textonly-title">${wgEsc(c.title)}</div><div class="wg-art-textonly-sub">Custom exercise — follow the form cues and timer below</div><span class="wg-zoom-hint" aria-hidden="true">⤢</span></div>`;

      return `
        <article class="wg-card ${c.full_width || hasSubsteps ? 'wg-card-wide' : ''} ${isDone ? 'is-done' : ''}">
          <div style="display:flex; flex-direction:column; gap:12px;">
            <div class="wg-card-head">
              <div>
                <h4 class="wg-card-title">${c.num}. ${wgEsc(c.title)}</h4>
                <div><span class="wg-badge ${badgeCls}">${wgEsc(c.badge)}</span>${loggedBadge}</div>
              </div>
              ${actionBtns}
            </div>
            ${hasSubsteps
              ? substepsHtml
              : `${artHtml}
                 <ul class="wg-cues">${(c.cues || []).map(x => `<li>${wgEsc(x)}</li>`).join('')}</ul>`}
            ${chipsHtml}
            ${stoicHtml}
          </div>
          <div class="wg-card-foot">
            ${subProgHtml}
            ${timersHtml}
          </div>
        </article>`;
    }).join('');

    // Auto-retry any exercise illustration if a transient network hiccup drops it
    grid.querySelectorAll('img').forEach(img => {
      img.addEventListener('error', () => {
        const tries = parseInt(img.dataset.retry || '0', 10);
        if (tries >= 2) return;
        img.dataset.retry = String(tries + 1);
        const base = img.getAttribute('src').split('?')[0];
        setTimeout(() => { img.src = `${base}?r=${tries + 1}`; }, 500 * (tries + 1));
      });
    });

    // Bind card handlers
    grid.querySelectorAll('[data-wg-check]').forEach(btn => {
      btn.addEventListener('click', () => {
        const num = parseInt(btn.dataset.wgCheck, 10);
        const cur = getDayState(day.date);
        cur[`card_${num}`] = !cur[`card_${num}`];
        setDayState(day.date, cur);
        renderView();
      });
    });

    grid.querySelectorAll('[data-wg-set]').forEach(btn => {
      btn.addEventListener('click', () => {
        const [num, sIdx, total] = btn.dataset.wgSet.split(':').map(Number);
        const cur = getDayState(day.date);
        const k = `set_${num}_${sIdx}`;
        cur[k] = !cur[k];
        let all = true;
        for (let i = 0; i < total; i++) if (!cur[`set_${num}_${i}`]) all = false;
        if (all) cur[`card_${num}`] = true;
        setDayState(day.date, cur);
        renderView();
      });
    });

    grid.querySelectorAll('[data-wg-subcheck]').forEach(btn => {
      btn.addEventListener('click', () => {
        const [num, subIdx, bIdx, btnTotal, subTotal] = btn.dataset.wgSubcheck.split(':').map(Number);
        const cur = getDayState(day.date);
        const k = `sub_${num}_${subIdx}_${bIdx}`;
        cur[k] = !cur[k];
        const card = day.cards.find(x => x.num === num);
        if (card && Array.isArray(card.substeps)) {
          const allDone = card.substeps.every((sub, sI) => {
            const cnt = (sub.checks && sub.checks.length) ? sub.checks.length : 1;
            for (let j = 0; j < cnt; j++) {
              if (!cur[`sub_${num}_${sI}_${j}`]) return false;
            }
            return true;
          });
          cur[`card_${num}`] = allDone;
        }
        setDayState(day.date, cur);
        renderView();
      });
    });

    grid.querySelectorAll('[data-wg-subtimer]').forEach(btn => {
      btn.addEventListener('click', () => {
        const [cIdx, subIdx, tIdx] = btn.dataset.wgSubtimer.split(':').map(Number);
        const card = day.cards[cIdx];
        const sub = card && card.substeps && card.substeps[subIdx];
        const t = sub && sub.timers && sub.timers[tIdx];
        if (t) wgStartPreset(t.sec, `${sub.title} — ${t.label}`, t.sub || '');
      });
    });

    grid.querySelectorAll('[data-wg-timer]').forEach(btn => {
      btn.addEventListener('click', () => {
        const [cIdx, tIdx] = btn.dataset.wgTimer.split(':').map(Number);
        const card = day.cards[cIdx];
        const t = card && card.timers && card.timers[tIdx];
        if (t) wgStartPreset(t.sec, `${card.title} — ${t.label}`, t.sub || '');
      });
    });

    grid.querySelectorAll('[data-wg-log]').forEach(btn => {
      btn.addEventListener('click', () => {
        const card = day.cards[parseInt(btn.dataset.wgLog, 10)];
        if (card) logCardToLifeline(day.date, card.raw_activity, card.duration_min, card.planned_id, false);
      });
    });

    grid.querySelectorAll('[data-wg-edit]').forEach(btn => {
      btn.addEventListener('click', () => {
        const card = day.cards[parseInt(btn.dataset.wgEdit, 10)];
        if (card) logCardToLifeline(day.date, card.raw_activity, card.duration_min, card.planned_id, true);
      });
    });

    grid.querySelectorAll('[data-wg-open-lb]').forEach(el => {
      el.addEventListener('click', (e) => {
        if (e.target && e.target.closest('button')) return;
        const idx = parseInt(el.dataset.wgOpenLb, 10);
        if (!Number.isNaN(idx)) openLightbox(idx);
      });
    });

    const breathBtn = document.getElementById('wgBreathBtn');
    if (breathBtn) breathBtn.addEventListener('click', wgToggleBreath);

    const stoicBtn = document.getElementById('wgNextStoic');
    if (stoicBtn) stoicBtn.addEventListener('click', () => {
      wgStoicOffset = (wgStoicOffset + 1) % STOIC_PROMPTS.length;
      renderView();
    });

    if (wgLbIndex >= 0) renderLightbox();
  }

  function ensureLightbox() {
    let el = document.getElementById('wgLightbox');
    if (!el) {
      el = document.createElement('div');
      el.id = 'wgLightbox';
      el.className = 'wg-lb hidden';
      el.setAttribute('role', 'dialog');
      el.setAttribute('aria-modal', 'true');
      el.innerHTML = `<div class="wg-lb-panel" id="wgLbPanel"></div>`;
      el.addEventListener('click', (e) => {
        if (e.target === el) closeLightbox();
      });
      document.body.appendChild(el);
    }
    if (!wgLbKeyBound) {
      wgLbKeyBound = true;
      document.addEventListener('keydown', (e) => {
        if (wgLbIndex < 0) return;
        const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : '';
        if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
        if (e.key === 'Escape') {
          e.preventDefault();
          closeLightbox();
        } else if (e.key === 'ArrowRight') {
          e.preventDefault();
          stepLightbox(1);
        } else if (e.key === 'ArrowLeft') {
          e.preventDefault();
          stepLightbox(-1);
        } else if (e.key === ' ') {
          e.preventDefault();
          wgToggleTimer();
        }
      });
    }
    return el;
  }

  function openLightbox(idx) {
    if (!wgLbItems.length) return;
    ensureLightbox();
    wgLbIndex = Math.max(0, Math.min(idx, wgLbItems.length - 1));
    document.getElementById('wgLightbox').classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    renderLightbox();
  }

  function closeLightbox() {
    wgLbIndex = -1;
    const el = document.getElementById('wgLightbox');
    if (el) el.classList.add('hidden');
    document.body.style.overflow = '';
  }

  function stepLightbox(delta) {
    if (wgLbIndex < 0 || !wgLbItems.length) return;
    const next = wgLbIndex + delta;
    if (next < 0 || next >= wgLbItems.length) return;
    wgLbIndex = next;
    renderLightbox();
  }

  function renderLightbox() {
    const panel = document.getElementById('wgLbPanel');
    if (!panel || wgLbIndex < 0 || !wgLbItems.length) return;
    if (wgLbIndex >= wgLbItems.length) wgLbIndex = wgLbItems.length - 1;
    const item = wgLbItems[wgLbIndex];
    const st = getDayState(item.date);
    const badgeCls = item.badgeTone === 'calm' ? 'wg-badge-calm' : 'wg-badge-work';
    const hasPrev = wgLbIndex > 0;
    const hasNext = wgLbIndex < wgLbItems.length - 1;

    let checksHtml = '';
    if (item.kind === 'sub') {
      checksHtml = item.checks.map((lbl, bIdx) => {
        const bDone = Boolean(item.logged || st[`sub_${item.cardNum}_${item.subIdx}_${bIdx}`]);
        return `<button class="wg-btn ${bDone ? 'wg-btn-ok' : ''}" data-lb-subcheck="${bIdx}">${bDone ? '✓ ' : ''}${wgEsc(lbl)}</button>`;
      }).join('');
    } else if (item.sets && item.sets.length) {
      checksHtml = item.sets.map((sLbl, sIdx) => {
        const sDone = Boolean(item.logged || st[`set_${item.cardNum}_${sIdx}`]);
        return `<button class="wg-btn ${sDone ? 'wg-btn-ok' : ''}" data-lb-set="${sIdx}">${sDone ? '✓ ' : ''}${wgEsc(sLbl)}</button>`;
      }).join('');
    } else if (item.groupMember) {
      const cDone = Boolean(item.logged || st[`card_${item.cardNum}`]);
      checksHtml = `<button class="wg-btn ${cDone ? 'wg-btn-ok' : ''}" data-lb-cardcheck="1">${cDone ? '✓ Done' : 'Done'}</button>`;
    }

    const logBtnHtml = (item.kind === 'card' && !item.groupMember)
      ? (item.logged
          ? `<span class="wg-badge wg-badge-logged" style="margin:0; font-size:0.95rem;">✓ Logged</span>`
          : `<button class="wg-btn wg-btn-ok" id="wgLbLogBtn">✓ Log Exercise</button>`)
      : (item.logged ? `<span class="wg-badge wg-badge-logged" style="margin:0; font-size:0.95rem;">✓ Logged</span>` : '');

    const presetsHtml = (item.timers || []).map((t, tIdx) => `
      <button class="wg-btn wg-btn-primary" data-lb-timer="${tIdx}">⏱ ${wgEsc(t.label)}</button>
    `).join('');

    const stoicBlock = item.isMeditation && item.stoicText
      ? `<div class="wg-lb-stoic"><strong>Stoic intention:</strong> ${wgEsc(item.stoicText)}</div>`
      : '';

    const lbArtHtml = item.icon
      ? `<div class="wg-lb-art"><img class="wg-lb-img" src="${wgImgUrl(item.icon)}" alt="${wgEsc(item.title)}"></div>`
      : `<div class="wg-lb-art wg-art-textonly"><div class="wg-art-textonly-title" style="font-size:1.4rem;">${wgEsc(item.title)}</div><div class="wg-art-textonly-sub" style="font-size:1rem;">Custom exercise — follow the form cues and timer below</div></div>`;

    panel.innerHTML = `
      <div class="wg-lb-head">
        <div class="wg-lb-head-left">
          <div class="wg-lb-kicker">Step ${wgLbIndex + 1} of ${wgLbItems.length} • ${wgEsc(item.groupTitle)}</div>
          <div class="wg-lb-title-row">
            <h3 class="wg-lb-title">${wgEsc(item.title)}</h3>
            <span class="wg-badge ${badgeCls} wg-lb-badge">${wgEsc(item.badge)}</span>
          </div>
        </div>
        <div class="wg-btn-group">
          ${logBtnHtml}
          <button class="wg-btn" id="wgLbClose" title="Close (Esc)">✕ Close</button>
        </div>
      </div>

      <div class="wg-lb-stage">
        <button class="wg-lb-arrow" id="wgLbPrev" ${hasPrev ? '' : 'disabled'} aria-label="Previous exercise" title="Previous (←)">‹</button>
        ${lbArtHtml}
        <button class="wg-lb-arrow" id="wgLbNext" ${hasNext ? '' : 'disabled'} aria-label="Next exercise" title="Next (→)">›</button>
      </div>

      <ul class="wg-lb-cues">${(item.cues || []).map(x => `<li>${wgEsc(x)}</li>`).join('')}</ul>
      ${stoicBlock}

      <div class="wg-lb-foot">
        <div class="wg-btn-group">
          ${checksHtml}
          ${presetsHtml}
        </div>
        <div class="wg-lb-timer">
          <div id="wgLbDigits" class="wg-lb-digits">${fmtTime(timerSec)}</div>
          <button class="wg-btn wg-btn-sm wg-btn-primary" id="wgLbToggle">${timerHandle ? 'Pause' : 'Start'}</button>
          <button class="wg-btn wg-btn-sm" id="wgLbPlus">+15s</button>
          <button class="wg-btn wg-btn-sm" id="wgLbReset">Reset</button>
        </div>
      </div>
      <div class="wg-lb-keys">← / → Arrow keys to scroll through workout • Space to Start / Pause timer • Esc to close</div>
    `;

    document.getElementById('wgLbClose').addEventListener('click', closeLightbox);
    document.getElementById('wgLbPrev').addEventListener('click', () => stepLightbox(-1));
    document.getElementById('wgLbNext').addEventListener('click', () => stepLightbox(1));
    document.getElementById('wgLbToggle').addEventListener('click', wgToggleTimer);
    document.getElementById('wgLbPlus').addEventListener('click', () => wgAddTimer(15));
    document.getElementById('wgLbReset').addEventListener('click', wgResetTimer);

    const logBtn = document.getElementById('wgLbLogBtn');
    if (logBtn) {
      logBtn.addEventListener('click', () => {
        logCardToLifeline(item.date, item.rawActivity, item.durationMin, item.plannedId, false);
      });
    }

    panel.querySelectorAll('[data-lb-timer]').forEach(btn => {
      btn.addEventListener('click', () => {
        const t = item.timers[parseInt(btn.dataset.lbTimer, 10)];
        if (t) wgStartPreset(t.sec, `${item.title} — ${t.label}`, t.sub || '');
      });
    });

    panel.querySelectorAll('[data-lb-subcheck]').forEach(btn => {
      btn.addEventListener('click', () => {
        const bIdx = parseInt(btn.dataset.lbSubcheck, 10);
        const cur = getDayState(item.date);
        const k = `sub_${item.cardNum}_${item.subIdx}_${bIdx}`;
        cur[k] = !cur[k];
        const day = wgWeekData && wgWeekData.days.find(d => d.date === item.date);
        const card = day && day.cards.find(x => x.num === item.cardNum);
        if (card && Array.isArray(card.substeps)) {
          cur[`card_${item.cardNum}`] = card.substeps.every((sub, sI) => {
            const cnt = (sub.checks && sub.checks.length) ? sub.checks.length : 1;
            for (let j = 0; j < cnt; j++) if (!cur[`sub_${item.cardNum}_${sI}_${j}`]) return false;
            return true;
          });
        }
        setDayState(item.date, cur);
        renderView();
      });
    });

    panel.querySelectorAll('[data-lb-set]').forEach(btn => {
      btn.addEventListener('click', () => {
        const sIdx = parseInt(btn.dataset.lbSet, 10);
        const cur = getDayState(item.date);
        const k = `set_${item.cardNum}_${sIdx}`;
        cur[k] = !cur[k];
        let all = true;
        for (let i = 0; i < item.sets.length; i++) if (!cur[`set_${item.cardNum}_${i}`]) all = false;
        if (all) cur[`card_${item.cardNum}`] = true;
        setDayState(item.date, cur);
        renderView();
      });
    });

    panel.querySelectorAll('[data-lb-cardcheck]').forEach(btn => {
      btn.addEventListener('click', () => {
        const cur = getDayState(item.date);
        cur[`card_${item.cardNum}`] = !cur[`card_${item.cardNum}`];
        setDayState(item.date, cur);
        renderView();
      });
    });

    syncTimerDom();
  }

  window.renderVisualGuide = async function (startIso) {
    ensureShell();
    if (typeof currentPerson === 'undefined' || !currentPerson) return;
    const todayStr = (typeof localDateStr === 'function') ? localDateStr() : new Date().toISOString().slice(0, 10);
    const qs = new URLSearchParams({ person: currentPerson, client_date: todayStr });
    if (startIso) qs.set('start', startIso);
    try {
      wgWeekData = await api(`/api/workout-guide/week?${qs.toString()}`);
      const todayDay = wgWeekData.days.find(d => d.is_today);
      if (!wgSelectedDate || !wgWeekData.days.some(d => d.date === wgSelectedDate)) {
        wgSelectedDate = todayDay ? todayDay.date : wgWeekData.days[0].date;
      }
      renderView();
    } catch (err) {
      const g = document.getElementById('wgCardsGrid');
      if (g) g.innerHTML = `<div class="wg-box">Could not load visual workout guide.</div>`;
    }
  };
})();
