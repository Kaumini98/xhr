// The first page: the app name, the API health, and either the chat or registration.
import { useEffect, useState } from "react";
import { getHealth, type Health } from "./api";
import Chat from "./Chat";
import Register from "./Register";

const MESSAGES: Record<Health, string> = {
  ok: "ok",
  down: "down",
  unreachable: "We can't reach the XHR server right now. Please try again in a moment.",
};

export default function App() {
  // null means "still checking".
  const [health, setHealth] = useState<Health | null>(null);
  const [page, setPage] = useState<"chat" | "register">("chat");

  useEffect(() => {
    getHealth().then(setHealth);
  }, []);

  return (
    <main>
      <h1>XHR</h1>
      <p role="status">API health: {health === null ? "checking…" : MESSAGES[health]}</p>
      <nav>
        <button type="button" aria-pressed={page === "chat"} onClick={() => setPage("chat")}>
          Chat
        </button>{" "}
        <button
          type="button"
          aria-pressed={page === "register"}
          onClick={() => setPage("register")}
        >
          Register
        </button>
      </nav>
      {page === "chat" ? <Chat /> : <Register />}
    </main>
  );
}
