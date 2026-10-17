"use client";

/**
 * Feature flag client. Mirrors the backend registry (GET /api/platform/features):
 * one codebase serves Lite / Pro / Enterprise, and the UI hides anything the
 * active tier does not include. Fails open — if the endpoint is unreachable
 * (old backend, network), every feature is treated as enabled so the product
 * never locks itself out.
 */

import { createContext, useContext, useEffect, useState } from "react";

import { api } from "@/lib/api";

export interface FeatureInfo {
  name: string;
  description: string;
  tier: "lite" | "pro" | "enterprise";
  channel: "ga" | "internal_beta" | "experimental";
  enabled: boolean;
}

export interface FeatureSnapshot {
  tier: string;
  tiers: string[];
  channels: string[];
  features: Record<string, FeatureInfo>;
}

interface FeaturesContextValue {
  snapshot: FeatureSnapshot | null;
  loaded: boolean;
  isEnabled: (key: string) => boolean;
  refresh: () => Promise<void>;
}

const FeaturesContext = createContext<FeaturesContextValue>({
  snapshot: null,
  loaded: false,
  isEnabled: () => true,
  refresh: async () => {},
});

export function FeaturesProvider({ children }: { children: React.ReactNode }) {
  const [snapshot, setSnapshot] = useState<FeatureSnapshot | null>(null);
  const [loaded, setLoaded] = useState(false);

  const refresh = async () => {
    try {
      const snap = await api.get<FeatureSnapshot>("/api/platform/features");
      setSnapshot(snap);
    } catch {
      setSnapshot(null); // fail open
    } finally {
      setLoaded(true);
    }
  };

  useEffect(() => {
    refresh();
  }, []);

  const isEnabled = (key: string) => {
    if (!snapshot) return true;
    const f = snapshot.features[key];
    return f ? f.enabled : true; // unknown keys never hide UI
  };

  return (
    <FeaturesContext.Provider value={{ snapshot, loaded, isEnabled, refresh }}>
      {children}
    </FeaturesContext.Provider>
  );
}

export function useFeatures() {
  return useContext(FeaturesContext);
}

export function useFeature(key: string): boolean {
  return useContext(FeaturesContext).isEnabled(key);
}

/** Renders children only when the feature is enabled for the active tier. */
export function FeatureGate({
  feature,
  fallback = null,
  children,
}: {
  feature: string;
  fallback?: React.ReactNode;
  children: React.ReactNode;
}) {
  const enabled = useFeature(feature);
  return <>{enabled ? children : fallback}</>;
}
