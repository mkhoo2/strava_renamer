import Link from "next/link";

export default function PrivacyPage() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-16 text-slate-200">
      <Link href="/" className="text-sm text-orange-300 hover:text-orange-200">
        ← Back to home
      </Link>
      <h1 className="mt-6 text-4xl font-bold text-white">Privacy policy</h1>
      <div className="mt-8 space-y-5 text-base leading-7 text-slate-300">
        <p>
          Strava Renamer uses Strava OAuth to authorize access to the minimum activity scopes required to read
          and update activity titles for connected athletes.
        </p>
        <p>
          The backend stores encrypted token material and the granted permissions in a server-side database.
          These credentials are used only for the connected Strava account and are never exposed to the browser.
        </p>
        <p>
          When a connection is disconnected, the app stores the deauthorized state and revokes or clears the
          stored credentials where supported. Logs are kept minimal and do not include raw OAuth tokens.
        </p>
      </div>
    </main>
  );
}
