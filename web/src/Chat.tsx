// The chat: a list of messages, a text box and a Send button.
// Messages live only in this page's memory: refreshing the page clears them.
import { useState, type FormEvent } from "react";
import { MAX_MESSAGE_LENGTH, sendMessage } from "./api";

type Message = { from: "You" | "XHR"; text: string };

export default function Chat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);

  // Runs for both the Send button and the Enter key, because they are in a <form>.
  async function handleSubmit(event: FormEvent) {
    event.preventDefault(); // stop the browser from reloading the page
    if (sending || text.trim() === "") return;

    const before = messages;
    const withMine: Message[] = [...before, { from: "You", text }];
    setMessages(withMine);
    setText("");
    setFailed(false);
    setSending(true);
    try {
      const reply = await sendMessage(text);
      setMessages([...withMine, { from: "XHR", text: reply }]);
    } catch {
      // Put the text back in the box, so the user can try again without retyping.
      setMessages(before);
      setText(text);
      setFailed(true);
    } finally {
      setSending(false);
    }
  }

  return (
    <section aria-label="Chat">
      <ul aria-label="Messages" aria-live="polite">
        {messages.map((message, index) => (
          <li key={index}>
            <strong>{message.from}:</strong> <span>{message.text}</span>
          </li>
        ))}
      </ul>
      {sending && <p role="status">sending...</p>}
      {failed && <p role="alert">Sorry, your message was not sent. Please try again.</p>}
      <form onSubmit={handleSubmit}>
        <input
          aria-label="Message"
          placeholder="Type a message"
          autoComplete="off"
          maxLength={MAX_MESSAGE_LENGTH}
          value={text}
          readOnly={sending}
          onChange={(event) => setText(event.target.value)}
        />
        <button type="submit" disabled={sending || text.trim() === ""}>
          Send
        </button>
      </form>
    </section>
  );
}
