"""Adjudicacion por mayoria, empates UNRESOLVED y log del adjudicador.

Jerarquia QEvasion (codebook v2.0):
- Bajo ``Clear Reply`` la tecnica es siempre ``Explicit``.
- La tecnica se adjudica SOLO entre anotadores que votaron la claridad
  ganadora.
- Empates y casos sin mayoria se marcan ``UNRESOLVED`` y van a la cola de
  desacuerdos para el adjudicador humano, cuyo log se aplica con
  ``apply_adjudication_log``.
"""

from __future__ import annotations

from collections import Counter
from typing import Iterable

import pandas as pd

from .. import config
from ..schema import is_missing

UNRESOLVED = "UNRESOLVED"


def majority_vote(values: Iterable[str | None]) -> tuple[str | None, bool]:
    """Devuelve ``(etiqueta, resuelto)``.

    Un empate entre las dos etiquetas mas frecuentes se marca como no resuelto.
    """
    clean = [str(value) for value in values if not is_missing(value)]
    if not clean:
        return None, False

    counts = Counter(clean)
    ranking = counts.most_common()
    if len(ranking) > 1 and ranking[0][1] == ranking[1][1]:
        return None, False
    return ranking[0][0], True


def adjudicate_long(
    df: pd.DataFrame,
    unit_col: str = "pair_id",
    rater_col: str = "annotator",
    label_col: str = "clarity_label",
    prefix: str = "clarity",
) -> pd.DataFrame:
    """Colapsa anotaciones largas en una fila por unidad.

    Empates y unidades sin votos quedan con la etiqueta ``UNRESOLVED`` y
    ``{prefix}_resolved = False``.
    """
    rows: list[dict[str, object]] = []
    for unit, group in df.groupby(unit_col, sort=False):
        values = list(group[label_col])
        label, resolved = majority_vote(values)
        clean = [str(value) for value in values if not is_missing(value)]
        counts = Counter(clean)
        agreement = counts.most_common(1)[0][1] / len(clean) if clean else 0.0
        rows.append(
            {
                unit_col: unit,
                f"{prefix}_label": label if resolved else UNRESOLVED,
                f"{prefix}_resolved": resolved,
                f"{prefix}_n_raters": len(clean),
                f"{prefix}_agreement": round(agreement, 4),
                f"{prefix}_votes": "|".join(f"{key}:{value}" for key, value in sorted(counts.items())),
            }
        )
    return pd.DataFrame(rows)


def _constrained_evasion(
    df: pd.DataFrame,
    winners: dict[str, str],
    unit_col: str,
    rater_col: str,
) -> list[dict[str, object]]:
    """Adjudica la tecnica solo entre quienes votaron la claridad ganadora."""
    mapping = config.evasion_map()
    rows: list[dict[str, object]] = []
    for unit, group in df.groupby(unit_col, sort=False):
        winner = winners.get(str(unit), UNRESOLVED)
        base: dict[str, object] = {
            unit_col: unit,
            "evasion_resolved": False,
            "evasion_n_raters": 0,
            "evasion_agreement": 0.0,
            "evasion_votes": "",
        }
        if winner == UNRESOLVED:
            base["evasion_label"] = UNRESOLVED
            rows.append(base)
            continue

        if winner == "Clear Reply":
            base.update(
                {
                    "evasion_label": "Explicit",
                    "evasion_resolved": True,
                    "evasion_n_raters": int(group[rater_col].notna().sum()),
                    "evasion_agreement": 1.0,
                    "evasion_votes": f"Explicit:{int(group[rater_col].notna().sum())}",
                }
            )
            rows.append(base)
            continue

        voters = group[group["clarity_label"].fillna("").astype(str) == winner]
        clean = [str(value) for value in voters["evasion_label"] if not is_missing(value)]
        counts = Counter(clean)
        label, resolved = majority_vote(clean)
        valid = {technique for technique, clarity in mapping.items() if clarity == winner}
        if resolved and label not in valid:
            # Tecnica invalida para la claridad ganadora (p. ej. Explicit bajo
            # Ambivalent): se invalida para re-adjudicacion.
            label, resolved = None, False
        base.update(
            {
                "evasion_label": label if resolved else UNRESOLVED,
                "evasion_resolved": resolved,
                "evasion_n_raters": len(clean),
                "evasion_agreement": round(counts.most_common(1)[0][1] / len(clean), 4) if clean else 0.0,
                "evasion_votes": "|".join(f"{key}:{value}" for key, value in sorted(counts.items())),
            }
        )
        rows.append(base)
    return rows


def adjudicate_both(
    df: pd.DataFrame,
    unit_col: str = "pair_id",
    rater_col: str = "annotator",
    enforce_consistency: bool = True,
) -> pd.DataFrame:
    """Adjudica claridad y tecnica y las une por unidad.

    La tecnica se adjudica solo entre anotadores que votaron la claridad
    ganadora; bajo ``Clear Reply`` es siempre ``Explicit``. Empates y
    inconsistencias quedan ``UNRESOLVED`` para el adjudicador humano.
    """
    clarity = adjudicate_long(df, unit_col, rater_col, "clarity_label", "clarity")
    winners = {str(unit): str(label) for unit, label in zip(clarity[unit_col], clarity["clarity_label"])}
    evasion_rows = _constrained_evasion(df, winners, unit_col, rater_col)
    evasion = pd.DataFrame(evasion_rows)
    result = clarity.merge(evasion, on=unit_col, how="outer")

    if not enforce_consistency:
        # Modo legado: mayoria simple para la tecnica, sin jerarquia forzada.
        legacy = adjudicate_long(df, unit_col, rater_col, "evasion_label", "evasion")
        return clarity.merge(legacy, on=unit_col, how="outer")
    return result


def disagreement_queue(adjudicated: pd.DataFrame) -> pd.DataFrame:
    """Filas pendientes del adjudicador humano (etiqueta ``UNRESOLVED``)."""
    if adjudicated.empty:
        return adjudicated.copy()
    clarity_col = "clarity_label" if "clarity_label" in adjudicated.columns else None
    evasion_col = "evasion_label" if "evasion_label" in adjudicated.columns else None
    mask = pd.Series(False, index=adjudicated.index)
    if clarity_col:
        mask |= adjudicated[clarity_col].fillna("").astype(str) == UNRESOLVED
    if evasion_col:
        mask |= adjudicated[evasion_col].fillna("").astype(str) == UNRESOLVED
    return adjudicated[mask].copy()


def apply_adjudication_log(
    adjudicated: pd.DataFrame,
    log: pd.DataFrame,
) -> tuple[pd.DataFrame, int]:
    """Aplica las decisiones del adjudicador humano sobre el CSV adjudicado.

    El log usa las columnas de ``annotation/adjudication_log_template.csv``;
    se requieren ``pair_id`` y al menos una de ``decision_clarity`` /
    ``decision_evasion``. Tras aplicar, se re-impone la jerarquia: bajo
    ``Clear Reply`` la tecnica queda ``Explicit`` y una tecnica ``Explicit``
    bajo otra claridad vuelve a ``UNRESOLVED``.

    Returns:
        ``(adjudicado_actualizado, filas_del_log_aplicadas)``.
    """
    result = adjudicated.copy()
    if "pair_id" not in result.columns:
        raise ValueError("El CSV adjudicado debe incluir la columna 'pair_id'.")
    if "pair_id" not in log.columns:
        raise ValueError("El log del adjudicador debe incluir la columna 'pair_id'.")

    if "adjudicator" not in result.columns:
        result["adjudicator"] = ""
    if "adjudication_note" not in result.columns:
        result["adjudication_note"] = ""

    def _as_flag(value: object) -> str:
        if isinstance(value, str):
            return "True" if value.strip().lower() == "true" else "False"
        return "True" if bool(value) else "False"

    # Normalizar banderas a texto para que el CSV sea estable round-trip.
    for column in ("clarity_resolved", "evasion_resolved"):
        if column in result.columns:
            result[column] = result[column].map(_as_flag)
        else:
            result[column] = "False"

    applied = 0
    index_by_pair = {str(pair): idx for idx, pair in result["pair_id"].items()}
    for _, decision in log.iterrows():
        pair_id = str(decision.get("pair_id", ""))
        if pair_id not in index_by_pair:
            continue
        row_index = index_by_pair[pair_id]
        decision_clarity = str(decision.get("decision_clarity", "") or "").strip()
        decision_evasion = str(decision.get("decision_evasion", "") or "").strip()
        if decision_clarity:
            result.at[row_index, "clarity_label"] = decision_clarity
            result.at[row_index, "clarity_resolved"] = "True"
        if decision_evasion:
            result.at[row_index, "evasion_label"] = decision_evasion
            result.at[row_index, "evasion_resolved"] = "True"
        result.at[row_index, "adjudicator"] = str(decision.get("adjudicador", "") or "")
        result.at[row_index, "adjudication_note"] = str(decision.get("motivo", "") or "")
        applied += 1

    # Re-imponer la jerarquia tras las decisiones humanas.
    clarity_col = result["clarity_label"].fillna("").astype(str)
    clear = clarity_col == "Clear Reply"
    result.loc[clear, "evasion_label"] = "Explicit"
    result.loc[clear, "evasion_resolved"] = "True"
    wrong = (~clear) & (clarity_col != "") & (result["evasion_label"].fillna("").astype(str) == "Explicit")
    result.loc[wrong, "evasion_label"] = UNRESOLVED
    result.loc[wrong, "evasion_resolved"] = "False"
    return result, applied
