// Landing page: explains the problem and features, links to sign up / log in.
import Link from "next/link";

const features = [
  ["🔧", "Complaints that don't get lost", "Residents report issues in English or Roman Urdu. The agent logs them, checks the bylaws and assigns the right technician."],
  ["💰", "Dues tracking + reminders", "See who has paid, who hasn't, and send reminders by email or WhatsApp — only after the committee approves."],
  ["📖", "Answers from your own documents", "Ask about bylaws or past meeting decisions and get answers with page-level citations, never guesses."],
  ["🏢", "Private per building", "Every building's data is isolated with database Row Level Security."],
];

export default function Landing() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col px-6">
      <header className="flex items-center justify-between py-6">
        <span className="text-xl font-bold text-emerald-700">SocietyDesk</span>
        <nav className="flex gap-2">
          <Link href="/login" className="btn-secondary">Log in</Link>
          <Link href="/signup" className="btn">Sign up</Link>
        </nav>
      </header>

      <section className="py-16 text-center">
        <h1 className="mx-auto max-w-3xl text-4xl font-bold leading-tight sm:text-5xl">
          An AI assistant for your apartment building committee
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-lg text-slate-600">
          Committees in Karachi lose track of complaints, unpaid maintenance and past decisions.
          SocietyDesk gives every building an AI agent that logs and assigns complaints, tracks dues,
          sends reminders, and answers questions from your own bylaws and meeting minutes, with sources.
        </p>
        <div className="mt-8 flex justify-center gap-3">
          <Link href="/signup" className="btn">Create your building</Link>
          <Link href="/login" className="btn-secondary">I have an account</Link>
        </div>
      </section>

      <section className="grid gap-4 pb-16 sm:grid-cols-2">
        {features.map(([icon, title, text]) => (
          <div key={title} className="card">
            <div className="text-2xl">{icon}</div>
            <h3 className="mt-2 font-semibold">{title}</h3>
            <p className="mt-1 text-sm text-slate-600">{text}</p>
          </div>
        ))}
      </section>
    </main>
  );
}
