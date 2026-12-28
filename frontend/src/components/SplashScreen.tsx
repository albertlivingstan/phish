import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

interface SplashScreenProps {
  onComplete: () => void;
}

export const SplashScreen: React.FC<SplashScreenProps> = ({ onComplete }) => {
  const [progress, setProgress] = useState(0);
  const [visible, setVisible] = useState(true);

  useEffect(() => {
    const start = performance.now();
    const duration = 1450;
    let raf = 0;

    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setProgress(Math.round(eased * 100));
      if (t < 1) {
        raf = requestAnimationFrame(tick);
      } else {
        setTimeout(() => {
          setVisible(false);
          setTimeout(onComplete, 450);
        }, 180);
      }
    };

    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [onComplete]);

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          initial={{ opacity: 1 }}
          exit={{ y: '-100%', opacity: 0.95 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="fixed inset-0 z-50 bg-[#09090b] flex flex-col items-center justify-center px-6 overflow-hidden select-none"
        >
          {/* Subtle ambient radial glow */}
          <motion.div
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.9, ease: 'easeOut' }}
            className="absolute w-[520px] h-[520px] rounded-full bg-indigo-600/10 blur-[120px] pointer-events-none"
          />

          <div className="relative z-10 flex flex-col items-center text-center max-w-md w-full space-y-6">
            {/* Animated geometric shield mark */}
            <div className="relative h-16 w-16 flex items-center justify-center">
              <svg viewBox="0 0 64 64" className="h-16 w-16" fill="none">
                <motion.path
                  d="M32 6L10 15V30C10 44.5 19.4 56.2 32 59C44.6 56.2 54 44.5 54 30V15L32 6Z"
                  stroke="#6366f1"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  initial={{ pathLength: 0, opacity: 0 }}
                  animate={{ pathLength: 1, opacity: 1 }}
                  transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
                />
                <motion.path
                  d="M23 32.5L29 38.5L41.5 26"
                  stroke="#34d399"
                  strokeWidth="2.75"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  initial={{ pathLength: 0, opacity: 0 }}
                  animate={{ pathLength: 1, opacity: 1 }}
                  transition={{ delay: 0.45, duration: 0.55, ease: 'easeOut' }}
                />
              </svg>
            </div>

            {/* Brand typography reveal */}
            <div className="space-y-1.5 overflow-hidden">
              <motion.h1
                initial={{ y: 24, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ delay: 0.15, duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
                className="text-3xl font-semibold tracking-tight text-white"
              >
                PhishGuard AI
              </motion.h1>
              <motion.p
                initial={{ y: 16, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ delay: 0.28, duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
                className="text-xs uppercase tracking-[0.22em] text-zinc-400"
              >
                Explainable Hybrid Threat Intelligence
              </motion.p>
            </div>

            {/* Progress bar & percentage */}
            <div className="w-64 space-y-2 pt-2">
              <div className="h-[2px] w-full bg-zinc-800 rounded-full overflow-hidden">
                <motion.div
                  className="h-full bg-gradient-to-r from-indigo-500 to-emerald-400"
                  style={{ width: `${progress}%` }}
                />
              </div>
              <div className="flex items-center justify-between text-[11px] font-mono text-zinc-500">
                <span>INITIALIZING_MODELS</span>
                <span className="text-zinc-300">{progress}%</span>
              </div>
            </div>

            <button
              type="button"
              onClick={() => {
                setVisible(false);
                setTimeout(onComplete, 350);
              }}
              className="text-[11px] text-zinc-500 hover:text-zinc-300 transition-colors pt-2"
            >
              Skip intro →
            </button>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
};
