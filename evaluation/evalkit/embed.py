"""BAAI/bge-large-en-v1.5 on the CPU: 8-bit ONNX weights, CLS pooling, L2-normalised. Same model as app.py:90, but quantised and
local, because the Hugging Face Inference API used by the original scripts now requires payment."""
import numpy as np
from .paths import PRIVATE
REPO_ID, FILE = "Xenova/bge-large-en-v1.5", "onnx/model_quantized.onnx"
class Embedder:
    def __init__(self, threads=2):
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer
        get = lambda f: hf_hub_download(REPO_ID, f, local_dir=str(PRIVATE/"bge"))
        o = ort.SessionOptions(); o.intra_op_num_threads = threads
        self.s = ort.InferenceSession(get(FILE), o, providers=["CPUExecutionProvider"]); self.names = {i.name for i in self.s.get_inputs()}
        self.t = Tokenizer.from_file(get("tokenizer.json")); self.t.enable_truncation(512); self.t.no_padding()
    def __call__(self, text):
        e = self.t.encode(text); f = lambda x: np.array([x], np.int64)
        d = {"input_ids": f(e.ids), "attention_mask": f(e.attention_mask), "token_type_ids": f(e.type_ids)}
        v = self.s.run(None, {k: x for k, x in d.items() if k in self.names})[0][0, 0]
        return (v/np.linalg.norm(v)).tolist()
