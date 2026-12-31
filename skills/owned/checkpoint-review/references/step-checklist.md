# Execution Step Checkpoint Checklist

Use after a coherent work step produces an observable result, even when no artifact file exists.

## 1. Intent and Scope

- Identify the step's objective and authorized scope; compare performed actions with the actual user decision.
- Check whether a dependent next step assumes an unconfirmed contract, external action, or expanded scope.

## 2. Actual Outcome

- Inspect the relevant command output, changed files, state transition, or user-visible result rather than the executor's success claim.
- Distinguish work attempted from work completed; record missing inputs, partial outputs, unexpected side effects, and directly coupled dependents.
- Check only verifiable step-specific failure modes and boundary cases; use an artifact checklist as a second lens if the step changed one.

## 3. Verification and Handoff

- Match every completion claim to a fresh observed check after the final change, with failures named rather than hidden.
- If evidence is absent or a dependency is blocked, state the exact gap and unblock step; never fabricate a pass.
- State whether the next dependent step is ready or must wait for a fix or user choice.
