"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";

function CallbackContent() {
  const searchParams = useSearchParams();
  const result = searchParams.get("result") ?? "unknown";
  const athleteId = searchParams.get("athlete_id");
  const [sessionState, setSessionState] = useState<"saving" | "ready" | "failed">("saving");

  useEffect(() => {
    let active = true;
    const sessionToken = new URLSearchParams(window.location.hash.slice(1)).get("session");
    if (!sessionToken) {
      setSessionState("ready");
      return () => {
        active = false;
      };
    }

    async function saveSession() {
      try {
        const response = await fetch("/api/strava/session", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token: sessionToken }),
        });
        if (!response.ok) {
          throw new Error(`Could not save the Strava session (HTTP ${response.status}).`);
        }

        window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}`);
        if (active) {
          setSessionState("ready");
        }
      } catch {
        if (active) {
          setSessionState("failed");
        }
      }
    }

    void saveSession();

    return () => {
      active = false;
    };
  }, []);

  const resultMap: Record<string, { title: string; detail: string }> = {
    connected: {
      title: "Connection successful",
      detail: "Your Strava account is linked and the service is ready to process eligible activities.",
    },
    missing_permissions: {
      title: "Missing required permissions",
      detail: "The connection was saved, but one or more required Strava permissions were not granted. Reconnect to continue.",
    },
    denied: {
      title: "Authorization denied",
      detail: "Strava authorization was cancelled or denied. No access token was exchanged.",
    },
    invalid_state: {
      title: "Invalid or expired session",
      detail: "The OAuth session timed out or the callback state was invalid. Please reconnect.",
    },
    already_linked: {
      title: "Account already linked",
      detail: "This athlete is already connected to the service and the existing connection was preserved.",
    },
    backend_error: {
      title: "Temporary backend issue",
      detail: "The backend could not complete the connection flow. Please try again in a moment.",
    },
  };

  const state = resultMap[result] ?? {
    title: "Connection status",
    detail: "The current connection state could not be determined from the callback.",
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl items-center justify-center px-6 py-20">
      <div className="w-full rounded-3xl border border-slate-700 bg-slate-900/80 p-8 shadow-xl">
        <p className="text-sm uppercase tracking-[0.18em] text-orange-300">Connection result</p>
        <h1 className="mt-4 text-3xl font-bold text-white">{state.title}</h1>
        <p className="mt-4 text-slate-300">{state.detail}</p>
        {athleteId ? <p className="mt-2 text-sm text-slate-400">Athlete ID: {athleteId}</p> : null}
        {sessionState === "saving" ? (
          <p className="mt-4 text-sm text-slate-300" role="status">Preparing your browser session…</p>
        ) : null}
        {sessionState === "failed" ? (
          <p className="mt-4 text-sm text-red-300" role="alert">
            Could not save your browser session. Please reconnect before checking your status.
          </p>
        ) : null}
        <div className="mt-8 flex flex-wrap gap-4">
          <Link
            href="/"
            aria-disabled={sessionState === "saving"}
            onClick={(event) => {
              if (sessionState === "saving") {
                event.preventDefault();
              }
            }}
            className="rounded-full bg-orange-500 px-5 py-3 text-sm font-semibold text-slate-950 hover:bg-orange-400 aria-disabled:cursor-wait aria-disabled:opacity-60"
          >
            Return home
          </Link>
          <Link href="/dashboard" className="rounded-full border border-slate-600 px-5 py-3 text-sm font-semibold text-slate-100 hover:border-slate-500">
            Open dashboard
          </Link>
        </div>
      </div>
    </main>
  );
}

export default function CallbackPage() {
  return (
    <Suspense fallback={<div className="flex min-h-screen items-center justify-center text-slate-200">Loading connection result…</div>}>
      <CallbackContent />
    </Suspense>
  );
}
