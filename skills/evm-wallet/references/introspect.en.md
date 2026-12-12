# Contract structure and exit diagnostics

[简体中文](introspect.md) · **English**

Start with a contract address to inspect what is deployed, what state is available, and which exit may be possible. `transaction.analyze` describes an observed transaction, while `contract.introspect` and `contract.diagnose` inspect a contract at a selected block. Their scope is read-only evidence and prerequisites.

## Commands and configuration

```bash
python contract.py introspect --describe
python contract.py diagnose --describe
python contract.py selector --signature 'redeemToken(address,uint256)'
python contract.py introspect --chain arbitrum --address "$CONTRACT"
python contract.py introspect --chain arbitrum --address "$CONTRACT" --view full
python contract.py diagnose --chain arbitrum --address "$CONTRACT" \
  --account "$ACCOUNT" --amount '15' --amount-unit shares --view full
```

Configure the chain and RPC CSV first. The commands use configured Blockscout, Sourcify V2, and Etherscan sources for verified ABI and source. For example, if verification is unavailable on Arbitrum, you can enable `sourcify=true` in its existing `[chains.arbitrum]` section or configure another supported source. Put API keys in `explorers.local.toml`. Use `--no-external` to disable verification providers and report unknowns wherever a reliable ABI is unavailable.

These commands operate without wallet keys. `account` takes a public address. `selector` works without configuration or network access. Use snake_case fields in JSON and Python, for example `amount_raw`, `amount_unit`, `max_requests` and `include_source`. The two inspection commands default to `summary`.

## Output and status

| Field in `data` | Meaning |
|---|---|
| `structure` | Proxy layers, code/storage/call addresses, effective implementation, resolution status, alternatives, and depth limits |
| `abi` | Effective business ABI, provider, address, verification status, and count. Null when unavailable |
| `probes` | Target, full signature, arguments, caller, block, status, raw bytes, and decoded or named values |
| `relations` | Nodes, roles, code and verification evidence, getter-backed edges, and truncation coverage |
| `semantics` | File and line evidence for modifiers, `require` expressions, member calls and internal call candidates. Null when unavailable |
| `patterns` and `patterns_status` | Recognized patterns and coverage. The full view includes signature and relationship evidence |
| `verdict` | Diagnostic exit candidate, checks, blockers, and unknowns |
| `block` and `checked_at` | Pinned block number, hash, canonicality, and check time |
| `components`, `issues` and `enhancements_missing` | Component coverage, structured problems, and optional gaps |
| `capabilities` | HTTP and logical RPC counts, budgets, and omitted probes |

`analysis_status=complete` means that root structure, the effective ABI, and the canonical block check are complete. Read `verdict.answer` separately for exit conditions. A failure to establish the root RPC, block or code returns an error with the structure already known. An address with no code at the pinned block returns `NOT_A_CONTRACT` with that block and `code_bytes=0`.

`summary` limits the complete JSON envelope, including the newline, to 2,048 UTF-8 bytes. The summary omits full ABI, source and calldata. `truncated`, `trimmed`, `verdict.blocker_count` and `verdict.unknown_count` report what was omitted. Use `--view full` for complete entry parameters, raw responses and evidence. The full view includes snippets by default. Add `--include-source` there for full source text.

## Proxies and cache validity

- Recognized structures include EIP-1967 implementation/beacon slots, legacy Zeppelin, EIP-1822, the exact EIP-1167 runtime template, and EIP-7702 delegation markers. A legacy Zeppelin match reports `proxy_type=zeppelin-legacy` and `pointer_evidence=legacy_implementation_slot`. The inspector also tries to read `layers[].proxy_admin` at the pinned block.
- A read-only `implementation()` from a verified ABI can provide a candidate. Getter-only evidence yields `proxy_type=getter_inferred`, `is_proxy=null` and `resolution_status=partial`. The effective implementation remains unknown. Explorer-reported implementations can also provide candidates.
- Implementation pointers are read on every run. An upgrade can change a pointer while leaving the proxy's code hash unchanged.
- Each layer distinguishes `code_address`, `storage_address`, and `call_address`. Read user state through the proxy with the effective implementation ABI. Proxy management entries are available separately in `management_abi`.
- The default traversal follows up to four implementation hops and detects loops, empty code and depth limits. Fixed pointers may be followed across layers. An unresolved storage context returns `PROXY_CONTEXT_UNRESOLVED`.
- RPC pointer evidence takes precedence over current explorer labels. ABI and source must correspond to the inspected code. When code differs at a historical block, report unavailable evidence separately from explicitly unverified code.
- Static ABI and source responses are cached for one hour by chain, address and code hash. Lexical analysis also keys on the source hash, path, ABI and parser version. Dynamic state and verdicts are fresh each run. `--no-cache` refreshes static material and preserves deduplication within the run.

## State probes and relationships

```bash
python contract.py introspect --chain arbitrum --address "$CONTRACT" \
  --account "$ACCOUNT" --functions "[\"getCash()\",{\"function\":\"balanceOf(address)\",\"args\":[\"$ACCOUNT\"]}]" --view full
python contract.py introspect --chain arbitrum --address "$CONTRACT" \
  --max-probes 25 --max-nodes 10 --max-requests 150 --time-budget-seconds 60 --no-semantics
```

Auto mode selects `view` and `pure` methods from the effective ABI. It prioritizes no-argument identity, token, Core, asset, pause and liquidity methods. Supplying `functions` selects that list by default. An explicit `--auto` merges the automatic list. Use full signatures for overloads. The automatic list marks methods that need unknown arguments as `skipped_requires_arguments`. An explicit `account` can fill the account for `balanceOf`, `maxRedeem` and `maxWithdraw`. A spender must come from the caller for an allowance probe. Relationship getters run as a separate bounded task.

The tool batches up to 20 independent `eth_call` requests, preserving `msg.sender`. Tuple, array and bytes outputs are decoded recursively. Failure rows retain raw bytes where available and distinguish `reverted`, `timeout`, `rejected` and `decode_failed`. Unsupported batching or eligible transport rejections can fall back to a bounded number of individual reads. Probes and diagnostics are restricted to read-only methods. Beacon discovery uses the standard `implementation()` query.

`tokenURI` and `uri` require explicit selection and return their strings only. Source paths, comments and returned URI strings are evidence to inspect.

Relations come from allowlisted no-argument address getters in the effective ABI. `introspect` displays immediate relationships. `diagnose` can follow up to two relationship hops for required dependencies such as Core to Validator. The 10-node default includes proxy, implementation and related addresses. Repeated addresses are merged with their roles, and the graph reports truncation.

## Source evidence

By default the tool processes one main implementation source file. `--max-source-files` can expand the files already returned by the provider. Files and imports are identified as evidence paths. The source text cap is 2 MiB per contract. An unidentified main file stays unknown.

The scanner distinguishes comments, strings, declarations without bodies, and function definitions. Matches include qualified contract names and signatures. Ambiguous definitions, complex declarations, inheritance and inline assembly may leave gaps. `semantics_partial`, `snippet_truncated` and `expr_truncated` mark incomplete evidence.

Source `require` clauses are lexical evidence. An `onlyCore` route needs a caller check, evidence that the modifier applies, and a matching on-chain `core()` relationship. `onlyOwner` supplies a caller constraint. Uncovered external callbacks or unverified dependencies remain unknown even when a contract reports sufficient cash.

## Diagnostics and amounts

Choose either `amount` in human-readable units or `amount_raw` in smallest units and supply a positive value. `amount_unit=shares` is the default. Use `assets` for underlying assets. If precision is unavailable, a raw amount can still be used, and its formatted value may be null.

You can start `diagnose` with an address only. Missing account or amount leaves dependent checks pending or unknown and the full exit calldata unavailable. `entry` is a candidate supported by ABI or source evidence. Exit diagnostics read prerequisites and do not run non-view exit methods.

| `verdict.answer` | Interpretation |
|---|---|
| `likely_no` | An observed prerequisite failed |
| `unknown` | A blocker-level unknown, a missing input or route, or an uncovered critical path remains |
| `likely_yes` | The supported checks passed at the selected block and no blocker-level unknown remains |

`compound_gtoken` describes the Gravity GToken variant. It checks Core pause and listing status, share balance, cash, and Validator evidence. Gross amounts require source evidence for the exchange-rate scaling formula. Non-view notifications after redemption remain unknown. If fee implementation or precision is unavailable, fee and net amounts remain unknown.

`erc4626` maps shares to `redeem` and assets to `withdraw`. It checks methods such as `maxRedeem`, `maxWithdraw`, `previewRedeem` and `previewWithdraw`. `convertToAssets` is an ideal conversion and the preview reflects the inspected state. Uncovered custom guards, external calls, and missing source coverage can remain blockers.

## Extend the pattern library

Built-in definitions live in `evmkit/patterns`. Each YAML `id` matches its filename. Matching uses full function signatures and observed relationships. The loader accepts bundled definitions and rejects duplicate keys, executable tags, aliases and excessive nesting.

Rules cover `match`, `entries`, `checks`, `asset_binding`, `reads`, `reads_by_unit`, `source_guards`, `route_guard`, `equations`, `unknowns`, and `estimate`. Targets are bound through observed relationships. Runtime probes require a compatible ABI and read-only mutability. Amount formulas use bounded `ref`, `add`, `sub`, `mul`, `div_floor` and `div_ceil` operations.

Add a complete YAML definition for a protocol that fits the existing operation set. New operations require a separate implementation and verification. A match establishes compatible interface evidence.

## Budgets and recovery

| Option | Default | Accepted range |
|---|---|---|
| `time_budget_seconds` | 60 seconds | 1–600 |
| `max_requests` | 150 HTTP requests | 5–5,000 |
| `max_probes` | 50 | 1–500 |
| `max_nodes` | 10 | 1–100 |
| `max_proxy_depth` | 4 hops | 1–16 |
| `max_source_files` | 1 | 0–20 |

Logical RPC calls have their own count. HTTP budgets include Chain ID validation and explorer requests. The inspection reserves a final canonicality check when feasible. Failure or reorganization degrades the verdict to `unknown`. Each transport call also has its own timeout.

For `ABI_UNAVAILABLE` or `ABI_REQUIRED`, check enabled verification sources, access, and implementation coverage. Supply the exact explicit ABI if available. Non-view guards, unverified dependencies, exhausted budgets, and missing decimals stay unknown. Actual execution uses the established `raw` or `contract` write flow with user authorization and a preview. [Execution and recovery](toolkit.en.md#transaction-execution-and-recovery)

## Verification recorded in the source documentation

A public Arbitrum sample resolved two proxy layers and an effective ABI, extracted main-file source evidence, and matched a GToken pattern. Core pause, listing and cash checks were readable. The Validator implementation was unverified in the available data and the non-view notification path remained untested. With no account, balance and eligibility stayed unknown and `entry=null`.

That verification used public read-only endpoints, temporary configuration and disabled broadcast. Synthetic cases also exercised three ERC-4626 verdicts, changing proxy pointers, batch fallback, pattern extension, source/rule parsing and summary bounds.

Both commands report `patterns_status`. With `complete`, an empty pattern list means there was no match in the inspected evidence. `partial` or `unavailable` indicates a gap in ABI, relationships, budget, or snapshot evidence.

Pattern commands require PyYAML. If you get `DEPENDENCY_MISSING`, install dependencies with the same interpreter using `python -m pip install -r requirements.txt`. Static help remains available.
