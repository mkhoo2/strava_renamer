import Link from "next/link";

export default function DashboardPage() {
  return (
    <main className="mx-auto max-w-4xl px-6 py-16">
      <div className="rounded-3xl border border-slate-700 bg-slate-900/80 p-8 shadow-xl">
        <div className="flex items-center justify-between gap-6">
          <div>
            <p className="text-sm uppercase tracking-[0.18em] text-orange-300">Dashboard</p>
            <h1 className="mt-3 text-3xl font-bold text-white">Connection overview</h1>
          </div>
          <Link href="/" className="rounded-full border border-slate-600 px-4 py-2 text-sm text-slate-100 hover:border-slate-500">
            Home
          </Link>
        </div>

        <div className="mt-8 grid gap-4 md:grid-cols-2">
          <div className="rounded-2xl border border-slate-700 bg-slate-800/80 p-5">
            <p className="text-sm text-slate-400">Connection status</p>
            <p className="mt-2 text-xl font-semibold text-white">Connected</p>
          </div>
          <div className="rounded-2xl border border-slate-700 bg-slate-800/80 p-5">
            <p className="text-sm text-slate-400">Processing</p>
            <p className="mt-2 text-xl font-semibold text-white">Enabled</p>
          </div>
          <div className="rounded-2xl border border-slate-700 bg-slate-800/80 p-5">
            <p className="text-sm text-slate-400">Required permissions</p>
            <p className="mt-2 text-xl font-semibold text-white">activity:read, activity:write</p>
          </div>
          <div className="rounded-2xl border border-slate-700 bg-slate-800/80 p-5">
            <p className="text-sm text-slate-400">Athlete</p>
            <p className="mt-2 text-xl font-semibold text-white">Connected athlete</p>
          </div>
        </div>

        <div className="mt-8 flex flex-wrap gap-4">
          <button className="rounded-full bg-orange-500 px-5 py-3 text-sm font-semibold text-slate-950 hover:bg-orange-400">
            Disconnect
          </button>
          <Link href="/privacy" className="rounded-full border border-slate-600 px-5 py-3 text-sm font-semibold text-slate-100 hover:border-slate-500">
            Privacy
          </Link>
        </div>
      </div>
    </main>
  );
}
