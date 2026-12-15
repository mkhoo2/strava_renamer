"use client";

import { useEffect, useState } from "react";

type ConnectionStatusResponse = {
  connected: boolean;
  status: string;
  missing_scopes: string[];
};

function isConnectionStatusResponse(value: unknown): value is ConnectionStatusResponse {
  return (
    typeof value === "object" &&
    value !== null &&
    "connected" in value &&
    typeof value.connected === "boolean" &&
    "status" in value &&
    typeof value.status === "string" &&
    "missing_scopes" in value &&
    Array.isArray(value.missing_scopes)
  );
}

export default function ConnectionStatus({ backendBaseUrl }: { backendBaseUrl: string }) {
  const [label, setLabel] = useState("Checking connection…");

  useEffect(() => {
    let active = true;

    async function loadStatus() {
      try {
        const statusUrl = new URL("/api/v1/strava/status", backendBaseUrl);
        const response = await fetch(statusUrl, {
          cache: "no-store",
          credentials: "include",
        });
        if (!response.ok) {
          throw new Error(`Could not load Strava connection status (HTTP ${response.status}).`);
        }

        const payload: unknown = await response.json();
        if (!isConnectionStatusResponse(payload)) {
          throw new Error("The backend returned an invalid Strava connection status.");
        }

        if (active) {
          setLabel(
            payload.connected
              ? "Connected"
              : payload.status === "connected" && payload.missing_scopes.length > 0
                ? "Missing permissions"
                : "Not connected",
          );
        }
      } catch (error) {
        if (active) {
          setLabel(error instanceof Error ? error.message : "Could not check connection");
        }
      }
    }

    void loadStatus();

    return () => {
      active = false;
    };
  }, [backendBaseUrl]);

  return <p className="text-2xl font-bold text-white" role="status">{label}</p>;
}
