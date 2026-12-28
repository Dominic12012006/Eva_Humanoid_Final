"""Virtual microphone: a PulseAudio null sink whose monitor is what production's sr.Microphone opens.
Recorded speech is therefore captured in real time by the original VAD / phrase logic. Speakers are unaffected."""
import os, subprocess, wave
from .paths import SANDBOX
from .trace import TRACE
ROOM_TONE_RMS = 40

class VirtualMic:
    def __init__(self, name="eva_eval_mic"):
        self.name, self.mod = f"{name}_{os.getpid()}", None
    def __enter__(self):
        self.mod = subprocess.check_output(["pactl", "load-module", "module-null-sink", f"sink_name={self.name}",
                                            "rate=44100", f"sink_properties=device.description={self.name}"], text=True).strip()
        self.tone = self._room_tone()
        os.environ["PULSE_SOURCE"] = self.name + ".monitor"      # read by the ALSA pulse plug-in at open
        return self
    def _room_tone(self, rms=ROOM_TONE_RMS):
        """Continuous low-level noise. Digital silence would collapse Recognizer.energy_threshold, which no real mic does."""
        import numpy as np
        p = SANDBOX/f"room_tone_{rms}.wav"; p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            x = np.random.default_rng(1).normal(0, rms, 44100*3600).astype(np.int16)
            with wave.open(str(p), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(x.tobytes())
        return self.play_bg(p)
    def __exit__(self, *a):
        self.tone.terminate()
        subprocess.run(["pactl", "unload-module", self.mod], check=False)
    def play(self, wav):
        TRACE.emit("stimulus_start", file=os.path.basename(str(wav)))
        subprocess.run(["paplay", f"--device={self.name}", str(wav)], check=True, timeout=120)
        return TRACE.emit("stimulus_end")
    def play_bg(self, wav):
        return subprocess.Popen(["paplay", f"--device={self.name}", str(wav)])

def duration(wav):
    with wave.open(str(wav)) as w: return w.getnframes() / w.getframerate()
