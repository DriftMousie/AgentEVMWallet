# Agent EVM Wallet

[简体中文](README.md) · **English**

Give your Agent a local self-custody wallet for multichain balance queries, transfers, token approvals, contract calls, NFT operations, and transaction analysis.

## 1. Connect the toolkit to your Agent

Put this repository in a directory your Agent can access. The Agent needs local file access and a terminal. Give it a prompt like this:

> The toolkit is at `<absolute path to this repository>`. Read `skills/evm-wallet/SKILL.en.md`, check the Python environment, install any missing dependencies, and help me configure the toolkit. Ask me for missing information. Keep my existing wallet configuration and leave initialization free of transactions.

If your Agent supports skill installation, install the `skills/evm-wallet` directory and tell the Agent where the toolkit itself lives. [English skill guide](skills/evm-wallet/SKILL.en.md)

## 2. Prepare your wallets and RPC endpoints

| File | What to configure |
|---|---|
| `.env` | Wallet private keys. Enter them locally and keep them out of the Agent conversation. |
| `config/rpc.csv` | RPC endpoints. You can list several endpoints for the same chain. |
| `config/settings.toml` | Wallet labels and chain settings. The Agent can help fill these in. |

Ask the Agent to walk you through the templates if needed. It can use the toolkit to get a wallet's public address. The toolkit warns when multiple wallet labels derive the same signing address. Configuration errors identify the relevant file or variable. [Setup reference](skills/evm-wallet/references/toolkit.en.md#setup)

## 3. Ask in plain English

- “Check the native token balance of my trading wallet on Base.”
- “Check my balance in this ERC-20 contract using the built-in interface.”
- “Preview a transfer from trading on the chain I specify. Ask for any missing address or amount.”
- “Summarize this transaction. Show what I spent, what I received, the fee, and any unknowns.”
- “Look at the latest 50 transactions for this address and summarize its call targets and selectors.”
- “Inspect this contract's proxy, state, and dependencies. Using my public address, check the exit conditions for 15 shares and report the candidate entry point, blockers, and unknowns.”
- “Extract the business call and an unsigned template from this transaction. Use my public address or trading wallet if I ask you to simulate it.”
- “Show the full internal calldata for this unresolved function. If the transaction uses delegation, preview the business call and check for expired fields and possible change returned.”
- “Read this Uniswap pool's price at the specified block and calculate how much liquidity my two token budgets can supply, including principal used and amounts left over.”

The toolkit defaults to previews. To transfer funds or write to a contract, specify the permitted operation and complete its parameters. After broadcasting, the Agent can follow the returned confirmation instructions using the original transaction hash before checking balances. Fee rates are labeled in wei and gwei. [Commands and execution reference](skills/evm-wallet/references/toolkit.en.md)

Transaction summaries fit within 2,048 UTF-8 bytes. Use the full view for original evidence, plus `--include-inputs` to show raw internal calldata. When editing unknown calldata, use explicitly identified fields and simulate the result. The toolkit can cache analysis locally, so request a refresh when you need current data. Standard logs can still show fund flows for unresolved functions, and the result flags unavailable trace, precision, or other evidence. Address history requires a configured Blockscout or Etherscan service. [Transaction analysis reference](skills/evm-wallet/references/analysis.en.md)

Standard analysis marks `complete` when the core input and events are resolved. Optional gaps appear under `enhancements_missing`. For strict tracing, request `--require-trace`. Full internal calls and transaction-level native balance changes need `debug_traceTransaction` with callTracer and prestateTracer diff support. To check BSC, ask the Agent to run `chain.py probe --chain bsc --explorer`. The toolkit can also bind common V2 swap amounts to path assets and interpret V2/V3 pool events while keeping minimum output separate from actual fills. [Tracing and provider requirements](skills/evm-wallet/references/analysis.en.md#rpc-requirements-and-live-capability-probes)

When historical state is pruned, analysis keeps raw amounts and reports available endpoint and block-range evidence. An amount prefixed with `~` uses latest token metadata for display. [Metadata and fund flows](skills/evm-wallet/references/analysis.en.md#log-metadata-and-inferred-intent)

For optional ABI and identity enrichment, configure Blockscout, Sourcify, or Etherscan in `config/explorers.toml`. Sourcify is enabled for BSC by default. Store API keys in `config/explorers.local.toml`. [Explorer configuration](skills/evm-wallet/references/analysis.en.md#optional-data-sources)

Delegation analysis can preview a unique eligible inner call. When several candidates qualify, the Agent selects one explicitly. Contract diagnostics offer compact summaries for GToken and ERC-4626 and report uncertain exit conditions. [Call selection](skills/evm-wallet/references/analysis.en.md#selecting-a-call-with-take-call-or-take-candidate) · [Contract diagnostics](skills/evm-wallet/references/introspect.en.md)

Feedback is welcome on WeChat (`Firefly_bit`) or [X](https://x.com/driftmousie).
