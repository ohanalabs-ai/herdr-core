# What to show a design partner

**Pitch a software factory that starts with release assurance.** Ask the partner for the last change they delayed because nobody could tell which revision was running, who reviewed it or whether the fix made it into the image. Start on that specific decision. Endpoint fleets, penetration testing and compliance certification are outside this pilot.

## Three-minute walkthrough

| Time | What the viewer sees | Suggested narration |
| --- | --- | --- |
| 0–25 s | Human operator types a customer statement | “Vote looks healthy. How do I know it is the build we reviewed?” |
| 25–55 s | Architecture diagram, criteria and named owners | “The Principal split runtime identity from component evidence. Both paths converge on review.” |
| 55–85 s | Readiness passes. The crew keeps the ticket blocked. | “The service is up. I still need its digest, inventory, build record, remediation, tests and approval.” |
| 85–110 s | Native shell below the Kubernetes role | “I can open the engineer’s worktree without losing the question or the evidence.” |
| 110–145 s | The operator loads the corrected example and inspects the human hold | “These seven records now agree. I can accept this rehearsal without granting deployment access.” |
| 145–165 s | Operator closes the window and returns to the same session | “I can step away. When I return, I can see who is waiting and why.” |
| 165–180 s | A farm or studio view chosen with the partner | “The work changes by customer. Ownership, evidence and approval still travel together.” |

Use a human speaker. The current lead is text and facts. A follow-up production could show the operator returning to family and later taking a team call where the lead explains the outstanding decision. The live meeting, voice provider and likeness permissions must be resolved separately. This rehearsal does not imply a call occurred.

## Select the right view during the interview

Ask which object the person recognizes first, what they can approve, what the next specialist needs and what evidence would change the decision. Ask them to point to their own place in the workflow. Choose one view and one record. Record the first wrong handoff and the time to find the correct reviewer.

| Customer | First view | Lead question | Data boundary |
| --- | --- | --- | --- |
| Platform owner | Vote board, PR and worktree | Which evidence is missing for this digest? | Immutable revision and release candidate |
| Farm manager | Pasture, tag, scale and corrals | Which weight, movement and pedigree entry needs checking? | One approved animal. No unrestricted herd export |
| Large farm group | Separate site selector, field and commercial offices | Which lots lack reviewed notes before sales? | Partition by legal entity, farm, role and purpose before using real sites |
| Individual artist | Single bench and sketch wall | Which commission is next? | One artist’s order queue |
| Gallery | Multi-bench studio and gallery review | Who can confirm the stage before promising delivery? | Separate studio and collector scopes |
| New domain | Named stations, assigned groups and task dependencies | Who owns the exception? | Start with no tools and request an approved projection |

The enterprise sites in this demo are illustrations. The read-only adapters share fixture data by domain. The office records notes, without posting an invoice or changing a CRM. We do not infer a breeding decision, sales eligibility, gallery rights or compliance from an observation.

## How to extend the desktop

| Layer | Running here | Next acceptance gate |
| --- | --- | --- |
| Herdr Core | Named local processes, OSC 7501 signals, detached worktrees and split shell | Compare harness sign-in and worktree identity for two real providers in disposable accounts |
| Herdr App | Persistent Planeo sidebar, images, status, browser links and optional Codexy and Architect | Add a native review editor and round-trip comments through the approval service |
| Customer profiles | Explicit fields and keyword selection produce stations, groups and role missions | Let a model propose a typed spec. Require a preview, revision, human approval and a reversible install |
| Security | Seven Vote checks, signed historical reports, 52 evidence categories, optional specialist staffing | Bind the actual Jira ticket, git revision, SBOM, CI attestation and independent reviewer identity to one run |
| Data | A generated read-only SQLite launch, gated subject reads and stateless HTTP with a grant | Broker short-lived credentials, separate tenant stores, enforce actor egress, test revocation and signed operation receipts |
| Context | Local notes, discussion, selected record and handoff history | Rekorda observations and OKF references scoped to the crew. Link each claim to a source and a versioned graph, including cross-repo changes |
| Leadership | One contextual lead per workspace with deterministic answers | An organization CTO service should query authorized summaries from crews, disclose gaps and preserve source permissions |
| Audio and video | Storyboard and text-only briefing | With consent, test Pipecat plus a selected WebRTC provider, Tavus presence, a transcript and redacted meeting context. No meeting agent may approve work |

### Generated UI and AG-UI

The [official protocol](https://github.com/ag-ui-protocol/ag-ui) carries state, assistant messages and events. It does not decide which farm layout to draw. [A2UI](https://a2ui.org/) describes declarative UI. Huddle is a promising example for constrained choices. The public catalog review did not establish a native AG-UI stream in the reviewed modules. This fork adds a local AG-UI endpoint.

Use `GET /state` for the active profile, revision and same-process nonce. `POST /ag-ui` accepts the official RunAgentInput JSON and an `X-Planeo` header carrying that nonce. The thread ID must match the active profile. Mutations include the revision in `forwardedProps`. Invalid cross-origin and stale requests are rejected. An operator action produces a finite server-sent event response. The browser reads the complete response and renders an allowlisted layout from the `planeo.view` activity. Read [the actual event stream](../proof/ag-ui.sse) for the contract. No prompt can introduce arbitrary JavaScript, SQL, shell commands, file paths or a new MCP destination through this UI.

For a new customer database, have the DBA supply an approved snapshot or read-only view. Confirm ownership, schema digest, field sensitivity, retention and subject binding. Generate the server registration, issue only the authorized record grant and test a neighboring record and a second tenant. Require denial before onboarding. The optional [actor experiment](../connectors/ACTOR.md) addresses placement. The [policy model](https://github.com/ohanalabs-ai/herdr-core/pull/1) addresses proposed grant semantics. Neither replaces broker authentication.

## Investment decision

Use [the fifteen pilots](../catalog/PILOTS.md) to avoid a gallery popularity contest. Start with Crew Board for the Kanban idea, Mission Control for issue and PR context, Corral for concurrent work, Handoff for transfer, Engineering Ops for cross-crew views and Huddle for clarifying questions. Keep Architect for plan feedback and Archify for portable explanations. Retain exit status as telemetry. Require a receipt and accountable human action before acceptance.

Compare one operator using their normal tools with the same operator using Planeo on a matched synthetic release. Reverse the order on a second ticket. Record time to locate the right terminal, missing evidence caught, incorrect approvals, context switches, reviewer corrections and total operator minutes. No performance or productivity multiplier was measured. Stop a partner trial on any cross-tenant read, unapproved mutation, lost terminal association or unexplained approval.
