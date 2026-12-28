"""Metric definitions. Verified against hand-worked examples in tests/test_metrics.py."""
import math, re, unicodedata

def pct(values, q):
    """Linear-interpolation percentile (numpy default). None when there are no values."""
    v = sorted(x for x in values if x is not None)
    if not v:
        return None
    k = (len(v) - 1) * q / 100
    lo, hi = math.floor(k), math.ceil(k)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)

def summary(values, prefix=""):
    v = [x for x in values if x is not None]
    r = lambda x: None if x is None else round(x, 1)
    return {f"{prefix}n": len(v), f"{prefix}median_ms": r(pct(v, 50)),
            f"{prefix}p90_ms": r(pct(v, 90)), f"{prefix}max_ms": r(max(v) if v else None)}

def wilson(k, n, z=1.959964):
    if not n:
        return (None, None)
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    h = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (max(0.0, c-h), min(1.0, c+h))

def poisson_upper(k, exposure, conf=0.95):
    """One-sided exact upper bound on a rate given k events (3.0/exposure when k = 0)."""
    target, lo, hi = 1-conf, 0.0, 10.0 + 5*k
    cdf = lambda m: sum(math.exp(-m) * m**i / math.factorial(i) for i in range(k+1))
    for _ in range(200):
        mid = (lo+hi)/2
        lo, hi = (mid, hi) if cdf(mid) > target else (lo, mid)
    return hi / exposure

def normalize(text):
    """NFC, casefold, zero-width characters removed, punctuation and symbols become spaces.
    Combining marks (Indic vowel signs, virama) are kept. No transliteration, no digit mapping."""
    t = unicodedata.normalize("NFC", text or "").casefold()
    t = re.sub("[\u200b\u200c\u200d\ufeff]", "", t)
    t = "".join(" " if unicodedata.category(c)[0] in "PSZC" else c for c in t)
    return " ".join(t.split())

def graphemes(text):
    """Base character plus following combining marks, so one Hindi/Tamil akshara part is one unit."""
    out = []
    for c in text:
        if out and unicodedata.category(c).startswith("M"):
            out[-1] += c
        else:
            out.append(c)
    return out

def edits(ref, hyp):
    prev = list(range(len(hyp)+1))
    for i, a in enumerate(ref, 1):
        cur = [i]
        for j, b in enumerate(hyp, 1):
            cur.append(min(prev[j]+1, cur[j-1]+1, prev[j-1]+(a != b)))
        prev = cur
    return prev[-1]

def wer_counts(ref, hyp):
    r, h = normalize(ref).split(), normalize(hyp).split()
    return edits(r, h), len(r)

def cer_counts(ref, hyp):
    r = graphemes(normalize(ref).replace(" ", "")); h = graphemes(normalize(hyp).replace(" ", ""))
    return edits(r, h), len(r)

def kappa(a, b):
    """Unweighted Cohen's kappa. Returns (observed agreement, kappa); kappa None if undefined."""
    if len(a) != len(b):
        raise ValueError("unequal lengths")
    n = len(a)
    if not n:
        return None, None
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c)/n) * (b.count(c)/n) for c in set(a) | set(b))
    return po, (None if pe == 1 else (po-pe)/(1-pe))

def script_language(text):
    """Dominant script of a reply: eng / hin / tam, or None if no letters. Not a spoken-language check."""
    c = {"hin": 0, "tam": 0, "eng": 0}
    for ch in text or "":
        o = ord(ch)
        if 0x0900 <= o <= 0x097F: c["hin"] += 1
        elif 0x0B80 <= o <= 0x0BFF: c["tam"] += 1
        elif ch.isascii() and ch.isalpha(): c["eng"] += 1
    return max(c, key=c.get) if any(c.values()) else None
