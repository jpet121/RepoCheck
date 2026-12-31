# Master assessment rule catalogue · v0.5

Findings, scoped verdicts and a remediation handoff · no numerical rating

**Findings are the product.** Use this catalogue to test a specific project against its purpose. A rule describes how to establish a problem and how to close it. The catalogue is a review specification. No detectors have been implemented.

## How to conduct a review

1. State what is being reviewed, for whom, at which revision, against which intended workflows and platforms. Record first-party versus third-party scope and any missing material. Separate the supplied snapshot from a published release.
2. Select applicable rules before collecting findings. Begin with first use, real inputs and outputs, costly failures and what the project actually ships. Use additional rules only where their triggers apply. For code review include ordinary paths as well as complex ones. Record inspected files and sampling limits.
3. For each selected rule record **confirmed**, **checked with no defect observed**, **unverified**, or **not applicable** with a reason. Lack of access means unverified. A claim that something is absent requires a complete view of where it should be. Show open questions separately. Never issue a repair instruction solely from a lead.
4. For a confirmed finding record its stable finding ID, primary rule, affected component and target, relative locations, expected versus observed outcome, evidence, impact, severity, correction boundary and retest. Cite a versioned contract, ordinary user expectation with justification, or explicit project rule. Avoid unsupported assumptions. Use redacted evidence.
5. Route to **repair**, **verify** or **owner decision**. A rule is not authorization to modify files. Preserve user work, published interfaces and intended behavior. Decisions about licensing, scope, destructive cleanup, changing history or accepting risk belong to the owner. After edits, mark awaiting verification until the stated retest passes.

### Decision rules for this revision

Ask one explicit question per workflow. Separate **confirmed findings**, **verification leads** and **owner decisions**. A lead needs a trigger, a source trace, a predicted consequence and a discriminating retest. A reviewer asking for routine execution without a specific counterexample has identified a coverage gap only.

For each workflow use the first matching verdict. Confirmed critical harm or a failed mandatory gate → **Blocked**. Confirmed major defect → **Needs work**. No applicable check completed, an unresolved required check or a concrete unresolved lead that could invalidate this workflow → **Inconclusive**. Otherwise confirmed minor findings → **Minor corrections**. Otherwise → **No issues found in scope**. Retain minor findings and leads even when another condition determines the headline. A clean static check never clears runtime behavior. Do not turn a Verify lead into an edit request.

Record the acquisition method. A source archive can intentionally exclude tracked material. If tests are absent, check the matching repository tree or export policy when available. Otherwise state “not present in supplied archive”. Never infer a project has no tests from that fact.

### Mandatory assessment coverage

For each of the 28 subjects record the workflow, rule IDs, evidence, disposition and limits. Use **examined**, **partial**, **unverified** or **not applicable with reason**. A detector running covers only its stated pattern. No detector, unreadable material or a skipped review never earns a clean result. Report static efficiency separately from runtime efficiency. Separate reviewed material from uninspected files. Distinguish a suspected issue from a confirmed defect. When the requested question is full publication readiness, unverified required behavior prevents clearance.

### Inspection integrity

Record source identity, intake method, tool and catalogue versions, original names and available modes, timestamps, links, exclusions, transformations and read failures. Compare evidence to the source before reporting a packaging problem. ZIP export rules can omit tracked files. Never infer an executable bit from an extracted review copy. Preserve inputs and do not follow links or execute inspected material. If evidence changes, mark affected checks unverified.

### Evidence modes

- **Scan** — Mechanical check possible with supported input, known semantics and stated prerequisites. Report unsupported formats as unverified.
- **Review** — Requires a human or LLM to connect cited evidence to the requirement. Unresolved intent stays open.
- **Verify** — Requires matching execution evidence, including target, revision, inputs and results. The scanner never runs the submitted software. A reviewer without matching evidence must leave the question open.

### Ownership when several rules fire

Group by the violated obligation and demonstrated cause. Preserve all symptoms as linked evidence. Ask whether the second issue would remain after the first repair. Split only independently supported defects. A single patch can address multiple independent defects, so patch size is not the test. Blocked downstream checks remain unverified.

| Situation | Primary finding |
|---|---|
| A performance budget fails and a profile explains why | 03a with the 03b evidence attached |
| A Windows-only interrupted save loses work | 09a with Windows as affected target. Prefer 09c for conflicts, then 09a for interruptions and 09b for other unintended changes. Use 15b for independent platform defects and 06a as fallback. |
| One cleanup fails | 11b for retained personal records, 25b for ordinary logs or 08b for other temporary files |
| Setup or installation fails | Prefer 13c for syntax, 14a for a missing declared local input, 22a for absent package contents and 26a for required notices. Otherwise use 13a for source setup or 22b for packaged installation. |
| First use fails | Use 16a only for omissions. Route broken links to 17a, wrong commands to 17b and hidden instructions to 18a. An omitted package file takes precedence over its broken link. |
| A test correctly detects a defect | Credit the evidence to the product defect. Open a test finding only for an independent test problem. |

## Rule cards

### 01 · Repository hygiene

**01a · Excluded files shipped** — Scan

- **Applies** — Complete distribution and explicit exclusion list.
- **Confirm** — An archive entry matches an exclusion under the stated matching rules.
- **Guard** — Do not infer exclusions from filenames or Git ignore patterns.
- **Retest** — Recheck rebuilt archive against the same exclusions.

**01b · Local development residue** — Review

- **Applies** — Tree intended for sharing.
- **Confirm** — A personal session, backup or machine setting is unrelated to any build, example, test or maintenance task.
- **Guard** — Exclude deliberate samples and necessary generated files.
- **Retest** — Verify only approved residue is absent from the shared tree and required inputs remain. Preserve local work.

**01c · Inspection fidelity** — Scan

- **Applies** — Every inspection, including transfers between environments.
- **Confirm** — Original metadata or content contradicts the review copy or a material part of the source could not be read. Record a limitation of the inspection, never charge the project for it.
- **Guard** — Missing metadata is unknown. Deliberate archive exclusions are not repository omissions.
- **Retest** — Reinspect the original source, compare identity and modes, and repeat affected rules.

### 02 · Clean code

**02a · Misleading names or units** — Review

- **Probe** — Compare the test name, actual fixture and asserted result. If the title describes the opposite operation, file a minor wording finding even when the assertion is sound. Vague but true wording is advisory.
- **Applies** — Maintained source with an established contract.
- **Confirm** — A name, test title or comment implies a different operation, unit, polarity or side effect from the correct implementation.
- **Guard** — Cite both the declaration and use. Wrong behavior belongs to 06.
- **Retest** — Trace the revised wording to the same behavior and check callers.

**02b · Obscured control flow** — Review

- **Applies** — Maintained decision logic.
- **Confirm** — Trace a specific branch where hidden mutation or nonlocal control makes the apparent outcome misleading.
- **Guard** — Nesting and length alone are leads.
- **Retest** — Trace normal and exceptional outcomes after clarification and compare behavior.

### 03 · Efficiency

**03a · Performance budget missed** — Verify

- **Applies** — Defined workload and time, resource or scaling budget.
- **Confirm** — Repeated comparable runs breach the agreed limit under the stated measurement protocol.
- **Guard** — Do not compare different workloads, build modes or unsteady environments.
- **Retest** — Repeat the same protocol and show compliance with output parity.

**03b · Redundant expensive work** — Verify

- **Applies** — Repeatable workload, comparable alternative and predefined material difference.
- **Confirm** — Profiles isolate repeated work and a controlled comparison shows material avoidable cost beyond normal variation.
- **Guard** — Allow required revalidation, freshness and isolation. Link the same breach to 03a.
- **Retest** — Repeat comparison with equivalent outputs and required checks intact.

**03c · Repeated work and scaling** — Review

- **Applies** — Processing collections, repeated operations and initialization, even without a performance budget.
- **Probe** — Follow an item through loops, calls and workers. Look for repeated searches, full scans, parsing, copies, I/O or setup inside each iteration. What happens when both inputs double?
- **Confirm** — Cite the repeated work, input sizes, expected growth and a comparison preserving results. This confirms a pattern only. Send a concrete lead to 03b for timing or resource verification.
- **Guard** — Check freshness, isolation, memory, cancellation, equality and ordering requirements. Never claim a measured slowdown from syntax.
- **Retest** — Compare small and representative large workloads with equivalent outputs, repeated measurements and a predefined materiality threshold.

### 04 · Code economy

**04a · Duplicated policy** — Review

- **Applies** — Separately maintained implementations.
- **Confirm** — Two sites implement the same policy and a single policy change requires synchronized edits without a justified boundary.
- **Guard** — Exclude independent test oracles, generated copies and intentional isolation.
- **Retest** — Trace one policy change and verify all callers including divergent cases.

**04b · Unused production component** — Review

- **Applies** — Complete source and supported build configurations.
- **Confirm** — An included dependency or component has no reachable role across supported entry points and configurations.
- **Guard** — Require evidence from a controlled removal or equivalent proof. Unresolved reflection, registration, external use or optional targets mean unknown.
- **Retest** — Verify removal preserves builds, public contracts and affected workflows.

**04c · Unnecessary indirection** — Review

- **Applies** — First-party abstraction layer.
- **Confirm** — Trace a pass-through that adds maintenance work and can be bypassed without changing a required contract.
- **Guard** — Require a behavior-preserving comparison. Unresolved compatibility, test or migration roles mean unknown.
- **Retest** — Verify the simpler call path preserves behavior and interface guarantees.

### 05 · Architecture

**05a · Boundary breach** — Review

- **Applies** — Established module or platform boundary.
- **Confirm** — An actual dependency crosses an explicit boundary outside its permitted interface.
- **Guard** — Exclude permitted adapters and test-only dependencies.
- **Retest** — Trace dependencies again and verify callers use the permitted interface.

**05b · Conflicting ownership** — Review

- **Applies** — Shared state with an ownership contract.
- **Confirm** — Multiple writers bypass the designated owner and can apply inconsistent state transitions.
- **Guard** — Allow coordinated writers under a shared protocol. Link resulting damage to 09.
- **Retest** — Trace every writer through the agreed transition contract.

### 06 · Functional correctness

**06a · Incorrect result** — Verify

- **Probe** — When transformations compose, work a small input through each stage. Compare exact fit, one below and one above a boundary. Include empty intermediate values, repeated delimiters and multi-character separators where meaningful. State the expected and predicted output.
- **Applies** — Specified behavior and independent expected result.
- **Confirm** — A reproducible supported case returns a different result or effect from the contract.
- **Guard** — Validate the oracle and version. Route preservation failures to 09.
- **Retest** — Replay the original case and adjacent boundaries against the oracle.

**06b · Unimplemented workflow** — Review

- **Applies** — Promised current feature with traceable entry point.
- **Confirm** — The active path ends in a stub or simulated success without performing the promised operation.
- **Guard** — Exclude mocks, demonstrations, previews and alternate backends. Merge with 06a for the same fault.
- **Retest** — Exercise the real workflow and observe its promised effect independently.

### 07 · Reliability

**07a · Unbounded recovery** — Verify

- **Applies** — Operation with defined retry, timeout or cancellation contract.
- **Confirm** — A controlled failure exceeds the stated bound or ignores an accepted cancellation.
- **Guard** — Exclude intentional waiting and approved long-running services.
- **Retest** — Replay the failure and show bounded termination or successful recovery.

**07b · Failure reported as success** — Verify

- **Applies** — Defined handling of invalid input or unavailable resources.
- **Confirm** — A controlled rejected operation signals success despite failing its required effect.
- **Guard** — Allow documented partial success. Merge with 06b for a stub.
- **Retest** — Replay the failure and verify status, then repeat a normal operation.

### 08 · Resource lifecycle

**08a · Retained resources** — Verify

- **Applies** — Repeated cycles with a fixed workload, cycle count, settling period, growth limit and time cap.
- **Confirm** — Handles, workers or retained memory grow beyond expected settled state across equivalent cycles.
- **Guard** — Exclude bounded pools, caches and intentional services. Peak use belongs to 03.
- **Retest** — Repeat the bounded protocol for success, failure and cancellation. Compare settled counts with the agreed limits.

**08b · Abandoned temporary files** — Verify

- **Applies** — Operation owns disposable storage.
- **Confirm** — Identified run-specific files persist beyond the promised cleanup point.
- **Guard** — Exclude recovery data, retained diagnostics and unrelated files.
- **Retest** — Verify owned temporary files disappear after completion and cancellation without touching unrelated data.

### 09 · Data integrity

**09a · Interrupted writes and recovery** — Verify

- **Probe** — Inventory all persistent outputs including indexes, summaries, links and recovery records. For every move, replacement or ledger save, stop immediately before and after it. Trace restart from durable state only. Separately trace a caught error on item A followed by success on B. Check whether every prior version, edit and recovery pointer remains reachable. Distinguish missing references, orphaned files and destroyed content.
- **Applies** — Publication, replacement or migration of persistent data or supporting records.
- **Confirm** — An interruption leaves a disposable fixture outside the contract’s allowed recovery states.
- **Guard** — Apply the documented recovery procedure before judging persistence.
- **Retest** — Repeat interruptions at the affected stages and verify complete valid recovery.

**09b · Unintended modification** — Verify

- **Applies** — Operation can change stored content.
- **Confirm** — A before-and-after comparison shows an out-of-scope change or loss of required content or metadata.
- **Guard** — Exclude authorized transformations and incidental metadata outside the contract.
- **Retest** — Repeat on disposable fixtures and compare intended results and untouched neighbors.

**09c · Conflict overwrites work** — Verify

- **Applies** — Concurrent or stale edits with a preservation requirement.
- **Confirm** — A controlled conflict silently discards a version that must be preserved.
- **Guard** — Respect explicit overwrite choices and documented conflict policy.
- **Retest** — Replay both edit orders and confirm preservation or informed resolution.

### 10 · Security controls

**10a · Excess privileges** — Review

- **Applies** — An install or runtime manifest requests elevated access.
- **Confirm** — The requested scope exceeds a documented permission boundary for the selected operation.
- **Guard** — Separate installer rights from normal operation and optional privileged features.
- **Retest** — Verify effective permissions match policy and legitimate privileged operations still work.

**10b · Sensitive diagnostics** — Review

- **Applies** — The application handles credentials.
- **Confirm** — A trace from credential input to recorded output shows the value reaches a log unchanged.
- **Guard** — Exclude masked values and inert examples. Never copy sensitive values into evidence.
- **Retest** — Verify synthetic markers are absent from retained logs on success and failure.

### 11 · Privacy

**11a · Unexpected disclosure** — Verify

- **Applies** — The product promises local processing or an opt-out.
- **Confirm** — A controlled trace shows protected user content leaving the approved boundary with that setting active.
- **Guard** — Distinguish user-directed exports and unrelated update traffic.
- **Retest** — Repeat with a synthetic record and verify the promised boundary holds.

**11b · Retention beyond policy** — Verify

- **Applies** — The product commits to deleting stored records.
- **Confirm** — A synthetic record remains retrievable after the stated deletion period and documented cleanup cycle.
- **Guard** — Check applicable exemptions and delayed synchronization.
- **Retest** — Repeat deletion through the full retention window across covered stores.

### 12 · Test quality

**12a · Ineffective assertion** — Review

- **Probe** — Check that the assertion compares the right representation on each supported target. If the expected representation varies by platform, route a platform-specific mismatch to 15b and a misleading title to 02a.
- **Applies** — A test claims to check a specific result.
- **Confirm** — The test never observes the relevant outcome or compares a value only to itself.
- **Guard** — Account for implicit assertions, fixture hooks and valid smoke tests.
- **Retest** — Show a deliberately incorrect result fails the test and the expected result passes.

**12b · Skipped required suite** — Verify

- **Applies** — A release workflow requires specific tests.
- **Confirm** — The run reports success while logs show required cases were filtered out or skipped.
- **Guard** — Check other jobs and approved platform conditions before reporting.
- **Retest** — Verify the required cases execute and an empty required selection fails the workflow.

**12c · Missing required verification** — Review

- **Applies** — A complete submission must include verification for a named outcome.
- **Confirm** — No supplied procedure or record checks that outcome against an expected result.
- **Guard** — Accept equivalent manual evidence. Inaccessible records are unknown. Use 12a for a defective existing check.
- **Retest** — Provide a repeatable check and record expected and observed results.

### 13 · Build integrity

**13a · Clean build failure** — Verify

- **Probe** — Trace the documented first launch before any development setup. Identify the interpreter, required installer, dependency destination and error handling. Contrast minimal declared prerequisites with a prepared machine. Check alternate entry points independently.
- **Applies** — The project specifies a source setup or compilation procedure.
- **Confirm** — The procedure fails reproducibly in a matching clean environment with declared prerequisites.
- **Guard** — Exclude temporary service outages and failures assigned to a more specific dependency rule.
- **Retest** — Repeat in a fresh environment and inspect the intended artifact.

**13b · Incorrect build output** — Verify

- **Applies** — A build promises a particular target or configuration.
- **Confirm** — A successful build produces an artifact whose inspected format or configuration contradicts the selected target.
- **Guard** — Inspect the build output before packaging and account for multi-target bundles.
- **Retest** — Rebuild and match output metadata to the requested target.

**13c · Invalid required manifest** — Scan

- **Applies** — An active, complete manifest requires a known strict grammar.
- **Confirm** — The matching parser rejects the file reproducibly at a recorded path and offset.
- **Guard** — Exclude negative fixtures, templates, truncated reads and permissive dialects.
- **Retest** — Parse the corrected file with the same grammar. Build status stays separate.

### 14 · Dependencies

**14a · Missing local dependency** — Scan

- **Applies** — A supported manifest declares a mandatory literal relative dependency within a complete source tree.
- **Confirm** — The referenced location is absent under the manifest resolver's documented path rules.
- **Guard** — Exclude generated paths, missing submodules, optional targets and unsupported resolver syntax.
- **Retest** — Resolve the dependency from a fresh complete snapshot.

**14b · Inconsistent dependency lock** — Scan

- **Applies** — A supported manifest and mandatory lock use directly comparable exact versions.
- **Confirm** — The locked direct dependency differs from the required exact version for the same package and target.
- **Guard** — Exclude aliases, overrides, version ranges and workspace indirection unless fully resolved.
- **Retest** — Confirm exact versions agree and frozen installation succeeds.

### 15 · Portability

**15a · Target path collision** — Scan

- **Applies** — A distribution maps distinct required files into one target directory with a known case-insensitive policy.
- **Confirm** — Two paths resolve to the same target name under that policy.
- **Guard** — Use actual installation mappings and exclude mutually exclusive target variants.
- **Retest** — Recheck destination uniqueness and verify both files survive installation.

**15b · Platform-specific behavior** — Verify

- **Probe** — Follow values through production formatting and the matching test expectation. Check native path separators versus portable strings, case and line endings. Identify whether the product or the test is at fault. Use 13a for missing setup prerequisites alone.
- **Applies** — The same workflow is supported on multiple native targets.
- **Confirm** — Equivalent fixtures pass on one target and fail on another due to demonstrated platform semantics.
- **Guard** — Match versions, permissions and prerequisites. Route common failures to correctness.
- **Retest** — Repeat the original scenario natively on every affected target.

### 16 · Documentation usefulness

**16a · Missing first-use step** — Review

- **Applies** — A first-use workflow is intended and all supplied guidance and entry points are available for review.
- **Confirm** — A necessary setup or invocation step cannot be found in any supported entry point and blocks first use.
- **Guard** — Accept inline help, working examples and assumed audience prerequisites.
- **Retest** — Have a fresh user reach the expected first result using the revised guidance.

**16b · Missing consequence warning** — Review

- **Applies** — A supported operation has an intentional irreversible effect.
- **Confirm** — Neither guidance nor the interface discloses a material, non-obvious effect before commitment.
- **Guard** — Unexpected damage belongs to data integrity. Count timely in-product warnings.
- **Retest** — Walk the normal workflow and verify the consequence is clear before commitment.

**16c · Documentation economy** — Review

- **Applies** — Maintained guidance for a shared audience and workflow.
- **Confirm** — Cite parallel instructions with the same purpose, audience and prerequisites. Describe the maintenance cost and one canonical home that preserves every necessary step.
- **Guard** — Retain independent distribution guides, safety reminders, translations and quick references where they serve distinct needs. Similar text alone is a review lead.
- **Retest** — Follow all entry points after consolidation. Check prerequisites, warnings, links and expected outcomes. Group repeated sections into one recommendation.

### 17 · Documentation accuracy

**17a · Broken local reference** — Scan

- **Applies** — A supported documentation format links to a literal local file in a complete published tree.
- **Confirm** — The exact target is absent under the renderer’s path rules, including a proven case mismatch.
- **Guard** — Ignore code samples, dynamic routes, generated destinations and unsupported syntax.
- **Retest** — Resolve the corrected link in the published layout.

**17b · Obsolete command** — Review

- **Probe** — Include built-in help and examples. Compare option spellings with registered aliases. Resolve executable and output paths from the documented working directory. Group repeated references to one wrong spelling.
- **Applies** — Versioned instructions show an invocation.
- **Confirm** — The example contradicts the authoritative interface for that release and no supported alias exists.
- **Guard** — Exclude examples for other versions. Route broken implementations of valid commands to correctness.
- **Retest** — Replay the revised command against the matching release and compare output.

**17c · Contradicted factual claim** — Review

- **Applies** — A current material statement describes a measured result or verification event.
- **Confirm** — An authoritative record directly contradicts the statement for the same revision, environment and scope.
- **Guard** — Missing proof is unknown. Route broken promised behavior to its technical owner.
- **Retest** — Reconcile the statement with the matching record without weakening product commitments.

### 18 · Presentation within documentation

**18a · Unreadable instructions** — Review

- **Applies** — The intended renderer presents required guidance.
- **Confirm** — Rendering clips, hides or merges essential text so the reader cannot recover a required step.
- **Guard** — Exclude stylistic preferences and content accessible by normal scrolling.
- **Retest** — Render again and verify users can read and copy the complete step.

**18b · Ambiguous labels** — Review

- **Applies** — Guidance directs readers to distinct actions or artifacts.
- **Confirm** — Identical labels obscure a consequential choice and surrounding text provides no distinction.
- **Guard** — Exclude interchangeable mirrors and labels clearly qualified by headings.
- **Retest** — Verify each choice can be identified by purpose or target before selection.

### 19 · Generated-content indicators

Optional view of existing findings only. Link confirmed stale session material (01b), redundant policy (04a), simulated success (06b) and contradicted claims (17c). Do not infer authorship, invent a second finding or change the verdict.

### 20 · Maintainability

**20a · Change isolation** — Review

- **Applies** — A representative maintenance change has an agreed scope.
- **Confirm** — A change exercise shows unrelated behavior must change despite a commitment to preserve it.
- **Guard** — Skip inferred difficulty, expected caller updates and defects already attributed to architecture.
- **Retest** — Repeat the change and demonstrate unchanged behavior outside scope.

### 21 · Change history

**21a · Release traceability** — Review

- **Applies** — A release must be traceable and complete history is available.
- **Confirm** — The published revision identifier resolves to a different release or cannot be resolved in the authoritative history.
- **Guard** — Partial clones, ZIPs and absent history leave this unknown.
- **Retest** — Resolve the corrected identifier to the source used for the release.

**21b · Change rationale** — Review

- **Applies** — A named process requires a decision record for a specific change.
- **Confirm** — The complete change record lacks the required rationale across commits and linked records.
- **Guard** — Accept equivalent records and squash merges, and leave inaccessible records unknown.
- **Retest** — Trace the change to its decision and documented trade-offs.

### 22 · Releases

**22a · Package contents** — Scan

- **Applies** — A complete artifact and authoritative target-specific file list are supplied.
- **Confirm** — An explicitly required file is missing from the matching package inventory.
- **Guard** — Exclude optional, platform-specific and installer-generated files.
- **Retest** — Compare the rebuilt package against the same required file list.

**22b · Installation and launch** — Verify

- **Applies** — A packaged installation path is supported.
- **Confirm** — Clean-target evidence shows the documented install or first launch fails with prerequisites satisfied.
- **Guard** — Route a proven missing file to 22a or a wrong command to 17.
- **Retest** — Install and launch the corrected release on the affected clean target.

**22c · Removal and upgrade** — Verify

- **Applies** — A removal or upgrade contract exists.
- **Confirm** — Before-and-after evidence shows obsolete installed components still run or conflict with the replacement.
- **Guard** — Exclude intentional shared services and preserved user settings, and route user data loss to 09.
- **Retest** — Repeat the affected transition and verify only intended components remain active.

### 23 · Usability and accessibility

**23a · Accessible interaction** — Verify

- **Applies** — A user workflow requires an identified input or assistive method.
- **Confirm** — Task evidence shows a required control cannot be reached, identified or activated using that method.
- **Guard** — Accept a documented equivalent accessible route.
- **Retest** — Complete the workflow with the affected method on the target platform.

**23b · Automation interface** — Verify

- **Applies** — A command exposes a documented machine-readable interface.
- **Confirm** — Captured status, stream or format contradicts the interface contract despite a correct underlying operation.
- **Guard** — Exclude interactive modes and route underlying operation failures to their cause.
- **Retest** — Replay the invocation and validate status and parsed output against the contract.

### 24 · Configuration

**24a · Settings precedence** — Verify

- **Applies** — Settings can come from more than one source.
- **Confirm** — Effective configuration differs from the declared precedence for conflicting valid values.
- **Guard** — Check the active profile and exclude mandatory policy overrides.
- **Retest** — Repeat with distinct values from each source and confirm the intended winner.

**24b · Invalid configuration** — Verify

- **Applies** — A documented fallback or rejection policy applies.
- **Confirm** — An invalid value is silently accepted or replaced contrary to the stated policy.
- **Guard** — Exclude supported coercions and settings for inactive components.
- **Retest** — Verify invalid, missing and valid cases follow their respective policies.

### 25 · Diagnostics

**25a · Actionable diagnostics** — Review

- **Applies** — An operator must recover from a known failure.
- **Confirm** — The supplied output and available guidance leave distinct recovery actions indistinguishable.
- **Guard** — Accept a brief message or documented code and avoid demanding sensitive details.
- **Retest** — Demonstrate that the operator can select the appropriate next step from the output.

**25b · Bounded logging** — Verify

- **Applies** — Persistent logs have a retention or storage limit.
- **Confirm** — Observed retained logs exceed that limit after scheduled cleanup has run.
- **Guard** — Include external rotation and documented grace periods in the assessment.
- **Retest** — Repeat the logging workload through cleanup and check retained size or age.

### 26 · Distribution rights

**26a · Distribution notices** — Review

- **Applies** — A shipped component has a verified notice obligation.
- **Confirm** — The complete distribution lacks the specific notice required for that component and version.
- **Guard** — Accept permitted consolidated notices and refer uncertain obligations for qualified review.
- **Retest** — Locate the required notice in the corrected distribution.

**26b · Conflicting terms** — Review

- **Applies** — Multiple explicit licensing statements cover the same material and revision.
- **Confirm** — Published statements give incompatible directions for that material without an explanation.
- **Guard** — Exclude dual licensing, exceptions and separately licensed components.
- **Retest** — Verify the rights holder has clarified which terms apply to each component.

### 27 · Systems engineering

**27a · Risk control traceability** — Review

- **Applies** — A named high-consequence risk requires a documented control chain.
- **Confirm** — The complete required record cannot connect the risk to a control and its verification criterion.
- **Guard** — Accept lightweight references and distinguish missing evidence from an actual control failure.
- **Retest** — Follow the risk through the control to a concrete acceptance criterion.

**27b · Interface agreement** — Review

- **Applies** — Independently maintained components exchange defined data.
- **Confirm** — Active producer and consumer contracts disagree on units, format or sequencing for the same interface version.
- **Guard** — Exclude adapters and negotiated versions, and link any resulting symptom once.
- **Retest** — Reconcile both contracts and check a shared example end to end.

### 28 · Fitness for purpose

**28a · Deployment fit** — Review

- **Applies** — A required operating constraint has no other rule owner.
- **Confirm** — A mandatory prerequisite conflicts with the intended environment, such as a required account where anonymous use is mandatory.
- **Guard** — Check for a supported alternative and route already covered constraints to their specific owner.
- **Retest** — Demonstrate a supported workflow meeting the original operating constraint.

