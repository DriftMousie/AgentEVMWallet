# Agent EVM Wallet

[简体中文](README.md) · **English**

**A wallet for your agent.**

Ask “How much ETH do I have on Base?” or have your agent transfer tokens, manage approvals, and interact with contracts. You keep custody of your assets and your private keys stay on your machine. Your agent can simulate a transaction, show you the result, then sign locally and broadcast once you confirm.

Your agent uses command-line tools that list the inputs each operation needs. They return structured results, transaction previews, and specific errors so the agent can ask for missing details.

## Five-minute setup

**Step 1. Put the project where your agent can access it**

Download and unzip the project or clone the repository. Your agent needs to be able to read the files and run terminal commands on your machine.

**Step 2. Ask your agent to set it up**

Replace `<absolute project path>` with the path on your machine and send this to your agent.

> The wallet toolkit is at `<absolute project path>`. Read `skills/evm-wallet/SKILL.en.md`, check for Python 3.12 or newer, and install any missing dependencies. Use the templates to create missing configuration files. Keep my existing wallets and RPC settings. Ask me for missing details. I'll enter private keys locally. Don't sign anything or send transactions during setup.

**Step 3. Edit two files locally**

- `.env` holds your private keys. For the default trading wallet, set `TRADING_PRIVATE_KEY`. Never paste a private key or the file contents into chat.
- `config/rpc.csv` holds your RPC endpoints. Find your network, fill in `url`, and change `enabled` from `false` to `true` on that row. You can add backup endpoints. Lower `priority` numbers go first.

Your agent can walk you through the [wallet template](.env.example) and [RPC template](config/rpc.csv.example). For balance checks and previews, you can skip the private key and ask your agent to set up a watch-only wallet with your public address.

**Step 4. Check a balance**

> How much ETH do I have on Base? Show my wallet address alongside the balance.

Use the network you just configured. Check that the address matches yours and that the balance query succeeds.

## What you can ask your agent to do

Replace the networks, wallet names, and amounts with your own. Include the public address or transaction hash when a prompt mentions a particular address or transaction.

### Wallets and assets

**Wallets and balances** (`wallet`). Lists local wallets, validates addresses, and checks native currency and selected token balances across multiple wallets.

> Check the ETH and USDC balances of my trading and treasury wallets on Base. The USDC contract is `<address>`.

**Token details** (`token`). Looks up an ERC-20 token's name, symbol, decimals, and total supply. It also converts amounts to and from the smallest unit.

> How many decimals does this token use? What number should I pass to the contract to send 1.25 tokens?

**Transfers** (`transfer`). Sends native currency and ERC-20 tokens. A preview simulates the transfer and estimates the fee.

> Send 0.01 ETH from my trading wallet to `<recipient>` on Base. Show me the recipient, amount, and estimated fee first. Wait for my confirmation before sending.

**Token approvals** (`approve`). Checks how much a contract can spend, sets an allowance, or revokes it. Unlimited approval requires an explicit request.

> How much of my USDC can this contract spend? If it's more than 50 USDC, preview lowering the allowance to 50.

**NFTs** (`nft`). Supports ERC-721 and ERC-1155 balances, metadata links, transfers, approvals, and revocations, including batch balance checks and transfers for ERC-1155. Minting uses the specific function and inputs provided by the collection's contract.

> Does my trading wallet still own NFT #42 from this collection? If so, check for an individual token approval and preview transferring it to `<recipient>`.

### Networks and transactions

**Networks and RPC endpoints** (`chain`). Lists configured chains, checks RPC and explorer access, and looks up blocks and gas prices.

> Which of my Base endpoints are working? Which can trace internal calls? Show the latest block and gas price too.

**Address history** (`address`). Uses a block explorer API to find recent transactions, filter by direction or destination, and summarize calls by contract and function.

> Look at the last 50 transactions this address sent on Base. Which contracts did it use most often, and which functions did it call?

**Transaction analysis** (`transaction`). Decodes inputs, events, and internal calls to show what you spent and received. You can export a template and simulate it with your own address.

> What did I spend on this swap, what did I actually receive, and how much did I pay in fees? Find the call that made the swap and export a template. Don't send anything.

**Transaction tracking** (`transaction`). Checks receipts, confirmations, nonces, and gas prices. It can wait for confirmation, try to speed up or cancel a pending transaction, or check the original hash and rebroadcast the same transaction if the broadcast outcome is unclear.

> This transfer hasn't arrived. Check the original transaction. If it's pending, estimate what it would cost to speed it up or cancel it.

**Event logs** (`events`). Filters and decodes contract logs by block range, event signature, or topic.

> Find Transfer events for this token contract over the last 500 blocks. List the sender, recipient, and amount for each one.

### Contracts, signatures, and batches

**Contract calls** (`contract`). Looks up contract interfaces (ABIs), computes function selectors, encodes and decodes arguments, reads state, and submits transactions. It can also identify the implementation behind a proxy and check redemption requirements.

> How many shares do I have in this vault, and how many can I redeem? Simulate redeeming half from my address and show what I'd receive.

**Storage and liquidity calculations** (`contract`). Reads storage slots using a supplied layout, converts between prices and ticks, and calculates Uniswap V3/V4 liquidity.

> I have 0.2 WETH and 500 USDC. Given this pool's current price and my price range, how much liquidity can I add? How much of each token would be left?

**Raw call data** (`raw`). Encodes and decodes calldata, edits template arguments, and patches bytes at specified positions. You can then simulate or submit the call.

> Who is the recipient in this calldata? Use this ABI to replace the recipient with my address. Show me the changes and simulate the call.

**Message signing** (`signing`). Previews, signs, and verifies plain messages (EIP-191) and typed data (EIP-712).

> This site wants me to sign an EIP-712 message. Who can use the signature, how much can they spend, and when does it expire? Don't sign yet.

**Batch operations** (`batch`). Runs tasks in order, reports each result, and stops at the first error by default.

> On Base, check my trading wallet's ETH balance, check this contract's USDC allowance, then preview a transfer of 10 USDC to `<recipient>`. Show each result.

### Two examples

**The project shut down. Can I still withdraw my USDC?**

The original deposit transaction can help you find the contract even if the website is gone. Whether you can withdraw depends on the contract's current state and your account's permissions.

> I deposited USDC on `<network>` in transaction `<hash>`. The project's website is gone. Find the contract that received my deposit and check how many shares I hold. Are withdrawals paused? Has my lockup ended? How much USDC is available? If you can verify the withdrawal method, simulate it from my address and show the expected amount and recipient. Tell me what you couldn't verify. Don't send a transaction yet.

**Another wallet minted an NFT. Can I mint one too?**

First check whether the wallet minted the NFT or received it from someone else. Then check eligibility and pricing for your address.

> Which NFTs did `<wallet address>` mint recently on `<network>`? List each collection, contract address, and transaction hash.

> I'd like to mint one NFT from `<collection>`. Use that transaction as a reference. Is minting still open, am I eligible, and what would it cost in total? Simulate minting one with my trading wallet as both sender and recipient. Stop if I need an allowlist proof or a signature issued to me. Wait for my confirmation before sending.

## Supported networks and custom chains

The [default configuration](config/settings.toml) includes six mainnets and one testnet. Add and enable at least one RPC endpoint for each network you use.

| Network | Alias | Chain ID | Native currency |
| --- | --- | ---: | --- |
| Ethereum | `ethereum` | 1 | ETH |
| Base | `base` | 8453 | ETH |
| Arbitrum One | `arbitrum` | 42161 | ETH |
| Optimism | `optimism` | 10 | ETH |
| Polygon | `polygon` | 137 | POL |
| BNB Smart Chain | `bsc` | 56 | BNB |
| Sepolia testnet | `sepolia` | 11155111 | ETH |

To add another EVM-compatible chain, give your agent the network details and enter the RPC URL locally.

> Add `<network>` to `config/settings.toml` with alias `<alias>`, Chain ID `<ID>`, native currency `<symbol>`, and `<decimals>` decimal places. Add a disabled row in `config/rpc.csv` using the same alias. Keep my existing settings. Once I enter the URL and enable the endpoint, verify the Chain ID and fetch the latest block.

Address history requires a block explorer API. Internal calls depend on RPC tracing support. Ask your agent to check both using the [agent guide](skills/evm-wallet/SKILL.en.md).

---

Questions or suggestions? You can reach me here.

WeChat `Firefly_bit` · [X @driftmousie](https://x.com/driftmousie)
