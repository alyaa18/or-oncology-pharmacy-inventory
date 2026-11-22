"""CONTINUOUS-REVIEW (s,Q) MONTE CARLO SIMULATOR (paper section 2.1.4).

PURPOSE : Evaluate inventory policies on a daily horizon with empirical lead
          times, an explicit order pipeline, backorders and urgent orders.
INPUTS  : policy arrays (s, q), monthly demand history, empirical lead-time
          samples per item, initial inventories, cost parameters.
OUTPUTS : per-replication KPI arrays (see `simulate_policies`).
DEPENDS ON : numpy, pandas.
USED BY : scripts/run_03_simulate.py, scripts/run_04_optimize.py, kpis.py.

Design notes
------------
* Vectorised over (replications x items); only the day loop is sequential.
* Common random numbers: the caller passes pre-generated `demand` and
  `u_leadtime` arrays, so every scenario sees exactly the same randomness.
* Memory is bounded by processing replications in chunks (`config.CHUNK_SIZE`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import config


@dataclass
class PolicySpec:
    """One inventory policy to simulate.

    q_mode:
      * "fixed"     -> order exactly q[i] units when IP <= s[i]
      * "up_to_max" -> order max(1, q[i] - IP) units (the institution's rule)
    """
    name: str
    s: np.ndarray
    q: np.ndarray
    q_mode: str = "fixed"
    metadata: dict = field(default_factory=dict)


def generate_demand(monthly: np.ndarray, n_rep: int, n_days: int, rng: np.random.Generator,
                    block_days: int = config.BLOCK_DAYS) -> np.ndarray:
    """Block-bootstrap daily demand, shape (n_rep, n_items, n_days).

    Every `block_days` days each (replication, item) draws one of the 24 observed
    monthly totals and splits it into Poisson daily demand with that month's mean.
    """
    n_items, n_months = monthly.shape
    n_blocks = int(np.ceil(n_days / block_days))
    block_choice = rng.integers(0, n_months, size=(n_rep, n_items, n_blocks))
    month_means = monthly / block_days                       # (n_items, n_months)
    demand = np.zeros((n_rep, n_items, n_days), dtype=np.int32)
    for b in range(n_blocks):
        start = b * block_days
        stop = min(start + block_days, n_days)
        lam = month_means[np.arange(n_items)[None, :], block_choice[:, :, b]]  # (n_rep, n_items)
        demand[:, :, start:stop] = rng.poisson(lam[:, :, None], size=(n_rep, n_items, stop - start))
    return demand


def _sample_lead_times(u: np.ndarray, lt_samples: list[np.ndarray]) -> np.ndarray:
    """Map uniforms to empirical lead-time samples (per item), shape like u."""
    out = np.empty(u.shape, dtype=np.int16)
    for i, sample in enumerate(lt_samples):
        idx = np.minimum((u[:, i] * len(sample)).astype(np.int64), len(sample) - 1)
        out[:, i] = sample[idx]
    return out


def simulate_policies(policies: list[PolicySpec],
                      monthly: np.ndarray,
                      lt_samples: list[np.ndarray],
                      initial_on_hand: np.ndarray,
                      holding_cost: float,
                      order_cost: float,
                      n_rep: int = config.R_REPLICATIONS,
                      warmup: int = config.WARMUP_DAYS,
                      n_days: int = config.EVAL_DAYS,
                      seed: int = config.SEED,
                      urgent_lt: int = config.URGENT_LT_DAYS,
                      urgent_premium: float = config.URGENT_PREMIUM,
                      lt_multiplier: float = 1.0,
                      delay_prob: float = 0.0,
                      delay_days: int = 0,
                      chunk_size: int = config.CHUNK_SIZE,
                      progress: bool = False) -> dict:
    """Run all policies on identical random streams and return per-replication KPIs."""
    n_items = monthly.shape[0]
    total_days = warmup + n_days
    max_lt = max(int(lt.max()) for lt in lt_samples)
    max_lt = max(int(np.ceil(max_lt * lt_multiplier)) + delay_days + 2, urgent_lt + 2, 2)

    names = [p.name for p in policies]
    acc: dict[str, dict[str, list[np.ndarray]]] = {
        name: {} for name in names
    }

    def push(name: str, key: str, arr: np.ndarray) -> None:
        acc[name].setdefault(key, []).append(arr)

    n_chunks = int(np.ceil(n_rep / chunk_size))
    for chunk in range(n_chunks):
        r0 = chunk * chunk_size
        n_r = min(chunk_size, n_rep - r0)

        rng_demand = np.random.default_rng([seed, chunk, 1])
        rng_lead = np.random.default_rng([seed, chunk, 2])
        rng_delay = np.random.default_rng([seed, chunk, 3])

        demand = generate_demand(monthly, n_r, total_days, rng_demand)
        u_lead = rng_lead.random((n_r, n_items, total_days))
        delay_draw = rng_delay.random((n_r, n_items, total_days))

        for spec in policies:
            res = _simulate_one(
                spec, demand, u_lead, delay_draw, lt_samples, initial_on_hand,
                holding_cost, order_cost, warmup, total_days, max_lt,
                urgent_lt, urgent_premium, lt_multiplier, delay_prob, delay_days,
            )
            for key, arr in res.items():
                push(spec.name, key, arr)
        if progress:
            print(f"  chunk {chunk + 1}/{n_chunks} done")

    out = {}
    for name in names:
        out[name] = {key: np.concatenate(parts, axis=0) for key, parts in acc[name].items()}
    return out


def _simulate_one(spec: PolicySpec, demand: np.ndarray, u_lead: np.ndarray, delay_draw: np.ndarray,
                  lt_samples: list[np.ndarray], initial_on_hand: np.ndarray,
                  holding_cost: float, order_cost: float, warmup: int, total_days: int,
                  max_lt: int, urgent_lt: int, urgent_premium: float,
                  lt_multiplier: float, delay_prob: float, delay_days: int) -> dict:
    """Simulate a single policy on a (replications x items) grid."""
    n_r, n_items, _ = demand.shape
    s = np.asarray(spec.s, dtype=np.float64)[None, :]
    q = np.asarray(spec.q, dtype=np.float64)[None, :]
    up_to_max = spec.q_mode == "up_to_max"

    on_hand = np.repeat(initial_on_hand[None, :].astype(np.float64), n_r, axis=0)
    backorders = np.zeros((n_r, n_items), dtype=np.float64)
    pipeline = np.zeros((max_lt, n_r, n_items), dtype=np.float64)   # [0] = arrives today
    urgent_pipe = np.zeros((urgent_lt + 1, n_r, n_items), dtype=np.float64)
    urgent_outstanding = np.zeros((n_r, n_items), dtype=np.float64)

    daily_holding = holding_cost / 365.0

    holding_cum = np.zeros(n_r)
    ordering_cum = np.zeros(n_r)
    urgent_cum = np.zeros(n_r)
    served_cum = np.zeros(n_r)
    demand_cum = np.zeros(n_r)
    arrivals_cum = np.zeros(n_r)
    lead_sum = np.zeros(n_r)
    lead_count = np.zeros(n_r)
    unmet_item = np.zeros((n_r, n_items))
    demand_item = np.zeros((n_r, n_items))
    stockout_days_item = np.zeros((n_r, n_items))
    orders_item = np.zeros((n_r, n_items))

    for day in range(total_days):
        evaluating = day >= warmup

        # 1. regular arrivals
        arrivals = pipeline[0]
        pipeline[:-1] = pipeline[1:]
        pipeline[-1] = 0.0
        # urgent arrivals
        u_arrivals = urgent_pipe[0]
        urgent_pipe[:-1] = urgent_pipe[1:]
        urgent_pipe[-1] = 0.0
        urgent_outstanding = np.maximum(urgent_outstanding - (u_arrivals > 0), 0)

        received = arrivals + u_arrivals
        on_hand += received

        # 2. clear backorders first
        served_bo = np.minimum(on_hand, backorders)
        on_hand -= served_bo
        backorders -= served_bo

        # 3. serve today's demand
        d = demand[:, :, day].astype(np.float64)
        served_now = np.minimum(on_hand, d)
        unmet = d - served_now
        on_hand -= served_now
        backorders += unmet

        # 4. KPI accumulation (evaluation window only)
        if evaluating:
            holding_cum += (daily_holding * on_hand).sum(axis=1)
            served_cum += served_now.sum(axis=1)
            demand_cum += d.sum(axis=1)
            arrivals_cum += received.sum(axis=1)
            unmet_item += unmet
            demand_item += d
            stockout_days_item += (unmet > 0)

        # 5. inventory position
        on_order = pipeline.sum(axis=0) + urgent_pipe.sum(axis=0)
        ip = on_hand + on_order - backorders

        # 6. regular replenishment
        order_mask = ip <= s
        if up_to_max:
            qty = np.maximum(1.0, q - ip)
        else:
            qty = np.broadcast_to(q, ip.shape).copy()
        qty = np.where(order_mask, np.maximum(qty, 1.0), 0.0)
        if order_mask.any():
            lt = _sample_lead_times(u_lead[:, :, day], lt_samples)
            lt = np.ceil(lt * lt_multiplier).astype(np.int64)
            if delay_prob > 0:
                lt = lt + np.where(delay_draw[:, :, day] < delay_prob, delay_days, 0)
            lt = np.clip(lt, 1, max_lt)
            rows, cols = np.nonzero(order_mask)
            np.add.at(pipeline, (lt[order_mask] - 1, rows, cols), qty[order_mask])
            if evaluating:
                ordering_cum += order_cost * order_mask.sum(axis=1)
                lead_sum += np.where(order_mask, lt, 0).sum(axis=1)
                lead_count += order_mask.sum(axis=1)
                orders_item += order_mask

        # 7. urgent order (enabled in every scenario, as in the paper)
        urgent_mask = (backorders > 0) & (urgent_outstanding <= 0)
        if urgent_mask.any():
            urgent_qty = np.where(urgent_mask, backorders + spec.metadata.get("d_daily", np.zeros(n_items))[None, :] * urgent_lt, 0.0)
            urgent_pipe[urgent_lt - 1] += urgent_qty
            urgent_outstanding += urgent_mask.astype(np.float64)
            if evaluating:
                urgent_cum += urgent_mask.sum(axis=1)
                ordering_cum += urgent_premium * urgent_mask.sum(axis=1)

    # stockout_days_item only accumulates during the evaluation window (day >= warmup),
    # so the exposure must be normalised by the evaluation days only, not total_days.
    eval_days = total_days - warmup
    exposure = stockout_days_item.sum(axis=1) / (n_items * eval_days)
    fill_rate = np.where(demand_cum > 0, served_cum / np.maximum(demand_cum, 1e-12), 1.0)
    mean_lt = np.where(lead_count > 0, lead_sum / np.maximum(lead_count, 1), 0.0)

    return {
        "stockout_exposure": exposure,
        "fill_rate": fill_rate,
        "mean_lead_time": mean_lt,
        "urgent_orders": urgent_cum,
        "holding_cost": holding_cum,
        "ordering_cost": ordering_cum,
        "total_cost": holding_cum + ordering_cum,
        "served_units": served_cum,
        "demand_units": demand_cum,
        "unmet_units": demand_cum - served_cum,
        "unmet_item": unmet_item,
        "demand_item": demand_item,
        "stockout_days_item": stockout_days_item,
        "orders_item": orders_item,
    }


def make_policy_specs(items, scenarios: dict[str, dict]) -> list[PolicySpec]:
    """Build PolicySpec objects from column names in `items`.

    `scenarios` maps a scenario name to {'s': column, 'q': column, 'mode': ...}.
    """
    specs = []
    for name, cfg in scenarios.items():
        specs.append(PolicySpec(
            name=name,
            s=items[cfg["s"]].to_numpy(dtype=float),
            q=items[cfg["q"]].to_numpy(dtype=float),
            q_mode=cfg.get("mode", "fixed"),
            metadata={"d_daily": items["d_daily"].to_numpy(dtype=float)},
        ))
    return specs
