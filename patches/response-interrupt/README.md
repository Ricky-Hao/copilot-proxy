# Codex Responses WebSocket interruption

The proxy handles `response.interrupt` with `mode: "discard_partial_items"` for the current public response ID. It terminates that Copilot socket, acknowledges the client, and emits a single `response.incomplete` with `incomplete_details.reason: "interrupted"`. The downstream socket can accept further turns. Copilot sees only `response.create` requests.

The interrupted terminal includes completed output items observed by the proxy, with up to 1 MiB of retained output for this snapshot. Completed items already travel to the client as `response.output_item.done`. Partial items are discarded from the terminal. Usage is included when the upstream supplied usable counts. Otherwise `usage` is `null`. Wrong IDs and invalid modes receive a `400` WebSocket error with `error.code: "response_not_active"` and the offending parameter. The relay can use this code or the echoed `event_id` to clear a pending control while the turn continues. A control for the most recent terminal receives an acknowledgment without a second terminal.

A new upstream socket needs a new chain. A continuation for unavailable state receives HTTP-style status `400` in the WebSocket error envelope with `error.code: "previous_response_not_found"`. Codex can open a new connection and retry with its full input. A full request on the same downstream socket also works. The proxy holds no prompt replay history and leaves the original delta unsent.

The feature contract in [tests.json](tests.json) covers ordinary creates, queue ordering, active cancellation, control validation, terminal and disconnect races, usage and lease settlement, continuation rejection, and full-context recovery.

## Protocol references

- Codex control frames, terminal handling, and retryable WebSocket errors. [Client source](https://github.com/openai/codex/blob/494c43b0c53d946a7e9ea7226116413fa5b74af5/codex-rs/codex-api/src/endpoint/responses_websocket.rs#L994-L1224) · [Steering tests](https://github.com/openai/codex/blob/494c43b0c53d946a7e9ea7226116413fa5b74af5/codex-rs/core/tests/suite/pending_input.rs#L1655-L1779)
- new-api control forwarding, upstream error parsing, and incomplete terminal accounting. [Relay source](https://github.com/Ricky-Hao/new-api/blob/808a166a4088c773bfc7f80ca219b41119b2a3ad/relay/responses_websocket.go#L149-L572)
- Copilot's native control rejection as reported in a public reproduction, and a separate local proxy implementation. [Native endpoint report](https://github.com/caozhiyuan/copilot-api/pull/495) · [Local implementation](https://github.com/Ashesh3/copilot-api/pull/172)
- VS Code Copilot closes its upstream socket when the active request is cancelled. [Cancellation handler](https://github.com/microsoft/vscode/blob/39d2c634d6c9e64e67afa8449be12671178d9467/extensions/copilot/src/platform/networking/node/chatWebSocketManager.ts#L692-L754)

Before publication, complete the paired real Codex HTTP/SSE and WSS gate from the application checkout. Also exercise active steering and full-context recovery through new-api and real Copilot for the intended model and account. Record the maintenance commit, application commit, and evidence for that release. [Upstream Codex gate](https://github.com/Jer-y/copilot-proxy/blob/ade882100ffc0be41084399cc8ff5f6b36a6dba6/docs/copilot-capability-validation.md#real-codex-cli)

Include the terminal-first race in the relay check. At `808a166a`, new-api can discard incoming controls or late acknowledgments once it marks a response ID finished. Codex still awaits an acknowledgment if it already sent an interrupt. [Relay control routing](https://github.com/Ricky-Hao/new-api/blob/808a166a4088c773bfc7f80ca219b41119b2a3ad/relay/responses_websocket.go#L149-L173) · [Codex completion handling](https://github.com/openai/codex/blob/494c43b0c53d946a7e9ea7226116413fa5b74af5/codex-rs/codex-api/src/endpoint/responses_websocket.rs#L1197-L1224)
