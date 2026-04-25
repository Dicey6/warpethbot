"""
Warp Bot — Feature Handlers
All V1 gated features: Buy/Sell, Sniper, Dev Sniping, Copy Trade,
Positions, Portfolio, Limit Orders, DCA, Withdraw, Rewards, Referral.
Each delivers premium copy explaining the feature, then gates execution behind balance.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.types import CallbackQuery

from bot.config import settings
from bot.config.logging_config import get_logger
from bot.keyboards.feature_gate import feature_gate_keyboard, back_only_keyboard
from bot.services.user_service import UserService
from bot.utils.formatters import fmt_sol

router = Router(name="features")
logger = get_logger(__name__)


# ── Shared helpers ────────────────────────────────────────────────────────────

async def _balance_line(user_id: int) -> str:
    balance = await UserService.get_sol_balance(user_id)
    return f"<b>Current SOL Balance:</b>  <code>{fmt_sol(balance)}</code>"


def _gate_footer(feature_name: str) -> str:
    return (
        f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{{balance_line}}\n\n"
        f"⚡ <b>Fund your wallet to engage {feature_name} at warp speed.</b>"
    )


# ── BUY & SELL ────────────────────────────────────────────────────────────────

BUY_SELL_TEXT = """
💰 <b>BUY & SELL — WARP EXECUTION</b>
<i>Hit the chain before the candle closes.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Warp Bot routes your trades through Jupiter's smart liquidity aggregator — finding the best price path across every Solana DEX in under a millisecond.

<b>⚡ Instant Buy</b>
Paste any token address and buy in one tap. Presets for 0.5, 1, 2 SOL, or enter a custom amount. Your order warps into the mempool before competitors even see the price.

<b>💸 Instant Sell</b>
Exit 25%, 50%, 75%, or 100% of any position with a single tap. No confirmation delays. No missed windows.

<b>🎛 Smart Slippage Control</b>
Auto-slippage adjusts dynamically to liquidity depth. Override with 1%, 5%, 10%, or custom. You decide how aggressive.

<b>⛽ Priority Fee Optimization</b>
Standard, Fast, or Turbo gas presets. Turbo mode ensures your transaction lands in the next block, ahead of the crowd.

<b>🛡 MEV Protection</b>
Warp routes through Jito when enabled — shielding your trades from sandwich bots and front-runners.
"""


@router.callback_query(F.data == "menu:buysell")
async def cb_buy_sell(callback: CallbackQuery) -> None:
    await callback.answer()
    balance_line = await _balance_line(callback.from_user.id)
    await callback.message.answer(
        text=BUY_SELL_TEXT + _gate_footer("Buy & Sell").format(balance_line=balance_line),
        parse_mode="HTML",
        reply_markup=feature_gate_keyboard(),
    )


# ── SNIPER ────────────────────────────────────────────────────────────────────

SNIPER_TEXT = """
⚡ <b>LAUNCH SNIPER — FIRST IN. ALWAYS.</b>
<i>Be in the transaction before the block confirms.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Warp Sniper monitors Solana in real time — watching for new liquidity additions, token launches, and Pump.fun migrations. When the trigger fires, your buy is already on the way.

<b>🎯 Auto-Buy on Launch</b>
Configure a snipe amount and let Warp Bot fire the moment a new pool goes live. Zero manual action required.

<b>💧 Liquidity Add Detection</b>
Track specific token addresses for liquidity events. The instant LP is added, Warp fires.

<b>🔀 Migration Sniping</b>
Pump.fun → Raydium migrations are high-velocity opportunities. Warp detects migrations and executes before the chart even renders.

<b>🔧 Sniper Presets</b>
Minimum liquidity filters, max buy tax limits, anti-rug scoring — all configurable so you only snipe tokens worth sniping.

<b>🛡 Anti-Rug Filter</b>
Warp's on-chain analysis auto-rejects tokens failing your safety criteria before a single lamport is spent.
"""


@router.callback_query(F.data == "menu:sniper")
async def cb_sniper(callback: CallbackQuery) -> None:
    await callback.answer()
    balance_line = await _balance_line(callback.from_user.id)
    await callback.message.answer(
        text=SNIPER_TEXT + _gate_footer("Sniper").format(balance_line=balance_line),
        parse_mode="HTML",
        reply_markup=feature_gate_keyboard(),
    )


# ── DEV SNIPING ───────────────────────────────────────────────────────────────

DEV_SNIPE_TEXT = """
🎯 <b>DEV SNIPING — TRACK THE SOURCE</b>
<i>Know what the devs know. Move faster.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Warp Dev Sniping monitors developer wallets in real time — the addresses that control the token supply, own the LP, and hold the team allocation. When they move, you move first.

<b>👁 Developer Wallet Tracking</b>
Add any wallet address to your watch list. Warp Bot monitors every transaction — buys, sells, transfers, and LP events.

<b>🚨 Dev Sell Detection</b>
The moment a developer moves tokens toward a DEX, Warp alerts you instantly. You're out before the chart reacts.

<b>⚠️ Suspicious Exit Alerts</b>
Large transfers to unknown wallets, LP removal, and rapid sell patterns trigger high-priority alerts — the classic rug signatures, caught in real time.

<b>📊 Behavioral Analysis</b>
Track wallet history: how often do they sell? What's their average hold time? Warp surfaces the pattern before you invest.
"""


@router.callback_query(F.data == "menu:devsnipe")
async def cb_dev_snipe(callback: CallbackQuery) -> None:
    await callback.answer()
    balance_line = await _balance_line(callback.from_user.id)
    await callback.message.answer(
        text=DEV_SNIPE_TEXT + _gate_footer("Dev Sniping").format(balance_line=balance_line),
        parse_mode="HTML",
        reply_markup=feature_gate_keyboard(),
    )


# ── COPY TRADE ────────────────────────────────────────────────────────────────

COPY_TRADE_TEXT = """
🐋 <b>COPY TRADING — MIRROR THE WHALES</b>
<i>Trade like the best. Automatically.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Warp Copy Trading mirrors the on-chain activity of profitable wallets in real time. When your target buys, you buy. When they exit, you exit — often in the same block.

<b>🎯 Target Wallet Tracking</b>
Add any Solana wallet address and Warp Bot monitors every trade. The moment a buy is detected, your copy order fires.

<b>⚡ Auto-Copy Buys</b>
Configurable copy size in SOL. Buy the same token at the same time — at warp speed.

<b>💸 Auto-Copy Sells</b>
When your target wallet sells any percentage, your position mirrors it automatically. Never get left holding while whales exit.

<b>🔒 Risk Controls</b>
Max position size, token blacklists, and minimum liquidity filters keep your exposure where you want it — even when copying aggressively.
"""


@router.callback_query(F.data == "menu:copytrade")
async def cb_copy_trade(callback: CallbackQuery) -> None:
    await callback.answer()
    balance_line = await _balance_line(callback.from_user.id)
    await callback.message.answer(
        text=COPY_TRADE_TEXT + _gate_footer("Copy Trade").format(balance_line=balance_line),
        parse_mode="HTML",
        reply_markup=feature_gate_keyboard(),
    )


# ── POSITIONS ─────────────────────────────────────────────────────────────────

POSITIONS_TEXT = """
📈 <b>POSITIONS — LIVE TRADE TRACKER</b>
<i>Every open position. Millisecond-accurate.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>📊 Live PNL Monitoring</b>
Track unrealized profit/loss on every open position in real time. Warp Bot refreshes prices faster than any chart.

<b>🎯 Entry & Exit Analysis</b>
See your average entry price, current value, and ROI percentage at a glance.

<b>📋 Full Position Visibility</b>
Token name, amount held, entry price, current price, and market cap — all in one clean view.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>Active Positions:</b>  None

⏳ No active positions — wallet not yet funded.

<i>Fund your wallet and execute your first trade to see positions appear here.</i>
"""


@router.callback_query(F.data == "menu:positions")
async def cb_positions(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer(
        text=POSITIONS_TEXT,
        parse_mode="HTML",
        reply_markup=back_only_keyboard(),
    )


# ── PORTFOLIO ─────────────────────────────────────────────────────────────────

PORTFOLIO_TEXT = """
📊 <b>PORTFOLIO — YOUR WARP HOLDINGS</b>
<i>Complete financial picture. One screen.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>💰 SOL Balance</b>
<code>0.00 SOL</code>

<b>🪙 Token Holdings</b>
No tokens detected.

<b>📈 Realized PNL</b>
<code>$0.00</code>

<b>📊 Unrealized PNL</b>
<code>$0.00</code>

<b>💎 Total Portfolio Value</b>
<code>$0.00</code>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<i>Fund your wallet and start trading — your portfolio builds at warp speed.</i>
"""


@router.callback_query(F.data == "menu:portfolio")
async def cb_portfolio(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer(
        text=PORTFOLIO_TEXT,
        parse_mode="HTML",
        reply_markup=feature_gate_keyboard(),
    )


# ── LIMIT ORDERS ─────────────────────────────────────────────────────────────

LIMIT_ORDERS_TEXT = """
📉 <b>LIMIT ORDERS — SET YOUR TRAJECTORY</b>
<i>Define your exit. Warp executes it automatically.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>🎯 Take Profit</b>
Automatically sell a percentage of your position when price hits your target. Lock in gains while you sleep.

<b>🛑 Stop Loss</b>
Floor your downside. Warp Bot monitors price in real time and executes your stop the moment the trigger is hit.

<b>📐 Trailing Stop</b>
Dynamic stop loss that follows price upward — locks in profits while riding the momentum, exits on reversal.

<b>🪜 Ladder Selling</b>
Distribute your exit across multiple price levels. Sell 25% at 2x, 25% at 5x, 50% at 10x — automated.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>Active Limit Orders:</b>  None

<i>No open orders. Fund your wallet to create your first automated exit strategy.</i>
"""


@router.callback_query(F.data == "menu:limitorders")
async def cb_limit_orders(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer(
        text=LIMIT_ORDERS_TEXT,
        parse_mode="HTML",
        reply_markup=feature_gate_keyboard(),
    )


# ── DCA ORDERS ────────────────────────────────────────────────────────────────

DCA_TEXT = """
🔁 <b>DCA ORDERS — ACCUMULATE FASTER THAN THE MARKET MOVES</b>
<i>Automate your accumulation. Never miss a dip.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>📅 Recurring Buys</b>
Set a token, an amount, and a schedule. Warp Bot buys on your behalf — hourly, daily, or weekly — regardless of price action.

<b>💸 Recurring Sells</b>
Automate partial exits over time. Reduce exposure gradually without watching charts.

<b>📈 Scheduled Accumulation</b>
Build positions in volatile markets methodically — average into entries without emotional decision-making.

<b>⚙️ Automated Scaling</b>
Dynamic DCA: buy more when price drops, buy less when price rises. Fully configurable scaling parameters.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>Active DCA Orders:</b>  None
"""


@router.callback_query(F.data == "menu:dca")
async def cb_dca(callback: CallbackQuery) -> None:
    await callback.answer()
    balance_line = await _balance_line(callback.from_user.id)
    await callback.message.answer(
        text=DCA_TEXT + _gate_footer("DCA Orders").format(balance_line=balance_line),
        parse_mode="HTML",
        reply_markup=feature_gate_keyboard(),
    )


# ── WITHDRAW ─────────────────────────────────────────────────────────────────

WITHDRAW_TEXT = """
💸 <b>WITHDRAW — YOUR FUNDS. ALWAYS.</b>
<i>Non-custodial. Instant. Irreversible.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>💰 Withdraw SOL</b>
Transfer any amount of SOL to any external wallet. Confirmation required before broadcast.

<b>🪙 Withdraw Tokens</b>
Send any SPL token from your Warp wallet to an external address. Full token list visible once wallet is funded.

<b>📤 External Transfer</b>
Paste any Solana wallet address as destination. Warp Bot shows a confirmation screen before signing.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>Available Balance:</b>  <code>0.00 SOL</code>

<i>No funds to withdraw. Send SOL to your wallet address to begin.</i>
"""


@router.callback_query(F.data == "menu:withdraw")
async def cb_withdraw(callback: CallbackQuery) -> None:
    await callback.answer()
    balance_line = await _balance_line(callback.from_user.id)
    await callback.message.answer(
        text=WITHDRAW_TEXT,
        parse_mode="HTML",
        reply_markup=feature_gate_keyboard(),
    )


# ── REWARDS ──────────────────────────────────────────────────────────────────

REWARDS_TEXT = """
🎁 <b>WARP REWARDS — EARN WHILE YOU TRADE</b>
<i>Every trade earns. Every referral compounds.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>📊 Trading Rewards</b>
Earn SOL rebates on every trade executed through Warp Bot. The more volume you push, the more you earn back.

<b>👥 Referral Rewards</b>
Bring traders to Warp and earn a percentage of their trading fees — forever. Passive income that scales with your network.

<b>🏆 Loyalty Tier</b>
Higher trading volume unlocks lower fees, priority execution, and exclusive campaigns.

<b>🎯 Bonus Campaigns</b>
Limited-time reward events for early users, high-volume traders, and community contributors.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>Rewards Balance:</b>  <code>0.00 SOL</code>
<b>Tier:</b>  Rookie

<i>Start trading to accumulate rewards at warp speed.</i>
"""


@router.callback_query(F.data == "menu:rewards")
async def cb_rewards(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer(
        text=REWARDS_TEXT,
        parse_mode="HTML",
        reply_markup=back_only_keyboard(),
    )


# ── REFERRAL ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "menu:referral")
async def cb_referral(callback: CallbackQuery) -> None:
    await callback.answer()
    user_id = callback.from_user.id
    stats = await UserService.get_referral_stats(user_id)

    bot_username = settings.bot_username
    referral_link = f"https://t.me/{bot_username}?start={user_id}"

    text = (
        f"👥 <b>WARP REFERRAL — PROFIT FROM YOUR NETWORK</b>\n"
        f"<i>Share the speed. Earn the rewards.</i>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"<b>🔗 Your Referral Link:</b>\n"
        f"<code>{referral_link}</code>\n\n"
        f"<b>📊 Your Stats:</b>\n"
        f"  Referrals:       <code>{stats['referral_count']}</code>\n"
        f"  Total Earned:    <code>{fmt_sol(stats['total_rewards_sol'])}</code>\n"
        f"  Pending:         <code>{fmt_sol(stats['pending_rewards_sol'])}</code>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"<b>💰 How it works:</b>\n"
        f"  · Share your link\n"
        f"  · Every trade your referrals make earns you <b>{settings.referral_fee_bps / 100:.1f}%</b> in fees\n"
        f"  · Paid in SOL. Automatically. Forever.\n\n"
        f"<i>Warp speed grows your income passively.</i>"
    )

    await callback.message.answer(
        text=text,
        parse_mode="HTML",
        reply_markup=back_only_keyboard(),
    )
