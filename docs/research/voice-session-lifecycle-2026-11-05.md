# Voice session lifecycle — 2026-11-05

## Scope

Voice Practice is a hands-free LiveKit conversation. Leaving Voice Practice by closing its document or navigating away ends the voice session. Switching to another browser tab or app should keep the session active. This distinction rules out treating every `visibilitychange` to `hidden` as an instruction to end the call.

## Findings

### Browser lifecycle signals

- A React/SPA route transition does not unload the document, so page lifecycle events are not an adequate route-leave hook. The Voice Practice component should explicitly end its session during route/component teardown. The transition should be idempotent because a route leave may be followed by document teardown.
- For full-document navigation or tab close, `pagehide` is the relevant browser signal. `unload` and `beforeunload` are unreliable and can harm back/forward cache behavior; `pagehide` is also not guaranteed on mobile, especially when the OS kills a background browser. [MDN: `pagehide`](https://developer.mozilla.org/en-US/docs/Web/API/Window/pagehide_event), [Chrome Page Lifecycle API](https://developer.chrome.com/docs/web-platform/page-lifecycle-api)
- `visibilitychange` to `hidden` is often the last observable event on mobile, but it also fires when a user merely switches tabs, minimizes the browser, or switches apps. Ending on this event conflicts with the product scope. [MDN: `visibilitychange`](https://developer.mozilla.org/en-US/docs/Web/API/Document/visibilitychange_event)
- A hidden page can be frozen or discarded; JavaScript execution and timers may stop. Chrome documents that WebRTC use can make a page less likely to be discarded, but that is a browser heuristic, not a cross-browser guarantee. The browser session should therefore tolerate abrupt network loss and eventual server-side disconnect detection. [Chrome Page Lifecycle API](https://developer.chrome.com/docs/web-platform/page-lifecycle-api)

### Best-effort end notification

`navigator.sendBeacon()` queues a small asynchronous HTTP POST without delaying navigation, and is suitable for a compact end-session signal. A `true` result means the browser queued the payload, not that the server processed it. It cannot set arbitrary request properties or read a response; use `fetch(..., { keepalive: true })` when headers or response handling are needed. Both approaches remain best effort during process termination. [MDN: `sendBeacon()`](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/sendBeacon), [MDN: deferred fetch lifecycle limits](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Deferred_Fetch)

Recommended browser behavior:

1. On explicit **End session** and SPA route leave, run the normal authenticated end-session API and call LiveKit room disconnect, then release local microphone/audio resources.
2. On `pagehide`, send a small idempotent end-session POST as a fallback. Do not block navigation waiting for it. Avoid `unload`/`beforeunload`.
3. Do not end on `visibilitychange` to hidden. The session remains active while the user changes tabs; the OS/browser may nevertheless suspend it under resource pressure.

### LiveKit server cleanup

LiveKit JS `Room.disconnect()` disconnects the client room and emits `RoomEvent.Disconnected`. The event can also indicate an unrecoverable connection failure, and the SDK exposes reconnecting/reconnected states, so transient network interruption should not be treated as an intentional user end by itself. [LiveKit JS `RoomEvent`](https://docs.livekit.io/reference/client-sdk-js/enums/RoomEvent.html), [LiveKit JS SDK](https://docs.livekit.io/reference/client-sdk-js/)

LiveKit Agents associates an `AgentSession` with a linked participant. By default, `closeOnDisconnect`/`close_on_disconnect` closes the session when that participant leaves. This should be the authoritative cleanup path for abrupt browser termination. The agent can use its session close/shutdown lifecycle to release inference and other resources. LiveKit's server lifecycle docs say a room closes by default after its last non-agent participant leaves; unexpected agent disconnect detection is approximately 15 seconds, so backend cleanup should not assume instantaneous detection. [LiveKit Agent session lifecycle](https://docs.livekit.io/agents/logic/sessions/), [LiveKit server lifecycle](https://docs.livekit.io/agents/server/lifecycle/), [LiveKit job lifecycle](https://docs.livekit.io/agents/server/job/)

## Recommended ownership

- **Normal navigation/explicit end:** frontend initiates one idempotent end operation; backend marks the app-level voice session ended; browser disconnects LiveKit and stops media tracks.
- **Document close/mobile kill/network loss:** browser `pagehide` beacon is only an optimization. LiveKit participant departure and AgentSession's default close-on-disconnect behavior clean up the call when the server observes departure.
- **Application session registry:** reconcile it with the agent/session close event or LiveKit participant disconnect, rather than relying only on the browser request. If the registry can outlive the worker or miss callbacks, add a server-owned lease/expiry as a fallback; the sources do not prescribe an application-level timeout value.
- **Background tab:** preserve the call. Do not infer that hidden means ended. Browser suspension and mobile OS termination are not fully observable, so server-side disconnect is the fallback after connectivity is actually lost.

## Reliability and uncertainty

No browser unload signal can guarantee delivery during mobile process kill. `pagehide` and `sendBeacon` improve graceful close handling but do not provide a durable acknowledgement. The reliable design is layered: explicit SPA cleanup for in-app navigation, best-effort beacon for document teardown, and server-observed LiveKit disconnect for abnormal termination. Backgrounding can suspend execution or connectivity on some devices; exact behavior depends on browser, OS, power state, and network. Keep a tab switch active per product scope, and validate the chosen browser/device combination with real mobile tests.

## Implemented in this workspace

- Voice Practice sends the end-session POST with `sendBeacon()` on `pagehide` and component unmount, so SPA route changes and normal document exit release the application session. It does not end on `visibilitychange`.
- The LiveKit agent's `on_session_end` callback also posts to the backend. The default backend URL is `http://127.0.0.1:8000`; set `VOICE_API_URL` when the API is hosted elsewhere. This reconciles the in-memory active-session slot when LiveKit detects participant departure after an abrupt close.
- Backend end-session cleanup is safe to call more than once, covering overlap between the browser beacon and LiveKit callback.
- Mobile OS process termination can skip browser lifecycle events; server cleanup waits for LiveKit's disconnect detection. No unload hook can guarantee instantaneous cleanup in that case.

## Small execution plan and evidence

- [x] Browser exit cleanup: verify page navigation sends one end beacon.
- [x] Background behavior: verify `visibilitychange` to hidden does not end the session.
- [x] SPA route cleanup: verify leaving `/voice` sends one end beacon.
- [x] Server cleanup: compile the agent script and restart the Debian WSL worker; it registered with LiveKit after restart.
- [x] Regression checks: lifecycle Playwright E2E 2/2, backend voice HTTP tests 9/9, web build/lint, and `git diff --check` passed. Lint reports existing warnings elsewhere in the app and one pre-existing cleanup-effect dependency warning in `VoicePage`.

## Stale-session incident

On 2026-11-05, the WSL API reproduced the exact `409 a voice session is already active` response while LiveKit reported no rooms or participants. The active session ID was held only in the older API process memory, so the new browser/agent cleanup code could not release that already orphaned session. Restarting the API cleared the stale in-memory lock; LiveKit stayed running. Through the Tailscale URL, two consecutive create/end cycles then succeeded. The two synthetic verification session rows were removed from the database.
