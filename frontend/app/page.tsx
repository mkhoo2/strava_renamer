import Link from "next/link";
import { Suspense } from "react";
import { cookies } from "next/headers";
import { connection } from "next/server";

const steps = [
  "Connect your Strava account.",
  "Upload activities as usual.",
  "Let the service generate and apply activity titles automatically.",
];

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

function getBackendBaseUrl(): URL {
  const backendBaseUrl = process.env.BACKEND_BASE_URL;
  if (!backendBaseUrl) {
    throw new Error("BACKEND_BASE_URL must be set to the backend origin.");
  }

  let backendUrl: URL;
  try {
    backendUrl = new URL(backendBaseUrl);
  } catch {
    throw new Error("BACKEND_BASE_URL must be an absolute HTTP or HTTPS URL.");
  }
  if (backendUrl.protocol !== "http:" && backendUrl.protocol !== "https:") {
    throw new Error("BACKEND_BASE_URL must use HTTP or HTTPS.");
  }

  return backendUrl;
}

async function StravaConnectButton() {
  await connection();
  const stravaConnectUrl = new URL("/api/v1/strava/connect", getBackendBaseUrl()).toString();

  return (
    <a
      href={stravaConnectUrl}
      className="inline-flex h-12 items-center justify-center rounded-full bg-[#fc4c02] px-6 text-sm font-bold text-white transition hover:bg-[#e34402]"
    >
      Connect with Strava
    </a>
  );
}

async function ConnectionStatus() {
  await connection();
  const sessionToken = (await cookies()).get("strava_user_session")?.value;
  if (!sessionToken) {
    return <p className="text-2xl font-bold text-white">Not connected</p>;
  }

  const response = await fetch(new URL("/api/v1/strava/status", getBackendBaseUrl()), {
    headers: { Authorization: `Bearer ${sessionToken}` },
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Could not load Strava connection status (HTTP ${response.status}).`);
  }

  const payload: unknown = await response.json();
  if (!isConnectionStatusResponse(payload)) {
    throw new Error("The backend returned an invalid Strava connection status.");
  }

  const label = payload.connected
    ? "Connected"
    : payload.status === "connected" && payload.missing_scopes.length > 0
      ? "Missing permissions"
      : "Not connected";

  return <p className="text-2xl font-bold text-white">{label}</p>;
}

export default function Home() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6 lg:px-10">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-orange-500 font-bold text-slate-950">
            S
          </div>
          <div>
            <div className="text-lg font-semibold tracking-tight">Strava Renamer</div>
            <div className="text-xs text-slate-400">Independent Strava app</div>
          </div>
        </div>
        <nav className="hidden items-center gap-6 text-sm text-slate-300 md:flex">
          <Link href="/privacy">Privacy</Link>
          <Link href="/terms">Terms</Link>
        </nav>
      </header>

      <main className="mx-auto max-w-7xl px-6 pb-16 pt-10 lg:px-10">
        <section className="grid items-center gap-12 lg:grid-cols-[1.2fr_0.8fr]">
          <div>
            <div className="mb-6 inline-flex rounded-full border border-orange-500/30 bg-orange-500/10 px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-orange-200">
              Activity automation
            </div>
            <h1 className="max-w-xl text-4xl font-black tracking-tight text-white sm:text-5xl lg:text-6xl">
              Your activities. Better titles. Automatically.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-slate-300">
              Strava Renamer connects to your Strava account, verifies the required permissions, and
              applies a consistent naming pattern to your new activities without requiring a separate
              account or password.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Suspense
                fallback={
                  <span className="text-sm text-slate-300" role="status">
                    Loading Strava connect button…
                  </span>
                }
              >
                <StravaConnectButton />
              </Suspense>
            </div>
            <p className="mt-4 text-sm text-slate-400">
              Used through Strava OAuth. Independent app, not operated by Strava.
            </p>
            <div className="mt-8">
              <p className="mb-3 text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">
                Find me elsewhere
              </p>
              <div className="flex flex-wrap gap-3">
                <a
                  href="https://www.strava.com/athletes/63058628"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-12 items-center rounded-xl border border-orange-500/30 bg-orange-500/10 px-4 text-sm font-semibold text-orange-200 transition hover:border-orange-400/60 hover:bg-orange-500/20"
                >
                  My Strava profile
                </a>
                <a
                  href="https://my-vanity-rho.vercel.app/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-12 items-center rounded-xl border border-slate-700 bg-slate-900 px-4 text-sm font-semibold text-slate-200 transition hover:border-slate-500 hover:bg-slate-800"
                >
                  About Me
                </a>
              </div>
            </div>
          </div>

          <div className="rounded-3xl border border-slate-700 bg-slate-900/70 p-6 shadow-2xl shadow-orange-500/10 backdrop-blur">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-400">Connection status</p>
                <Suspense fallback={<p className="text-sm text-slate-300" role="status">Checking connection…</p>}>
                  <ConnectionStatus />
                </Suspense>
              </div>
              <div className="rounded-full border border-slate-700 bg-slate-800 px-3 py-1 text-xs text-slate-300">
                OAuth only
              </div>
            </div>
            <div className="space-y-4">
              <div className="rounded-2xl border border-slate-700 bg-slate-800/80 p-4">
                <p className="text-xs uppercase tracking-[0.18em] text-slate-400">Required permissions</p>
                <ul className="mt-3 space-y-2 text-sm text-slate-200">
                  <li>• Activity read</li>
                  <li>• Activity write</li>
                </ul>
              </div>
              <div className="rounded-2xl border border-slate-700 bg-slate-800/80 p-4">
                <p className="text-xs uppercase tracking-[0.18em] text-slate-400">How it works</p>
                <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm text-slate-200">
                  {steps.map((step) => (
                    <li key={step}>{step}</li>
                  ))}
                </ol>
              </div>
            </div>
          </div>
        </section>

        <section className="mt-20 rounded-3xl border border-slate-800 bg-slate-900/60 p-8">
          <div className="grid gap-8 md:grid-cols-3">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.18em] text-orange-300">Permissions</p>
              <h2 className="mt-4 text-2xl font-bold text-white">Why activity access is needed</h2>
            </div>
            <div className="md:col-span-2 text-slate-300">
              We request the minimum Strava scopes required to read the relevant activity data and update the
              title after generation. The backend keeps credentials server-side, stores only the encrypted
              OAuth tokens, and never exposes raw access tokens to the browser.
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-800 bg-slate-950/60">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-6 py-8 text-sm text-slate-400 md:flex-row md:items-center md:justify-between lg:px-10">
          <div className="flex gap-6">
            <Link href="/privacy">Privacy policy</Link>
            <Link href="/terms">Terms</Link>
          </div>
          <p>Independent application. Strava is the authorization provider and brand owner.</p>
        </div>
      </footer>
    </div>
  );
}
