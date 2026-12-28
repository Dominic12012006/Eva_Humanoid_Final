"""Hand-worked checks of every metric used in the reports."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from evalkit import metrics as m

def near(a, b, t=1e-3): assert abs(a-b) < t, (a, b)

def test_percentiles():
    assert m.pct([1, 2, 3, 4], 50) == 2.5
    near(m.pct(list(range(1, 11)), 90), 9.1)
    assert m.pct([None], 50) is None and m.pct([5, None], 90) == 5
    assert m.summary([10, None, 30]) == {"n": 2, "median_ms": 20.0, "p90_ms": 28.0, "max_ms": 30}

def test_wer():
    assert m.wer_counts("the cat sat", "the cat sat") == (0, 3)
    assert m.wer_counts("the cat sat", "the bat sat down") == (2, 3)     # 1 sub + 1 ins
    assert m.wer_counts("Hello, World!", "hello world") == (0, 2)        # punctuation and case ignored
    assert m.wer_counts("a b c", "") == (3, 3)

def test_indic():
    assert m.wer_counts("मेरा नाम क्या है?", "मेरा नाम क्या है") == (0, 4)
    assert m.wer_counts("என் பெயர் என்ன", "உன் பெயர் என்ன") == (1, 3)
    assert m.graphemes("कि") == ["कि"] and len(m.graphemes("தமிழ்")) == 3
    assert m.cer_counts("कि", "की") == (1, 1)                            # wrong vowel sign = 1 unit
    assert m.normalize("\u0958") == m.normalize("\u0915\u093c")          # precomposed = decomposed
    assert m.wer_counts("hello", "हेलो") == (1, 1)                        # no transliteration credit

def test_kappa():
    # 2x2: 20 yes/yes, 5 yes/no, 10 no/yes, 15 no/no -> po .7, pe .5, kappa .4
    a = ["y"]*25 + ["n"]*25; b = ["y"]*20 + ["n"]*5 + ["y"]*10 + ["n"]*15
    po, k = m.kappa(a, b); near(po, .7); near(k, .4)
    assert m.kappa(["y"]*3, ["y"]*3) == (1.0, None)                      # undefined, not 1
    near(m.kappa(list("abc"), list("abc"))[1], 1)
    # 3 categories: po=3/5, pe=(2*2+2*2+1*1)/25=.36
    near(m.kappa(list("aabbc"), list("aabcc")[:4]+["b"])[1], (.6-.36)/.64)

def test_intervals():
    lo, hi = m.wilson(8, 10); near(lo, .4902, .001); near(hi, .9433, .001)
    assert m.wilson(0, 0) == (None, None)
    near(m.poisson_upper(0, 1), 2.9957); near(m.poisson_upper(1, 1), 4.7439)

def test_script():
    assert m.script_language("Hello") == "eng" and m.script_language("नमस्ते SRM") == "hin"
    assert m.script_language("வணக்கம்") == "tam" and m.script_language("123") is None

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n)
