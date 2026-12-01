---
spec: 026-escalations-reach-on-call
tier_declared: high
owner_role: solutions-architect
principles: [P-6, P-8, P-20]
touches: [topic-escalation.required]
changes_existing_code: false
depends_on:
  nodes: [pubsub]
  specs: []
programme:
  contract: topic-escalation.required
  children:
    - {spec: 001-escalation-notice, repo: imatiqul/healthq-escalation-notifier, ref: 9d3319189a9368e4f871754c2c2396d9da028981}
  rollout: [001-escalation-notice]
---
# Feature Specification: An escalation reaches the person on call

- **Phase and date:** stage 7 of agentic-spec-kit's live test, 2026-12-01 (UTC). Draft, waiting at gate G1. Its gates after G1 come in Part 2 of Stage 7
- **Upstream and reference:** spec-kit `v1.4.3`; this repository at commit `a80ba05`; the child spec `001-escalation-notice` of `imatiqul/healthq-escalation-notifier`, at the commit its entry under `programme` pins
- **Assumptions:** A1 to A3 under "Assumptions"
- **Unverified:** nothing is built in either repository. The event's fields are read from this repository's code at `a80ba05`

## Why

When an agent workflow hands a case to a clinician, `EscalationRequiredHandler` publishes `escalation.required`. Three services of this repository subscribe to it. Nothing tells the person on call. This spec is a programme: a parent that owns no code here, with one child in another repository, `imatiqul/healthq-escalation-notifier`, which turns each event into a notice to whoever is on call when the event was raised. The parent holds the requirements and the shared contract; the child meets the requirements in its own repository, through its own gates.

## The shared contract

The topic `escalation.required` of the pub/sub component `pubsub`, the node `topic-escalation.required` on the system map. `src/HealthQCopilot.Agents/EventHandlers/EscalationRequiredHandler.cs` publishes four fields: `WorkflowId` (a GUID), `SessionId` (text), `Level` (text) and `OccurredAt` (a time). The map classes the topic as restricted until a person classifies it.

## The children

| Child | Repository | Pinned at | What it does |
|---|---|---|---|
| `001-escalation-notice` | `imatiqul/healthq-escalation-notifier` | the commit under `programme`, which holds the child's G1 record | an event becomes a notice to the person on call; a notice never holds `SessionId` |

Rollout order: the one child.

## User Stories

- As the clinician on call, I want each escalation raised while I am on call to reach me, so that a handed-off case does not wait in a queue nobody watches.
- As the owner of this repository, I want the event's consumers outside it to take no more of the event than they need, and to take its shape from here.

## Requirements

- **FR-001**: Each `escalation.required` event with a `WorkflowId`, a `Level` and an `OccurredAt` MUST reach the person on call at `OccurredAt` as one notice, through the child `001-escalation-notice`.
- **FR-002**: A notice MUST hold no field of the event other than `WorkflowId`, `Level` and `OccurredAt`. `SessionId` does not leave this repository in a notice.
- **FR-003**: The child MUST read the event as this repository publishes it: the topic `escalation.required`, with the four fields above. A change to either is a change to this programme's shared contract.

## Acceptance Criteria

- **AC-001** (verifies FR-001): Given a synthetic event with all three fields and a rota that names a person for its `OccurredAt`, When the child consumes it, Then that person gets one notice. The child's AC-001 shows it.
- **AC-002** (verifies FR-002): Given a synthetic event with a `SessionId`, When the child makes its notice, Then the notice does not hold the `SessionId`. The child's AC-002 shows it.
- **AC-003** (verifies FR-003): Given the fields that `EscalationRequiredHandler` publishes, When they are compared with the fields the child's spec reads, Then they are the same four, under the same topic.

## Assumptions

- **A1:** only synthetic events reach the child. Nothing of a running HealthQCopilot is sent to the other repository in this stage.
- **A2:** the child's repository is public, so this repository's pipeline reads it with its own token.
- **A3:** the parent's later gates follow its child's: its plan is the rollout, and its verification is the child's.

## Out of Scope

- Sending the event out of this repository's broker. In this stage the child's events are written by its tests.
- Classifying the topic. It stays restricted until a person classifies it.
- Any change to the three services of this repository that subscribe to the topic.

## PHI Involved
None in this stage. The topic is classed restricted, and `SessionId` may link an event to a patient's session; FR-002 keeps it out of every notice, and A1 keeps real events out of the child's repository.

## Access Control
Not applicable: this spec changes no access here.

## Audit Controls
Not applicable: this spec changes no audit trail here. `EscalationRequiredHandler` keeps logging each escalation as it does.

## Integrity
Not applicable: this spec changes nothing that stores data here.

## Authentication
Not applicable: this spec changes no sign-in here.

## Transmission Security
Not applicable in this stage: no event leaves this repository's broker.

## Minimum Necessary
FR-002: three of the event's four fields reach a notice, and never `SessionId`.
