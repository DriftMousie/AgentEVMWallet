# Toolkit reference

[简体中文](toolkit.md) · **English**

Run commands from the toolkit root. The local self-custody EVM wallet has 13 standalone Python entry points backed by `evmkit/`. Writes and message signing default to previews. Use `--execute` for an explicitly authorized action.

## Setup

Choose Python 3.12 or newer with the project's dependencies. Use the same interpreter to run the scripts and install dependencies. The lock file records the runtime dependency closure tested on Python 3.12/macOS, including the pre-release `eth-abi==6.0.0b1`. `requirements.txt` pins direct runtime dependencies. Recheck the environment after changing interpreter, platform or dependency versions.

```bash
python --version
# Install dependencies if they are missing.
python -m pip install -r requirements.lock.txt
test -e .env || cp .env.example .env
chmod 600 .env
test -e config/rpc.csv || cp config/rpc.csv.example config/rpc.csv
python chain.py list
python wallet.py list
python token.py convert --amount '1.25' --decimals 6
```

Use `.env` for private keys, `config/rpc.csv` for endpoints, and `config/settings.toml` for wallet labels, watch-only addresses and chains. The example watch-only address is a placeholder. Keep private keys local and share public addresses when needed. Existing configuration files take precedence over the templates.

### RPC CSV

```csv
chain,name,url,priority,enabled
base,primary,https://your-primary-provider.example/rpc,10,true
base,backup,https://your-backup-provider.example/rpc,20,true
ethereum,primary,https://your-ethereum-provider.example/rpc,10,true
```

Each `chain` must match a TOML alias, and `name` must be unique on that chain. `priority` is a nonnegative integer. Lower numbers come first, with ties in file order. `enabled` accepts `true`/`false` or `1`/`0`. Enabled endpoints require HTTP(S) URLs. Disabled rows may have empty URLs.

`[rpc].csv_file` in the main TOML defaults to `rpc.csv` relative to the TOML's directory. RPC endpoints come from the CSV. The toolkit checks Chain ID and can switch endpoints for recoverable reads. Health output identifies nodes by name. Git ignores the live CSV, which can contain provider keys. Use `config/rpc.csv.example` as the template.

### Wallets and configuration errors

Select a wallet by ID or unique label. Watch-only wallets support queries and previews. Explicit execution with a watch-only wallet returns `WATCH_ONLY_WALLET` before RPC reads or simulation. Writes require a specified wallet and chain. `DUPLICATE_SIGNING_ADDRESS` and `duplicate_signing_wallets` show which configured IDs derive the same signing address. Watch-only aliases are excluded. For isolated funds, configure distinct signing addresses.

Process environment values override `.env` values. The default is the toolkit root's `.env`. `--config`, `--env-file` and `--state-dir` can select alternative locations. Relative CLI paths are resolved from the working directory.

- `WALLET_ERROR` identifies the affected wallet ID, `key_env` and config paths. Failure `data` can include `wallet_id`, `env_file`, `key_env`, `env_file_exists` and `config_file`. An absent `.env` is acceptable when the process environment supplies the key.
- In `wallet list`, inspect each row's `error`, `message` and `details`. The top-level `ok` reflects the list request.
- `INVALID_INPUT` for addresses includes `data.field` and `data.reason`, with `invalid_type`, `invalid_length`, `invalid_characters` or `invalid_checksum`. Supply 40 hexadecimal characters with an optional `0x` prefix. Mixed case requires an EIP-55 checksum. All-lowercase and all-uppercase inputs are accepted.

## Commands

| Script | Subcommands |
|---|---|
| `chain.py` | `list`, `health`, `probe`, `block`, `fees` |
| `address.py` | `history`, `actions` |
| `wallet.py` | `list`, `validate`, `balance`, `balances` |
| `token.py` | `info`, `convert` |
| `transaction.py` | `inspect`, `status`, `nonce`, `gas`, `wait`, `decode`, `analyze`, `plan`, `export-template`, `accelerate`, `cancel`, `replay` |
| `contract.py` | `functions`, `encode`, `decode`, `call`, `write`, `selector`, `introspect`, `diagnose`, `math`, `storage` |
| `transfer.py` | `native`, `erc20` |
| `approve.py` | `allowance`, `set`, `revoke` |
| `nft.py` | `info`, `balance-batch`, `transfer`, `transfer-batch`, `approve`, `revoke`, `mint` |
| `events.py` | `read` |
| `raw.py` | `encode`, `decode`, `patch`, `call`, `write`, `template`, `reencode` |
| `signing.py` | `message`, `typed`, `verify-message`, `verify-typed` |
| `batch.py` | `run` |

Use `python <script> <subcommand> --help` for arguments and `--describe` for `accepted_fields` and unconditional `required_fields`. Missing known inputs return `INVALID_INPUT` with parameter names and `data.missing_fields`. Unknown CLI options with safe flag syntax can be identified by name, with their values omitted. CLI options use hyphens and JSON and Python use underscores. Arrays such as `--args '["42"]'` use JSON. Boolean switches include `--execute` and `--no-approved`.

```bash
# Check endpoint capabilities, wallet balances, and token details.
python chain.py health --chain base
python chain.py probe --chain bsc --explorer
python wallet.py balance --chain base --wallet treasury
python wallet.py balances --chain base --wallets '["treasury","trading"]' --tokens '[]'
python wallet.py balances --chain base --wallets treasury,trading --tokens '[]'
python wallet.py balances --chain base --wallet trading --tokens '[]'
python token.py info --chain base --token 0x0000000000000000000000000000000000000001

# Preview first. Use execute and wait for an authorized transfer.
python transfer.py native --chain base --wallet treasury \
  --to 0x0000000000000000000000000000000000000002 --amount '0.001'
python transfer.py native --chain base --wallet treasury \
  --to 0x0000000000000000000000000000000000000002 --amount '0.001' --execute --wait

# Use either human-readable amount or smallest units.
python transfer.py erc20 --chain base --wallet trading \
  --token 0x0000000000000000000000000000000000000001 \
  --to 0x0000000000000000000000000000000000000002 --amount-raw '1000000'

# Set an explicit allowance. Unlimited allowances require --unlimited.
python approve.py set --chain base --wallet trading \
  --token 0x0000000000000000000000000000000000000001 \
  --spender 0x0000000000000000000000000000000000000002 --amount-raw '1000'

# Use the built-in ERC-20 ABI. Set ERC20 and OWNER to the actual addresses.
python contract.py functions --abi erc20
python contract.py encode --abi erc20 --function 'balanceOf(address)' \
  --args "[\"$OWNER\"]"
python contract.py call --chain base --contract "$ERC20" \
  --function 'balanceOf(address)' --args "[\"$OWNER\"]"

# NFT standard is 721 or 1155. Minting uses a specific function.
python nft.py mint --chain base --wallet trading \
  --contract 0x0000000000000000000000000000000000000001 \
  --signature 'mint(address,uint256)' --args '["0x0000000000000000000000000000000000000002","1"]'

# By default, event reads cover blocks that meet the configured confirmation count.
python events.py read --chain base --contract 0x0000000000000000000000000000000000000001 \
  --from-block 100 --to-block 200 --chunk-size 100
python events.py read --chain base --contract "$ERC20" --from-block 100 --to-block 200 \
  --event 'Transfer(address,address,uint256)'

# Preview a message or typed-data signature.
python signing.py message --wallet trading --message 'hello'
python signing.py typed --chain base --wallet trading --typed-data examples/typed-data.json
```

Replace placeholder addresses with the ones for your task. Pass `--hash` to `chain probe` to test historical trace support for a specific transaction. NFT metadata URIs are returned as strings.

`approve allowance --owner` is a CLI alias for `--address`. `events read --event` derives topic0 from a full canonical event signature. `--signature` is its CLI alias. Use `--topics` instead for indexed or OR filters. JSON and Python use the `address` and `event` fields. `nft info` defaults to `721`. For ERC-1155, supply `--standard 1155` and `--token-id`. Event and history rows keep their original timestamp and add `timestamp_iso` in UTC and `timestamp_epoch` as decimal seconds in a string. Both normalized fields are null when the timestamp is missing or invalid.

`wallets` accepts a JSON array or a comma-separated string. Surrounding spaces are trimmed. Use an array for labels that contain commas. Empty entries such as `trading,,treasury` are rejected. Only the `wallet balances` CLI accepts `--wallet` as an alias for `--wallets`. It accepts one spelling at a time. JSON and Python use `wallets`.

### Fee units

`chain fees` and `transaction gas` report wei and gwei per gas. A legacy result's `data` can look like this:

```json
{
  "fee_model": "legacy",
  "rate_unit": "per_gas",
  "fees": {"gasPrice": {"wei": "34", "gwei": "0.000000034"}},
  "scope": "EVM execution; excludes chain-specific data fees"
}
```

For EIP-1559, `fee_model=eip1559` and both `maxFeePerGas` and `maxPriorityFeePerGas` carry dual-unit strings. Read `data.fees.gasPrice.wei` in clients that previously used a bare `gasPrice`. Use *.gwei for presentation as needed. The ratios are per gas, and `execution_fee_cap_wei` is the total cap for EVM execution. A write preview includes `data.fee_summary` and keeps the raw wei amounts in `data.transaction`. Fee overrides ending in `_wei` take integer wei per gas. 34 gwei is `34000000000` wei per gas.

### Choosing an ABI

- For standard ERC-20 `contract call` methods `balanceOf`, `allowance`, `name`, `symbol`, `decimals` and `totalSupply`, the toolkit can select the local ABI by function name or complete signature.
- The built-in names are `erc20`, `erc721`, `erc1155`, `weth`, `erc4626`, `uniswap_v2_router`, `dex_v2_pair`, `uniswap_v3_pool`, `pancake_v3_pool`, `delegation_manager` and `erc1271`. Choose an ABI through `--abi` wherever a command accepts it. An explicit local preset works offline for encoding and ABI inspection.
- Custom ABIs can be JSON array files, artifacts with an `abi` field, or inline values in a JSON/Python request. Custom writes use an explicit ABI. `functions`, `encode` and eligible read-only `call` operations can also discover a verified effective ABI given chain and address.
- `examples/contract-abi.json` demonstrates a set/get interface. The built-in `erc20` and `examples/erc20.abi.json` provide standard token layouts. Returned `balanceOf`, `allowance` and `totalSupply` values are raw smallest units. Use the token's `decimals` for display.
- The V2 router preset covers nine swap methods. The V2 pair and Uniswap/Pancake V3 pool presets cover token lookups and events, including distinct V3 Swap layouts. Presets establish compatible layouts. Check actual code and ABI evidence for contract identity.

```json
{
  "operation": "call",
  "params": {
    "chain": "base",
    "contract": "0x0000000000000000000000000000000000000001",
    "function": "balanceOf(address)",
    "args": ["0x0000000000000000000000000000000000000002"]
  }
}
```

Substitute real contract and account addresses. The result contains `data.return_data` and `data.values`. Add `"abi": "erc20"` in `params` for explicit preset selection.

## Analyze a transaction and prepare a call template

```bash
# Use the correct chain and a reference ERC-20 transfer hash.
python transaction.py inspect --chain base --hash "$TX_HASH"
python transaction.py decode --chain base --hash "$TX_HASH" --abi erc20
python transaction.py export-template --chain base --hash "$TX_HASH" \
  --abi erc20 --output template.json

# Inspect an export. Existing output files are protected.
python raw.py template --template template.json
python raw.py reencode --template template.json --args "[\"$RECIPIENT\",\"43\"]" --output template-43.json
python raw.py write --chain base --wallet trading --template template-43.json
```

The output file contains the template object. Stdout contains the result envelope. Templates carry source, destination, native value, calldata and optional decoded fields. Each new transaction gets current nonce and fee parameters. The example uses `transfer(address,uint256)` with amount `43` in the smallest unit. Supply the right arguments for the actual reference function.

`raw write --template` checks that the template's chain matches the execution chain. You can override `--to` and `--value-wei` explicitly. Use `reencode` to change decoded arguments and keep them consistent with the calldata. The template input is mutually exclusive with raw `--data` or `--signature`. When authorized, use `--execute` and optionally `--wait` on the write command.

`transaction decode` can identify built-in layouts and use configured verified ABI providers, then 4byte candidates. An unresolved template keeps original calldata and `decoded.status=unknown`. Use `transaction analyze` to examine trace evidence, internal calls, amounts, logs and risks. Internal calls may have distinct context. Before reusing a call, check its recipient, deadline, signatures, proofs and current state. [Analysis reference](analysis.en.md)

```bash
python raw.py encode --signature 'transfer(address,uint256)' \
  --args '["0x0000000000000000000000000000000000000002","100"]'
python raw.py call --chain base --to 0x0000000000000000000000000000000000000001 \
  --signature 'balanceOf(address)' --args '["0x0000000000000000000000000000000000000002"]' \
  --output-types '["uint256"]'
```

Use an even-length `0x` hexadecimal string for `--data` and a full canonical signature such as one using `uint256`. Use ABI encoding for tuples, arrays and dynamic arguments.

## Agent queries and live previews

```bash
# Describe operations without configuration or network access.
python transaction.py analyze --describe
python transaction.py plan --describe
python address.py history --describe
python address.py actions --describe

python transaction.py analyze --chain bsc --hash "$TX_HASH" --view summary
python transaction.py analyze --chain bsc --hash "$TX_HASH" --view full --no-cache
python transaction.py analyze --chain bsc --hash "$TX_HASH" --focus-address "$OWNER"
python address.py history --chain bsc --address "$OWNER" --limit 50
python address.py history --chain bsc --address "$CONTRACT" --direction in --limit 50
python address.py actions --chain bsc --address "$OWNER" --limit 50
python transaction.py plan --chain base --hash "$TX_HASH" --wallet trading --abi erc20 \
  --override '{"amount":"2000000000000000000"}'
```

The last command uses `override.amount` for a confirmed ERC-20 transfer, in smallest units. For general overrides use `override.args` with a full argument array or a unique parameter-name map, and `override.value_wei` for native value. Supply `--abi uniswap_v2_router` if that interface applies. For unresolved calldata, preview the original bytes or explicitly identify a whole-word field with a typed `field_map` and simulate it.

`plan` can update a confirmed standard recipient to the selected sender and report `parameter_diff`. Owner, proof and signature fields remain caller-controlled. Deadline edits require an explicit override. Use a chain and hash alone for an unsigned template, or supply `--wallet` or `--address` for live pending simulation, fee estimation, nonce and balance checks. Preview results are unsigned and leave broadcast state untouched. Reverts preserve the template and diff in an `ok=false`, `status=blocked` response. The preview interface excludes `execute`, `nonce` and `skip_simulation`.

`analyze` defaults to `full`. `summary` fits the complete envelope within 2,048 UTF-8 bytes. `--require-trace` requires complete callTracer and prestate diff. The analysis groups core failures under `warnings` and optional gaps under `enhancements_missing`. `enhancements_missing` can include trace, explorers or historic precision even when core analysis is complete. Read `suggested_next` and `issues` as structured follow-up guidance. [Fund flows, analysis budgets, caching and history](analysis.en.md)

## Inner calls, timing and raw patches

```bash
python transaction.py analyze --chain sepolia --hash "$TX_HASH" --view full --include-inputs
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading \
  --take-call "$CONTRACT:$SELECTOR" --abi uniswap_v2_router \
  --override '{"recipient":"self","deadline":"now+1800"}'
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading --take-call 'path:0.1.2'
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading --take-call 'execution:0'
python raw.py patch --chain sepolia --to "$CONTRACT" --address "$OWNER" \
  --data "$CALLDATA" --word 6 --type address --value "$RECIPIENT" --verify
python raw.py patch --describe
```

Use complete addresses and four-byte selectors. Word 6 is the seventh 32-byte word after the selector. Verify the actual layout before substituting any field. Use re-encoding with a known ABI or an explicit `field_map` for semantic overrides in an unknown layout.

Configured DelegationManager addresses support decoding the all-zero single-CALL mode as `source=encoded_execution`. Declared calls have no observed trace path. A complete and unique delegated business candidate can be selected automatically for preview. Otherwise the result is `CONTEXT_DEPENDENT_CALL` with the candidates. `transaction.plan` and `raw.patch` produce previews. `raw.write` simulates again when using a template carrying `payload_unverified` and preserves the warning.

`timing` describes timestamp fields and their evidence. `now+1800` uses the latest chain block timestamp. `fund_flows.refunds` lists refunds and candidates already incorporated in the corresponding flow totals. [Call selection, mapped fields and refunds](analysis.en.md)

## JSON and Python interfaces

```bash
python token.py --input-json examples/convert-request.json
echo '{"operation":"convert","params":{"amount":"1.25","decimals":6}}' | python token.py --input-json -
```

Use a request with `{"operation":"...","params":{...}}`. Pass operation parameters through JSON or CLI flags. JSON accepts inline ABI, template and typed-data values. CLI options can read those from files and `--abi` accepts a built-in preset name.

A successful JSON envelope looks like this:

```json
{"schema_version":1,"ok":true,"operation":"token.convert","chain_id":null,"wallet":null,"data":{"amount_raw":"1250000","amount":"1.25","decimals":6},"warnings":[],"error":null}
```

The CLI exits with 0 for success and 1 for errors. A failure sets `ok=false` and provides `error.code`, `message`, `retryable` and structured `suggested_next`. On-chain amounts, token IDs and raw RPC integers are serialized as strings. The schema version, chain ID, token precision and confirmation counts are numeric where specified by the interface.

```python
from evmkit.config import Config
from evmkit.operations import Toolkit

toolkit = Toolkit(Config())
response = toolkit.run("token", "convert", {"amount": "1.25", "decimals": 6})
assert response["ok"]

# Entry points also expose run(). Prefer Toolkit for token operations.
import transfer
response = transfer.run({"chain": "base", "wallet": "trading", "to": "0x0000000000000000000000000000000000000002", "amount": "0.001"}, "native")
```

Use `args_file` in JSON or Python, or `--args-file ./args.json` on the CLI, as an alternative to `args`. The input must be a UTF-8 JSON array.

## Transaction execution and recovery

Once signing produces a hash, later waiting, serialization and local update errors preserve it. Interpret `data.hash`, `status`, `phase`, `broadcast_attempted`, `receipt` and `transactions` together.

| `data.status` | `error.code` | Meaning or action |
|---|---|---|
| `not_broadcast` | `SIMULATION_REVERTED` | Simulation or gas estimation reverted. See `phase`. |
| `not_broadcast` | `SIMULATION_INCONCLUSIVE` | The first RPC reverted and the backup could not finish preflight. Details cover both attempts. |
| `signed_not_broadcast` | `JOURNAL_SAVE_FAILED` or a pre-send endpoint error | A hash exists. Check the original hash after restoring the journal or connection. |
| `broadcast_unknown` | `BROADCAST_UNKNOWN` | Send was attempted with an unknown outcome. Look up the original hash. |
| `broadcast_unconfirmed` | None, `CONFIRMATION_TIMEOUT` or `CONFIRMATION_UNAVAILABLE` | Broadcast is recorded. Confirmation has yet to finish, timed out or could not be queried. |
| `confirmed` | None | A canonical receipt has `status="1"` and the requested confirmations. |
| `reverted` | `EXECUTION_REVERTED` | A canonical receipt has `status="0"` and the requested confirmations. |
| `partial_execution` | The error from the failed step | Some steps finished. `transactions` and `completed_steps` preserve their identities. |

A signed transaction may have a hash and `broadcast_attempted=false`. Replay can also return `already_known` with `broadcast_attempted=false` when the original already exists on chain or is known to the node. `nonce_check` can report a missing baseline with `before=null`. A change may come from external wallet activity.

The confirmation hint in `suggested_next` supplies the chain and hash for `transaction wait`. Confirmation queries do not rebroadcast. `RPC_REQUEST_REJECTED` describes a rejected read. Preflight errors use `SIMULATION_REVERTED` and confirmed reverts use `EXECUTION_REVERTED` in place of the older preflight `CALL_REVERTED` and `TRANSACTION_FAILED` naming. A lower-level EVM read can still return `CALL_REVERTED`.

A recognized node rejection for insufficient funds during simulation or estimation maps to `INSUFFICIENT_BALANCE` with `rpc_error_kind=insufficient_funds` and the available RPC error code. The toolkit omits the node's original message.

`transaction wait` returns `data.hash`, lifecycle `data.status` and `data.receipt`. Other legacy top-level receipt fields are retained for compatibility. Read the original numeric receipt status as `data.receipt.status`, serialized as `"0"` or `"1"`. If a receipt is available but unconfirmed, reorganized or temporarily unavailable to recheck, the result preserves it with canonicality and confirmation details.

The signed record must be durable before broadcast. `JOURNAL_UPDATE_FAILED` after broadcast appears among `data.warnings` and preserves a confirmed success. Later local processing failures can return `POST_CONFIRMATION_PROCESSING_FAILED` with the confirmed hash and status. For `EXECUTION_REVERTED`, the toolkit can try the original `callTracer` with `onlyTopCall` in at most two HTTP requests within a three-second budget. Otherwise `revert_details_status=unavailable`. `minted_nfts` in a successful receipt lists ERC-721 mints reported by Transfer events from the zero address.

- Chain ID is checked on RPC use. Read requests have bounded retries and may switch nodes. The send itself is attempted once.
- Execution refreshes nonce and simulation. The default gas limit is 1.2 times the estimate rounded upward. The fee override modes are `--gas-price-wei` or the EIP-1559 pair `--max-fee-per-gas-wei` and `--max-priority-fee-per-gas-wei`.
- Simulation failures block execution. An explicit bypass requires `--skip-simulation --gas 300000 --reason 'specific reason'` with appropriate gas and reason. Address, Chain ID and balance checks still apply.
- POSIX locks coordinate submissions by chain and wallet across toolkit processes. `.state/transactions.sqlite3` stores unsigned transaction parameters, hashes and statuses. Keep the journal available and look up the original hash when a broadcast is uncertain.
- Nonce selection uses the RPC pending value and signed local records. If a dropped transaction leaves a gap, inspect and resolve that transaction. For `BROADCAST_UNKNOWN`, first use `transaction inspect`. Use `transaction replay --hash ... --execute` with the same chain and wallet only to rebroadcast the same hash.
- `accelerate` and `cancel` apply to pending transactions from the selected wallet. The default replacement fee increases by about 13% or more. Check any provider requirement and the confirmed hash.
- `approve set --zero-first` waits for the zero-allowance transaction before proceeding. Its preview marks the second operation as dependent on the first.

Use `--execute --wait` for confirmation according to the configured chain setting. `--confirmations 1` requests a single confirmation. A default broadcast returns `broadcast_unconfirmed`, with the original chain and hash for follow-up. Fee estimates cover EVM execution, and L1 or other chain-specific charges may be additional. Local user access applies to `.env`. Review calldata, templates, messages and signatures before sharing them.

## Sequential batches and Hermes

```bash
python batch.py run --file examples/batch.json
python batch.py run --file examples/batch.json --execute
```

Batches run in list order and preview by default. With execution enabled, writes wait for confirmation before continuing. With `--continue-on-error`, independent items can continue. After an unknown broadcast or confirmation timeout, later writes for that chain and wallet are blocked. Run a batch once and consult the per-item results.

Copy the `skills/evm-wallet` directory into Hermes's skill location or configure it to scan the project directory. Give Hermes the toolkit's absolute path. Global configuration is user-managed. [English skill guide](../SKILL.en.md)

## Distribution and optional service coverage

The repository contains runtime code, templates, examples, and user and Agent documentation. Historical verification records in the references describe tests used during development. Development fixtures and test scripts are outside the published directory.

`chain probe` is a bounded, read-only live capability check. It can check configured explorer sources even with no enabled RPC. The five-column CSV example has disabled trace/archive rows for BSC and Sepolia. Enable an endpoint once you have the needed access. Historical tracing uses the two tracers under `debug_traceTransaction`. `debug_traceCall` is checked separately.

Address history uses configured Blockscout/Etherscan ordinary transaction APIs. Verify access for that feature independently of ABI lookups. Missing configuration returns `SOURCE_UNCONFIGURED`. [Provider requirements and historical coverage](analysis.en.md#rpc-requirements-and-live-capability-probes)

The toolkit covers local EOA operations and optional read-only internal call analysis. Its current scope excludes MCP, smart-account writes, contract deployment, full asset and authorization indexing, bridges, markets, scheduling and task recovery.

## Call selection and interpreting reverts

```bash
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading --include-inputs
python transaction.py plan --chain sepolia --hash "$TX_HASH" --wallet trading --take-candidate 0 --include-inputs
```

For known outer delegation calls, `plan` can prepare and simulate a complete, unique business candidate. If more evidence or an explicit choice is needed, it returns `template=null` and candidates for `--take-candidate N` or `--take-call`. `--include-inputs` exposes complete original candidate and source inputs. Preview errors preserve available candidates and templates. [Call selection and NFT ID overrides](analysis.en.md#selecting-a-call-with-take-call-or-take-candidate)

Revert details can include `revert_data`, `error_signature`, `error_named_args`, `error_explanation` and `error_candidates`. Source values include `explicit_abi`, verified effective `contract_abi`, `defi_static`, Solidity built-ins, ERC-6093, and the `Expired()` name pattern. A proxy or router may propagate another contract's revert, so treat the source as the matched error layout. For `error_lookup: not_found`, `error.suggested_next` can point to the verified ABI's `error` entries.

The built-in DeFi errors include `SliceOutOfBounds()`, Permit2's `AllowanceExpired(uint256)` with an expiration timestamp, and `MaximumAmountExceeded(uint128,uint128)` with maximum and requested principal. Error strings come from the contract. [Permit2 interface](https://github.com/Uniswap/permit2/blob/main/src/interfaces/IAllowanceTransfer.sol) · [Uniswap v4 slippage checks](https://github.com/Uniswap/v4-periphery/blob/main/src/libraries/SlippageCheck.sol)

On a definite preflight revert, `contract.write` and `transaction.plan` may repeat preflight once on a different enabled RPC. A successful backup reports `simulation.revert_consensus=false` and supplies the relevant pending nonce and balance. An authorized execution broadcasts once through that endpoint. If both revert, `revert_consensus=true` and `revert_payload_agreement` reports whether their bytes agree. An unavailable backup returns `SIMULATION_INCONCLUSIVE` with the original evidence. Check upstream receipts and preview output before execution. `contract.write` uses live latest or pending state and has no `no_cache` option.

## ABI discovery and contract diagnostics

```bash
python contract.py introspect --describe
python contract.py diagnose --describe
python contract.py selector --signature 'redeemToken(address,uint256)'
python contract.py functions --chain arbitrum --contract "$CONTRACT"
python contract.py encode --chain arbitrum --contract "$CONTRACT" \
  --function 'balanceOf(address)' --args "[\"$ACCOUNT\"]"
python contract.py diagnose --chain arbitrum --address "$CONTRACT" \
  --account "$ACCOUNT" --amount '15' --amount-unit shares --view full
```

Use `introspect` and `diagnose` for read-only contract inspection without loading wallet keys. Their default summary is at most 2,048 UTF-8 bytes. `--view full` expands source evidence, probes and ABI. Use `--include-source` with full view.

`functions` and `encode` can use an explicit ABI or discover one from chain and contract with an enabled verified source. Standard ERC-20 reads use the local interface. Other discovered `call` methods are limited to `view`/`pure`. `contract.write` encodes from an explicit ABI and can use verified sources for error enrichment.

The locked `PyYAML==6.0.3` dependency loads bundled pattern definitions with restrictions. Root RPC or block failures return errors. Optional gaps retain known structure and unknowns. Code hash isolates static material. Proxy pointers and current state are read afresh. Use current observations for diagnostics. `DEPENDENCY_MISSING` identifies a missing runtime dependency. Unexpected errors may include `exception_type`. Set `HERMES_DEBUG=1` to include the repository-relative `exception_at`. [Contracts, patterns and response fields](introspect.en.md)

## Position math and packed storage

```bash
python contract.py math tick2sqrt --tick -176040
python contract.py math sqrt2tick --sqrt-price-x96 "$SQRT_PRICE_X96"
python contract.py math tick2price --tick -173025 --decimals0 18 --decimals1 6
python contract.py math price2tick --price 3000 --decimals0 18 --decimals1 6
python contract.py math amounts2liquidity --sqrt-price-x96 "$SQRT_PRICE_X96" \
  --tick-lower -176040 --tick-upper -170040 --amount0 2000000000000000 --amount1 61380054
python contract.py math liquidity2amounts --sqrt-price-x96 "$SQRT_PRICE_X96" \
  --tick-lower -176040 --tick-upper -170040 --liquidity "$LIQUIDITY" --round up
python contract.py storage --chain sepolia --contract "$POOL_MANAGER" --block "$BLOCK" \
  --mapping-key "$POOL_ID" --base-slot 6 --layout 'uint160:sqrtPriceX96,int24:tick,uint24:protocolFee,uint24:lpFee'
```

For a position, supply either actual `sqrt_price_x96` or a `tick_current` boundary approximation. The price direction is token1 per token0, and each decimals field defaults to zero. `tick2price` returns a truncated decimal and exact fraction. `price2tick` rounds down on the Q64.96 grid. Principal is in raw token units, with formatted amounts when `decimals0` or `decimals1` is supplied. [Uniswap TickMath](https://github.com/Uniswap/v3-core/blob/main/contracts/libraries/TickMath.sol) · [Uniswap SqrtPriceMath](https://github.com/Uniswap/v4-core/blob/main/src/libraries/SqrtPriceMath.sol)

`amounts2liquidity` rounds liquidity down by default and required principal up, reporting `leftover0`, `leftover1` and `within_budget`. Explicit `--round up` may produce `shortfall0` or `shortfall1`. `liquidity2amounts` rounds up mint principal by default, with `--round down` for downward estimates. An out-of-range position uses one asset. Use a transaction preview for fees, slippage, price changes and hooks.

`storage` accepts decimal `--slot`, 32-byte `--slot-hex`, or `--mapping-key` together with `--base-slot`. Provide a single ABI-encoded 32-byte static mapping key. Reads return `block`, `slot` and `raw` at a pinned mined block. A backup RPC must agree on the block hash. Historical reads may require an archive RPC. `--layout` lists fields from low to high bits and sign-extends signed types such as `int24`. Use the layout of the deployed contract version. [Uniswap v4 StateLibrary](https://github.com/Uniswap/v4-core/blob/main/src/libraries/StateLibrary.sol)
