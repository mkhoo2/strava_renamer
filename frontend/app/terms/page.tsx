import Link from "next/link";

export default function TermsPage() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-16 text-slate-200">
      <Link href="/" className="text-sm text-orange-300 hover:text-orange-200">
        ← Back to home
      </Link>
      <h1 className="mt-6 text-4xl font-bold text-white">Terms</h1>
      <div className="mt-8 space-y-5 text-base leading-7 text-slate-300">
        <p>
          This service is an independent application that uses Strava OAuth to authorize account access. It is
          not operated by Strava and may be used only with a valid Strava account and a compatible browser.
        </p>
        <p>
          The service changes activity titles after verifying the connected account and the required permission
          scopes. Manual changes made by the athlete remain the athlete&apos;s responsibility and may be overwritten
          only in accordance with the service&apos;s policy.
        </p>
        <p>
          By continuing with authorization, the athlete confirms that they understand the requested permissions,
          the connection lifecycle, and the fact that updates are handled by the backend after a valid OAuth flow.
        </p>
      </div>
    </main>
  );
}
