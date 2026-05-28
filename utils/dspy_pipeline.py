"""
DSPy DPIA Pipeline.

Flow: build context â†’ run 3 shared steps in parallel â†’ run all 23 sections in parallel.

Entry point: run_dspy_pipeline(ropa_id, dfs, selected_dpra_ids, columns)
Returns:     dict[str, str]  â€” column key â†’ assembled text
"""

from __future__ import annotations

import copy
import dspy
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional

import pandas as pd

from utils.prompt_building import (
    MAPPING_RULES,
    _aggregate_unique_nonempty_values,
    _build_dpra_grouped_block,
    _build_lia_grouped_block,
    _build_ropa_grouped_block,
    _link_matches_ropa,
    _normalize_simple_id,
)
from utils.sections import shared
from utils.sections import (
    s211, s212, s213,
    s221, s222, s223,
    s311, s312, s313, s314, s315,
    s321, s322, s323, s324, s325, s326, s327,
    s331, s332, s333, s334, s335,
)

logger = logging.getLogger(__name__)

ALL_COLUMNS: List[str] = [
    "2.1.1", "2.1.2", "2.1.3",
    "2.2.1", "2.2.2", "2.2.3",
    "3.1.1", "3.1.2", "3.1.3", "3.1.4", "3.1.5",
    "3.2.1", "3.2.2", "3.2.3", "3.2.4", "3.2.5", "3.2.6", "3.2.7",
    "3.3.1", "3.3.2", "3.3.3", "3.3.4", "3.3.5",
]

SECTION_MAP = {
    "2.1.1": s211, "2.1.2": s212, "2.1.3": s213,
    "2.2.1": s221, "2.2.2": s222, "2.2.3": s223,
    "3.1.1": s311, "3.1.2": s312, "3.1.3": s313, "3.1.4": s314, "3.1.5": s315,
    "3.2.1": s321, "3.2.2": s322, "3.2.3": s323, "3.2.4": s324, "3.2.5": s325,
    "3.2.6": s326, "3.2.7": s327,
    "3.3.1": s331, "3.3.2": s332, "3.3.3": s333, "3.3.4": s334, "3.3.5": s335,
}


# ---------------------------------------------------------------------------
# Phase 0: Context builder
# ---------------------------------------------------------------------------

def _all_dpra_fields() -> List[str]:
    """Full list of DPRA source fields used across all sections."""
    return [
        "dpra.Title", "dpra.1.5", "dpra.1.12", "dpra.1.13",
        "dpra.External Suppliers", "dpra.1.14", "dpra.1.15",
        "dpra.3.2", "dpra.Data Categories",
    ]


def _build_context(
    ropa_id: str,
    dfs: Dict[str, Optional[pd.DataFrame]],
    selected_dpra_ids: Optional[List[str]] = None,
) -> dict:
    """
    Build a comprehensive field_data dict for one RoPA, covering all 23 sections.
    Returns all individual field values + pre-built grouped blocks.
    """
    t0 = time.perf_counter()
    logger.info("[CTX] Building context | ropa_id=%s | selected_dpra_ids=%s", ropa_id, selected_dpra_ids)
    ctx: dict = {}

    ropa_df: Optional[pd.DataFrame] = dfs.get("ropa")
    ropa_row = pd.DataFrame()
    if ropa_df is None or ropa_df.empty:
        logger.warning("[CTX] ROPA DataFrame is missing or empty â€” all ROPA fields will be empty strings.")
    else:
        id_col = "ropa.RoPA_ID" if "ropa.RoPA_ID" in ropa_df.columns else ropa_df.columns[0]
        ropa_row = ropa_df[ropa_df[id_col].astype(str) == str(ropa_id)]
        logger.info("[CTX] ROPA match: %d row(s) for id_col='%s'", len(ropa_row), id_col)
        if ropa_row.empty:
            logger.warning("[CTX] No ROPA row found for ropa_id=%s â€” check ID format.", ropa_id)

    def _ropa(col: str) -> str:
        if ropa_row.empty or col not in ropa_row.columns:
            return ""
        val = ropa_row.iloc[0][col]
        return "" if pd.isna(val) else str(val).strip()

    ropa_fields = [
        "ropa.1.1 Processing Activity Name",
        "ropa.1.2 Description of Personal Data Processing",
        "ropa.2.1 Purpose of Personal Data Processing",
        "ropa.3.1 Categories of Personal Data",
        "ropa.4.1 Categories of Internal Recipients",
        "ropa.4.1.1 Other Categories of Internal Recipients",
        "ropa.4.2 Categories of External Recipients",
        "ropa.4.2.1 Other Categories of External Recipients",
        "ropa.4.3 Provider DBG (Data Processor)",
        "ropa.4.4 Provider Non-DBG (Data Processor)",
        "ropa.4.5 User DBG (Data Controller)",
        "ropa.4.6 User Non-DBG (Data Controller)",
        "ropa.4.7 Data Processing Agreement Reference",
        "ropa.4.8 Joint Controllership Scenario",
        "ropa.4.9 Data Transfer to Third Country",
        "ropa.7.2 Legal Basis for Personal Data Processing",
        "ropa.7.2.1 Other Legal Basis for Personal Data Processing",
        "ropa.7.3 Information of the Data Subject",
        "ropa.7.3.1 Description of Information",
        "ropa.Categories of Personal Data",
    ]
    for field in ropa_fields:
        ctx[field] = _ropa(field)

    _empty_ropa = [f for f in ropa_fields if not ctx[f]]
    if _empty_ropa:
        logger.debug("[CTX] ROPA fields that are empty: %s", _empty_ropa)
    logger.info(
        "[CTX] ROPA key fields | activity_name='%.80s' | description_len=%d | purpose_len=%d",
        ctx["ropa.1.1 Processing Activity Name"],
        len(ctx["ropa.1.2 Description of Personal Data Processing"]),
        len(ctx["ropa.2.1 Purpose of Personal Data Processing"]),
    )

    dpra_df: Optional[pd.DataFrame] = dfs.get("dpra")
    dpra_rows = pd.DataFrame()
    if dpra_df is None or dpra_df.empty:
        logger.warning("[CTX] DPRA DataFrame is missing or empty” all DPRA fields will be empty strings.")
    else:
        link_col = next(
            (c for c in ["dpra.RoPA_ID", "dpra.ROPA_ID", "dpra.Connected RoPA entries",
                         "dpra.connected ropa id"] if c in dpra_df.columns),
            None,
        )
        if link_col:
            dpra_rows = dpra_df[
                dpra_df[link_col].map(lambda v: _link_matches_ropa(v, str(ropa_id)))
            ]
            logger.info("[CTX] DPRA rows linked to ropa_id=%s: %d (via '%s')", ropa_id, len(dpra_rows), link_col)
            if selected_dpra_ids:
                id_col = next(
                    (c for c in ["dpra.ID", "dpra.Id", "dpra.id"] if c in dpra_rows.columns),
                    None,
                )
                if id_col:
                    norm_sel = {_normalize_simple_id(x) for x in selected_dpra_ids if str(x).strip()}
                    dpra_rows = dpra_rows[
                        dpra_rows[id_col].astype(str).map(_normalize_simple_id).isin(norm_sel)
                    ]
                    logger.info("[CTX] DPRA rows after user ID filter: %d (filter=%s)", len(dpra_rows), list(norm_sel))
                else:
                    logger.warning("[CTX] DPRA ID column not found â€” selected_dpra_ids filter skipped.")
        else:
            logger.warning("[CTX] No DPRA link column found in DataFrame columns: %s", list(dpra_df.columns[:10]))

    # Aggregate individual DPRA fields (concatenated from all matched rows)
    for field in _all_dpra_fields():
        ctx[field] = _aggregate_unique_nonempty_values(dpra_rows, field)

    # Comprehensive grouped DPRA block (all fields, not just the per-column subset)
    ctx["dpra.grouped_block"] = _build_dpra_grouped_block(dpra_rows, _all_dpra_fields())
    ctx["_dpra_rows"] = dpra_rows
    # logger.info(
    #     "[CTX] DPRA grouped block: %d chars | dpra.Title len=%d | dpra.1.5 len=%d | dpra.1.14 len=%d",
    #     len(ctx["dpra.grouped_block"]),
    #     len(ctx["dpra.Title"]),
    #     len(ctx["dpra.1.5"]),
    #     len(ctx["dpra.1.14"]),
    # )

    lia_df: Optional[pd.DataFrame] = dfs.get("lia")
    lia_rows = pd.DataFrame()
    if lia_df is None or lia_df.empty:
        logger.info("[CTX] LIA DataFrame is empty â€” LIA block will be empty (normal if no LIA exists).")
    else:
        lia_link_col = next(
            (c for c in ["lia.RoPA_ID", "lia.ROPA_ID", "lia.Connected RoPA Entries",
                         "lia.Connected RoPA entries", "lia.Connected RoPA entries "] if c in lia_df.columns),
            None,
        )
        if lia_link_col:
            lia_rows = lia_df[
                lia_df[lia_link_col].map(lambda v: _link_matches_ropa(v, str(ropa_id)))
            ]
            logger.info("[CTX] LIA rows linked to ropa_id=%s: %d", ropa_id, len(lia_rows))
        else:
            logger.warning("[CTX] No LIA link column found â€” LIA block will be empty.")
    lia_sources = [
        "lia.Part 1: Purpose test", "lia.Part 2: Necessity test",
        "lia.Part 3: Balancing test", "lia.Assessment",
    ]
    ctx["lia.grouped_block"] = _build_lia_grouped_block(lia_rows, lia_sources)
    ctx["_lia_rows"] = lia_rows
    logger.info("[CTX] LIA grouped block: %d chars", len(ctx["lia.grouped_block"]))

    delcon_df: Optional[pd.DataFrame] = dfs.get("delcon")
    delcon_rows_block = ""
    if delcon_df is not None and not delcon_df.empty:
        delcon_link_col = next(
            (c for c in [
                "delcon.Connected_ROPA_ID", "delcon.Connected_RoPA_ID",
                "delcon.RoPA_ID", "delcon.ROPA_ID",
            ] if c in delcon_df.columns),
            None,
        )
        if delcon_link_col is None:
            logger.warning("[CTX] No DelCon link column found — delcon block will be empty.")
        delcon_matched = delcon_df[
            delcon_df[delcon_link_col].map(lambda v: _link_matches_ropa(v, str(ropa_id)))
        ] if delcon_link_col is not None else pd.DataFrame()
        logger.info("[CTX] DelCon rows linked to ropa_id=%s: %d", ropa_id, len(delcon_matched))

        if not delcon_matched.empty:
            delcon_fields = [
                "delcon.Title", "delcon.Data Categories", "delcon.Retention Period",
                "delcon.Starting_Point", "delcon.Deletion_Mechanism", "delcon.Frequency",
                "delcon.Monitoring", "delcon.Comment_Starting_Point", "delcon.Comment",
            ]
            row_blocks: List[str] = []
            for _, row in delcon_matched.iterrows():
                parts = []
                for f in delcon_fields:
                    label = f.replace("delcon.", "")
                    val = str(row[f]).strip() if f in delcon_matched.columns and pd.notna(row[f]) else ""
                    parts.append(f"{label}: {val}")
                row_blocks.append("\n".join(parts) + "\n---")
            delcon_rows_block = "\n".join(row_blocks)
    ctx["delcon_rows_block"] = delcon_rows_block
    logger.info("[CTX] DelCon block: %d chars", len(delcon_rows_block))

    elapsed = time.perf_counter() - t0
    logger.info("[CTX] Context built in %.2fs", elapsed)
    ctx["_ropa_id"] = str(ropa_id)
    return ctx


# ---------------------------------------------------------------------------
# Debug helper
# ---------------------------------------------------------------------------

def _save_debug(ropa_id: str, col: str, history: list) -> None:
    """Write the isolated LM history for one section to C:\\Temp\\dspy_debug\\."""
    out_dir = os.path.join("C:\\", "Temp", "dspy_debug")
    try:
        if not history:
            return
        ropa_dir = os.path.join(out_dir, str(ropa_id))
        os.makedirs(ropa_dir, exist_ok=True)
        file_path = os.path.join(ropa_dir, f"dspy_{col.replace('.', '_')}_prompt.txt")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(f"=== Section {col} | RoPA {ropa_id} | {len(history)} LLM call(s) ===\n\n")
            for i, entry in enumerate(history, 1):
                f.write(f"--- CALL {i} | {entry.get('timestamp', '')} ---\n")
                for msg in (entry.get("messages") or []):
                    f.write(f"[{msg.get('role','').upper()}]\n{msg.get('content','')}\n\n")
                for out in (entry.get("outputs") or []):
                    text = out.get("text", "") if isinstance(out, dict) else str(out)
                    f.write(f"[RESPONSE]\n{text}\n\n")
                f.write(f"[USAGE] {entry.get('usage', {})}\n\n")
        logger.info("[DEBUG] %s â†’ %s", col, file_path)
    except Exception as exc:
        logger.warning("[DEBUG] Could not save debug for %s: %s", col, exc)


# ---------------------------------------------------------------------------
# Section runner
# ---------------------------------------------------------------------------

def _run_section(col: str, ctx: dict) -> str:
    """Run one section with its own isolated LM so its history is self-contained."""
    t0 = time.perf_counter()
    lm = copy.copy(dspy.settings.lm)
    lm.history = []

    # Build section-specific grouped blocks from MAPPING_RULES
    mapping = MAPPING_RULES.get(col, [])
    section_ctx = dict(ctx)
    if mapping:
        dpra_sources = [s for s in mapping if s.startswith("dpra.")]
        lia_sources = [s for s in mapping if s.startswith("lia.")]
        ropa_sources = [s for s in mapping if s.startswith("ropa.")]
        if dpra_sources:
            section_ctx["dpra.grouped_block"] = _build_dpra_grouped_block(
                ctx["_dpra_rows"], dpra_sources
            )
        if lia_sources:
            section_ctx["lia.grouped_block"] = _build_lia_grouped_block(
                ctx["_lia_rows"], lia_sources
            )
        if ropa_sources:
            section_ctx["ropa.grouped_block"] = _build_ropa_grouped_block(
                ropa_sources, ctx
            )

    with dspy.context(lm=lm):
        result = SECTION_MAP[col].run(section_ctx)
    logger.info("[SECTION %s] done in %.2fs", col, time.perf_counter() - t0)
    _save_debug(ctx["_ropa_id"], col, lm.history)
    return result


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run_dspy_pipeline(
    ropa_id: str,
    dfs: Dict[str, Optional[pd.DataFrame]],
    selected_dpra_ids: Optional[List[str]] = None,
    columns: Optional[List[str]] = None,
) -> Dict[str, str]:
    """Run the full DSPy DPIA pipeline for one RoPA. Returns dict column -> text."""
    t0 = time.perf_counter()
    requested = [c for c in (columns or ALL_COLUMNS) if c in SECTION_MAP]
    if not requested:
        return {}
    logger.info("[PIPELINE] START | ropa_id=%s | sections=%s", ropa_id, requested)

    ctx = _build_context(ropa_id, dfs, selected_dpra_ids)

    # Run the 3 shared steps first (in parallel with each other), each with isolated LM
    def _run_shared(name: str, fn, *args):
        lm = copy.copy(dspy.settings.lm)
        lm.history = []
        with dspy.context(lm=lm):
            result = fn(*args)
        _save_debug(ropa_id, f"shared_{name}", lm.history)
        return result

    with ThreadPoolExecutor(max_workers=4) as ex:
        f_entity   = ex.submit(_run_shared, "entity_resolver",
                               shared.EntityResolver(), ctx["dpra.grouped_block"])
        f_scenario = ex.submit(_run_shared, "scenario_identifier",
                               shared.ScenarioIdentifier(),
                               ctx["ropa.1.2 Description of Personal Data Processing"],
                               ctx["ropa.2.1 Purpose of Personal Data Processing"],
                               ctx["dpra.1.5"])
        f_vendor   = ex.submit(_run_shared, "vendor_identifier",
                               shared.VendorIdentifier(),
                               ctx["ropa.1.2 Description of Personal Data Processing"],
                               ctx["dpra.External Suppliers"])
        f_retraining = ex.submit(_run_shared, "retraining_info",
                               shared.RetrainingInfo(),
                               ctx["ropa.1.2 Description of Personal Data Processing"],
                               ctx["ropa.2.1 Purpose of Personal Data Processing"])
    ctx["_entity"]     = f_entity.result().entity_resolutions or []
    ctx["_scenario"]   = f_scenario.result().identified_scenarios or []
    ctx["_vendor"]     = f_vendor.result()
    ctx["_retraining"] = f_retraining.result().retraining_paragraph or ""
    logger.info("[PIPELINE] Shared steps done | entity=%d scenario=%d vendor=%s retraining_len=%d",
                len(ctx["_entity"]), len(ctx["_scenario"]), ctx["_vendor"].vendor_name, len(ctx["_retraining"]))

    # Run all requested sections in parallel, each with isolated LM history
    results: Dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=len(requested)) as ex:
        futures = {ex.submit(_run_section, col, ctx): col for col in requested}
        for future in as_completed(futures):
            col = futures[future]
            try:
                results[col] = future.result()
            except Exception as exc:
                logger.error("[SECTION %s] FAILED: %s", col, exc, exc_info=True)
                results[col] = ""

    logger.info("[PIPELINE] DONE | ropa_id=%s | total=%.2fs", ropa_id, time.perf_counter() - t0)
    return results
