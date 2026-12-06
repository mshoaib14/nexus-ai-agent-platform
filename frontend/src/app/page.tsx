import { Logo } from "@/components/layout/logo";
import { ButtonLink } from "@/components/ui/button";

const FEATURES = [
  {
    title: "Agents that use real tools",
    body: "Agents search open issues, log new ones and plan follow-ups as real records in your workspace, not as text in a chat window.",
  },
  {
    title: "People approve sensitive actions",
    body: "Alerting the team channel is a protected action. The run pauses until a workspace owner or admin approves or rejects it.",
  },
  {
    title: "Every step on the record",
    body: "Each decision, tool call, argument, result, error and approval is stored, so you can see exactly what an agent did and why.",
  },
  {
    title: "Separate workspaces and roles",
    body: "Agents, tasks and records are isolated per workspace. Owners and admins manage agents and decide on approvals.",
  },
];

const STEPS = [
  {
    title: "Configure an agent",
    body: "Write its instructions and choose which tools it may use.",
  },
  {
    title: "Submit a task",
    body: "Paste customer complaints or support notes and pick the agent.",
  },
  {
    title: "Review and approve",
    body: "Follow the run step by step and decide on protected actions.",
  },
  {
    title: "Act on the results",
    body: "Work through the logged issues and follow-ups the run created.",
  },
];

export default function LandingPage() {
  return (
    <div className="bg-surface">
      <header className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
        <Logo href="/" />
        <nav className="flex items-center gap-2">
          <ButtonLink href="/login" variant="ghost">
            Sign in
          </ButtonLink>
          <ButtonLink href="/signup">Create account</ButtonLink>
        </nav>
      </header>

      <main>
        <section className="mx-auto max-w-6xl px-6 pb-20 pt-16 sm:pt-24">
          <div className="max-w-3xl">
            <p className="text-sm font-medium text-accent">AI operations agents for support teams</p>
            <h1 className="mt-3 text-4xl font-semibold tracking-tight text-ink sm:text-5xl">
              Let agents triage the inbox. Keep people in charge of what happens next.
            </h1>
            <p className="mt-5 max-w-2xl text-lg text-ink-muted">
              Nexus runs AI agents that read customer complaints, classify their urgency, log issues and plan
              follow-ups with real tools, and stop for human approval before any protected action.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <ButtonLink href="/signup">Get started</ButtonLink>
              <ButtonLink href="/login" variant="secondary">
                Sign in
              </ButtonLink>
            </div>
          </div>
        </section>

        <section className="border-t border-line bg-canvas">
          <div className="mx-auto grid max-w-6xl gap-px px-6 py-16 sm:grid-cols-2">
            {FEATURES.map((feature) => (
              <div key={feature.title} className="p-6">
                <h2 className="text-base font-semibold text-ink">{feature.title}</h2>
                <p className="mt-2 text-sm leading-6 text-ink-muted">{feature.body}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-6 py-16">
          <h2 className="text-2xl font-semibold tracking-tight text-ink">How it works</h2>
          <ol className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((step, index) => (
              <li key={step.title} className="rounded-lg border border-line p-5">
                <span className="text-sm font-semibold text-accent">Step {index + 1}</span>
                <h3 className="mt-1 font-semibold text-ink">{step.title}</h3>
                <p className="mt-2 text-sm leading-6 text-ink-muted">{step.body}</p>
              </li>
            ))}
          </ol>
        </section>
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto max-w-6xl px-6 py-6 text-sm text-ink-subtle">
          Nexus is open source under the MIT license.
        </div>
      </footer>
    </div>
  );
}
