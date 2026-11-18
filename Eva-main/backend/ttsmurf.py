import logging
import os
import threading
import queue
import pyaudio
from murf import Murf, MurfRegion
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

logger = logging.getLogger(__name__)

# ---------------- ROS NODE ---------------- #

_ros_node = None


class TTSROSNode(Node):
    def __init__(self):
        super().__init__('tts_helper_node')
        self.arm_pub = self.create_publisher(String, 'arm_state', 10)
        self.talk_pub = self.create_publisher(String, 'talk_state', 10)


def init_ros_node(executor=None):
    global _ros_node
    if _ros_node is None:
        _ros_node = TTSROSNode()
        if executor:
            executor.add_node(_ros_node)
    return _ros_node


# ---------------- CONFIG ---------------- #

SAMPLE_RATE = 24000
CHANNELS = 1
FORMAT = pyaudio.paInt16
BYTES_PER_SAMPLE = 2

FRAME_SIZE = 3840  # 80 ms stable Murf frame
QUEUE_MAX = 32     # jitter buffer depth

# ---------------- MURF CLIENT ---------------- #

client = Murf(
    api_key=os.getenv("MURF_API_KEY"),
    region=MurfRegion.IN   # use closest region
)

# ---------------- AUDIO PLAYER THREAD ---------------- #

def _audio_player(audio_q: queue.Queue, ros_node=None):
    pa = pyaudio.PyAudio()
    stream = None
    try:
        stream = pa.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=SAMPLE_RATE,
            output=True,
            frames_per_buffer=FRAME_SIZE
        )

        if ros_node is not None:
            msg = String()
            msg.data = "talking"
            ros_node.talk_pub.publish(msg)
            print("[ROS] talk_state -> talking")

        while True:
            frame = audio_q.get()
            if frame is None:
                break
            stream.write(frame)
    except Exception:
        logger.exception("audio player crashed")
    finally:
        if ros_node is not None:
            try:
                msg = String()
                msg.data = "not_talking"
                ros_node.talk_pub.publish(msg)
                print("[ROS] talk_state -> not talking")
            except Exception:
                logger.exception("failed to publish not_talking on cleanup")
        if stream is not None:
            try:
                stream.stop_stream()
                stream.close()
            except Exception:
                logger.exception("failed to close audio stream")
        try:
            pa.terminate()
        except Exception:
            logger.exception("failed to terminate PyAudio")

# ---------------- PUBLIC NON-BLOCKING FUNCTION ---------------- #

def play_streaming_audio(text: str, user: str = "", ros_node=None):
    """Non-blocking streaming TTS playback.
    Safe to call from other code.
    """
    if ros_node is not None:
        msg = String()
        if "hello" in user.lower():
            msg.data = "hello"
            ros_node.arm_pub.publish(msg)
            print("[ROS] arm_state -> hello")
        elif "bye" in user.lower():
            msg.data = "bye"
            ros_node.arm_pub.publish(msg)
            print("[ROS] arm_state -> bye")
        elif "handshake" in user.lower():
            msg.data = "handshake"
            ros_node.arm_pub.publish(msg)
            print("[ROS] arm_state -> handshake")

    audio_q = queue.Queue(maxsize=QUEUE_MAX)
    pcm_buffer = bytearray()

    # Start playback thread
    player_thread = threading.Thread(
        target=_audio_player,
        args=(audio_q, ros_node),
        daemon=True
    )
    player_thread.start()

    def producer():
        try:
            audio_stream = client.text_to_speech.stream(
                text=text,
                voice_id="Anisha",
                model="FALCON",
                sample_rate=SAMPLE_RATE,
                format="PCM"
            )
        except Exception:
            logger.exception("Murf TTS stream() failed")
            audio_q.put(None)
            return

        got_any_valid_chunk = False

        for chunk in audio_stream:
            if not chunk or len(chunk) != 3840:
                if ros_node is not None:
                    msg = String()
                    msg.data = "not_talking"
                    ros_node.talk_pub.publish(msg)
                    print("[ROS] talk_state -> not_talking")
                continue

            if not got_any_valid_chunk:
                got_any_valid_chunk = True
                if ros_node is not None:
                    msg = String()
                    msg.data = "talking"
                    ros_node.talk_pub.publish(msg)
                    print("[ROS] talk_state -> talking")

            # Accumulate PCM
            pcm_buffer.extend(chunk)

            # Ensure int16 alignment
            remainder = len(pcm_buffer) % BYTES_PER_SAMPLE
            if remainder:
                del pcm_buffer[-remainder:]

            # Emit fixed-size frames
            while len(pcm_buffer) >= FRAME_SIZE:
                frame = bytes(pcm_buffer[:FRAME_SIZE])
                del pcm_buffer[:FRAME_SIZE]
                audio_q.put(frame)

        # Flush remainder with silence padding
        if pcm_buffer:
            pad = FRAME_SIZE - len(pcm_buffer)
            pcm_buffer.extend(b"\x00" * pad)
            audio_q.put(bytes(pcm_buffer))

        # Signal playback end
        audio_q.put(None)

    # Run producer in background
    threading.Thread(target=producer, daemon=True).start()

# ---------------- EXAMPLE USAGE ---------------- #

if __name__ == "__main__":
    play_streaming_audio(
        "A link to the audio file will be returned in the response. "
        "You can use this link to download the audio file and use it wherever you need it. "
        "The audio file will be available for download for 72 hours after generation."
    )

    print("TTS started — main thread continues running.")
