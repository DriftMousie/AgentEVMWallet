# Transaction analysis reference

[简体中文](analysis.md) · **English**

Run commands from the toolkit root. Analysis does not sign or broadcast. The analysis, decoding, inspection, template export, address history, chain probe and event read CLI commands run without loading wallet keys. For Python reads, use `Toolkit(Config(load_wallets=False))`.

## Entry points and defaults

```bash
# Basic transaction and receipt.
python transaction.py inspect --chain base --hash "$TX_HASH"

# Resolve a selector automatically.
python transaction.py decode --chain base --hash "$TX_HASH"

# Keep the complete JSON envelope within 2,048 UTF-8 bytes.
python transaction.py analyze --chain base --hash "$TX_HASH" --view summary

# Show input, events, amounts, counterparties, balances, risks, and internal calls.
python transaction.py analyze --chain base --hash "$TX_HASH"

# Use configured RPC endpoints without explorer or 4byte HTTP requests.
python transaction.py analyze --chain base --hash "$TX_HASH" --no-external

# Keep ordinary RPC reads, events and block balance comparisons.
python transaction.py analyze --chain base --hash "$TX_HASH" --no-external --no-trace

# Require complete callTracer output and transaction-level prestate diff.
python transaction.py analyze --chain base --hash "$TX_HASH" --require-trace

# Add addresses and ERC-20 tokens to the balance checks.
python transaction.py analyze --chain base --hash "$TX_HASH" \
  --addresses "[\"$OWNER\"]" --tokens "[\"$TOKEN\"]"

# Decode standard event layouts automatically.
python events.py read --chain base --contract "$TOKEN" --from-block 100 --to-block 200
```

Supply the actual chain and full transaction hash. The toolkit keeps calldata as returned by the RPC and uses recognized layouts for nested input. `--no-external` still allows RPC for transactions, receipts, metadata and historical state. `--no-trace` disables trace and internal transaction enrichment while preserving ordinary RPC and enabled ABI queries.

## Selectors, standard ABIs and ambiguity

Supported presets are `erc20`, `erc721`, `erc1155`, `weth`, `erc4626`, `uniswap_v2_router`, `dex_v2_pair`, `uniswap_v3_pool`, `pancake_v3_pool`, `delegation_manager` and `erc1271`.

```bash
python contract.py functions --abi erc721
python transaction.py decode --chain base --hash "$TX_HASH" --abi erc20
python transaction.py decode --chain base --hash "$TX_HASH" --signature 'approve(address,uint256)'
```

Decoding precedence is explicit ABI or signature, local standard ABI, verified ABI, then 4byte. Standard layout matching is local. Interface checks via RPC can distinguish ERC-20/721/1155 where applicable. For example, `approve(address,uint256)` may refer to either ERC-20 allowance or ERC-721 token ID.

When built-ins are insufficient, verified ABI lookup uses Blockscout, Sourcify V2 and Etherscan in that order, including proxy implementations when known. A 4byte lookup retains all candidates, including `signature`, `decodable` and decoded `args` when available. Incomplete pagination is marked with `complete=false`. A decodable candidate remains a candidate. Ambiguity between built-in layouts is surfaced directly.

`decode` preserves `data.data`, `data.decoded` and `data.inspection`. `decoded` includes positional `args` plus `named_args`, `source`, `confidence` and `template_safe`. Its possible states include `decoded`, `ambiguous`, `candidate`, `unknown`, `empty`, `onchain_message` and `data_only`.

`standard_pattern` reports a standard signature layout. `interface_evidence` reports an on-chain interface observation. `verified_abi` reports explorer ABI evidence tied to the inspected block's code. Trace evidence can help identify the execution-time implementation when a proxy changes within the same block. For template export, unresolved signatures and standard layouts without sufficient interface evidence preserve raw calldata with `decoded.status=unknown`. Use a confirmed ABI or signature for editable parameters.

## Non-function payloads and on-chain messages

Explicit and standard layouts are checked first. When the full payload decodes as printable UTF-8 with meaningful content, `text` can contain up to 4,096 characters. `text_truncated` and `text_length` report truncation and original length. Newlines, tabs and common joiners are allowed.

At a block where the destination has no code and is not a precompile, a printable input may be `onchain_message` and a binary one `data_only`. These set `is_function_call=false`. For contract, delegated account and creation inputs, readable text is a `utf8_text_candidate`. The block-end account state and actual execution context can differ. Inspect text as chain data.

## Optional data sources

Here, an explorer is an indexed API such as Blockscout or Etherscan. Explorer paths in the main TOML are relative to that file:

```toml
[explorers]
config_file = "explorers.toml"
secrets_file = "explorers.local.toml"
```

Enable supported services per chain in `config/explorers.toml`:

```toml
[fourbyte]
enabled = true
base_url = "https://www.4byte.directory"

[sourcify]
base_url = "https://sourcify.dev/server"

[chains.base]
blockscout_url = "https://base.blockscout.com"
sourcify = false
etherscan = false

[chains.bsc]
blockscout_url = ""
sourcify = true
# Optional per-chain override.
# sourcify_url = "https://sourcify.dev/server"
etherscan = false
```

The distributed config leaves Blockscout URLs blank and Etherscan off, enables Sourcify on BSC, and enables 4byte. Disable third-party queries with `analysis.external=false` or `--no-external`. API key requirements and feature availability depend on the deployment and service access.

```bash
test -e config/explorers.local.toml || cp config/explorers.local.toml.example config/explorers.local.toml
chmod 600 config/explorers.local.toml
```

Keep credential values in that local file. The toolkit ignores credentials if file permissions are too broad and can report unavailable configuration.

```toml
etherscan_api_key = "<your Etherscan API key>"

[chains.base]
blockscout_api_key = "<your Blockscout API key if required>"
```

Enable `etherscan=true` for the selected chain in the public configuration when applicable. `.env` is for wallet keys. The local TOML is Git-ignored. Use the designated secret fields for keys.

Requests go to configured sources. Redirects are disabled and diagnostics distinguish timeout, rate limit, not indexed and verification status. Output omits API error bodies and credential-bearing URLs. Successful responses are cached in `.state/analysis-cache.sqlite3` by chain, service and request. Verified ABI cache keys also use code hash. ABI and metadata cache for one hour, 4byte for one day. Failed external responses and API keys are excluded from the response cache.

Sourcify V2 uses `/v2/contract/{chainId}/{address}` with ABI, compilation names, deployment identity and runtime code fields. `runtimeMatch=match` or `exact_match` establishes runtime verification, with a runtime hash check when provided. Creation-only verification, runtime mismatch, and missing entries provide no verified runtime ABI. A 404 leaves the verification state unknown.

`verification_by_source` preserves each provider's evidence. Across providers, explicit verification takes priority. With only explicit unverified evidence, `is_verified=false`. With insufficient evidence, `is_verified=null`. Explorer metadata is generally current. Historical RPC metadata is reused per address and block within a run.

## Output and amounts

| Field in `data` | Meaning |
|---|---|
| `inspection` | Transaction, receipt, status and execution fee evidence |
| `input_decode` | Top-level input, sources, candidates and named arguments |
| `decoded_events` | Per-log address, index and decoded event |
| `amounts` | Argument and native-value amount annotations |
| `sender` and `counterpart` | Account identity, verification, proxy and delegated EOA evidence |
| `balance_changes` | Transaction-level native diff, token logs and block-level balance differences |
| `internal_calls` | Call tree or explorer summary with provenance and coverage |
| `fund_flows` | Native, ERC-20 and NFT movement for the focal address |
| `token_metadata` | At-block metadata for log emitters and identified assets, with optional latest-state display references |
| `suggested_next` and `issues` | Structured follow-ups and core issues |
| `cached`, `analyzed_at` and `cache` | Snapshot status and timing, canonicality check time, and current request count |
| `classification` | Intent, interface evidence, confidence and commitment |
| `risks` | Rule codes, descriptions and optional call paths |
| `analysis_profile` and `analysis_status` | Coverage under `standard` or `strict_trace` |
| `core_status` and `warnings` | Input/event decoding coverage and core issues |
| `enhancements_missing` | Optional gaps with capability, source, reason and message |

For example, a log row's `decoded` value might be:

```json
{
  "status": "decoded",
  "event": "Approval",
  "args": {
    "owner": "0x1111111111111111111111111111111111111111",
    "spender": "0x2222222222222222222222222222222222222222",
    "value": "10000000000000000"
  },
  "amount_readable": "0.01 WETH",
  "source": "builtin"
}
```

Standard layouts cover `Transfer`, `Approval`, `ApprovalForAll`, `TransferSingle`, `TransferBatch`, WETH deposit and withdrawal, ERC-4626 deposit and withdrawal, and the DEX events below. ERC-20/721 layouts are distinguished by indexed fields and data. Unknown logs retain original hex.

`events.read` reports raw range coverage in `complete`, enrichment coverage in `enrichment_status`, and core decoding in `analysis_status`. Optional gaps go in `enhancements_missing`.

Amount annotations include `raw`, `token_address`, `decimals`, `symbol`, `amount`, `amount_readable`, `source` and `block`. Missing metadata can leave formatted amounts null. ERC-20 and WETH amounts use the log emitter's precision. ERC-4626 distinguishes the underlying asset and share token. NFT IDs stay in integer units, ERC-1155 quantities are integers, and native value uses the chain's native precision.

## V2 path amounts and DEX pool events

`uniswap_v2_router` covers six exact-input or exact-output swap methods and three fee-on-transfer variants. [V2 Router01](https://github.com/Uniswap/v2-periphery/blob/master/contracts/interfaces/IUniswapV2Router01.sol) · [V2 Router02](https://github.com/Uniswap/v2-periphery/blob/master/contracts/interfaces/IUniswapV2Router02.sol)

| Parameter | Asset | `amounts.role` |
|---|---|---|
| `amountIn` | `path[0]` | `input_exact` |
| `amountInMax` | `path[0]` | `input_maximum` |
| `amountOut` | `path[-1]` | `output_exact` |
| `amountOutMin` | `path[-1]` | `output_minimum` |

A known custom ABI with matching `uint256` names and `address[] path` can use `binding.source=abi_parameter_convention`. Built-in layouts use `builtin_router`. A path needs at least two valid nonzero addresses. 4byte candidates stay unresolved. Keep raw amounts when precision is missing. Input amounts and minimums describe constraints. Confirm actual fills and net movements using receipts and balance evidence.

Native variants use transaction or frame `value` with native decimals, identifying a wrapped path token separately in `wrapped_token_address`. Native output bounds are in native units. In `swapETHForExactTokens`, value is a maximum and part may be returned. An explicit known signature can resolve local parameter positions. Custom signatures without names may leave amount roles unknown.

| Pool family | Built-in events |
|---|---|
| V2 pair | Swap, Mint, Burn, Sync |
| Uniswap V3 | Swap, Mint, Burn, Collect, Flash, Initialize |
| Pancake V3 | Same family, with protocol fee fields in the Swap layout |

Matching uses the topic, indexed layout and canonical ABI bytes. Pool identity is a separate question. [V2 pair events](https://github.com/Uniswap/v2-core/blob/master/contracts/interfaces/IUniswapV2Pair.sol) · [Uniswap V3 pool events](https://github.com/Uniswap/v3-core/blob/main/contracts/interfaces/pool/IUniswapV3PoolEvents.sol) · [Pancake V3 pool events](https://github.com/pancakeswap/pancake-v3-contracts/blob/main/projects/v3-core/contracts/interfaces/pool/IPancakeV3PoolEvents.sol)

Pool amounts use historical `token0()` and `token1()` from the emitting pool and each asset's own precision. `amounts.binding` records the pool address, getter and block. Asset lookup failures preserve the decoded event and raw values. V2 Swap amounts have `pool_input` and `pool_output` roles. Sync reports `reserve`. V3 signed deltas use `role=pool_delta` with positive amounts entering the pool. Protocol fees and Flash repayments are labeled separately. Liquidity, tick and sqrtPriceX96 retain their own units. Transfer flows are counted independently of swap and liquidity events.

WETH and ERC-4626 use their own event layouts. Supported DEX decoding covers the listed layouts. Packed V3 paths, Universal Router command streams and arbitrary aggregator instructions remain outside this scope.

## Counterparties and internal calls

`sender` and `counterpart` share identity fields for addresses, names, account type, contract code, verification and proxy implementation. `account_type` can be `eoa`, `contract`, `delegated_eoa` or `unknown`. Names prefer token metadata, then explorer names. Unknown booleans are null.

- EIP-1967, legacy Zeppelin, EIP-1167 and EIP-7702 evidence can identify implementation candidates. `implementation_scope=block_end` comes from code and storage at the end of the block.
- A directly observed top-level DELEGATECALL can establish `transaction_trace` scope. Multiple implementations stay in `executed_implementations`.
- Current explorer metadata has separate `current_explorer_implementations` and `current_explorer_proxy_type` fields. Explorer EIP-7702 hints can supplement missing RPC code evidence and have current-explorer scope.
- `creator_address`, `creation_transaction_hash`, `has_transactions`, `transactions_count`, `activity_scope` and `identity_sources` preserve provenance. Activity describes indexed ordinary transactions. Missing counts remain unknown.

The primary trace is `debug_traceTransaction` with callTracer. The root has `path=[]`. DELEGATECALL uses its code address for ABI lookup and execution context for state. Reverted frames and descendants are `committed=false`. `may_carry_value` is a CALL, CREATE, CREATE2 or SELFDESTRUCT type capability. `is_value_transfer=true` requires a positive committed value. `null` means available evidence cannot settle the question.

If trace RPC is unavailable, a configured Blockscout provider can supply paginated internal transaction summaries. This component has partial coverage and may omit input, delegate calls or hierarchy. Standard mode treats a missing complete trace as an optional gap.

## Three balance change scopes

| Output | Scope | Evidence |
|---|---|---|
| `native_transaction` | `transaction` | prestateTracer native balance diff, including fee effects |
| `token_event_flows` | `transaction_events` | Receipt Transfer log activity, with `is_exact_balance_change=false` |
| `block_level` | `block` | End-of-block N−1 vs N balances, with `is_transaction_attribution=false` |

Default subjects include sender, destination and event participants. `--addresses` and `--tokens` add explicit subjects. Vault and ERC-20 calls and resolved events can identify token candidates. Failed transactions contribute no committed logs. A diff can identify zero delta for an unchanged account while leaving `pre_raw` and `post_raw` unknown. `execution_fee_paid_wei` is reported separately and may exclude additional fees.

Native historical reads use `eth_getBalance` and token reads use historical `balanceOf`. The requested block is preserved even when historical state is unavailable. Rebases, fees on transfer, nonstandard logs and other transactions in the block can affect these measurements. The analysis does not fork or replay the block.

Block coverage reports inapplicable candidates under `skipped_tokens`. Examples include known NFTs and inferred candidates whose first account returns empty `balanceOf` results at both boundaries. These candidates are excluded from planned pairs. A failed pair for an explicitly requested or evidenced ERC-20 keeps `status=unavailable` and its `pre_reason` and `post_reason`. Successful pairs remain available.

The final block hash check detects observed reorganizations. On a reorg, balance evidence is invalidated. If the check cannot run, `canonicality=unverified`. Use the available evidence scope in the conclusion.

## Required coverage and optional gaps

`analysis_profile=standard` requires resolved core input and events and checks basic receipt and canonicality issues. `empty`, `onchain_message` and `data_only` are resolved input states. Unknown or ambiguous decode, truncated logs, mined transactions missing receipts and observed reorgs can produce `analysis_status=partial` and `warnings`. Failure of basic RPC lookup returns `ok=false`.

Explorer, 4byte, identity, metadata, trace and historical balances are optional in standard mode. `enhancements_missing` deduplicates by capability, source and reason:

```json
{"capability":"abi","source":"etherscan","reason":"not_configured","message":"Optional abi from etherscan: not_configured"}
```

Reasons distinguish `not_configured`, `unsupported`, `unauthorized`, `rate_limited`, `timeout`, `history_unavailable` and `not_found`. `INPUT_UNRESOLVED` is a core issue even if missing ABI lookup is optional.

`--require-trace` sets `analysis_profile=strict_trace`, overrides config-level trace disablement, and requires both complete callTracer and usable prestate diff. It conflicts with explicit `--no-trace`. A missing, truncated or summary-only trace or pending transaction can report `REQUIRED_CALL_TRACE_UNAVAILABLE` or `REQUIRED_STATE_DIFF_UNAVAILABLE`. Other optional gaps keep their original status.

## Classification, risk and limits

Classification covers native transfers and value calls, token transfers and approvals, NFT transfers and approvals, wrapping/unwrapping, and ERC-4626 vault operations. It distinguishes interface patterns, probes and observed execution. An attempted action can have `committed=false`.

| Risk code | Evidence |
|---|---|
| `UNLIMITED_APPROVAL` | Confirmed ERC-20 approval of the maximum `uint256` |
| `UNVERIFIED_SPENDER` | Spender is a deployed contract and provider evidence explicitly says unverified. Any verified source takes priority. `identity` includes creator and activity evidence when available. |
| `SPENDER_VERIFICATION_UNKNOWN` | Lookup failed or has insufficient verification records |
| `OPERATOR_APPROVAL_ALL` | NFT `setApprovalForAll(true)` |

Risk `severity=warning` describes business risk. The envelope's `warnings` describe analysis coverage. Use code and behavior evidence for assessment. Provider labels, names and token symbols have data scope only.

The main TOML's `[analysis]` defaults are `external=true`, `trace=true`, 60 seconds, 300 requests, 1,000 frames, depth 64, 10 pages, 20 tokens and 20 addresses. Existing explicit configuration still takes precedence over defaults. Override individual options with CLI flags such as `--max-frames 2000` and `--time-budget-seconds 90`. Calls also have transport timeout and body size limits.

Within an analysis, successful historical calls, code, storage and balance reads are reused at the same block. Chain ID is checked on first use of each endpoint per run and checked on new endpoints after failover.

`capabilities.requests_used` and `requests_by_stage` count enhancement HTTP requests, including failed attempts. Stages include metadata, input decoding, amounts, events, trace, identity, block balances and canonicality. External lookup and Chain ID validation are counted separately. These totals exclude basic `inspect` requests and cache hits. `rpc_calls` and `rpc_calls_by_method` count logical subcalls because one batch can use one HTTP request. Snapshot hits report zero current requests in `cache.current_requests_used`. Up to two requests are reserved for final block checks where feasible.

`balance_changes.block_level_coverage` reports `planned_pairs`, `attempted_pairs`, `completed_pairs` and `omitted_pairs`. Analysis limits preserve the completed evidence and mark omissions. `max_frames` also limits enriched logs, while original logs remain in `inspection` or the raw fields of `events.read`. Basic lookup uses its own bounded retries and timeouts. With `ok=true`, still inspect component status and optional gaps.

## Fund flows

`fund_flows` defaults to the original sender. `--focus-address` changes the observed account and adds it to the balance checks. The calculation matches standard ERC-20/721 Transfer and ERC-1155 TransferSingle/TransferBatch logs independently of the supplied contract ABI.

| Field | Meaning |
|---|---|
| `native.spent_wei` and `native.received_wei` | Native outflow and inflow in committed CALL, CREATE, CREATE2 and SELFDESTRUCT frames |
| `native.refund_wei` | Evidence-backed native refund amount, when confirmed |
| `native.net_wei` | Spent minus received. Positive means net spent. |
| `native.fee_wei` and `native.net_with_fee_wei` | Observed address's EVM execution fee and net spend including that fee. Blob or L2 fees can be additional. |
| `native.balance_delta_wei` | Transaction-level native balance delta from prestate diff, if available |
| `tokens[].in`, `out` and `net` | Standard log inflow, outflow and in minus out in smallest units |
| `tokens[].address`, `symbol` and `decimals` | Address, symbol if known or `?`, precision if known or `null` |
| `tokens[].role` | `received` for positive net, `payment` for outflow paired with other asset intake, `sent` for other negative net, `mixed` for net zero |
| `nfts` | Address, standard, token ID, and in/out/net quantities |
| `status`, `tokens_status`, `confidence` and `scope` | Coverage and evidence scope. Standard log scope is `logs_derived`. |

Reverted frames and failed logs are excluded from committed movement. Self-transfers net to zero, and DELEGATECALL value does not add another transfer. A failed transaction can still consume the execution fee. When trace coverage is incomplete, native amounts can be null. `top_level_value_wei` is the supplied parameter. If trace plus execution fee disagrees with prestate, the result retains both and reports `native.reconciliation=mismatch_or_additional_fees` and partial coverage.

The fund flow status applies to standard logs and observed value transfers. Nonstandard contracts can change balances outside this evidence. `metadata_status` describes formatting coverage separately. Raw amounts and addresses remain available even when precision and symbol are missing.

## Log metadata and inferred intent

Metadata addresses are deduplicated before fetching. Asset methods can be read in batches of up to 20 `eth_call` requests, matched by response ID. Unsupported batching can fall back to eligible individual requests. Authorization or rate-limit failures avoid indiscriminate fallback. String and bytes32 symbols are supported. Preserve partial results from contracts that do not expose a metadata method.

Only affected historical batch items are retried once on an alternate RPC. When a node supplies an earliest available block, `enhancements_missing[].reason_detail` can include `earliest_available_block` and `rpc_name`. Subsequent state calls below that floor skip that node within the run. Other endpoints remain eligible.

If historical metadata remains unavailable, affected fields can be read at `latest` for display. Historical `decimals` and `symbol` retain observed values or null. Current values appear separately under `token_metadata[].latest` with `source=rpc@latest` and `block_mismatch=true`. The row reports `complete_from_latest` when the at-block and fallback values supply both fields. `latest_amount_readable` and any `net` or `got` display using these values are prefixed with `~`. Raw values, historical balances and historical metadata caching retain their own evidence.

`classification.type` remains the explicit classification. `inferred_intent` can add `value`, `confidence`, `evidence` and `scope` for payments, NFT purchases, token exchange, inflow, outflow and configured wrapped-native patterns. `wrapped_native_address` is an optional chain setting. Use address evidence for the wrapping contract.

Incomplete flows lower inference confidence. A possible approval with uncertain ABI semantics and explicit unverified spender evidence may produce low-confidence `approval_like` and `UNVERIFIED_SPENDER_CANDIDATE`. Use `inferred_intent` as an evidence-backed hypothesis.

## Summary and next steps

The interface defaults to `--view full`. `--view summary` compresses the existing analysis without reducing trace or lookup coverage. Its JSON envelope including newline is at most 2,048 UTF-8 bytes. It includes `status`, `analysis_status`, `intent`, `intent_confidence`, `net`, `got`, `fee`, compact `fund_flows`, risks, unknowns and follow-up guidance where space permits. Full inspection, raw calldata and complete logs are available in the full view.

The formatter trims display strings and asset detail first, then lower-priority risks and unknowns as needed. `risk_count`, `unknowns_count`, `token_count`, `nft_count` and `truncated` help interpret omissions. Unknown amounts are null. The displayed signs reflect spent and received directions, while full flow fields retain their documented arithmetic.

The full view also returns `unknowns` and `unknowns_count`. The summary trims that same list. An identical deadline in the top-level input and root trace yields one `DEADLINE_EXPIRED` risk. Distinct paths retain their own risks.

Partial analysis can return `ok=true` and `error=null` with `issues` or `data.suggested_next`. An error uses `error.suggested_next`. Follow-up suggestions can include `module`, `operation`, `params` and `reason`, or a path to existing data with requirements. Select read-only follow-ups with verified inputs. Only selector-matched signatures already obtained are suggested for `raw.decode`.

```bash
python transaction.py analyze --describe
python transaction.py plan --describe
python address.py history --describe
python address.py actions --describe
python raw.py patch --describe
python contract.py introspect --describe
python contract.py diagnose --describe
```

These detailed machine-readable help commands return purpose, schema, defaults and cost considerations without configuration, keys or network. Use the explicit chain for RPC requests. Actual time and request count depend on the selected providers and options.

## Address history and actions

```bash
python address.py history --chain bsc --address "$OWNER" --limit 50
python address.py history --chain bsc --address "$CONTRACT" --direction in --limit 50
python address.py actions --chain bsc --address "$OWNER" --limit 50
```

`history` defaults to the latest 50 ordinary transactions and accepts 1–200. `--direction` is `in`, `out` or `both`, and `--to` filters the target. It uses configured Blockscout `/addresses/{address}/transactions` or Etherscan V2 `account/txlist`. API keys are local to `explorers.local.toml`. Missing configuration, authentication, rate limits and empty results have distinct outcomes.

Normalized rows report `hash`, `block_number`, `timestamp`, `from`/`to`, `value_wei`, `selector`, `status` and `reported_function`. `resolved_function` uses matching local layouts, then the explorer's label, then the selector. It includes `name`, `signature`, `source`, `ambiguous` and `candidates`. Shared layouts such as ERC-20/721 `approve` require context to disambiguate.

`status` reports whether the requested window was filled. `complete` means the configured source and filter are exhausted. `next_cursor` can resume a partially consumed page. Cursors are tied to chain, address and filters. `actions` groups recent direct outgoing calls by target and selector with count, success, failed and unknown statuses. The aggregation is limited to the requested history window. It can leave the target's contract status null.

## Live preview with transaction.plan

```bash
python transaction.py plan --chain sepolia --hash "$TX_HASH" --include-inputs
python transaction.py plan --chain sepolia --hash "$TX_HASH" --address "$ACCOUNT"
```

Choose a `wallet` or `address` for live simulation. With neither, the chain and hash can still produce `status=template_only`, `preview=null` and `simulation.status=skipped` with `SIMULATION_SKIPPED_NO_SENDER`. The original recipient is preserved in this mode. A sender-dependent edit such as `recipient:self` requires a sender and can return `SENDER_REQUIRED` with the available template and candidates.

```bash
python transaction.py plan --chain base --hash "$TX_HASH" --wallet trading --abi erc20 \
  --override '{"amount":"2000000000000000000"}'
python transaction.py plan --chain bsc --hash "$TX_HASH" --wallet trading --abi uniswap_v2_router \
  --override '{"args":{"amountIn":"2000000000000000000"}}'
```

`override.amount` is a smallest-unit shortcut for a uniquely recognized principal input. `override.args` accepts a full array or a map of unique top-level argument names. Tuples and arrays use full top-level replacements. `value_wei` is a separate override. Repeated overrides of the same field are rejected.

The preview can update confirmed standard recipients to the supplied sender, with an explicit override taking precedence. Match `template_safe` before editing known arguments. Owner, proof, signature and deadline changes are caller-controlled. Unknown calldata can be carried through unchanged or edited using an explicit typed field map. Wallet secrets are unnecessary with a public sender address or template-only mode.

The result includes `template`, `parameter_diff`, `preview`, `source_status`, `template_safe` and `warnings`. Live preview reads pending nonce, balance, fees and simulation state. It reserves no nonce and writes no broadcast intent. The interface excludes `execute`, `skip_simulation` and `nonce`. Failures preserve the relevant template and diff with `ok=false`, `data.status=blocked` and follow-up guidance.

## Raw internal input and output options

```bash
python transaction.py analyze --chain sepolia --hash "$TX_HASH" --view full --include-inputs
```

Internal and declared calls include `selector`, `input_bytes` and `input_available`. Sizes include the four-byte selector. Missing input is null. Empty calldata is zero bytes. `--include-inputs` returns complete `input_raw` and the legacy `input` alias, while normal full output retains original top-level input in `inspection`. `--view summary` cannot be combined with `--include-inputs`.

The flag controls output fields. Full, summary and expanded-input views share the same versioned snapshot. `path`, `call_path` and `field_path` are arrays of indices. Receipt position and block log index describe different scopes.

## EIP-7702 and declared execution

`classification.type=eip7702_delegated_execution` includes `delegator`, `delegators`, `manager`, `confidence`, `status`, `evidence_scope`, `authorization_intents`, `delegation_accounts` and `requires_original_authorization_context`. Use trace and prestate evidence to connect a delegation to the actual execution. Sending an ordinary call from an already delegated EOA alone leaves execution type unproven. An authorization list can change a pointer in the transaction, so a prestate implementation may remain a candidate. Keep alternative accounts and current versus historical observations explicit. [EIP-7702](https://eips.ethereum.org/EIPS/eip-7702) · [ERC-1271](https://eips.ethereum.org/EIPS/eip-1271)

Known manager addresses are configured per chain in `delegation_managers`. The distributed config includes a Sepolia example. `redeemDelegations(bytes[],bytes32[],bytes[])` with selector `0xcef6d209` is decoded only for a known manager, canonical ABI data and the supported all-zero mode. Single-call `executionCalldata` has a 20-byte target, a 32-byte value and subsequent calldata. `declared_calls` records `source=encoded_execution`, zero-based `execution_index`, `execution_observed=false`, `committed=null` and `path=null`. Other modes and incomplete encodings are marked unsupported or partial. [ERC-7579 execution encoding](https://eips.ethereum.org/EIPS/eip-7579) · [DelegationManager interface](https://github.com/MetaMask/delegation-framework/blob/main/src/interfaces/IDelegationManager.sol)

For a known manager's outer transaction, a unique complete business call can become the preview. Multiple, missing or incomplete candidates return `CONTEXT_DEPENDENT_CALL` and `template=null` with candidate details. The outer manager bytes belong to the original authorization context. The toolkit prepares a supported business call without creating delegation authorizations or signatures.

## Selecting a call with take-call or take-candidate

```bash
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading \
  --take-call "$CONTRACT:$SELECTOR" --abi uniswap_v2_router \
  --override '{"recipient":"self","deadline":"now+1800"}'
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading --take-call 'path:0.1.2'
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading --take-call 'execution:0'
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading --take-candidate 0 --include-inputs
```

Choose one of `--take-candidate` and `--take-call`. `--take-candidate N` uses a zero-based displayed index. Known managers sort declared candidates by `execution_index`. Other complete traces sort eligible internal calls by path. Incomplete declarations prevent automatic selection, while a specific supported available execution can still be selected.

`--include-inputs` exposes `input_raw` in `candidates` and `source_call`. `template.data` contains the full payload. With no unique eligible candidate, the template stays null. Later ABI, input or simulation errors retain the selected call evidence where available.

A full `address:selector` requires a unique match in a complete callTracer trace, or a supported complete declared sequence when trace is unavailable. Use a precise `path:…` for an available frame in a truncated trace. `execution:N` selects a declared call. Path indices start at the root `[]` and are zero-based.

Observed selections require a committed ordinary CALL to a non-precompile with full calldata. A declared call needs a successful source receipt and keeps declaration-only provenance. Use the selected call's destination, value and bytes. Explicit ABI or signature applies to that call. `source_call` and `template.source` preserve the original caller context where known. `simulation_context` identifies the actual sender, and `simulation.details` preserves available revert bytes and decoding after failure.

### Semantic overrides and field maps

Use `recipient=self` or a full address, and `deadline` as integer seconds or `now+SECONDS` with a positive offset. The ABI can identify unique nested `recipient`, `to` or `receiver` address fields, and `deadline`, `expiry` or `validUntil` unsigned fields. Use explicit argument replacement for ambiguity. Duplicate edits conflict, and owners, proofs and signatures are caller-controlled.

For unresolved ABI, explicitly supply a typed `field_map`. The following indices are only examples:

```json
{
  "recipient": {"word": 6, "type": "address"},
  "deadline": {"word": 5, "type": "uint256", "unit": "seconds"}
}
```

These mappings address different full words after the selector. Choose reliable ABI editing or explicit raw field mapping. Packed and dynamic layouts require reliable layout evidence. Mapped calldata keeps `payload_unverified=true` and preserves the diff on failure. An edited deadline can invalidate an existing signature.

## NFT IDs and lock creation

`override.tokenId` edits a unique unsigned `tokenId` or `token_id` field in reliable ABI, including nested paths and leading-underscore variants. Duplicate overrides and ambiguous fields are rejected. For common ERC-721 operations, `nft_context` can report `matches_wallet`, `different_owner` or `unavailable` from a pending `ownerOf` lookup. Simulate with the actual sender to check authorization.

`"tokenId":"auto"` applies to supported `createLock(uint256,uint256)`, `create_lock(uint256,uint256)` and corresponding `For(uint256,uint256,address)` interfaces with contract-assigned IDs and no token ID argument. The expected ID remains null until a confirmed mint receipt reports `minted_nfts`. Other operations return `TOKEN_ID_AUTO_UNSUPPORTED`. User-supplied ABI or signature states the intended interface. Check its applicability.

```bash
# Confirm the interface and the unit of the lock parameter first.
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading \
  --take-candidate 0 --signature 'createLock(uint256,uint256)' \
  --override '{"tokenId":"auto","recipient":"self"}' --include-inputs
```

The amount shortcut applies to the first `uint256` in these creation interfaces. In the two-argument form the caller owns the new lock. The `For` form exposes an explicit recipient. Use ABI arguments and verified units for lock duration or unlock time. The deadline override requires a distinct deadline field.

A documented public veNFT sample matched the two-argument selector and exposed the original ID in a mint log. The available Sourcify data verified the proxy, while implementation ABI and the second parameter's unit remained unconfirmed.

## Timing and expired parameters

`timing.reference_timestamp` and `clock_source` identify the observation clock. Each field records `field_path`, `name`, `raw`, `type`, `deadline`, `expired`, `expires_in_s`, `unit`, `semantic_source` and confidence. Seconds are integer strings and paths index nested arguments.

Analysis uses `local_utc_clock`. Cache hits recalculate timing and `DEADLINE_EXPIRED` locally. Relative plan deadlines use `latest_block_timestamp` and require a readable chain timestamp. The tool annotates known ABI names and types or explicit field maps. Unclear units, possible milliseconds, zero and maximum values can remain unknown. An equal timestamp has `expires_in_s=0`. Check actual contract checks and live simulation.

## Whole-word raw.patch and required simulation

```bash
python raw.py patch --chain sepolia --to "$CONTRACT" --address "$OWNER" \
  --data "$CALLDATA" --word 6 --type address --value "$RECIPIENT" --verify
python raw.py patch --chain sepolia --from-trace "$TX_HASH" --frame path:0.4 \
  --set "0:address=$RECIPIENT" --set 1=2000000000000000 --set 2=59858606 \
  --address "$OWNER" --verify
python raw.py patch --describe
python contract.py introspect --describe
python contract.py diagnose --describe
```

Word zero starts after the selector, at `byte_offset=4+word×32`. A single edit defaults to `bytes32` and accepts `address`, `uint256` or `bytes32`. Supply repeatable `--set INDEX[:TYPE]=VALUE` for multiple edits, with each index used once. With no type, 20-byte hex is an address, 32-byte hex is bytes32, and other inputs use uint256. Uint256 supports decimal and hex. Edits replace existing complete words.

Supply a chain, exactly one wallet or public address, and `--verify`. Choose `--data` and `--to` or `--from-trace` and `--frame`. Trace input requires a committed ordinary CALL in a successful canonical source transaction. `path:0.4` selects an exact trace path. Address/selector selection requires a unique match in a complete trace. Native value defaults to the trace frame's value, or zero for direct input. Use `--value-wei` for an explicit override.

The combined result runs one pending `eth_call` verification. `parameter_diff` records word indices, offsets and before/after bytes. `patch_proof` checks the selector, length and unedited bytes. `tail_unchanged` checks the suffix after the final edited word. Evidence covers byte positions and the simulation result, with `payload_unverified=true` retained. A failed simulation still returns calldata, diff and revert details. An explicit `--abi` can enrich error decoding.

This is a preview. `raw.write` simulates a template again and keeps its payload-verification warning. CLI/SDK preview with a public address works without wallet keys.

## Refunds within net flows

`fund_flows.refunds` records asset type, address, raw and formatted amounts, from/to, kind, confidence, evidence and source. `receipt_position` is zero-based within the transaction. `log_index` is block-scoped, and native refunds can use `call_path`.

A standard refund with supporting evidence is `confirmed_refund`. `refund_candidate` can describe an outflow followed by movement of the same asset back from the counterparty or a committed path, up to the original outflow in total. Amount size alone cannot establish a refund. Keep the observed quantity exact even if the business meaning or historical decimals is unknown.

Refunds are already included in token inflow/net or native received/net fields. `native.refund_wei` is reserved for confirmed refunds. Summary may display a refund count and compact entries within its byte budget.

## Sepolia verification records

The documented read-only check returned `confirmed` for four reference interactions and one approval. A newer plan selected unique declared calls for a swap and a veNFT action, preserving their 868-byte and 68-byte inputs. The public RPC reported simulation reverts for those previews. Templates, candidates, the simulation wallet and `SIMULATION_REVERTED` remained available. The veNFT used an explicit interface and left `expected_token_id=null`. Its original receipt supplied the mint ID.

In an earlier check, four public interactions were inspected and the delegation payload yielded a 676-byte declared input. It differed from a direct-swap reference at two words. The refund candidate was reported as `40555791` raw, at receipt position 7 and block log index 74. The public node refused the historical precision read, leaving the formatted amount null. A 1,580-byte cached summary also served offline and recalculated time hints.

Those checks used temporary watch-only settings with broadcast disabled. Lifecycle, candidate selection and NFT behavior were also tested separately with local failure cases.

## Broadcast status and revert decoding

After a broadcast or confirmation error, use the original hash and execution status to decide the next query. `SIMULATION_REVERTED` in `plan` or `raw.patch` means a definite preview revert. `RPC_REQUEST_REJECTED` describes an RPC request rejection. [Transaction execution and recovery](toolkit.en.md#transaction-execution-and-recovery)

Decoded revert data retains raw bytes, all candidates, named arguments, source and confidence. `ERC20InsufficientAllowance` has spender, allowance and required amount. `Expired()` alone leaves the specific expired condition unknown. For a mined failed transaction, use its original trace as evidence.

## Cache and forced refresh

The cache stores whole analysis snapshots and metadata, along with applicable provider responses. Snapshot keys include schema, analysis parameters, focal address, budgets, ABI content and provider configuration. Metadata keys distinguish chain, endpoint configuration, address and block hash. Summary and full views share snapshots. The SQLite cache is `.state/analysis-cache.sqlite3`. Keys use hashes for sensitive provider configuration. Snapshots over 20 MiB report `unavailable_or_oversize`.

A mined snapshot with verified canonicality lasts 300 seconds when enhancement coverage is complete, or 60 seconds when partial. Pending transactions, failed basic reads and observed reorganizations are ineligible. Successful ABI and metadata cache for one hour, 4byte for one day, and address history pages for 60 seconds. Cached partial snapshots can carry optional gaps for their short TTL.

`cached=true` identifies a previous observation. Read `analyzed_at`, `cache.canonicality_checked_at` and `ttl_seconds`. `cache.current_requests_used=0` on a snapshot hit. `capabilities` retains the original request counts. `--no-cache` refreshes persistent data while preserving in-run deduplication. Plan nonce, balances, fees and simulation use live state. Refresh to check for a new reorg or provider configuration change.

## Historical request-budget measurements

An earlier BSC single-hop V2 swap test used one public endpoint with a 120-second budget and independently cold and hot runs. These measurements preceded batched metadata reads and analysis snapshots.

| Request limit | Cold requests/time | Hot requests/time | Historical balance coverage |
|---|---|---|---|
| 100 | 34 / 7.14 s | 33 / 6.59 s | 9/9 |
| 200 | 34 / 6.78 s | 33 / 7.74 s | 9/9 |
| 300 | 34 / 6.75 s | 33 / 7.06 s | 9/9 |
| 500 | 34 / 6.78 s | 33 / 7.74 s | 9/9 |

A separate run at the default 300-request, 60-second budget used 34 requests in 7.24 seconds and covered nine pairs. The cold request breakdown was one Chain ID check, four amount lookups, two event lookups, two trace attempts, five identity lookups, one external request, 18 balance reads and one block check. The endpoint did not provide the tracers for that sample. Limits, timing and coverage vary by transaction and endpoint.

## RPC requirements and live capability probes

Historical internal calls use `debug_traceTransaction` with callTracer. Transaction-level native state changes use the same method with prestateTracer and `diffMode`. Both capabilities must be checked separately. Ordinary balance reads use ordinary RPC. Historical block balances need the endpoint to retain historical state. `debug_traceCall` is a separate simulation capability.

```bash
python chain.py probe --chain bsc --explorer
python chain.py probe --chain bsc --explorer --hash "$TX_HASH"
python chain.py probe --chain bsc --explorer --time-budget-seconds 90 --max-requests 150
```

Probe validates Chain ID and health per enabled CSV endpoint. Without an explicit hash, it searches up to five recent blocks per healthy endpoint until it finds a mined transaction. It uses that same sample for both historical tracers on every healthy endpoint. `sample_source` identifies the endpoint or `provided`. Without a sample, historical tracers are `not_tested` and `debug_traceCall` is checked separately. Configured explorer probes run live and mark disabled sources `not_configured`.

Output includes `rpc_name`, `health`, `sample_hash`, `tracers`, `explorers`, `requests_used` and `historical_trace_ready`. The ready field reflects the tested endpoints and sample. Reasons include `unsupported`, `unauthorized`, `rate_limited`, `timeout`, `history_unavailable` and `not_tested`. The bounded check uses provider quotas, and omits endpoint URLs, keys and original error bodies.

The CSV uses `chain,name,url,priority,enabled`. BSC and Sepolia trace/archive example rows are disabled. Confirm current retention, account access and tracer support before enabling an endpoint. These links cover BSC provider capabilities:

- NodeReal. [Debug-BSC](https://nodereal.io/api-marketplace/debug-bsc)
- Chainstack. [BSC capability reference](https://chainstack.com/build-better-with-bnb-smart-chain/)
- BlockPI. [BSC API reference](https://docs.blockpi.io/build/api-reference/bsc)
- QuickNode. [BSC debug_traceTransaction](https://www.quicknode.com/docs/bnb-smart-chain/debug_traceTransaction)

## Upstream API references

- [Blockscout smart contract APIs](https://raw.githubusercontent.com/blockscout/agent-skills/main/blockscout-analysis/references/blockscout-api/smart-contracts.md)
- [Etherscan V2 contract source API](https://docs.etherscan.io/api-reference/endpoint/getsourcecode)
- [4byte API](https://www.4byte.directory/docs/)
- [Geth built-in call and prestate tracers](https://geth.ethereum.org/docs/developers/evm-tracing/built-in-tracers)
- [Sourcify V2 lookup endpoints](https://docs.sourcify.dev/blog/apiv2-lookup-endpoints/)
- [Sourcify API](https://docs.sourcify.dev/docs/api/)
- [Geth debug RPC](https://geth.ethereum.org/docs/interacting-with-geth/rpc/ns-debug)

## Later read-only integration measurements

The documented cold BSC single-hop analysis took 9.51 seconds, with 34 enhancement HTTP requests and 37 logical RPC calls. It covered three metadata addresses and two token flows and decoded four logs. A 1,398-byte cached summary served in approximately 0.001 seconds with network blocked. A forced refresh took about 9.01 seconds.

The tested public endpoint lacked usable trace and refused historical state, so all nine historical balance pairs remained incomplete. Native and overall flow coverage were partial, with complete token log coverage. Live unsigned simulation of an expired reference reverted and preserved the template and diff. The tested Base Blockscout history endpoint required authorization. Offline adapter checks covered cursor paging, empty results, rate limits and aggregation.

## Inspecting a contract address

Use `transaction.analyze` for a known transaction hash. Use `contract.introspect` or `contract.diagnose` for proxy, state, source and exit prerequisites at a contract address. [Contract structure and diagnostics](introspect.en.md)

## Conclusion fields, depth and word hints

Both views share `status`, `intent`, `intent_confidence`, `net`, `got`, `fee` and `fund_flows`. The summary may omit fields to fit 2,048 UTF-8 bytes and reports `truncated`. Retained conclusions are consistent with the full view. Older snapshots can be supplemented with these fields when read.

A callTracer frame's `depth` is the length of its `path`. The root is at depth zero. Declared calls and flat explorer lists have `depth=null`. Use `path:…` for observed paths and `execution:N` for declared indices.

With `--include-inputs`, unresolved calldata can include `word_hints`. It inspects up to 128 complete words and records scan size, truncation, tail bytes and local UTC reference. `word_index` starts after the selector. Candidates can include zero-padded addresses, possible timestamps close to the reference clock and raw integer magnitudes. `matches` records equality to known transaction or call addresses. Hints retain low confidence and do not drive edits. Original bytes remain complete.
