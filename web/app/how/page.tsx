import { Accuracy } from "@/components/Accuracy";

export const metadata = { title: "How VLR Agent works" };

export default function How() {
  return (
    <article className="how">
      <h1>How it works</h1>
      <p className="lede">VLR Agent learns from the lineups pro teams locked in at VCT events since 2023. It suggests the agent a pro team would most likely pick next on that map, given the agents you already have.</p>

      <h2>What the percentage means</h2>
      <p>It is the share of similar pro situations where the team picked that agent. A high number means &ldquo;this is what pros do&rdquo;, not &ldquo;this wins more&rdquo;. In our tests, win rate did not make the suggestions more accurate, so it is left out of the ranking.</p>

      <h2>How the model is built</h2>
      <ol className="steps">
        <li>Every pro lineup is split into all the ways a draft can unfold: zero, one, two, three or four agents known.</li>
        <li>A random forest learns which agent completes each situation. Newer games count more: a game three months old weighs half as much as one played today.</li>
        <li>Every possible draft on every map is scored in advance, so the site answers instantly without a server.</li>
        <li>Each update is tested on the most recent event before it goes live.</li>
      </ol>

      <h2>How accurate it is</h2>
      <p>Tested on every VCT 2026 event so far, training only on games played before each one.</p>
      <Accuracy />

      <h2>Limits</h2>
      <ul>
        <li>It copies pro habits, which may not suit your rank or your team.</li>
        <li>New agents and returning maps have little data, and their suggestions are marked.</li>
        <li>Event dates are estimated from the schedule, so very close events may be ordered slightly wrong.</li>
      </ul>

      <footer className="legal">
        <p>
          VLR Agent was created under Riot Games&apos; &ldquo;Legal Jibber Jabber&rdquo; policy using assets owned by Riot Games.
          Riot Games does not endorse or sponsor this project.
        </p>
        <p>Match data: VCT professional matches. Built by Felix Benedictus Setiawan.</p>
      </footer>
    </article>
  );
}
