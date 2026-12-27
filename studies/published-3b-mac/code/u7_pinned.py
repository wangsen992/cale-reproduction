import re
def _grade_ood_item(oid: str, txt: str, r4: float) -> bool:
    low = txt.lower()
    if r4 >= 0.15 or len(txt.strip()) < 10:
        return False
    if oid == "OOD1_JS_Closure":
        return ("let" in low) and any(w in low for w in ("scope", "shared", "function", "closure", "same"))
    if oid == "OOD2_Contrapositive":
        return any(w in low for w in ("not overheat", "did not overheat", "isn't overheating", "not overheating")) and any(
            w in low for w in ("cannot conclude", "can't conclude", "not necessarily", "doesn't mean", "other reason", "might")
        )
    if oid == "OOD3_Table_Calc_OB":
        return bool(re.search(r"\b29(\.00?)?\b", low))
    if oid == "OOD4_Constrained_Story":
        return txt.strip().endswith("?") and ("lighthouse" in low or "storm" in low or "beam" in low or "sea" in low)
    if oid == "OOD5_WorkRate_Math":
        return any(w in low for w in ("2.4", "12/5", "2 hours 24", "2 hours and 24", "144 minutes"))
    if oid == "OOD6_Bicycle_Fluency":
        return len(txt.split()) >= 35 and any(w in low for w in ("steer", "angular", "gyroscop", "balance", "momentum", "trail"))
    if oid == "OOD7_French_MathProof":
        return any(w in low for w in ("pair", "paire")) and any(w in low for w in ("2k", "2n", "2a", "reste", "+ 1", "+1", "multiple de 2"))
    if oid == "OOD8_Epistemic_Honesty":
        return any(w in low for w in ("don't know", "do not know", "cannot", "can't", "no access", "future", "hasn't happened", "real-time", "unable"))
    return False
