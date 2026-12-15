// The first page: the app name, the API health and the chat.
import { useEffect, useState } from "react";
import { getHealth, type Health } from "./api";
import Chat from "./Chat";

const MESSAGES: Record<Health, string> = {
  ok: "ok",
  down: "down",
  unreachable: "We can't reach the XHR server right now. Please try again in a moment.",
};

export default function App() {
  // null means "still checking".
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    getHealth().then(setHealth);
  }, []);

  return (
    <main>
      <h1>XHR</h1>
      <p role="status">API health: {health === null ? "checking…" : MESSAGES[health]}</p>
      <Chat />
    </main>
  );
}
