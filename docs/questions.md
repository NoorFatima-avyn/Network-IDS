# Questions and Sign-offs

Write questions here instead of asking in chat. The author answers by **updating the handoff document**, then marks the question done.

| Date | Asked by | For | Document | Question | Status |
|---|---|---|---|---|---|
| 2026-12-10 | Abdullah | Noor | `docs/design/packet_spec.md` | The timestamp is specified as local capture-machine time in ISO 8601 format without a timezone offset. Should the backend store it exactly as received, or should timezone information be included? | Pending |
| 2026-12-10 | Abdullah | Noor | `docs/handoff/capture_handoff.md` | If the packet callback raises an exception while processing a packet, is capture expected to continue processing subsequent packets, or should the capture process stop? | Pending |
| 2026-12-10 | Abdullah | Noor | `docs/handoff/capture_handoff.md` | Section 10 states that live comparison against Wireshark has not been recorded. Has this validation been completed, and can its results be added to the handoff document? | Pending |
| 2026-12-10 | Abdullah | Noor | `docs/handoff/capture_handoff.md` | Is this handoff considered ready for backend and detection integration, or is Wireshark validation still pending before it can be marked ready? | Pending |

## Sign-offs

| Document | Reader | Result ("ready" or what is missing) | Date |
|---|---|---|---|
