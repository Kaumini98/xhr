# 0007: Conversation memory and rate limits

Date: 2026-12-16 | Status: Accepted | Phase: 1 | Tasks: T1.6, T1.7

Changed on 2026-12-17: the limit per IP address is 60 a minute instead of 10. Decided by
Kaumini (developer), 17 Dec 2026, to be reviewed by the senior at the gate.

## Context
A model remembers nothing between calls, so XHR must send the old messages again each time. More
memory gives better follow-up answers, but costs more and keeps more private text. XHR must also
stop anyone from flooding the chat, or from trying many Employee IDs, phone numbers or PINs.

## Options considered
A turn is one message and its reply. Cost is the extra input for 1,000 messages when the memory is
full, at $0.30 per million tokens.

| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| **Memory** A. 5 turns | Cheapest, about $0.20 | Forgets in the middle of a longer question | Estimate: 130 tokens a turn |
| **B. 10 turns** | Room for a question with follow-ups, about $0.39 | Twice the cost of A | Same estimate. Long turns (750 tokens): about $2.25 |
| C. 20 turns | Remembers most | About $0.78, and more private text stored | Same estimate |
| **Limit** **D. Counter that starts at the first request** | One small step in Valkey | Up to 39 messages can fit around the moment the minute restarts | Test P1-I3: message 21 is refused |
| E. Exact sliding minute | Never more than 20 in any minute | More code and more stored data | Not built |

The 130 tokens are an assumption, not a measurement. The log line of each model call has the real
token counts.

## Decision
B and D. The memory is deleted 30 minutes after the last message: longer than the 15-minute
session, so a worker can log in again and continue. Chat allows 20 messages a minute per worker.
Lookup, register, set PIN and login each allow 60 a minute per IP address. Register and set PIN
were added to the task because they also reveal facts about Employee IDs and phone numbers.

## Consequences
- Chat needs a login. The memory key uses the employee ID from the session, never from the request.
- `reset` clears the memory, and so does `make reset-pin`. Logging out does not.
- Without `LLM_API_KEY` the chat echoes, in development only. Elsewhere the API does not start.
- The limits are settings: `CHAT_LIMIT_PER_MINUTE` and `IP_LIMIT_PER_MINUTE`.
- If Valkey is down, the limited endpoints fail instead of working without a limit.

**Known risks, to review before a pilot**
- **Shared Wi-Fi.** Workers in one factory can share one IP address. The limit was raised from 10
  to 60 for this. It can still be too low when a large shift starts, so measure it in the pilot.
- **Faster guessing.** 60 a minute also lets one person look up names 6 times faster, about 3,600
  IDs an hour. The lock after 3 wrong PINs still protects each account.
- **Proxy.** Behind a proxy all users seem to have one IP address until the proxy is set up as
  trusted (Phase 7).
- **Chat text is stored as plain text in Valkey** for up to 30 minutes, so access to Valkey must be
  protected. Phase 5 must decide whether an anonymous grievance may enter the memory at all.

## Revisit when
Real token counts are known (T1.10), or before any pilot with real data.
