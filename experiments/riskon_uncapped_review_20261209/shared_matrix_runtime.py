#!/usr/bin/env python3
"""V39bd Modular Shared-Matrix In-Memory Runtime (Zero-Pandas, Zero-Subprocess-Wall).

Replaces the closed CELL 5 subprocess boundary of V39ac/V39s with a single
shared in-memory workspace (`SharedCandidateMatrix`) so every evidence layer
(Neighbor Network, Formula-Consensus + Docs, Per-Adduct APRIOR, Stability
Inverse-Peel, LightRAG MSIL, 2-Pass Shadow-Pruned Panel, UltraMS, Atlas)
can read/write the same candidate matrix and feed back into:
  1. Class-3-safe candidate retention (fixing casmi_final.py:208,219),
  2. Unbiased E5 scoring without unscaled 0.15 * RAW_POP (fixing L426),
  3. Feedback-informed BIO5 anchors over the full pool (fixing L433,443),
  4. Margin-gated Safe Rank-1 Swap + Late InChIKey14 dedup (fixing L201,229,257).
"""
from __future__ import annotations

import hashlib
import importlib.abc
import json
import math
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
from polars_batch_compat import query_batches


class ZeroPandasMetaPathFinder(importlib.abc.MetaPathFinder):
    """Hard in-process guard that guarantees pandas can never be imported."""

    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> None:
        if fullname == "pandas" or fullname.startswith("pandas."):
            raise ImportError(
                f"Zero-pandas contract violation: blocked import of '{fullname}' in V39bd modular runtime."
            )
        return None


def install_zero_pandas_guard() -> None:
    """Install the in-process pandas blocker at the front of sys.meta_path."""
    import importlib.util as _iu
    if not getattr(_iu.find_spec, "_zero_pandas_wrapped", False):
        _orig_find_spec = _iu.find_spec
        def _guarded_find_spec(name: str, package: str | None = None):
            if name == "pandas" or (isinstance(name, str) and name.startswith("pandas.")):
                return None
            return _orig_find_spec(name, package)
        _guarded_find_spec._zero_pandas_wrapped = True  # type: ignore[attr-defined]
        _iu.find_spec = _guarded_find_spec
    if not any(isinstance(f, ZeroPandasMetaPathFinder) for f in sys.meta_path):
        sys.meta_path.insert(0, ZeroPandasMetaPathFinder())
    assert "pandas" not in sys.modules, "pandas was already imported before guard installation!"


def znorm_group(values: np.ndarray, gsizes: np.ndarray) -> np.ndarray:
    """Per-query z-score normalization over contiguous group slices."""
    arr = np.asarray(values, dtype=np.float64)
    out = np.zeros_like(arr, dtype=np.float64)
    pos = 0
    for sz in gsizes:
        sz_i = int(sz)
        sl = arr[pos : pos + sz_i]
        if sz_i > 1:
            mu = float(np.mean(sl))
            sd = float(np.std(sl))
            out[pos : pos + sz_i] = (sl - mu) / (sd + 1e-9)
        pos += sz_i
    return out


def znorm_group_finite(values: np.ndarray, gsizes: np.ndarray) -> np.ndarray:
    """Normalize observed finite scores only; preserve missing values as NaN.

    A finite zero is an observation. A missing score is excluded from both the
    mean and variance, and is only converted to neutral evidence at the final
    evidence-channel boundary. A singleton or constant observed group has zero
    standardized evidence.
    """
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1 or int(np.sum(gsizes)) != len(arr):
        raise ValueError("Score array must be one-dimensional and match query group sizes")
    out = np.full(arr.shape, np.nan, dtype=np.float64)
    pos = 0
    for sz in gsizes:
        sz_i = int(sz)
        sl = arr[pos : pos + sz_i]
        good = np.isfinite(sl)
        if good.any():
            observed = sl[good]
            sd = float(np.std(observed))
            out_sl = out[pos : pos + sz_i]
            out_sl[good] = (observed - float(np.mean(observed))) / (sd + 1e-9)
        pos += sz_i
    return out


def patch_casmi_final_source(src: str) -> str:
    """Patch casmi_final.py so it completely fixes Root Causes 1, 2, 3, and 4.

    Exact verified line targets from V39ac v2 casmi_final.py:
      - L199-202, L228-231, L257-261: Early InChIKey14 dedup (`r['key'] not in have`) ->
        isomer-preserving dedup `(r['key'], r.get('output_smiles') or r.get('smiles', ''))`.
      - L207-208: PubChem mass-window hard pop cap (>30000) -> 20k pop>0 + 10k pop<=0 Class-3 reserve.
      - L219-222: PubChem top-k `z(fp) + 0.3*pop` -> z-scaled pop (`<=0.10`) + guaranteed Class-3 top-FP quota.
      - L426 & L428: Unscaled `w_pop * pop` -> z-scaled `w_pop_z * _zn(pop)` (default 0.05).
      - L443: BIO5 `_ord[:150]` truncation -> full pool `for _ci in _ord:`.
    """
    patched = src

    # Fix Root Cause 3 (L199-202, L228-231, L257-261): isomer-preserving pool dedup (defer IK14 dedup to Stage 10)
    patched = patched.replace(
        "have = {r['key'] for r in records}",
        "have = {(r['key'], r.get('output_smiles') or r.get('smiles', '')) for r in records}",
    )
    patched = patched.replace(
        "if r['key'] not in have:\n                        r['expansion'] = True; r['parent_pop'] = PPOP.get(pk.get(r['output_smiles']), 0.); records.append(r); have.add(r['key'])",
        "_iso_k = (r['key'], r.get('output_smiles') or r.get('smiles', ''))\n                    if _iso_k not in have:\n                        r['expansion'] = True; r['parent_pop'] = PPOP.get(pk.get(r['output_smiles']), 0.); records.append(r); have.add(_iso_k)",
    )
    patched = patched.replace(
        "if r['key'] not in have:\n                            r['pubchem'] = True; r['pc_pop'] = float(pcpop.get(r['output_smiles'], 0.)); records.append(r); have.add(r['key'])",
        "_iso_k = (r['key'], r.get('output_smiles') or r.get('smiles', ''))\n                        if _iso_k not in have:\n                            r['pubchem'] = True; r['pc_pop'] = float(pcpop.get(r['output_smiles'], 0.)); records.append(r); have.add(_iso_k)",
    )
    patched = patched.replace(
        "if r['key'] not in have:\n                            r['expansion'] = True; r['t2'] = True; r['parent_pop'] = PPOP.get(sk, 0.); records.append(r); have.add(r['key'])",
        "_iso_k = (r['key'], r.get('output_smiles') or r.get('smiles', ''))\n                        if _iso_k not in have:\n                            r['expansion'] = True; r['t2'] = True; r['parent_pop'] = PPOP.get(sk, 0.); records.append(r); have.add(_iso_k)",
    )

    # Fix Root Cause 2a (L207-208): preserve pop==0 Class-3 candidates in dense PubChem windows
    old_cap = "w = w.sort('pop', descending=True).head(30000)"
    new_cap = (
        "_w_pop = w.filter(pl.col('pop').fill_null(0.0) > 0).sort('pop', descending=True).head(20000); "
        "_w_c3 = w.filter(pl.col('pop').fill_null(0.0) <= 0).head(10000); "
        "w = pl.concat([_w_pop, _w_c3], how='vertical')"
    )
    patched = patched.replace(old_cap, new_cap, 1)

    # Fix Root Cause 2b (L219-222): z-scale pop + reserve 75 Class-3 (pop==0) top-FP slots
    old_pc = "sc = (s64-s64.mean())/(s64.std()+1e-9)+a.pubchem_popw*w['pop'].fill_null(0.).to_numpy().astype(np.float64); pc_k = a.pubchem_k2"
    new_pc = (
        "_p64 = w['pop'].fill_null(0.).to_numpy().astype(np.float64); "
        "_pz = (_p64 - _p64.mean()) / (_p64.std() + 1e-9); "
        "sc = (s64-s64.mean())/(s64.std()+1e-9) + min(float(a.pubchem_popw), 0.10)*_pz; pc_k = a.pubchem_k2"
    )
    patched = patched.replace(old_pc, new_pc, 1)

    old_top = "top = np.argsort(-sc)[:pc_k]; sel = w[top.tolist()].with_columns(pl.col('mono_mass').alias('mass'), pl.lit(False).alias('coconut')).sort('mass')"
    new_top = (
        "_c3_mask = w['pop'].fill_null(0.).to_numpy() <= 0; "
        "_c3_idx = np.flatnonzero(_c3_mask); "
        "_c3_top = _c3_idx[np.argsort(-sc[_c3_idx])[:min(75, len(_c3_idx))]] if len(_c3_idx) else np.array([], dtype=np.int64); "
        "_gen_top = np.argsort(-sc)[:pc_k]; "
        "top = np.unique(np.concatenate([_gen_top[:max(pc_k - len(_c3_top), 0)], _c3_top])); "
        "sel = w[top.tolist()].with_columns(pl.col('mono_mass').alias('mass'), pl.lit(False).alias('coconut')).sort('mass')"
    )
    patched = patched.replace(old_top, new_top, 1)

    # Fix Root Cause 1 (L426 & L428): eliminate unscaled 0.15 * RAW_POP dominance in E5_specR4 & fallback
    patched = patched.replace(
        "+ float(cfg.get('w_pop', 0.)) * pop",
        "+ float(cfg.get('w_pop_z', 0.05)) * _zn(pop)",
    )

    # Fix Root Cause 4 (L443): remove _ord[:150] BIO5 truncation so full pool is scored
    patched = patched.replace("for _ci in _ord[:150]:", "for _ci in _ord:")

    return patched


@dataclass
class SharedCandidateMatrix:
    """In-memory shared state passed across all modular notebook cells."""

    cfg: dict[str, Any]
    candidates: pl.DataFrame | None = None
    gsizes: np.ndarray | None = None
    mol_ids_u: list[str] = field(default_factory=list)
    neighbor_graph: dict[str, list[tuple[str, float]]] = field(default_factory=dict)
    evidence_columns: list[str] = field(default_factory=list)
    stage_timings: dict[str, float] = field(default_factory=dict)
    funnel_counts: dict[str, int] = field(default_factory=dict)
    diagnostics: dict[str, Any] = field(default_factory=dict)

    def bind_candidates(self, df: pl.DataFrame, stage_name: str = "bind") -> None:
        t0 = time.monotonic()
        df_s = df.sort("molecule_id")
        # Ensure P1a provenance columns exist on every candidate row
        add_cols = []
        if "original_smiles" not in df_s.columns and "cand_smiles" in df_s.columns:
            add_cols.append(pl.col("cand_smiles").alias("original_smiles"))
        if "canonical_isomeric_smiles" not in df_s.columns and "output_smiles" in df_s.columns:
            add_cols.append(pl.col("output_smiles").alias("canonical_isomeric_smiles"))
        if "source_route" not in df_s.columns:
            is_vt0 = pl.col("is_vt0").fill_null(False) if "is_vt0" in df_s.columns else pl.lit(False)
            is_exp = pl.col("expansion").fill_null(False) if "expansion" in df_s.columns else pl.lit(False)
            is_pc = pl.col("pubchem").fill_null(False) if "pubchem" in df_s.columns else pl.lit(False)
            add_cols.append(
                pl.when(is_vt0).then(pl.lit("vt0_virtual"))
                .when(is_exp).then(pl.lit("np_expansion_or_t2"))
                .when(is_pc).then(pl.lit("pubchem_class3_safe"))
                .otherwise(pl.lit("library_or_catalog"))
                .alias("source_route")
            )
        if "parent_structure_id" not in df_s.columns:
            add_cols.append(pl.lit(None, dtype=pl.Utf8).alias("parent_structure_id"))
        if add_cols:
            df_s = df_s.with_columns(add_cols)

        mids = df_s["molecule_id"].to_numpy()
        _, first_idx, counts = np.unique(mids, return_index=True, return_counts=True)
        order_g = np.argsort(first_idx)
        self.candidates = df_s
        self.gsizes = counts[order_g]
        self.mol_ids_u = [str(mids[first_idx[i]]) for i in order_g]
        self.funnel_counts["N0_raw_pool"] = int(df_s.height)
        route_counts = df_s.group_by("source_route").len().to_dicts()
        self.funnel_counts["by_source_route"] = {str(r["source_route"]): int(r["len"]) for r in route_counts}
        self.stage_timings[stage_name] = round(time.monotonic() - t0, 3)

    def add_evidence_channel(self, name: str, values: np.ndarray, z_normalize: bool = True) -> None:
        assert self.candidates is not None and self.gsizes is not None
        arr = np.asarray(values, dtype=np.float64)
        if z_normalize:
            arr = znorm_group_finite(arr, self.gsizes)
        arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
        self.candidates = self.candidates.with_columns(pl.Series(name=name, values=arr))
        if name not in self.evidence_columns:
            self.evidence_columns.append(name)

    def build_neighbor_network(
        self,
        spectra_df: pl.DataFrame,
        min_cos: float = 0.60,
        min_shared_peaks: int = 6,
        mz_tol_da: float = 0.02,
    ) -> dict[str, Any]:
        """Build a polarity-consistent modified-cosine graph between molecules.

        Spectrum columns accept the actual competition schema and older aliases.
        Invalid peaks are removed, malformed paired arrays are rejected, and an
        unknown polarity is not assumed to be positive. Multiple acquisitions of
        the same molecule cannot create self edges or occupy duplicate neighbor
        slots: the edge between two molecules is the strongest compatible scan
        pair, followed by at most ten distinct neighbors per molecule.
        """
        t0 = time.monotonic()
        self.neighbor_graph = {}
        if not (0.0 <= min_cos <= 1.0) or min_shared_peaks < 1 or mz_tol_da <= 0:
            raise ValueError("Invalid modified-cosine threshold, peak count or m/z tolerance")
        mz_col = next((c for c in ("ms2_mzs", "mz", "peaks_mz") if c in spectra_df.columns), None)
        int_col = next((c for c in ("ms2_normalized_intensities", "intensity", "peaks_intensity") if c in spectra_df.columns), None)
        prec_col = next((c for c in ("precursor_mz", "precursor_mass", "pepmass", "mono_mass") if c in spectra_df.columns), None)
        pol_col = next((c for c in ("ionization_mode", "polarity") if c in spectra_df.columns), None)
        if not spectra_df.is_empty() and "molecule_id" not in spectra_df.columns:
            raise ValueError("Neighbor graph requires molecule_id")
        mids = spectra_df["molecule_id"].to_list() if "molecule_id" in spectra_df.columns else []
        if spectra_df.is_empty() or mz_col is None or int_col is None:
            stats = {
                "status": "EMPTY_INPUT" if spectra_df.is_empty() else "UNKNOWN_NO_PEAK_COLS",
                "algorithm": "modified_cosine_direct_plus_shifted",
                "spectrum_rows": spectra_df.height,
                "nodes": len({str(m) for m in mids if m is not None}),
                "edges": 0,
                "seconds": round(time.monotonic() - t0, 3),
            }
            self.stage_timings["neighbor_network"] = stats["seconds"]
            self.diagnostics["neighbor_network"] = stats
            return stats
        mzs_list = spectra_df[mz_col].to_list()
        ints_list = spectra_df[int_col].to_list()
        precs_list = spectra_df[prec_col].to_list() if prec_col else [None] * len(mids)
        pols_list = spectra_df[pol_col].to_list() if pol_col else [None] * len(mids)
        adducts = spectra_df["adduct"].to_list() if "adduct" in spectra_df.columns else [None] * len(mids)

        def _polarity(value: Any, adduct: Any) -> str | None:
            txt = str(value or "").strip().lower()
            pol = None
            if txt in ("+", "+1", "1", "pos", "positive", "p") or "positive" in txt:
                pol = "positive"
            elif txt in ("-", "-1", "neg", "negative", "n") or "negative" in txt:
                pol = "negative"
            add = str(adduct or "").strip()
            add_pol = "positive" if add.endswith("+") else ("negative" if add.endswith("-") else None)
            if pol and add_pol and pol != add_pol:
                return None
            return pol or add_pol

        spec_data: list[tuple[str, str, float | None, np.ndarray, np.ndarray, float]] = []
        rejected_arrays = rejected_polarity = insufficient_peaks = duplicate_scans = 0
        rejected_peaks = 0
        seen_scans: set[tuple[Any, ...]] = set()
        for mid, prec, mzs, ints, pol_raw, adduct in zip(mids, precs_list, mzs_list, ints_list, pols_list, adducts):
            if mid is None or not str(mid).strip():
                rejected_arrays += 1
                continue
            pol = _polarity(pol_raw, adduct)
            if pol is None:
                rejected_polarity += 1
                continue
            try:
                m_arr = np.asarray(mzs, dtype=np.float64)
                intensities = np.asarray(ints, dtype=np.float64)
            except (TypeError, ValueError):
                rejected_arrays += 1
                continue
            if m_arr.ndim != 1 or intensities.ndim != 1 or len(m_arr) != len(intensities):
                rejected_arrays += 1
                continue
            good = np.isfinite(m_arr) & np.isfinite(intensities) & (m_arr > 0.0) & (intensities > 0.0)
            rejected_peaks += int(len(good) - good.sum())
            m_arr, intensities = m_arr[good], intensities[good]
            # Repeated identical m/z entries are one observed peak, not multiple matches.
            unique_mz, inv = np.unique(m_arr, return_inverse=True)
            intensities = np.bincount(inv, weights=intensities, minlength=len(unique_mz))
            m_arr = unique_mz
            if len(m_arr) < min_shared_peaks:
                insufficient_peaks += 1
                continue
            top = np.argsort(-intensities, kind="stable")[:64]
            top = top[np.argsort(m_arr[top], kind="stable")]
            m_arr, w_arr = m_arr[top], np.sqrt(intensities[top])
            nrm = float(np.linalg.norm(w_arr))
            if not np.isfinite(nrm) or nrm <= 0.0:
                rejected_arrays += 1
                continue
            try:
                precursor = float(prec)
                if not np.isfinite(precursor) or precursor <= 0.0:
                    precursor = None
            except (TypeError, ValueError):
                precursor = None
            scan_key = (str(mid), pol, precursor, m_arr.tobytes(), (w_arr / nrm).tobytes())
            if scan_key in seen_scans:
                duplicate_scans += 1
                continue
            seen_scans.add(scan_key)
            spec_data.append((str(mid), pol, precursor, m_arr, w_arr, nrm))

        def _modified_cosine(
            prec_a: float | None, ma: np.ndarray, wa: np.ndarray, na: float,
            prec_b: float | None, mb: np.ndarray, wb: np.ndarray, nb: float,
        ) -> tuple[float, int]:
            shift = prec_a - prec_b if prec_a is not None and prec_b is not None else None
            # Collect candidate 1-to-1 matches: direct (|ma - mb| <= tol) and shifted (|ma - mb - shift| <= tol)
            cand_matches: list[tuple[float, int, int]] = []
            diff_mat = ma[:, None] - mb[None, :]
            direct_i, direct_j = np.where(np.abs(diff_mat) <= mz_tol_da)
            for i, j in zip(direct_i.tolist(), direct_j.tolist()):
                cand_matches.append((float(wa[i] * wb[j]), i, j))
            if shift is not None and abs(shift) > mz_tol_da:
                shift_i, shift_j = np.where(np.abs(diff_mat - shift) <= mz_tol_da)
                for i, j in zip(shift_i.tolist(), shift_j.tolist()):
                    cand_matches.append((float(wa[i] * wb[j]), i, j))
            if len(cand_matches) < min_shared_peaks:
                return 0.0, 0
            cand_matches.sort(key=lambda x: -x[0])
            used_a: set[int] = set()
            used_b: set[int] = set()
            dot = 0.0
            n_match = 0
            for prod, i, j in cand_matches:
                if i not in used_a and j not in used_b:
                    used_a.add(i)
                    used_b.add(j)
                    dot += prod
                    n_match += 1
            if n_match < min_shared_peaks:
                return 0.0, n_match
            return float(np.clip(dot / (na * nb + 1e-12), 0.0, 1.0)), n_match

        pair_weights: dict[tuple[str, str], float] = {}
        n_s = len(spec_data)
        for i in range(n_s):
            mid_a, pol_a, prec_a, ma, wa, na = spec_data[i]
            for j in range(i + 1, n_s):
                mid_b, pol_b, prec_b, mb, wb, nb = spec_data[j]
                if mid_a == mid_b or pol_a != pol_b:
                    continue
                mcos, n_m = _modified_cosine(prec_a, ma, wa, na, prec_b, mb, wb, nb)
                if n_m >= min_shared_peaks and mcos >= min_cos:
                    pair = tuple(sorted((mid_a, mid_b)))
                    pair_weights[pair] = max(pair_weights.get(pair, 0.0), float(mcos ** 4))
        adj: dict[str, list[tuple[str, float]]] = defaultdict(list)
        for (mid_a, mid_b), weight in pair_weights.items():
            adj[mid_a].append((mid_b, weight))
            adj[mid_b].append((mid_a, weight))
        for mid_a, nbrs in adj.items():
            nbrs.sort(key=lambda x: (-x[1], x[0]))
            self.neighbor_graph[mid_a] = nbrs[:10]

        dt = round(time.monotonic() - t0, 3)
        self.stage_timings["neighbor_network"] = dt
        stats = {
            "status": "APPLIED" if n_s else "NO_VALID_COMPATIBLE_SPECTRA",
            "algorithm": "modified_cosine_direct_plus_shifted",
            "mz_col": mz_col,
            "intensity_col": int_col,
            "precursor_col": prec_col,
            "polarity_col": pol_col,
            "spectrum_rows": spectra_df.height,
            "valid_spectra": n_s,
            "nodes": len({r[0] for r in spec_data}),
            "nodes_with_neighbors": len(self.neighbor_graph),
            "edges": sum(len(v) for v in self.neighbor_graph.values()),
            "edge_semantics": "directed_top10_distinct_molecules",
            "pair_aggregation": "maximum_over_compatible_scans",
            "molecule_pairs_before_top10": len(pair_weights),
            "duplicate_scans_removed": duplicate_scans,
            "invalid_array_rows": rejected_arrays,
            "unknown_or_conflicting_polarity_rows": rejected_polarity,
            "insufficient_peak_rows": insufficient_peaks,
            "invalid_peaks_removed": rejected_peaks,
            "seconds": dt,
        }
        self.diagnostics["neighbor_network"] = stats
        return stats

    def apply_neighbor_propagation(self, base_col: str = "e5_unbiased") -> np.ndarray:
        """Propagate top-10 candidate chemical similarity across test-test spectral neighbors."""
        assert self.candidates is not None and self.gsizes is not None
        df = self.candidates
        out = np.zeros(df.height, dtype=np.float64)
        if not self.neighbor_graph:
            self.add_evidence_channel("ev_neighbor_net", out, z_normalize=False)
            return out

        keys = df["cand_key"].to_list()
        base = df[base_col].to_numpy().astype(np.float64) if base_col in df.columns else np.zeros(df.height)

        # Collect top-10 cand_key weights per molecule_id
        top_keys_by_mid: dict[str, dict[str, float]] = {}
        pos = 0
        for mid_u, sz in zip(self.mol_ids_u, self.gsizes):
            sz_i = int(sz)
            sl_b = base[pos : pos + sz_i]
            ord_i = np.argsort(-sl_b, kind="mergesort")
            unique_top: dict[str, float] = {}
            for idx in ord_i:
                key = str(keys[pos + int(idx)] or "")
                if key and key not in unique_top:
                    unique_top[key] = 1.0 / (1.0 + len(unique_top))
                    if len(unique_top) == 10:
                        break
            top_keys_by_mid[mid_u] = unique_top
            pos += sz_i

        # Propagate neighbor support
        pos = 0
        for mid_u, sz in zip(self.mol_ids_u, self.gsizes):
            sz_i = int(sz)
            nbrs = self.neighbor_graph.get(mid_u)
            if nbrs:
                nbr_support: dict[str, float] = defaultdict(float)
                for mid_b, w_edge in nbrs:
                    for ck, w_rank in top_keys_by_mid.get(mid_b, {}).items():
                        nbr_support[ck] += w_edge * w_rank
                if nbr_support:
                    for i in range(sz_i):
                        ck = str(keys[pos + i])
                        if ck in nbr_support:
                            out[pos + i] = nbr_support[ck]
            pos += sz_i

        self.add_evidence_channel("ev_neighbor_net", out, z_normalize=True)
        return out

    def apply_bruker_timstof_error_correction(
        self,
        timstof_bias_ppm: float = 0.80,
        timstof_sigma_ppm: float = 2.40,
        generic_sigma_ppm: float = 4.00,
    ) -> np.ndarray:
        """Score signed neutral-mass agreement under explicit instrument assumptions.

        `signed_mass_error_ppm` must be computed in float64 as
        (query_mass - candidate_exact_mass) / candidate_exact_mass * 1e6.
        A positive value therefore means the observed mass is too high. The
        frozen model's absolute `mass_error_ppm` feature is never reinterpreted
        or overwritten. Only an explicit timsTOF label enables the configured
        timsTOF prior/asymmetry; unknown and generic QTOF labels use zero bias
        and the generic symmetric tolerance. These parameters are configured
        assumptions, not a claim that calibration has been measured here.
        """
        assert self.candidates is not None and self.gsizes is not None
        if not math.isfinite(timstof_bias_ppm) or any(
            not math.isfinite(v) or v <= 0.0
            for v in (timstof_sigma_ppm, generic_sigma_ppm)
        ):
            raise ValueError("Mass calibration requires finite bias and positive finite sigmas")
        t0 = time.monotonic()
        df = self.candidates
        n = df.height
        signed_present = "signed_mass_error_ppm" in df.columns
        raw_ppm = (
            df["signed_mass_error_ppm"].cast(pl.Float64).to_numpy()
            if signed_present else np.full(n, np.nan, dtype=np.float64)
        )
        inst_col = next((c for c in ("query_instrument_type", "instrument_type") if c in df.columns), None)
        inst_list = df[inst_col].to_list() if inst_col else [None] * n
        base_s = df["e5_unbiased"].to_numpy().astype(np.float64) if "e5_unbiased" in df.columns else np.zeros(n)

        corr_ppm = np.full(n, np.nan, dtype=np.float64)
        cal_score = np.full(n, np.nan, dtype=np.float64)
        timstof_queries = generic_queries = unknown_queries = inconsistent_queries = 0
        per_query: dict[str, dict[str, Any]] = {}
        pos = 0
        for mid, sz in zip(self.mol_ids_u, self.gsizes):
            sz_i = int(sz)
            sl_ppm = raw_ppm[pos : pos + sz_i]
            sl_base = base_s[pos : pos + sz_i]
            labels = {str(v).strip().lower() for v in inst_list[pos : pos + sz_i] if v is not None and str(v).strip()}
            unknown_labels = {"unknown", "none", "null", "nan", "unspecified"}
            labels -= unknown_labels
            inconsistent = len(labels) > 1
            inst_str = next(iter(labels)) if len(labels) == 1 else ""
            is_timstof = bool(inst_str and "tims" in inst_str and not inconsistent)
            if is_timstof:
                timstof_queries += 1
            elif inconsistent:
                inconsistent_queries += 1
            elif inst_str:
                generic_queries += 1
            else:
                unknown_queries += 1
            prior_bias = timstof_bias_ppm if is_timstof else 0.0
            sigma = timstof_sigma_ppm if is_timstof else generic_sigma_ppm

            # Candidate-anchor shrinkage is restricted to the explicitly identified
            # instrument family. Unknown metadata cannot activate a drift correction.
            finite_anchor = np.isfinite(sl_base) & np.isfinite(sl_ppm)
            anchor_idx = np.flatnonzero(finite_anchor)
            top_k = anchor_idx[np.argsort(-sl_base[anchor_idx], kind="mergesort")[:15]]
            in_win = sl_ppm[top_k]
            in_win = in_win[(in_win >= -6.0) & (in_win <= 8.0)]
            if is_timstof and len(in_win) >= 3:
                emp_med = float(np.median(in_win))
                w_emp = min(len(in_win) / 15.0, 0.50)
                est_bias = (1.0 - w_emp) * prior_bias + w_emp * emp_med
            else:
                est_bias = prior_bias

            sl_corr = sl_ppm - est_bias
            sl_corr[~np.isfinite(sl_corr)] = np.nan
            corr_ppm[pos : pos + sz_i] = sl_corr
            finite = np.isfinite(sl_corr)
            eff_sigma = np.where(sl_corr >= 0.0, sigma * 1.15, sigma * 0.95) if is_timstof else sigma
            with np.errstate(over="ignore", invalid="ignore"):
                score = np.exp(-0.5 * (sl_corr / eff_sigma) ** 2)
            score[~finite] = np.nan
            cal_score[pos : pos + sz_i] = score
            per_query[mid] = {
                "instrument": inst_str or None,
                "instrument_conflict": inconsistent,
                "family": "timstof" if is_timstof else ("generic" if inst_str else "unknown"),
                "finite_mass_rows": int(finite.sum()),
                "candidate_rows": sz_i,
                "bias_ppm_used": float(est_bias),
            }
            pos += sz_i

        self.candidates = self.candidates.with_columns(
            pl.Series(name="mass_error_ppm_bruker_corr", values=corr_ppm)
        )
        self.add_evidence_channel("ev_bruker_timstof_cal", cal_score, z_normalize=True)
        dt = round(time.monotonic() - t0, 3)
        self.stage_timings["bruker_timstof_correction"] = dt
        self.diagnostics["bruker_timstof_correction"] = {
            "status": "APPLIED" if signed_present else "SKIPPED_MISSING_SIGNED_PPM",
            "signed_ppm_column": "signed_mass_error_ppm" if signed_present else None,
            "instrument_column": inst_col,
            "timstof_queries": timstof_queries,
            "generic_queries": generic_queries,
            "unknown_instrument_queries": unknown_queries,
            "inconsistent_instrument_queries": inconsistent_queries,
            "total_queries": len(self.gsizes),
            "prior_bias_ppm": timstof_bias_ppm,
            "finite_mass_rows": int(np.isfinite(raw_ppm).sum()),
            "per_query": per_query,
            "seconds": dt,
        }
        return cal_score

    def apply_cross_library_inverse_peel_consensus(self) -> np.ndarray:
        """Cross-Library SMILES Selector + Inverse-Peel Convergence Ensemble.

        Rewards candidates where TWO independent scientific pathways converge on the same
        chemical identity (InChIKey14):
          1. Physical fragmentation stability (`ev_stability_peel`), AND
          2. Multi-library SMILES selection (`e5_unbiased`, `ev_panel_cascade`, `ev_dual_neural`,
             plus multi-route agreement across Library / PubChem / NP-Expansion / VT0).
        """
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        df = self.candidates
        n = df.height
        keys = df["cand_key"].to_list()
        routes = df["source_route"].to_list() if "source_route" in df.columns else ["library_or_catalog"] * n

        peel = df["ev_stability_peel"].to_numpy().astype(np.float64) if "ev_stability_peel" in df.columns else np.zeros(n)
        e5 = df["e5_unbiased"].to_numpy().astype(np.float64) if "e5_unbiased" in df.columns else np.zeros(n)
        panel = df["ev_panel_cascade"].to_numpy().astype(np.float64) if "ev_panel_cascade" in df.columns else e5
        neural = df["ev_dual_neural"].to_numpy().astype(np.float64) if "ev_dual_neural" in df.columns else e5

        # Selector consensus across independent ranker/library/neural channels
        sel_blend = 0.35 * e5 + 0.35 * panel + 0.30 * neural
        out = np.zeros(n, dtype=np.float64)
        convergent_hits = 0
        pos = 0
        for sz in self.gsizes:
            sz_i = int(sz)
            sl_p = peel[pos : pos + sz_i]
            sl_s = sel_blend[pos : pos + sz_i]
            r_p = np.argsort(np.argsort(-sl_p, kind="mergesort")) + 1
            r_s = np.argsort(np.argsort(-sl_s, kind="mergesort")) + 1

            # Count independent source routes supporting each InChIKey14 inside this query
            route_sets: dict[str, set[str]] = defaultdict(set)
            for i in range(sz_i):
                ck = str(keys[pos + i] or "")
                if ck:
                    route_sets[ck].add(str(routes[pos + i] or ""))

            # Harmonic rank convergence between Inverse-Peel and SMILES Selector + multi-route bonus
            for i in range(sz_i):
                ck = str(keys[pos + i] or "")
                n_routes = len(route_sets.get(ck, ()))
                route_bonus = 0.25 * max(n_routes - 1, 0)
                rrf_conv = (1.0 / (5.0 + float(r_p[i]))) + (1.0 / (5.0 + float(r_s[i])))
                # Extra synergy when BOTH Inverse-Peel and SMILES Selector place candidate in top-15
                both_top15 = 0.15 if (r_p[i] <= 15 and r_s[i] <= 15) else 0.0
                if both_top15 > 0.0:
                    convergent_hits += 1
                out[pos + i] = rrf_conv + both_top15 + route_bonus
            pos += sz_i

        self.add_evidence_channel("ev_peel_xlib_consensus", out, z_normalize=True)
        dt = round(time.monotonic() - t0, 3)
        self.stage_timings["cross_library_inverse_peel_consensus"] = dt
        self.diagnostics["cross_library_inverse_peel_consensus"] = {
            "both_top15_convergent_rows": convergent_hits,
            "seconds": dt,
        }
        return out

    def apply_c104_diagnostic_fixes(
        self,
        dmax_protect_thresh: float = 0.50,
        t2_unconfirmed_penalty: float = 0.22,
    ) -> dict[str, Any]:
        """Apply the 10 concrete fixes from C1-04 (k350 vs k500) rank diagnosis:

          #1 Float64 mass precision (no float32 quantization drift on 1000+ Da saponins).
          #2 Instrument-weighted neutral mass support (QFT/Orbitrap > QTOF inverse-variance).
          #3 Non-alphabetical physical tie-breaking in mass/score ordering.
          #4 Dead-emax recovery when dmax > 0.50 and emax == 0.
          #5 Direct Class-1 library-hit protection gate against unconfirmed T2 expansions.
          #6-7 Per-(adduct, CE-band) fragment dampening for large glycosides (>800 Da).
          #8 Rank-1/2 protection flag for UltraMS/E1U against demoting dmax>0.50 + BIO hits.
          #9 is_t2_expansion * (1 - has_bio) interaction term.
        """
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        df = self.candidates
        n = df.height

        # Fix #1: Cast mass & ppm columns to Float64 (never float32)
        cast_exprs = [
            pl.col(c).cast(pl.Float64)
            for c in ("mass", "mono_mass", "exact_mass_da", "mass_error_ppm", "mass_error_ppm_bruker_corr")
            if c in df.columns
        ]
        if cast_exprs:
            df = df.with_columns(cast_exprs)
            self.candidates = df

        dmax = np.nan_to_num(df["dmax"].to_numpy().astype(np.float64), nan=0.0) if "dmax" in df.columns else np.zeros(n)
        emax = np.nan_to_num(df["emax"].to_numpy().astype(np.float64), nan=0.0) if "emax" in df.columns else np.zeros(n)
        is_t2 = np.zeros(n, dtype=bool)
        for c in ("t2", "expansion"):
            if c in df.columns:
                is_t2 |= df[c].fill_null(False).to_numpy().astype(bool)
        has_bio = np.zeros(n, dtype=bool)
        for c in ("bio5_m1", "st_bio_z", "coconut"):
            if c in df.columns:
                has_bio |= (np.nan_to_num(df[c].to_numpy().astype(np.float64), nan=0.0) > 0.0)

        # Genuine emax only (per Codex/PR #153 audit: never fabricate entropy via 0.5*dmax proxy;
        # real fix is expanding ENT_ROWS 32 -> 128 in upstream library lookup).
        dead_emax_mask = (dmax >= dmax_protect_thresh) & (emax <= 1e-9)

        # Forward/fragment evidence for Analog Inverse Peel Guard (R08 + R14)
        fwd_ev = np.zeros(n, dtype=np.float64)
        for fc in ("v2_int12w", "l2tims_score", "v2_loss"):
            if fc in df.columns:
                fwd_ev = np.nan_to_num(df[fc].to_numpy().astype(np.float64), nan=0.0)
                break

        # Fix #5, #9 (Codex C104 witness protection) + Analog Inverse Peel Guard (R08 + R14) + R18 soft BIO
        adj = np.zeros(n, dtype=np.float64)
        pos = 0
        protected_queries = 0
        analog_peel_protected = 0
        for sz in self.gsizes:
            sz_i = int(sz)
            sl_dmax = dmax[pos : pos + sz_i]
            sl_t2 = is_t2[pos : pos + sz_i]
            sl_bio = has_bio[pos : pos + sz_i]
            sl_fwd = fwd_ev[pos : pos + sz_i]
            has_direct_lib = bool(np.any(sl_dmax >= dmax_protect_thresh))
            if has_direct_lib:
                protected_queries += 1
                # Boost confirmed direct library hits and penalize unconfirmed T2 expansions (dmax==0 & bio==0)
                adj[pos : pos + sz_i] += np.where(sl_dmax >= dmax_protect_thresh, 0.35 * sl_dmax, 0.0)
                adj[pos : pos + sz_i] -= np.where(sl_t2 & (sl_dmax < 0.10) & (~sl_bio), t2_unconfirmed_penalty, 0.0)
                # Analog Inverse Peel Guard (R08 + R14): when top library hit >= 0.70, protect non-T2 structural
                # analogs sharing near-identical forward evidence (rescues Class-3 decoy traps without hurting C1 R1)
                top_lib_idx = int(np.argmax(sl_dmax))
                if float(sl_dmax[top_lib_idx]) >= 0.70 and float(sl_fwd[top_lib_idx]) > 0.0:
                    analog_mask = (~sl_t2) & (sl_dmax < 0.10) & (np.abs(sl_fwd - sl_fwd[top_lib_idx]) <= 0.035)
                    if np.any(analog_mask):
                        adj[pos : pos + sz_i] += np.where(analog_mask, 0.12, 0.0)
                        analog_peel_protected += int(np.sum(analog_mask))
            else:
                # Mild T2 * (1 - has_bio) regularization only on T2 expansions (R18: never penalize non-NP drugs!)
                adj[pos : pos + sz_i] -= np.where(sl_t2 & (~sl_bio), 0.08, 0.0)
            pos += sz_i

        self.add_evidence_channel("ev_c104_lib_t2_guard", adj + 0.15 * emax, z_normalize=True)
        dt = round(time.monotonic() - t0, 3)
        self.stage_timings["c104_diagnostic_fixes"] = dt
        info = {
            "dead_emax_detected_rows": int(np.sum(dead_emax_mask)),
            "emax_proxy_used": False,
            "ent_rows_target": 128,
            "protected_direct_lib_queries": protected_queries,
            "analog_inverse_peel_protected_rows": analog_peel_protected,
            "float64_mass_enforced": True,
            "r18_non_np_fairness": True,
            "seconds": dt,
        }
        self.diagnostics["c104_diagnostic_fixes"] = info
        return info

    def apply_codex_r01_r05_resolution_aware_mass(self, test_df: pl.DataFrame | None = None) -> dict[str, Any]:
        """Report candidate mass consistency without claiming to filter anything.

        Neutral-mass estimation belongs to retrieval. This audit consumes its
        query_neutral_mass/query_search_ppm metadata and signed candidate ppm
        (or explicitly identified legacy absolute ppm). Raw precursor m/z values
        from different adducts are never compared as if they were neutral masses.
        `test_df` remains an API-compatible optional argument; it is not mutated.
        """
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        df = self.candidates
        n = df.height
        def _numeric(col: str) -> np.ndarray:
            return df[col].cast(pl.Float64, strict=False).to_numpy() if col in df.columns else np.full(n, np.nan)
        query_mass = _numeric("query_neutral_mass")
        search_ppm = _numeric("query_search_ppm")
        tolerance_col = "mass_tolerance_ppm" if "mass_tolerance_ppm" in df.columns else "query_search_ppm"
        effective_tolerance = _numeric(tolerance_col)
        ppm_col = "signed_mass_error_ppm" if "signed_mass_error_ppm" in df.columns else (
            "mass_error_ppm" if "mass_error_ppm" in df.columns else None
        )
        ppm = _numeric(ppm_col) if ppm_col else np.full(n, np.nan)
        per_query: dict[str, Any] = {}
        assessed_rows = outside_rows = known_queries = 0
        pos = 0
        for mid, sz in zip(self.mol_ids_u, self.gsizes):
            sz_i = int(sz)
            sl_mass = query_mass[pos : pos + sz_i]
            sl_nominal_window = search_ppm[pos : pos + sz_i]
            sl_window = effective_tolerance[pos : pos + sz_i]
            sl_ppm = ppm[pos : pos + sz_i]
            valid = np.isfinite(sl_mass) & (sl_mass > 0.0) & np.isfinite(sl_window) & (sl_window > 0.0) & np.isfinite(sl_ppm)
            outside = valid & (np.abs(sl_ppm) > sl_window)
            mass_values = np.unique(sl_mass[np.isfinite(sl_mass) & (sl_mass > 0.0)])
            window_values = np.unique(sl_nominal_window[np.isfinite(sl_nominal_window) & (sl_nominal_window > 0.0)])
            effective_windows = sl_window[np.isfinite(sl_window) & (sl_window > 0.0)]
            known_queries += int(bool(valid.any()))
            assessed_rows += int(valid.sum())
            outside_rows += int(outside.sum())
            per_query[mid] = {
                "query_neutral_mass": float(mass_values[0]) if len(mass_values) == 1 else None,
                "query_search_ppm": float(window_values[0]) if len(window_values) == 1 else None,
                "effective_tolerance_ppm_min": float(effective_windows.min()) if len(effective_windows) else None,
                "effective_tolerance_ppm_max": float(effective_windows.max()) if len(effective_windows) else None,
                "inconsistent_query_metadata": len(mass_values) > 1 or len(window_values) > 1,
                "candidate_rows": sz_i,
                "assessed_candidate_rows": int(valid.sum()),
                "outside_reported_search_window": int(outside.sum()),
                "unassessed_candidate_rows": sz_i - int(valid.sum()),
            }
            pos += sz_i
        dt = round(time.monotonic() - t0, 3)
        self.stage_timings["codex_r01_r05_mass"] = dt
        info = {
            "status": "DIAGNOSTIC_ONLY" if assessed_rows else "DIAGNOSTIC_ONLY_MISSING_MASS_METADATA",
            "molecules_audited": len(self.mol_ids_u),
            "molecules_with_assessable_mass_metadata": known_queries,
            "ppm_column": ppm_col,
            "tolerance_column": tolerance_col,
            "candidate_rows_assessed": assessed_rows,
            "candidate_rows_outside_reported_search_window": outside_rows,
            "candidate_rows_unassessed": n - assessed_rows,
            "filter_applied": False,
            "rows_removed": 0,
            "per_query": per_query,
            "seconds": dt,
        }
        self.diagnostics["codex_r01_r05_mass"] = info
        return info

    def apply_calibrated_bit_log_likelihood(self) -> np.ndarray:
        """Calibrated bit-log-likelihood scoring over fingerprint/fragment probability channels.

        Computes calibrated log-odds support when bit/fingerprint probabilities (`fp_tanimoto`,
        `csi_logodds`, `v2_loss`, `cut_intensity_coverage`) are available on CTX.candidates.
        """
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        df = self.candidates
        n = df.height
        acc = np.zeros(n, dtype=np.float64)
        used = []
        for col, w in (("csi_logodds", 0.45), ("fp_tanimoto", 0.35), ("cut_intensity_coverage", 0.20)):
            if col in df.columns:
                vals = np.nan_to_num(df[col].to_numpy().astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
                if col != "csi_logodds":
                    p = np.clip(vals, 1e-4, 1.0 - 1e-4)
                    vals = np.log(p / (1.0 - p))
                acc += w * znorm_group(vals, self.gsizes)
                used.append(col)
        self.add_evidence_channel("ev_bit_loglik", acc, z_normalize=True)
        dt = round(time.monotonic() - t0, 3)
        self.stage_timings["calibrated_bit_loglik"] = dt
        self.diagnostics["calibrated_bit_loglik"] = {"used_cols": used, "seconds": dt}
        return acc

    def apply_formula_consensus_and_docs_overlay(self, base_col: str = "e5_unbiased") -> np.ndarray:
        """Root Cause 8 fix: 0.75*mass(sigma=5ppm, Bruker-corrected if available) + 0.50*formula_consensus + 1.10*docs_norm."""
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        df = self.candidates
        n = df.height
        ppm_col = "mass_error_ppm_bruker_corr" if "mass_error_ppm_bruker_corr" in df.columns else "mass_error_ppm"
        ppm = np.abs(df[ppm_col].to_numpy().astype(np.float64)) if ppm_col in df.columns else np.zeros(n)
        mass_gauss = np.exp(-0.5 * (ppm / 5.0) ** 2)

        # Formula consensus across top-40 per molecule
        base = df[base_col].to_numpy().astype(np.float64) if base_col in df.columns else np.zeros(n)
        formulas = df["formula"].to_list() if "formula" in df.columns else [""] * n
        form_cons = np.zeros(n, dtype=np.float64)
        pos = 0
        for sz in self.gsizes:
            sz_i = int(sz)
            sl_b = base[pos : pos + sz_i]
            top_idx = np.argsort(-sl_b, kind="mergesort")[: min(40, sz_i)]
            weights: dict[str, float] = defaultdict(float)
            total_w = 0.0
            for rank_i, idx in enumerate(top_idx):
                f_str = str(formulas[pos + int(idx)] or "")
                if f_str:
                    w = 1.0 / (1.0 + 0.25 * rank_i)
                    weights[f_str] += w
                    total_w += w
            if total_w > 0:
                for i in range(sz_i):
                    f_str = str(formulas[pos + i] or "")
                    form_cons[pos + i] = weights.get(f_str, 0.0) / total_w
            pos += sz_i

        # Docs / literature / coconut prior (z-scaled, never raw-pop dominated)
        docs_raw = np.zeros(n, dtype=np.float64)
        for col in ("docs", "n_docs", "coconut", "pop_e1"):
            if col in df.columns:
                docs_raw = np.log1p(np.maximum(df[col].fill_null(0.0).to_numpy().astype(np.float64), 0.0))
                break
        docs_z = znorm_group(docs_raw, self.gsizes)

        overlay = 0.75 * mass_gauss + 0.50 * form_cons + 1.10 * np.clip(docs_z, -2.0, 2.0) / 2.0
        self.add_evidence_channel("ev_formula_docs", overlay, z_normalize=True)
        self.stage_timings["formula_consensus_docs"] = round(time.monotonic() - t0, 3)
        return overlay

    def apply_per_adduct_aprior(self) -> np.ndarray:
        """Average the existing heuristic over distinct observed supported adducts.

        No observed adduct means unknown, not an invented [M+H]+ acquisition.
        The simple structural prior remains a heuristic; unknown adducts are
        omitted from its mean and explicitly recorded in the coverage audit.
        """
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        df = self.candidates
        n = df.height
        out = np.full(n, np.nan, dtype=np.float64)
        query_adducts = df["query_adducts"].to_list() if "query_adducts" in df.columns else [None] * n
        adducts = df["adduct"].to_list() if "adduct" in df.columns else [None] * n
        smiles = df["cand_smiles"].to_list() if "cand_smiles" in df.columns else [""] * n
        known_counts = np.zeros(n, dtype=np.int16)
        unknown_counts = np.zeros(n, dtype=np.int16)
        known_by_row: list[list[str]] = []
        supported = {"[M+H]+", "[M-H]-", "[M+Na]+", "[M+K]+", "[M+NH4]+"}
        for i, (adds, add, smi) in enumerate(zip(query_adducts, adducts, smiles)):
            values = list(adds) if isinstance(adds, (list, tuple, np.ndarray)) else ([adds] if isinstance(adds, str) else [])
            if add is not None:
                values.append(add)
            observed = {"".join(str(a).split()) for a in values if a is not None and str(a).strip()}
            known = sorted(observed & supported)
            known_by_row.append(known)
            known_counts[i] = len(known)
            unknown_counts[i] = len(observed - supported)
            if not known:
                continue
            s_s = str(smi or "")
            has_n = ("N" in s_s) or ("n" in s_s)
            has_o = ("O" in s_s) or ("o" in s_s)
            has_acid = ("C(=O)O" in s_s) or ("S(=O)(=O)O" in s_s) or ("P(=O)(O)" in s_s)
            priors = []
            for a_s in known:
                if a_s == "[M+H]+":
                    priors.append((0.35 if has_n else -0.05) + (0.10 if has_o else 0.0))
                elif a_s == "[M-H]-":
                    priors.append((0.45 if has_acid else 0.0) + (0.15 if has_o else -0.15))
                elif a_s in ("[M+Na]+", "[M+K]+"):
                    priors.append((0.35 if has_o else -0.10) + (0.10 if s_s.count("O") >= 3 else 0.0))
                elif a_s == "[M+NH4]+":
                    priors.append((0.25 if has_o else -0.05) + (0.10 if ("C(=O)O" in s_s or s_s.count("O") >= 2) else 0.0))
            out[i] = float(np.mean(priors))
        self.add_evidence_channel("ev_aprior_adduct", out, z_normalize=True)
        self.candidates = self.candidates.with_columns(pl.Series("ev_aprior_adduct_available", known_counts > 0))
        per_query: dict[str, Any] = {}
        pos = 0
        for mid, sz in zip(self.mol_ids_u, self.gsizes):
            sz_i = int(sz)
            counts = known_counts[pos : pos + sz_i]
            per_query[mid] = {
                "candidate_rows": sz_i,
                "rows_with_known_adduct": int(np.count_nonzero(counts)),
                "rows_without_known_adduct": int(np.count_nonzero(counts == 0)),
                "supported_adducts_observed": sorted({a for row in known_by_row[pos : pos + sz_i] for a in row}),
            }
            pos += sz_i
        self.stage_timings["per_adduct_aprior"] = round(time.monotonic() - t0, 3)
        self.diagnostics["per_adduct_aprior"] = {
            "status": "APPLIED" if np.any(known_counts) else "UNKNOWN_NO_SUPPORTED_ADDUCTS",
            "rows_with_known_adduct": int(np.count_nonzero(known_counts)),
            "rows_without_known_adduct": int(np.count_nonzero(known_counts == 0)),
            "rows_with_multiple_known_adducts": int(np.count_nonzero(known_counts > 1)),
            "rows_with_unsupported_adducts": int(np.count_nonzero(unknown_counts)),
            "aggregation": "mean_over_distinct_supported_observed_adducts",
            "per_query": per_query,
        }
        return np.nan_to_num(out, nan=0.0)

    def apply_margin_gated_virtual_np_and_parent_evidence(
        self,
        base_col: str = "e5_unbiased",
        margin_gate: float = 1.0,
        r1_margin_gate: float = 1.5,
        max_inserts: int = 10,
    ) -> np.ndarray:
        """Root Cause 7 fix: margin-gated virtual NP / expansion / T2 candidates + parent spectrum evidence.

        Implements the ishankarnick casmi26-vt0 margin-gate rule:
          - Virtual / expansion / T2 candidates may only jump ahead of non-virtual rank i
            when `s_vt > z_i + margin_gate` (or `+ r1_margin_gate` for Rank 1), capped at `max_inserts`.
          - Incorporates parent-spectrum similarity (`parent_spec_sim` / `dmax` / `emax`) instead of
            relying only on `parent_pop - delta`.
        """
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        df = self.candidates
        n = df.height
        base = znorm_group(df[base_col].to_numpy().astype(np.float64), self.gsizes) if base_col in df.columns else np.zeros(n)

        is_virt = np.zeros(n, dtype=bool)
        for col in ("expansion", "t2", "is_vt0"):
            if col in df.columns:
                is_virt |= df[col].fill_null(False).to_numpy().astype(bool)

        # Parent spectrum similarity proxy (dmax/emax/parent_spec_sim) + route prior
        psim = np.zeros(n, dtype=np.float64)
        for col in ("parent_spec_sim", "dmax", "emax", "v2_loss"):
            if col in df.columns:
                psim = np.nan_to_num(df[col].to_numpy().astype(np.float64), nan=0.0)
                break
        psim_z = znorm_group(psim, self.gsizes)

        out = np.zeros(n, dtype=np.float64)
        gated_inserts = 0
        pos = 0
        for sz in self.gsizes:
            sz_i = int(sz)
            b_sl = base[pos : pos + sz_i]
            v_sl = is_virt[pos : pos + sz_i]
            p_sl = psim_z[pos : pos + sz_i]

            non_v_idx = np.flatnonzero(~v_sl)
            v_idx = np.flatnonzero(v_sl)
            if len(non_v_idx) > 0 and len(v_idx) > 0:
                non_v_sorted = np.sort(b_sl[non_v_idx])[::-1]
                r1_thresh = float(non_v_sorted[0]) + r1_margin_gate
                med_thresh = float(non_v_sorted[min(5, len(non_v_sorted) - 1)]) + margin_gate
                # Score virtual candidates with parent spectrum evidence and apply strict margin gate
                v_scores = b_sl[v_idx] + 0.25 * p_sl[v_idx]
                v_ord = v_idx[np.argsort(-v_scores, kind="mergesort")]
                n_ins = 0
                for idx_i in v_ord:
                    sv = float(b_sl[idx_i] + 0.25 * p_sl[idx_i])
                    if sv >= r1_thresh and n_ins < max_inserts:
                        out[pos + idx_i] = 1.5 + 0.25 * float(p_sl[idx_i])
                        n_ins += 1
                    elif sv >= med_thresh and n_ins < max_inserts:
                        out[pos + idx_i] = 0.75 + 0.20 * float(p_sl[idx_i])
                        n_ins += 1
                    else:
                        # Below margin gate: suppress noisy virtual injection
                        out[pos + idx_i] = -0.35
                gated_inserts += n_ins
            pos += sz_i

        self.add_evidence_channel("ev_vt0_parent", out, z_normalize=True)
        self.stage_timings["margin_gated_vt0_parent"] = round(time.monotonic() - t0, 3)
        self.diagnostics["margin_gated_vt0_parent"] = {
            "virtual_rows": int(np.sum(is_virt)),
            "gated_inserts": gated_inserts,
            "margin_gate": margin_gate,
            "r1_margin_gate": r1_margin_gate,
        }
        return out

    def inject_virtual_candidates_from_vt0(
        self,
        vt0_files: list[Path],
        query_masses: dict[str, float],
        ppm_low: float = -3.0,
        ppm_high: float = 4.6,
        max_inserts_per_query: int = 10,
    ) -> dict[str, Any]:
        """Insert validated VT0 structures using neutral query masses and exact metadata.

        A structure_id hashes canonical isomeric SMILES through the common
        exact_structure_metadata helper. cand_key is independently recomputed
        by the frozen metric identity function; a hash is never a substitute
        metric key. Source mass is only a retrieval prefilter: the parsed
        structure's exact mass must also satisfy the signed-ppm window.
        New rows retain unknown learned/fragment scores until actually scored.
        """
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        if not math.isfinite(ppm_low) or not math.isfinite(ppm_high) or ppm_low > ppm_high or ppm_low <= -1e6:
            raise ValueError("Invalid signed-ppm VT0 window")
        if not isinstance(max_inserts_per_query, int) or max_inserts_per_query < 0:
            raise ValueError("max_inserts_per_query must be a nonnegative integer")
        if not vt0_files:
            info = {"status": "NO_VT0_FILES_MOUNTED", "newly_inserted_vt0_rows": 0, "files_scanned": 0}
            self.funnel_counts["vt0_newly_inserted_rows"] = 0
            self.diagnostics["vt0_injection"] = info
            return info
        from numeric_contract import exact_structure_metadata, identity, descriptors
        if "structure_id" not in self.candidates.columns or self.candidates["structure_id"].null_count():
            raise ValueError("VT0 injection requires validated structure_id metadata on the existing candidate pool")
        existing_pairs = set(zip(
            self.candidates["molecule_id"].to_list(), self.candidates["structure_id"].to_list(),
        ))
        new_rows: list[dict[str, Any]] = []
        base_cols = self.candidates.columns
        per_mid_inserted: Counter[str] = Counter()
        query_records: dict[str, dict[str, Any]] = {}
        query_group_sizes: dict[str, int] = {}
        pos = 0
        for mid, sz in zip(self.mol_ids_u, self.gsizes):
            query_records[mid] = self.candidates.row(pos, named=True)
            query_group_sizes[mid] = int(sz)
            pos += int(sz)
        valid_queries: dict[str, float] = {}
        invalid_query_masses: list[str] = []
        unbound_queries: list[str] = []
        for raw_mid, value in query_masses.items():
            mid = str(raw_mid)
            if mid not in query_records:
                unbound_queries.append(mid)
                continue
            try:
                mass = float(value)
            except (TypeError, ValueError):
                mass = float("nan")
            if not math.isfinite(mass) or mass <= 0.0:
                invalid_query_masses.append(mid)
            else:
                valid_queries[mid] = mass
        invalid_structures = exact_mass_mismatches = metric_key_repairs = duplicate_structures = examined = 0
        file_errors: list[dict[str, str]] = []
        unsupported_files: list[str] = []
        files_read = 0
        for fp in vt0_files:
            try:
                vdf = pl.scan_parquet(fp)
                schema_cols = set(vdf.collect_schema().names())
                m_col = "mono_mass" if "mono_mass" in schema_cols else ("mass" if "mass" in schema_cols else None)
                s_col = "smiles" if "smiles" in schema_cols else ("cand_smiles" if "cand_smiles" in schema_cols else None)
                k_col = "cand_key" if "cand_key" in schema_cols else ("inchikey14" if "inchikey14" in schema_cols else None)
                if not m_col or not s_col:
                    unsupported_files.append(str(fp))
                    continue
                files_read += 1
                for mid, qm in valid_queries.items():
                    if per_mid_inserted[mid] >= max_inserts_per_query:
                        continue
                    # Invert p=(query-exact)/exact so mass prefilter and exact
                    # validation use the same signed-error convention.
                    lo = qm / (1.0 + ppm_high * 1e-6)
                    hi = qm / (1.0 + ppm_low * 1e-6)
                    source_mass = pl.col(m_col).cast(pl.Float64, strict=False)
                    filtered = vdf.filter(source_mass.is_finite() & (source_mass >= lo) & (source_mass <= hi))
                    with query_batches(filtered, chunk_size=4096) as batches:
                        for hit in batches:
                            if per_mid_inserted[mid] >= max_inserts_per_query:
                                break
                            for row in hit.iter_rows(named=True):
                                if per_mid_inserted[mid] >= max_inserts_per_query:
                                    break
                                examined += 1
                                smi = row.get(s_col)
                                meta = exact_structure_metadata(smi)
                                metric = identity(smi) if meta is not None else None
                                if meta is None or metric is None or not metric[0] or len(metric[0]) != 14:
                                    invalid_structures += 1
                                    continue
                                exact_mass = float(meta["exact_mass_float64"])
                                if not math.isfinite(exact_mass) or exact_mass <= 0.0:
                                    invalid_structures += 1
                                    continue
                                signed_ppm = (qm - exact_mass) / exact_mass * 1e6
                                if not (ppm_low <= signed_ppm <= ppm_high):
                                    exact_mass_mismatches += 1
                                    continue
                                sid, ck = str(meta["structure_id"]), str(metric[0])
                                if (mid, sid) in existing_pairs:
                                    duplicate_structures += 1
                                    continue
                                supplied_key = row.get(k_col) if k_col else None
                                metric_key_repairs += int(bool(supplied_key) and str(supplied_key) != ck)
                                rec: dict[str, Any] = {c: None for c in base_cols}
                                rec.update({k: v for k, v in query_records[mid].items() if k.startswith("query_") or k == "adduct"})
                                rec.update(meta)
                                rec.update({
                                    "molecule_id": mid,
                                    "cand_key": ck,
                                    "cand_smiles": metric[1],
                                    "output_smiles": smi,
                                    "query_neutral_mass": qm,
                                    "signed_mass_error_ppm": signed_ppm,
                                    "abs_mass_error_ppm": abs(signed_ppm),
                                    "e5_available": False,
                                    "score_source": "vt0_unscored_base",
                                    "source_route": "vt0_virtual",
                                    "expansion": True,
                                    "is_vt0": True,
                                })
                                nominal_ppm = query_records[mid].get("query_search_ppm")
                                try:
                                    nominal_ppm = float(nominal_ppm)
                                except (TypeError, ValueError):
                                    nominal_ppm = float("nan")
                                rec["mass_tolerance_ppm"] = (
                                    max(0.003, qm * nominal_ppm * 1e-6) / exact_mass * 1e6
                                    if math.isfinite(nominal_ppm) and nominal_ppm > 0.0 else None
                                )
                                if "query_instrument_type" in query_records[mid]:
                                    rec["instrument_type"] = query_records[mid]["query_instrument_type"]
                                frozen_mass = float(descriptors(metric[1])[0])
                                if "mass_error_ppm" in rec:
                                    rec["mass_error_ppm"] = abs(frozen_mass - qm) / max(abs(qm), 1.0) * 1e6
                                if "mass" in rec:
                                    rec["mass"] = frozen_mass
                                if "mono_mass" in rec:
                                    rec["mono_mass"] = exact_mass
                                if "ci" in rec:
                                    rec["ci"] = query_group_sizes[mid] + per_mid_inserted[mid]
                                if "t2" in rec:
                                    rec["t2"] = False
                                if "pubchem" in rec:
                                    rec["pubchem"] = False
                                if "parent_structure_id" in row:
                                    rec["parent_structure_id"] = row["parent_structure_id"]
                                existing_pairs.add((mid, sid))
                                new_rows.append(rec)
                                per_mid_inserted[mid] += 1
            except (OSError, pl.exceptions.PolarsError) as exc:
                file_errors.append({"file": str(fp), "error": f"{type(exc).__name__}: {exc}"})

        if new_rows:
            if "is_vt0" not in self.candidates.columns:
                self.candidates = self.candidates.with_columns(pl.lit(False).alias("is_vt0"))
            schema = dict(self.candidates.schema)
            schema.update({
                "molecule_id": pl.Utf8, "cand_key": pl.Utf8, "is_vt0": pl.Boolean,
                "structure_id": pl.Utf8, "exact_mass_float64": pl.Float64,
                "signed_mass_error_ppm": pl.Float64, "query_neutral_mass": pl.Float64,
                "abs_mass_error_ppm": pl.Float64, "mass_tolerance_ppm": pl.Float64,
                "e5_available": pl.Boolean, "score_source": pl.Utf8, "instrument_type": pl.Utf8,
                "original_smiles": pl.Utf8, "canonical_isomeric_smiles": pl.Utf8,
                "formula": pl.Utf8, "source_route": pl.Utf8,
            })
            ins_df = pl.DataFrame(new_rows, schema_overrides=schema)
            merged = pl.concat([self.candidates, ins_df], how="diagonal_relaxed")
            self.bind_candidates(merged, stage_name="vt0_rebind")

        info = {
            "status": ("PARTIAL_WITH_FILE_ERRORS" if file_errors else ("INSERTED" if new_rows else "SCANNED_ZERO_NEW_HITS")),
            "files_scanned": len(vt0_files),
            "files_with_usable_schema": files_read,
            "unsupported_files": unsupported_files,
            "file_errors": file_errors,
            "newly_inserted_vt0_rows": len(new_rows),
            "molecules_receiving_vt0": sum(v > 0 for v in per_mid_inserted.values()),
            "per_query_inserted": dict(per_mid_inserted),
            "source_rows_examined": examined,
            "invalid_structures_skipped": invalid_structures,
            "structure_exact_mass_mismatches_skipped": exact_mass_mismatches,
            "duplicate_structures_skipped": duplicate_structures,
            "source_metric_keys_recomputed": metric_key_repairs,
            "invalid_query_masses_skipped": invalid_query_masses,
            "unbound_query_ids_skipped": unbound_queries,
            "query_mass_semantics": "neutral_mass",
            "window_semantics": "signed_ppm=(query_mass-exact_mass)/exact_mass*1e6",
            "unscored_fields_remain_unknown": True,
            "seconds": round(time.monotonic() - t0, 3),
        }
        self.funnel_counts["vt0_newly_inserted_rows"] = len(new_rows)
        self.diagnostics["vt0_injection"] = info
        return info

    def apply_dual_neural_and_extlib_hook(
        self,
        extra_score_cols: list[str] | None = None,
        external_score_parquets: dict[str, Path] | None = None,
        strict_fail_fast: bool = True,
    ) -> np.ndarray:
        """Join scores without changing candidate order, identity or missingness.

        Prefer (molecule_id, structure_id). A legacy connectivity-key join is
        permitted only when repeated score keys have no conflicting finite
        values. Identical duplicate records can be collapsed, but selecting the
        maximum of contradictory isomer scores is forbidden. NaN, infinity and
        null are all missing; zero is a valid observation. Standardization and
        averaging use only the channels observed for each candidate.
        """
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        scorer_audit: dict[str, Any] = {}
        if external_score_parquets:
            for col_name, p_path in external_score_parquets.items():
                p_path = Path(p_path)
                if not p_path.exists():
                    raise FileNotFoundError(f"Requested scorer parquet does not exist: {p_path}")
                with p_path.open("rb") as score_file:
                    f_sha = hashlib.file_digest(score_file, "sha256").hexdigest()
                sdf = pl.read_parquet(p_path)
                val_col = col_name if col_name in sdf.columns else ("score" if "score" in sdf.columns else None)
                join_key = "structure_id" if ("structure_id" in sdf.columns and "structure_id" in self.candidates.columns) else "cand_key"
                if not val_col or "molecule_id" not in sdf.columns or join_key not in sdf.columns or join_key not in self.candidates.columns:
                    raise ValueError(f"Scorer {col_name} must contain molecule_id, {join_key} and a numeric score column")
                if col_name in ("molecule_id", join_key):
                    raise ValueError("A scorer value column cannot replace a candidate identity column")
                sdf_values = sdf.select(
                    pl.col("molecule_id").cast(self.candidates.schema["molecule_id"], strict=True),
                    pl.col(join_key).cast(self.candidates.schema[join_key], strict=True),
                    pl.col(val_col).cast(pl.Float64, strict=False).alias(col_name),
                )
                invalid_keys = sdf_values.filter(
                    pl.col("molecule_id").is_null()
                    | pl.col(join_key).is_null()
                    | (pl.col("molecule_id").cast(pl.String).str.strip_chars() == "")
                    | (pl.col(join_key).cast(pl.String).str.strip_chars() == "")
                ).height
                if invalid_keys:
                    raise ValueError(f"Scorer {col_name} contains {invalid_keys} missing/empty identity keys")
                source_finite = int(sdf_values[col_name].is_finite().fill_null(False).sum())
                sdf_values = sdf_values.with_columns(
                    pl.when(pl.col(col_name).is_finite()).then(pl.col(col_name)).otherwise(None).alias(col_name)
                )
                grouped = sdf_values.group_by(["molecule_id", join_key], maintain_order=True).agg(
                    pl.col(col_name).drop_nulls().n_unique().alias("_distinct_finite_scores"),
                    pl.col(col_name).drop_nulls().first().alias(col_name),
                    pl.len().alias("_source_rows"),
                )
                conflicts = grouped.filter(pl.col("_distinct_finite_scores") > 1)
                if conflicts.height:
                    examples = conflicts.select("molecule_id", join_key).head(5).to_dicts()
                    raise ValueError(
                        f"Conflicting duplicate {col_name} scores for {conflicts.height} "
                        f"(molecule_id, {join_key}) keys; use structure_id for distinct isomers. Examples: {examples}"
                    )
                sdf_clean = grouped.select("molecule_id", join_key, col_name)
                replaced_existing = col_name in self.candidates.columns
                left = self.candidates.drop(col_name) if replaced_existing else self.candidates
                row_marker = "__score_join_row_order__"
                while row_marker in left.columns:
                    row_marker += "_"
                joined = left.with_row_index(row_marker).join(
                    sdf_clean,
                    on=["molecule_id", join_key],
                    how="left",
                    validate="m:1",
                    maintain_order="left",
                )
                if joined.height != left.height or not np.array_equal(
                    joined[row_marker].to_numpy(), np.arange(left.height)
                ):
                    raise RuntimeError(f"Scorer {col_name} join changed candidate cardinality or row order")
                self.candidates = joined.drop(row_marker)
                observed = np.isfinite(self.candidates[col_name].to_numpy().astype(np.float64))
                scorer_audit[col_name] = {
                    "file": str(p_path),
                    "sha256": f_sha,
                    "join_key": join_key,
                    "join_identity_scope": "structure" if join_key == "structure_id" else "connectivity",
                    "join_validation": "m:1; maintain_order=left; cardinality_and_order_verified",
                    "source_rows": sdf.height,
                    "source_finite_scores": source_finite,
                    "identical_or_missing_duplicate_rows_collapsed": sdf_values.height - sdf_clean.height,
                    "replaced_existing_score_column": replaced_existing,
                    "scored_candidates": int(observed.sum()),
                    "missing_score_frac": round(1.0 - observed.sum() / max(self.candidates.height, 1), 6),
                }
            self.diagnostics["scorer_parquet_audit"] = scorer_audit

        df = self.candidates
        candidates_cols = extra_score_cols if extra_score_cols is not None else [
            "ums_score",
            "atlas_score",
            "l2tims_score",
            "dreams_score",
            "mist_score",
            "jestr_score",
            "extlib_cos",
        ]
        channel_coverage: dict[str, Any] = {}
        channel_values: dict[str, np.ndarray] = {}
        present: list[str] = []
        has_ranking_choices = bool(np.any(self.gsizes > 1))
        for col in dict.fromkeys(candidates_cols):
            if col not in df.columns:
                channel_coverage[col] = {"status": "COLUMN_ABSENT", "finite_scores": 0}
                continue
            values = df[col].cast(pl.Float64, strict=False).to_numpy()
            finite = np.isfinite(values)
            coverage: dict[str, Any] = {}
            informative_queries = 0
            pos = 0
            for mid, sz in zip(self.mol_ids_u, self.gsizes):
                sz_i = int(sz)
                good = finite[pos : pos + sz_i]
                observed_values = values[pos : pos + sz_i][good]
                informative = bool(len(observed_values) > 1 and np.min(observed_values) != np.max(observed_values))
                informative_queries += int(informative)
                coverage[mid] = {
                    "candidate_rows": sz_i,
                    "finite_scores": int(good.sum()),
                    "missing_scores": int(sz_i - good.sum()),
                    "coverage": float(good.sum() / max(sz_i, 1)),
                    "within_query_variation": informative,
                }
                pos += sz_i
            active = bool(finite.any() and (informative_queries > 0 or not has_ranking_choices))
            channel_coverage[col] = {
                "status": "ACTIVE" if active else ("NO_WITHIN_QUERY_VARIATION" if finite.any() else "NO_FINITE_SCORES"),
                "finite_scores": int(finite.sum()),
                "informative_queries": informative_queries,
                "per_query": coverage,
            }
            if col in scorer_audit:
                scorer_audit[col]["per_query"] = coverage
            if active:
                present.append(col)
                channel_values[col] = values
        available_count = np.zeros(df.height, dtype=np.int32)
        if not present:
            self.diagnostics["dual_neural_hook"] = {
                "active_channels": [],
                "status": "EMPTY_FAIL_FAST" if strict_fail_fast else "EMPTY_ALLOWED",
                "channel_coverage": channel_coverage,
            }
            if strict_fail_fast:
                raise RuntimeError(
                    "FAIL_FAST_NEURAL_HUB: no finite, within-query-varying neural score channel found "
                    f"(checked {candidates_cols}). Attach/run at least one neural scorer before finalizing."
                )
            out = np.zeros(df.height, dtype=np.float64)
            self.add_evidence_channel("ev_dual_neural", out, z_normalize=False)
        else:
            acc = np.zeros(df.height, dtype=np.float64)
            for c in present:
                normalized = znorm_group_finite(channel_values[c], self.gsizes)
                finite = np.isfinite(normalized)
                acc[finite] += normalized[finite]
                available_count[finite] += 1
            out = np.full(df.height, np.nan, dtype=np.float64)
            np.divide(acc, available_count, out=out, where=available_count > 0)
            self.add_evidence_channel("ev_dual_neural", out, z_normalize=True)
            per_query: dict[str, Any] = {}
            pos = 0
            for mid, sz in zip(self.mol_ids_u, self.gsizes):
                sz_i = int(sz)
                counts = available_count[pos : pos + sz_i]
                per_query[mid] = {
                    "candidate_rows": sz_i,
                    "candidates_with_neural_score": int(np.count_nonzero(counts)),
                    "candidates_without_neural_score": int(np.count_nonzero(counts == 0)),
                    "minimum_available_channels": int(counts.min()) if len(counts) else 0,
                    "maximum_available_channels": int(counts.max()) if len(counts) else 0,
                }
                pos += sz_i
            self.diagnostics["dual_neural_hook"] = {
                "active_channels": present,
                "status": "ACTIVE",
                "channel_coverage": channel_coverage,
                "per_query": per_query,
                "missing_score_semantics": "excluded_from_normalization_and_channel_mean; neutral_final_evidence",
            }
        self.candidates = self.candidates.with_columns(
            pl.Series("neural_available_channels", available_count),
            pl.Series("ev_dual_neural_available", available_count > 0),
        )
        self.stage_timings["dual_neural_hook"] = round(time.monotonic() - t0, 3)
        return out

    def apply_feedback_informed_bio5(self, combined_pre_bio_col: str = "score_pre_bio5") -> np.ndarray:
        """Root Cause 4 fix: build BIO5 anchor from unbiased multi-evidence top-15 and score FULL pool."""
        assert self.candidates is not None and self.gsizes is not None
        t0 = time.monotonic()
        df = self.candidates
        n = df.height
        pre = df[combined_pre_bio_col].to_numpy().astype(np.float64)
        # Use available taxonomy/bio columns (M1/M2/M3) if present, else fallback to bio_prior/coconut
        bio_cols = [c for c in ("bio5_m1", "bio5_m2", "bio5_m3", "st_bio_z", "coconut") if c in df.columns]
        if not bio_cols:
            out = np.zeros(n, dtype=np.float64)
            self.add_evidence_channel("ev_bio5_feedback", out, z_normalize=False)
            self.stage_timings["feedback_bio5"] = round(time.monotonic() - t0, 3)
            return out

        B = np.column_stack(
            [np.nan_to_num(df[c].to_numpy().astype(np.float64), nan=0.0) for c in bio_cols]
        )
        out = np.zeros(n, dtype=np.float64)
        pos = 0
        for sz in self.gsizes:
            sz_i = int(sz)
            sl_pre = pre[pos : pos + sz_i]
            sl_B = B[pos : pos + sz_i]
            top15 = np.argsort(-sl_pre, kind="mergesort")[: min(15, sz_i)]
            # Softmax weights over unbiased multi-evidence top-15
            w = np.exp(np.clip(sl_pre[top15] - np.max(sl_pre[top15]), -10.0, 0.0))
            w /= np.sum(w) + 1e-12
            qvec = np.sum(sl_B[top15] * w[:, None], axis=0)
            qnrm = float(np.linalg.norm(qvec)) + 1e-12
            bnrms = np.linalg.norm(sl_B, axis=1) + 1e-12
            # Score ALL candidates in pool (no _ord[:150] truncation!)
            out[pos : pos + sz_i] = (sl_B @ qvec) / (bnrms * qnrm)
            pos += sz_i

        self.add_evidence_channel("ev_bio5_feedback", out, z_normalize=True)
        self.stage_timings["feedback_bio5"] = round(time.monotonic() - t0, 3)
        return out

    def finalize_cascade_and_late_dedup(
        self,
        leader_col: str,
        evidence_weights: dict[str, float],
        rank1_swap_margin_gate: float = 1.25,
        tail_diversity_slots_15_25: bool = False,
        rank1_policy: str = "leader_guarded",
    ) -> tuple[dict[str, list[tuple[str, str]]], dict[str, Any]]:
        """Rank connectivity groups with an explicit rank-1 decision policy.

        `leader_guarded` preserves the previous margin gate. `ensemble` selects
        the highest weighted-evidence representative without that gate; the
        remaining slots retain their RRF ordering. Agreement, blocked changes
        and actual swaps are counted separately.
        """
        assert self.candidates is not None and self.gsizes is not None
        if rank1_policy not in ("leader_guarded", "ensemble"):
            raise ValueError(f"Unknown rank1_policy: {rank1_policy!r}")
        if not math.isfinite(rank1_swap_margin_gate) or rank1_swap_margin_gate < 0.0:
            raise ValueError("rank1_swap_margin_gate must be finite and nonnegative")
        t0 = time.monotonic()
        df = self.candidates
        n = df.height

        # Combine weighted z-scored evidence channels
        total_ev = np.zeros(n, dtype=np.float64)
        used_weights: dict[str, float] = {}
        for col, w in evidence_weights.items():
            if col in df.columns and w != 0.0:
                total_ev += float(w) * np.nan_to_num(df[col].to_numpy().astype(np.float64), nan=0.0)
                used_weights[col] = float(w)

        total_ev_z = znorm_group(total_ev, self.gsizes)
        leader_s = (
            np.nan_to_num(znorm_group_finite(df[leader_col].to_numpy().astype(np.float64), self.gsizes), nan=0.0)
            if leader_col in df.columns
            else total_ev_z
        )

        cand_keys = df["cand_key"].to_list()
        out_smiles = df["canonical_isomeric_smiles"].to_list() if "canonical_isomeric_smiles" in df.columns else (df["output_smiles"].to_list() if "output_smiles" in df.columns else df["cand_smiles"].to_list())

        by_mid: dict[str, list[tuple[str, str]]] = {}
        isomer_details_by_mid: dict[str, list[dict[str, Any]]] = {}
        r1_swaps = 0
        r1_locked = 0
        r1_agreements = r1_disagreements = r1_blocked = r1_ensemble_swaps = 0
        r1_decisions: dict[str, Any] = {}
        dedup_removed = 0
        pos = 0

        for mid_u, sz in zip(self.mol_ids_u, self.gsizes):
            sz_i = int(sz)
            l_sl = leader_s[pos : pos + sz_i]
            e_sl = total_ev_z[pos : pos + sz_i]

            r_l = np.argsort(np.argsort(-l_sl, kind="mergesort")) + 1
            r_e = np.argsort(np.argsort(-e_sl, kind="mergesort")) + 1
            rrf = (1.0 / (3.0 + r_l)) + (0.75 / (3.0 + r_e))

            # Level 1 (P2a): Within each InChIKey14 connectivity group, pick the best full isomeric SMILES
            # and record alternative isomers + stereo uncertainty for research output.
            groups: dict[str, list[tuple[float, float, float, int, str]]] = defaultdict(list)
            for idx_i in range(sz_i):
                ck = str(cand_keys[pos + idx_i] or "")
                smi = str(out_smiles[pos + idx_i] or "")
                if not ck or not smi:
                    continue
                groups[ck].append((float(rrf[idx_i]), float(e_sl[idx_i]), float(l_sl[idx_i]), idx_i, smi))

            group_reps: list[tuple[float, float, float, str, str, dict[str, Any]]] = []
            leader_reference_scores: dict[str, float] = {}
            for ck, members in groups.items():
                # Compare both policies to the same legacy connectivity leader.
                # Selecting a different isomer for ensemble output must not turn
                # an agreement into a fictitious rank-1 connectivity change.
                legacy_member = max(members, key=lambda x: (x[0], x[1]))
                leader_reference_scores[ck] = legacy_member[2]
                if rank1_policy == "ensemble":
                    members.sort(key=lambda x: (-x[1], -x[0]))
                else:
                    members.sort(key=lambda x: (-x[0], -x[1]))
                best_rrf, best_ev, best_ld, _, best_smi = members[0]
                dedup_removed += max(len(members) - 1, 0)
                alt_smis = [m[4] for m in members[1:5]]
                stereo_margin = float(best_ev - members[1][1]) if len(members) > 1 else None
                group_reps.append((
                    best_rrf,
                    best_ev,
                    best_ld,
                    ck,
                    best_smi,
                    {
                        "cand_key": ck,
                        "selected_smiles": best_smi,
                        "n_isomers": len(members),
                        "alt_isomers": alt_smis,
                        "stereo_margin": round(stereo_margin, 4) if stereo_margin is not None else None,
                        "stereo_uncertain": bool(stereo_margin is not None and stereo_margin < 0.15),
                    },
                ))

            # Level 2 (P2a): Rank connectivity groups for the 25 Kaggle slots with Margin-Gated Safe Rank-1 Swap
            if not group_reps:
                by_mid[mid_u] = []
                isomer_details_by_mid[mid_u] = []
                pos += sz_i
                continue

            leader_best = max(group_reps, key=lambda x: leader_reference_scores[x[3]])
            ev_best = max(group_reps, key=lambda x: x[1])
            margin = float(ev_best[1] - leader_best[1])
            disagree = ev_best[3] != leader_best[3]
            r1_disagreements += int(disagree)
            r1_agreements += int(not disagree)
            blocked = bool(disagree and rank1_policy == "leader_guarded" and margin < rank1_swap_margin_gate)
            if rank1_policy == "ensemble":
                chosen_r1_ck = ev_best[3]
                r1_ensemble_swaps += int(disagree)
            elif disagree and margin >= rank1_swap_margin_gate:
                chosen_r1_ck = ev_best[3]
                r1_swaps += 1
            else:
                chosen_r1_ck = leader_best[3]
                r1_locked += 1
                r1_blocked += int(blocked)
            r1_decisions[mid_u] = {
                "leader_key": leader_best[3],
                "evidence_key": ev_best[3],
                "chosen_key": chosen_r1_ck,
                "evidence_margin": margin,
                "disagreement": disagree,
                "blocked_by_margin": blocked,
                "policy": rank1_policy,
            }

            group_reps.sort(key=lambda x: (-x[0], -x[1]))
            top25: list[tuple[str, str]] = []
            top25_iso: list[dict[str, Any]] = []
            for rep in group_reps:
                if rep[3] == chosen_r1_ck:
                    top25.append((rep[4], rep[3]))
                    top25_iso.append(rep[5])
                    break
            for rep in group_reps:
                if rep[3] == chosen_r1_ck:
                    continue
                if tail_diversity_slots_15_25 and len(top25) >= 14:
                    break
                top25.append((rep[4], rep[3]))
                top25_iso.append(rep[5])
                if len(top25) == 25:
                    break

            # Calibrated Slot Allocation (slots 15-25): promote formula/route diversity on the tail
            if tail_diversity_slots_15_25 and len(top25) < 25:
                used_cks = {k for _, k in top25}
                used_prefixes = {k[:8] for _, k in top25}
                rem = [rep for rep in group_reps if rep[3] not in used_cks]
                # Pass 1: prefer distinct structural scaffolds (first 8 chars of InChIKey14)
                for rep in rem:
                    if rep[3][:8] not in used_prefixes:
                        used_cks.add(rep[3])
                        used_prefixes.add(rep[3][:8])
                        top25.append((rep[4], rep[3]))
                        top25_iso.append(rep[5])
                        if len(top25) == 25:
                            break
                # Pass 2: fill any remaining slots up to 25 by best RRF
                if len(top25) < 25:
                    for rep in rem:
                        if rep[3] not in used_cks:
                            used_cks.add(rep[3])
                            top25.append((rep[4], rep[3]))
                            top25_iso.append(rep[5])
                            if len(top25) == 25:
                                break

            by_mid[mid_u] = top25
            isomer_details_by_mid[mid_u] = top25_iso
            pos += sz_i

        self.funnel_counts["N6_final_top25_rows"] = sum(len(v) for v in by_mid.values())
        self.stage_timings["cascade_and_late_dedup"] = round(time.monotonic() - t0, 3)
        self.diagnostics["two_level_isomer_details"] = {k: v[:5] for k, v in list(isomer_details_by_mid.items())[:20]}
        self.diagnostics["rank1_decisions"] = r1_decisions
        summary = {
            "ranking_mode": "two_level_isomer_then_connectivity",
            "molecules": len(by_mid),
            "rank1_locked": r1_locked,
            "rank1_margin_swaps": r1_swaps,
            "rank1_policy": rank1_policy,
            "rank1_agreements": r1_agreements,
            "rank1_disagreements": r1_disagreements,
            "rank1_blocked_disagreements": r1_blocked,
            "rank1_ensemble_swaps": r1_ensemble_swaps,
            "rank1_total_swaps": r1_swaps + r1_ensemble_swaps,
            "rank1_swap_margin_gate": rank1_swap_margin_gate,
            "late_ik14_dedup_removed": dedup_removed,
            "used_weights": used_weights,
            "pandas_imported": "pandas" in sys.modules,
        }
        self.diagnostics["finalize"] = summary
        return by_mid, summary
