"""테스트용 손으로 만든 정답·엔진 요구 생성기."""

from eval.normalize import normalize_engine, normalize_gold


def gold(rid, section, verdict, reasons=(), match=(), hard=(), missing=(), bulk=None,
         case="C1", doc="D-REQ-1", origin=None, edge=None):
    return normalize_gold({
        "requirement_id": rid,
        "case_id": case,
        "origin": origin,
        "source": {"document_id": doc, "section": section},
        "verdict": verdict,
        "reasons": list(reasons),
        "missing_conditions": list(missing),
        "match": {"test_item_ids": list(match), "hard_negatives": list(hard)},
        "gold": {"bulk_should_exclude": bulk, "edge_case": edge, "label_status": "final"},
    })


def engine(rid, section, verdict, reasons=(), candidates=(), matches=None, missing=(), bulk=(),
           case="C1", doc="D-REQ-1", origin=None):
    record = {
        "requirement_id": rid,
        "case_id": case,
        "origin": origin,
        "source": {"document_id": doc, "section": section},
        "verdict": verdict,
        "reasons": list(reasons),
        "missing_conditions": list(missing),
        "candidates": [{"test_item_id": t, "confidence": c} for t, c in candidates],
        "bulk_exclude_reasons": list(bulk),
    }
    if matches is not None:
        record["matches"] = list(matches)
    return normalize_engine(record)
